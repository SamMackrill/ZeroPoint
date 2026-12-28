"""Light slowed near a charge, run in 3D: the solver, the camera and the packed results."""
import copy
import json
import math
from types import SimpleNamespace
import unittest

import numpy as np
import torch

from sim.williamson_fleming import gradual as gr, handover as ho, slow_light as sl, slow_pairs as sp
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_slow import SlowStages
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E
from sim.williamson_fleming.torque_check import Heavy, ahead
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
            # The card takes up to ten steps in one, and its waves then slip by some millionths of a turn. Shorter steps leave that out.
            slow, short = sim.march(p, Pi, 40, .0025), sp.Slowed(n, n/20, 1., dt=.005, law=law, slow=m)
            fast = sp.engine(short, n == 24).advance(p, Pi, 20)
            for x, y in ((slow[0], fast[0]), (part(slow[1]), part(fast[1]))):
                size = max(float(a.abs().max()) for a in x)
                self.assertLess(max(float((a-b).abs().max()) for a, b in zip(x, y)), 2e-6*size, (law, m, n))

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_the_processor_can_take_over_and_hand_back(self):
        sim, p, Pi = begin(24, 1.2, 1.)
        ends = []
        for take_over in (False, True):
            run = sp.engine(sim, True)
            run.load(p, Pi)
            run.go(2)
            if take_over:
                run.stages.creep(sim.dt)
            else:
                run.go(1)
            run.go(2)
            ends.append(run.state())
        for x, y in zip(sum(ends[0], []), sum(ends[1], [])):
            self.assertLess(float((x-y).abs().max()), 2e-6*max(float(a.abs().max()) for a in ends[0][0]+ends[0][1]))

    def test_pairs_that_pass_on_the_very_last_step_are_noticed(self):
        sim, over, kept = sp.Slowed(8, 1., 1.), [torch.full((8,)*3, x) for x in (1.01, 0., 0.)], []
        cpu = SimpleNamespace(march=lambda *_: (over, over), stiff=sim.stiff)
        stages = SimpleNamespace(gpu=SimpleNamespace(cpu=cpu, state=lambda: (over, over), load=lambda *_, **__: kept.append(1)), time=0., short=0)
        self.assertRaises(FloatingPointError, SlowStages.creep, stages, .01)
        self.assertEqual((kept, stages.time), ([], 0.))

    def test_pairs_near_full_alignment_still_have_a_field(self):
        """There M rises steeply over a few cells, and its average says little."""
        sim, p, _ = begin(24, 1.2, 2.)
        p = [.995/math.sqrt(float(sim.q(p).max()))*x for x in p]
        B = _yee_curl_E(*(.01*x for x in p), 1/sim.h)
        _, G, M, _ = sim.stiff(p)
        got = sim.field(sim.momentum(B, G, M), G, M, 1e-9)
        self.assertLess(max(float((a-b).abs().max()) for a, b in zip(got, B)), 1e-6*max(float(x.abs().max()) for x in B))


class LaunchTests(unittest.TestCase):
    def test_light_sets_off_just_as_its_pattern_says(self):
        """Its B has no ends and no average, comes back from its own momentum, and moves the pairs as the second pattern says."""
        far = lambda a, b: math.sqrt(sum(float(((x-y)**2).sum()) for x, y in zip(a, b))/sum(float((y**2).sum()) for y in b))
        for c in (sp.Slow(1., amplitude=.05, n=40), sp.Slow(2., 3, amplitude=.02, n=40, tilt=45., launch=1.), sp.Path(1., amplitude=.05, n=40)):
            sim = sp.Slowed(c.n, c.length, c.beta, law=c.law, slow=c.slow)
            if isinstance(c, sp.Path):
                p0, P, f, B = sp.looped(sim, c)
            else:
                p0, _, P, f, _, B = sp.through(sim, c)
            top = max(float(x.abs().max()) for x in B)
            self.assertLess(float(sum((ahead(x, i)-x) for i, x in enumerate(B)).abs().max()), 1e-6*top)
            self.assertLess(max(abs(float(x.mean())) for x in B), 1e-9*top)
            p = [a+b for a, b in zip(p0, P[0])]
            _, G, M, _ = sim.stiff(p)
            got = sim.field(sim.begin(p, B), G, M, 1e-9)
            self.assertLess(far(got, B), 1e-7)
            self.assertLess(far(_yee_curl_B(*sim.drive(got, M), 1/sim.h), [math.tau*f*x for x in P[1]]), 1e-7)

    def test_a_launch_that_was_not_found_says_so(self):
        sim, p, _ = begin(16, 1., 1.)
        with self.assertRaises(RuntimeError):
            sp.easiest(sim, _yee_curl_B(*p, 1/sim.h), sim.stiff(p)[2], rounds=1)

    def test_light_askew_to_the_grid_is_the_same_light_turned(self):
        """A quarter turn takes the grid to itself, so there light turned by it must match, place for place."""
        c = sp.Slow(1., n=24)
        sim = sp.Slowed(c.n, c.length, c.beta, law=c.law, slow=c.slow)
        flat, up = (sp.through(sim, sp.Slow(1., n=24, tilt=t))[2] for t in (0., 90.))
        # z goes to y, and y to -z. A z that was on a corner stays on one, so compare the parts along x, on faces of the same kind.
        flip = lambda x: torch.roll(x.flip(2), 1, 2)
        for a, b in zip(flat, up):
            np.testing.assert_allclose(b[0][1:, 1:, 1:], flip(a[0].transpose(1, 2))[1:, 1:, 1:], atol=1e-12)


