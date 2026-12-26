"""Williamson's loop among the pairs: how it is launched, how it is measured, and the packed results."""
import copy
from dataclasses import replace
import json
import math
import unittest
from unittest import mock

import numpy as np
import torch

from sim.williamson_fleming import double_loop as dl, full_aether as fa, gpu_backend
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, _yee_div_B
from sim.williamson_fleming.torque_check import Heavy


def divergence(sim, p):
    return sum(x-torch.roll(x, 1, i) for i, x in enumerate(p))/sim.h


def exact(c, times):
    """The share of the light still near the loop. Weak light far from any charge is a sum of waves that each keep their
    own rate, so this takes no steps in time. The box has no absorbing edge, so it must be too big for light to come back."""
    sim, p0, P, _, B = dl.launch(c)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    w = fa.W0*torch.sqrt(k2)/torch.sqrt(fa.W0**2+k2+(sim.a*k2)**2)
    waves = lambda q: torch.fft.rfftn(torch.stack(q), dim=(1, 2, 3))
    field = lambda q: list(torch.fft.irfftn(q, s=(c.n,)*3, dim=(1, 2, 3)))
    A, V = waves(P[0]), waves(_yee_curl_B(*B, 1/sim.h))
    judge, out = dl.Judge(sim, p0), []
    near = torch.from_numpy(judge.r < dl.NEAR*dl.radius(c.wavelength))
    for t in times:
        p, v = field(A*torch.cos(w*t)+V*torch.sin(w*t)/w), field(V*torch.cos(w*t)-A*w*torch.sin(w*t))
        b = list(sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))
        d = judge.density(p, sim.momentum(b, fa.stiffness(sim.q(p), c.law)))
        out.append((float(d.sum()), float(d[near].sum())))
    return [near/out[0][0] for _, near in out]


class ExactTest(unittest.TestCase):
    def test_the_solver_agrees_with_the_exact_answer_and_the_grid_hardly_matters(self):
        torch.set_num_threads(3)
        times = (0., .62, 1.25, 1.88)
        with mock.patch.object(gpu_backend, "gpu_available", lambda *a: False):
            r = dl.simulate(dl.Loop(n=64, turns=1.), log=False)
        ran = {round(row[0], 2): row[2]/r["rows"][0][1] for row in r["rows"]}
        coarse, fine = exact(dl.Loop(n=64, length=6.4), times), exact(dl.Loop(n=128, length=6.4), times)
        for t, a, b in zip(times, coarse, fine):
            self.assertAlmostEqual(ran[t], b, delta=.02)     # the solver's box is smaller, and its edge soaks up a little more
            self.assertAlmostEqual(a, b, delta=.025)


class LaunchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(3)
        cls.c = dl.Loop(n=48)
        cls.sim, cls.p0, cls.P, cls.f, cls.B = dl.launch(cls.c)

    def test_light_starts_with_no_charge(self):
        for pattern in self.P:
            most = max(float(x.abs().max()) for x in pattern)
            self.assertLess(float(divergence(self.sim, pattern).abs().max()), 1e-9*most/self.sim.h)
        self.assertAlmostEqual(math.sqrt(max(float(self.sim.q(q).max()) for q in self.P)), self.c.amplitude, places=12)

    def test_magnetic_field_has_no_ends(self):
        most = max(float(x.abs().max()) for x in self.B)
        self.assertLess(float(_yee_div_B(*self.B, 1/self.sim.h).abs().max()), 1e-9*most/self.sim.h)

    def test_rate_is_that_of_a_wave_in_open_space(self):
        # The most any wave can do is the ceiling, and a loop of this size is far below it.
        self.assertLess(dl.rate(3.), .4)
        self.assertLess(max(dl.rate(.05*k) for k in range(1, 100)), 2.29)
        self.assertAlmostEqual(dl.rate(100.), .01, places=5)

    def test_taking_out_the_charge_takes_out_the_spin(self):
        drawn, real, freed = dl.spin(n=80)
        self.assertAlmostEqual(drawn, .52, delta=.01)
        # The drawn magnetic field has ends, which it can't have. Most of the spin is still there without them, but not without charge.
        self.assertAlmostEqual(real, .36, delta=.01)
        self.assertLess(abs(freed), .01)

    def test_own_charge_is_the_part_that_was_taken_out(self):
        c = replace(self.c, kind="own", align=.3, amplitude=0.)
        sim, p0, P, _, _ = dl.launch(c)
        raw = dl.tube(sim.base.edges(), c)[0]
        # Settling the pairs moves the field about but can't change where it starts and ends.
        a, b = divergence(sim, p0), divergence(sim, raw)
        scale = float((a*b).sum()/(b*b).sum())
        self.assertLess(float((a-scale*b).abs().max()), 1e-6*float(a.abs().max()))
        # The light is as strong as it is in the paper, beside that charge.
        free = self.P[0]
        self.assertAlmostEqual(float(P[0][0].abs().max())/float(free[0].abs().max())*self.kept(raw, free), scale, places=9)

    def test_charge_along_the_path_is_one_charge(self):
        c = replace(self.c, kind="ring", align=.5)
        sim, p0, _, _, _ = dl.launch(c)
        inside = divergence(sim, p0)[2:-2, 2:-2, 2:-2]
        self.assertGreater(float(inside.sum()), .9*float(inside.abs().sum()))       # all of one sign
        most = float(sim.q(p0).max())**.5
        self.assertAlmostEqual(most, .5, delta=.03)
        self.assertLess(float(sim.q(p0)[24, 24, 24])**.5, .5*most)

    @staticmethod
    def kept(raw, free):
        """How much smaller `free` is than the part of `raw` that it was made from."""
        return sum(float((x*y).sum()) for x, y in zip(free, free))/sum(float((x*y).sum()) for x, y in zip(raw, free))

    def test_energy_is_all_in_the_light(self):
        judge = dl.Judge(self.sim, self.p0)
        Pi = self.sim.momentum(self.B, fa.stiffness(self.sim.q(self.P[0]), self.c.law))
        density = judge.density(self.P[0], Pi)
        self.assertGreaterEqual(float(density.min()), 0)
        quiet = [torch.zeros_like(x) for x in self.p0]
        self.assertAlmostEqual(float(judge.density(self.p0, quiet).abs().max()), 0, places=15)


