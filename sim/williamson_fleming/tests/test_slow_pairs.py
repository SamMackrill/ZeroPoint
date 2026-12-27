"""Light slowed near a charge, run in 3D: the solver, the camera and the packed results."""
import copy
import json
import math
import unittest

import numpy as np
import torch

from sim.williamson_fleming import slow_light as sl, slow_pairs as sp
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E
from sim.williamson_fleming.torque_check import Heavy
from sim.williamson_fleming.tests.test_torque_check import TorqueTests


def begin(n, length, slow, law="share", size=.4, **more):
    """A box of smooth, tangled pairs on the move."""
    sim = sp.Slowed(n, length, 1., dt=.01, law=law, slow=slow, **more)
    p, B = TorqueTests.start(None, sim, size)
    return sim, p, sim.begin(p, B)


class SolverTests(unittest.TestCase):
    def test_the_magnetic_constant_is_the_one_in_slow_light(self):
        p, step = np.array([.2, .6, .9]), 1e-6
        for law in ("share", "barrier"):
            for m in (.5, 1., 2.):
                sim = sp.Slowed(8, 1., 1., law=law, slow=m)
                M, slope = sim.magnetic(p*p)
                np.testing.assert_allclose(M, sl.along(p, law)**m, rtol=1e-12)
                np.testing.assert_allclose(slope, (sim.magnetic(p*p+step)[0]-sim.magnetic(p*p-step)[0])/(2*step), rtol=1e-6)

    def test_nothing_changes_when_the_magnetic_constant_stays_put(self):
        sim, p, Pi = begin(16, 1., 0.)
        plain = Heavy(16, 1., 1., dt=.01, law="share")
        for x, y in zip(sum(sim.march(p, Pi, 10, .01), []), sum(plain.march(p, Pi, 10, .01), [])):
            np.testing.assert_allclose(x, y, atol=1e-7*float(y.abs().max()))

    def test_energy_is_kept(self):
        """It wouldn't be without the pull that the field gives the pairs when M depends on them."""
        for law, m in (("share", 1.), ("barrier", 1.), ("share", 2.)):
            sim, p, Pi = begin(20, 1., m, law, loss=False)
            before, _, peak = sim.energy(p, Pi)
            self.assertGreater(peak, .3)
            after = sim.energy(*sim.advance(p, Pi, 60))[0]
            self.assertAlmostEqual(after/before, 1, delta=3e-4)
            q, Q = p, Pi
            pull, sim.flux = sim.flux, lambda H: 0*pull(H)
            for _ in range(6):
                q, Q = sim.advance(q, Q, 10)
            sim.flux = pull
            self.assertGreater(abs(sim.energy(q, Q)[0]/before-1), 3e-3)

    def test_energy_the_light_adds_counts_the_same_as_the_whole(self):
        sim, p, Pi = begin(16, 1., 1.)
        still = [.3*x for x in p]
        p0 = still
        _, G, M, _ = sim.stiff(p)
        B = sim.field(Pi, G, M)
        both, alone = sim.density(p, B).sum(), sim.density(p0, [0*b for b in B]).sum()
        pull = sum(float((sim.edges(sim.stiff(p0)[0])[i]*p0[i]*(p[i]-p0[i])).sum()) for i in range(3))
        self.assertAlmostEqual(float(sim.density(p, B, p0).sum()), float(both-alone)-pull, delta=1e-9*float(both))

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_graphics_card_gives_the_same_answer(self):
        for law, m, n in (("share", 1., 20), ("share", 2., 24), ("barrier", 1., 32), ("share", 0., 20)):
            sim, p, Pi = begin(n, n/20, m, law)
            k2 = sim.k2.clone()
            k2[0, 0, 0] = 1
            part = lambda x: sim.base._inverse(list(_yee_curl_E(*_yee_curl_B(*x, 1/sim.h), 1/sim.h)), k2)
            slow, fast = sim.march(p, Pi, 40, .0025), sp.engine(sim, n == 24).advance(p, Pi, 10)
            for x, y in ((slow[0], fast[0]), (part(slow[1]), part(fast[1]))):
                size = max(float(a.abs().max()) for a in x)
                self.assertLess(max(float((a-b).abs().max()) for a, b in zip(x, y)), 2e-6*size, (law, m, n))