class WalkTests(unittest.TestCase):
    def test_a_gentle_start_gets_up_to_speed_and_no_faster(self):
        c = sp.Walk(.01, .1, 500, after=0., ramp=20.)
        places = np.array([c.place(k) for k in range(501)])
        steps = np.diff(places)
        self.assertEqual(places[0], 0)
        self.assertLess(steps[0], 1e-5)
        self.assertLessEqual(steps.max(), .01+1e-12)
        np.testing.assert_allclose(steps[200:], .01)
        moves = gr.moves(c)
        self.assertAlmostEqual(sum(share*(b-a) for a, b, share, _ in moves.values()), places[-1])
        self.assertEqual(gr.moves(sp.Walk(.01, .1, 30)), gr.moves(gr.Relay(.01, .1, 30)))

    def test_moving_light_is_weighed_like_light_round_a_still_charge(self):
        c = sp.Slow(1., amplitude=.05, n=32)
        sim, bare = (sp.Slowed(c.n, c.length, c.beta, law=c.law, slow=c.slow) for _ in range(2))
        p0, _, P, _, _, B = sp.through(sim, c)
        p = [a+b for a, b in zip(p0, P[0])]
        sim.B, bare.B = B, [torch.zeros_like(x) for x in B]
        whole, near = sp.Kit().weigh([sim, bare], [(p, None), (p0, None)], 0., 0)
        d = sim.density(p, B, p0)
        self.assertAlmostEqual(whole, float(d.sum())*sim.h**3, delta=1e-12*whole)
        x = np.meshgrid(*(sim.base.xv,)*3, indexing="ij")
        self.assertAlmostEqual(near, float(d[torch.from_numpy(sum(y*y for y in x) < sp.NEAR**2)].sum())*sim.h**3, delta=1e-12*whole)

    def test_a_run_says_which_copy_broke(self):
        class Stub:
            """Goes nowhere, and breaks when told to."""
            def __init__(self, sim):
                self.sim, self.fails = sim, False
            def load(self, p, Pi, fresh=True):
                self.now = p, Pi
            def follow(self, other):
                pass
            def go(self, steps):
                if self.fails:
                    raise FloatingPointError
            def hand(self, change, share):
                return 2.
            def state(self):
                return self.now
            def solved(self):
                return [0*x for x in self.now[0]]
        class Fragile(sp.Kit):
            def engine(self, sim):
                stub = Stub(sim)
                stub.fails = self.fails == self.count
                self.count += 1
                return stub
        for fails, says in ((0, "with light"), (1, "without light"), (None, "handing on")):
            kit = Fragile()
            kit.fails, kit.count = fails, 0
            c = sp.Walk(.01, .1, 2, n=16, length=1., after=0.)
            r = ho.simulate(c, log=False, moves=gr.moves(c), kit=kit)
            self.assertEqual(r["broke"], says)
            self.assertIsNotNone(r["failed"])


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
        spoil(lambda d: d["runs"]["bare"].update(rows=[d["runs"]["bare"]["rows"][i] for i in (0, -1)]))
        spoil(lambda d: d["runs"]["bare"].update(f=float("nan")))
        spoil(lambda d: d["runs"]["bare"].update(half_gone=50.))
        for t in (None, 0., 16., 17.):
            spoil(lambda d: d["runs"]["last/1/0.05/160"].update(shape_tenth_gone=t))
        spoil(lambda d: d["runs"]["glide/1/0.002"].update(speed=.05))
        spoil(lambda d: d["runs"]["glide/1/0.002"]["rows"][9].__setitem__(1, 0.))
        spoil(lambda d: d["runs"]["glide/0/0.01"].update(broke=None))
        spoil(lambda d: d["runs"]["gentle/1/0.002"].update(heft=None))
        spoil(lambda d: d["runs"]["gentle/1/0.002"]["heft"].reverse())
        spoil(lambda d: d["columns"].update(still=["t", "shape", "near"]))
        other = self.data["films"]["gentle/0/0.002"]
        spoil(lambda d: d["films"]["gentle/0/0.001"].update(blob=other["blob"]))
        spoil(lambda d: d["films"]["gentle/1/0.002"].update(apart=.05))
        spoil(lambda d: d["films"]["gentle/1/0.002"]["first"].__setitem__(5, 0))
        # Even with a fresh seal
        def reseal(name, **change):
            def spoiled(d):
                d["films"][name].update(change)
                d["films"][name]["seal"] = sp.seal(d["films"][name])
            return spoiled
        film = self.data["films"]["gentle/1/0.002"]
        spoil(reseal("gentle/1/0.002", first=[film["first"][0]]*len(film["first"])))
        spoil(reseal("gentle/1/0.002", t=[film["t"][0], *film["t"][:-1]]))
        spoil(reseal("gentle/1/0.002", side=film["side"]-2))
        spoil(lambda d: d["films"]["gentle/1/0.002"].update(differs=.2))
        spoil(lambda d: d["films"]["gentle/1/0.002"]["t"].pop(5))

    def test_light_turns_as_fast_as_its_shape_says(self):
        """To 2%. The gap shrinks with finer cells and with a wider box, which squeezes the charge's field less."""
        for name, k, m, near in (("finer", 4, 1., .011), ("crests/2", 2, 1., .02), ("crests/3", 3, 1., .02), ("crests/5", 5, 1., .02), ("still/0/0.02", 4, 0., .02)):
            f = sl.light("through", "share", 1., m, .9, k, points=2*sl.POINTS, span=2*sl.SPAN)[0]
            self.assertAlmostEqual(self.runs[name]["f"], f, places=9)
            self.assertAlmostEqual(self.runs[name]["turns"]/f, 1, delta=near)

    def test_what_the_study_says(self):
        near = lambda name: self.runs[name]["rows"][-1][3 if name.startswith(("glide", "gentle", "walk")) else 1]
        lasts = self.runs["last/1/0.02/128"]
        self.assertIsNone(lasts["tenth_gone"])
        self.assertGreater(lasts["rows"][-1][2], .98)
        self.assertLess(near("bare"), .06)
        self.assertLess(near("crests/1"), .01)
        self.assertGreater(min(near(f"crests/{k}") for k in (2, 3, 5)), .95)
        # Strong light breaks up at the same time on the two finest grids, in a wider box, and askew to the grid
        ends = [self.runs["last/1/0.05"+k]["shape_tenth_gone"] for k in ("/128", "/160", "/wider", "/askew")]
        self.assertLessEqual(max(ends)-min(ends), 1)
        at = lambda name, t: np.interp(t, *np.array(self.runs[name]["rows"])[:, :2].T)
        self.assertAlmostEqual(at("last/1/0.05/128", 40), at("last/1/0.05/160", 40), delta=.02)
        self.assertEqual([round(near("last/1/0.05"+k), 2) for k in ("/128", "/askew")], [.24, .17])
        # A charge sped up gently takes its light along at up to 10% of c if it doesn't slow it, and loses some if it does
        self.assertGreater(min(near(f"gentle/0/{d:g}") for d in (.001, .002, .004, .006, .01)), .95)
        self.assertLess(max(near(f"gentle/0/{d:g}") for d in (.02, .03)), .05)
        for d in (.004, .006):
            self.assertTrue(.7 < near(f"gentle/1/{d:g}") < .85)
        broken = {k for k in self.runs if k.startswith("gentle") and self.runs[k]["failed"] is not None}
        self.assertEqual(broken, {"gentle/1/0.01", "gentle/1/0.02", "gentle/1/0.03"})
        for name in broken:         # all at about a tenth of c
            r = self.runs[name]
            s = r["failed"]/r["config"]["ramp"]
            self.assertTrue(.095 < r["speed"]*(3*s*s-2*s**3) < .11)
            self.assertIn(r["broke"], ("with light", "handing on"))
        # Slowing light makes the charge heavier, but the light it holds has its momentum backwards
        heft = lambda m: {r["speed"]: r["heft"] for k, r in self.runs.items() if k.startswith(f"gentle/{m}") and r["heft"]}
        for v, (own, *_) in heft(0).items():
            self.assertAlmostEqual(own, 1.4, delta=.05)
        for v, (own, light, _, most) in heft(1).items():
            self.assertAlmostEqual(own, 2.5, delta=.03)
            self.assertLess(light, -30)
            self.assertTrue(most < 0 or v == .06)
        self.assertGreater(near("glide/0/0.004"), 1.2)      # set off at once, the light gains energy
        self.assertGreater(self.runs["loop/0"]["rows"][-1][1], 5*max(self.runs[f"loop/{m}"]["rows"][-1][1] for m in (1, 2)))
        self.assertEqual({k for k in self.runs if k.startswith("glide") and self.runs[k]["broke"]}, {"glide/1/0.006", "glide/1/0.01", "glide/0/0.01"})


if __name__ == "__main__":
    unittest.main()