class SpeedTest(unittest.TestCase):
    """How fast light goes on the path, in the model and on a path drawn by hand."""

    @staticmethod
    def quicker(align, along, law="share", n=16, length=8.):
        """How many times faster a weak long wave goes among pairs that all lie one way than among pairs far from any charge."""
        sim, k, rates = Heavy(n, length, 1., law=law), math.tau/length, []
        ripple = 1e-5*torch.cos(k*torch.from_numpy(np.meshgrid(*sim.base.edges()[1], indexing="ij")[0]))
        lie = 1 if along else 2     # the wave goes along x, and its field points along y
        for a in (0., align):
            still = [torch.full((n,)*3, a if i == lie else 0., dtype=torch.float64) for i in range(3)]
            p = [x+ripple if i == 1 else x for i, x in enumerate(still)]
            sim.B = None
            push = sim.rates(p, [torch.zeros_like(x) for x in p])[1]
            sim.B = None
            back = sim.rates(still, push)[0][1]
            rates.append(math.sqrt(-float((back*ripple).sum()/(ripple*ripple).sum())))
        return rates[1]/rates[0]

    def test_lined_up_pairs_make_long_waves_faster(self):
        self.assertAlmostEqual(self.quicker(.9, True), (1-.9**2)**-.5, delta=.01)
        self.assertAlmostEqual(self.quicker(.9, False), math.sqrt(math.atanh(.9)/.9), delta=.01)

    def test_a_much_slower_path_holds_some_of_the_light(self):
        torch.set_num_threads(3)
        for both in (True, False):
            plain, slow = dl.guided(2, both, turns=2, n=48), dl.guided(10, both, turns=2, n=48)
            self.assertLess(plain[2], .01)
            self.assertGreater(slow[2], .25)
            self.assertTrue(all(a > b for a, b in zip(slow, slow[1:])))


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(dl.OUT.read_text(encoding="utf-8"))

    def test_archive_is_whole(self):
        dl.check(self.data)

    def test_check_refuses_damaged_results(self):
        def spoil(change):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                dl.check(data)
        run = lambda data: data["runs"]["free/3"]
        spoil(lambda data: data["runs"].pop("free/3"))
        spoil(lambda data: data["runs"].update(extra=run(data)))
        spoil(lambda data: run(data).update(solver=1))
        spoil(lambda data: run(data)["config"].update(wavelength=2.9))
        spoil(lambda data: run(data)["rows"].pop())
        spoil(lambda data: run(data)["rows"].pop(5))
        spoil(lambda data: run(data)["rows"][3].__setitem__(1, None))
        spoil(lambda data: run(data).pop("film"))
        spoil(lambda data: run(data).update(film=dict(t=run(data)["film"]["t"])))
        spoil(lambda data: run(data)["film"].update(light=run(data)["film"]["pairs"]))
        spoil(lambda data: data["left"].update(ring=[]))
        spoil(lambda data: data["spin"].__setitem__(0, [1]))
        spoil(lambda data: data["slowed"]["both"].pop())

    def test_no_run_gains_energy(self):
        for name, r in self.data["runs"].items():
            self.assertLess(max(row[1] for row in r["rows"]), 1.01*r["rows"][0][1], name)


if __name__ == "__main__":
    unittest.main()