class CameraTests(unittest.TestCase):
    def test_a_film_gives_back_what_it_saw(self):
        """Pairs keep their places in the film while the box goes along with the charge."""
        c = sp.Slow(n=32, length=1.)
        camera, n, h, w = sp.Camera(c, 1.), 32, 1/32, 3.
        swing = lambda x, y, t: .1*np.exp(-40*((x-.04*t)**2+y*y))
        for i, gone in ((0, 0), (50, 0), (100, 1), (200, 2)):
            t = i*c.step
            face, mid = (np.arange(n)-n//2+gone)*h, (np.arange(n)-n//2+gone+.5)*h
            y, z = (np.arange(n)-n//2)*h, np.zeros(n)
            cube = lambda x, y, f: torch.from_numpy(np.repeat(f(*np.meshgrid(x, y, indexing="ij"))[:, :, None], n, 2))
            fields = lambda f: [cube(mid, y, f), cube(face, y+h/2, lambda *q: 2*f(*q)), cube(face, y, lambda *q: 0*q[0])]
            camera(i, gone, fields(lambda x, y: .5*swing(x, y, t)), fields(lambda x, y: swing(x, y, t)), fields(lambda x, y: 0*x), w)
        film = json.loads(json.dumps(camera.pack()))
        self.assertEqual((film["t"], film["first"]), ([0., 1., 2.], [-13, -12, -11]))
        seen = sp.unpack(film)
        self.assertEqual(seen.shape, (6, 3, 27, 27))
        y = np.arange(-13, 14)*h
        for k, first in enumerate(film["first"]):
            x = np.arange(first, first+27)*h
            want = swing(*np.meshgrid(x, y, indexing="ij"), film["t"][k])
            for part, share in ((0, .5), (1, 1.), (2, 1.), (3, 2.)):
                np.testing.assert_allclose(seen[part, k], share*want, atol=.012)


@unittest.skipUnless(sp.OUT.exists(), "needs the packed results")
class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(sp.OUT.read_text(encoding="utf-8"))
        cls.runs = cls.data["runs"]

    def test_the_results_are_whole(self):
        sp.check(self.data)
        def spoil(change):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                sp.check(data)
        spoil(lambda d: d.update(solver=0))
        spoil(lambda d: d["runs"].pop("bare"))
        spoil(lambda d: d["films"].pop("last/1/0.02/128"))
        spoil(lambda d: d["runs"]["bare"]["config"].update(amplitude=.03))
        spoil(lambda d: d["runs"]["bare"]["rows"].pop())
        spoil(lambda d: d["runs"]["bare"]["rows"][3].__setitem__(1, None))
        spoil(lambda d: d["films"]["glide/1/0.002"].update(differs=.2))
        spoil(lambda d: d["films"]["glide/1/0.002"]["t"].pop(5))

    def test_the_rates_match_the_ones_worked_out_from_the_shape(self):
        for name, k in (("finer", 4), ("crests/2", 2), ("crests/3", 3), ("crests/5", 5)):
            f = sl.light("through", "share", 1., 1., .9, k, points=2*sl.POINTS, span=2*sl.SPAN)[0]
            self.assertAlmostEqual(self.runs[name]["f"], f, places=9)

    def test_what_the_study_says(self):
        near = lambda name: self.runs[name]["rows"][-1][-1 if name.startswith(("glide", "walk")) else 1]
        lasts = self.runs["last/1/0.02/128"]
        self.assertIsNone(lasts["tenth_gone"])
        self.assertGreater(lasts["rows"][-1][2], .98)
        self.assertLess(near("bare"), .06)
        self.assertLess(near("crests/1"), .01)
        self.assertGreater(min(near(f"crests/{k}") for k in (2, 3, 5)), .95)
        self.assertGreater(min(near("glide/1/0.001"), near("glide/1/0.002")), .99)
        self.assertLess(near("glide/1/0.004"), .7)
        self.assertGreater(min(near(f"glide/0/{d}") for d in (.001, .002, .004, .006)), .99)
        self.assertEqual({k for k in self.runs if k.startswith("glide") and self.runs[k]["failed"] is not None}, {"glide/1/0.006", "glide/1/0.01", "glide/0/0.01"})
        self.assertGreater(self.runs["loop/0"]["rows"][-1][1], 5*self.runs["loop/1"]["rows"][-1][1])


if __name__ == "__main__":
    unittest.main()
