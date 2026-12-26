import json
import math
import unittest
from dataclasses import replace
from unittest import mock

import numpy as np

from sim.williamson_fleming import collocation as co, full_aether as fa, gpu_spectrum, gradual as gr, handover as ho
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU
from sim.williamson_fleming.tests import test_torque_check
from sim.williamson_fleming.torque_check import Heavy


class MethodTests(unittest.TestCase):
    def test_nothing_is_damped_and_turns_are_timed_better_than_by_runge_kutta(self):
        c, b, A = co.gauss(co.STAGES)
        self.assertLess(abs(A.sum(1)-c).max(), 1e-14)
        for f in (2.4, 3.2):
            z = 2j*math.pi*f*.1
            step = 1+z*b@np.linalg.solve(np.eye(len(c))-z*A, np.ones(len(c)))
            y = z/10
            old = (1+y+y**2/2+y**3/6+y**4/24)**10
            self.assertAlmostEqual(abs(step), 1, delta=1e-14)
            self.assertLess(abs(step-np.exp(z)), abs(old-np.exp(z)))

    def test_an_interval_that_sticks_is_halved_and_then_marched(self):
        done = []

        def solve(m):
            if m > 2 or sum(x for _, x in done) >= 6:
                raise co.Stuck
            done.append(("solve", m))
        co.cover(8, 1, solve, lambda m: done.append(("march", m)))
        self.assertEqual(done, [("solve", 2)]*3+[("march", 1)]*2)

    def test_intervals_shorten_near_full_alignment_in_strong_light_and_with_the_step(self):
        for law in ("share", "barrier", "plain"):
            pace = co.Pace(Heavy(8, 1., 1., dt=.01, law=law))
            self.assertAlmostEqual(pace.longest(.01), .1)
            self.assertAlmostEqual(co.Pace(Heavy(8, 1., 1., dt=.0025, law=law)).longest(.01), .05)
            if law != "plain":
                self.assertLess(pace.longest(.95), .07)
            pace.check(.02, .1)
            self.assertEqual(pace.parts(.01, 10), 1)
            self.assertRaises(co.Stuck, pace.check, .4, .1)
            self.assertGreater(pace.parts(.01, 10), 1)


class SolverTests(unittest.TestCase):
    def test_strong_waves_are_followed_better_than_by_runge_kutta(self):
        for law, size in (("share", .4), ("share", .8), ("barrier", .6), ("barrier", .9)):
            sim = Heavy(20, 1., 1., dt=.01, law=law)
            p, B = test_torque_check.TorqueTests().start(sim, 1.)
            k = size/float(sim.q(p).max())**.5
            p, B = [k*x for x in p], [k*x for x in B]
            Pi = sim.momentum(B, fa.stiffness(sim.q(p), law))
            best = sim.march(p, Pi, 80, .0025)[0]
            error = lambda x: max(float((a-b).abs().max()) for a, b in zip(x, best))
            old = error(sim.march(p, Pi, 20, .01)[0])
            self.assertLess(error(sim.advance(p, Pi, 20)[0]), old)
            if gpu_available("float64"):
                self.assertLess(error(HeavyGPU(sim).advance(p, Pi, 20)[0]), old)

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_a_walk_comes_out_the_same_on_the_card(self):
        """With and without light, through handovers, and with the box moving along with the charge."""
        for law in ("share", "barrier"):
            c = gr.Relay(.1, .8, 2, after=.4, n=24, align=.6, every=.4, law=law)
            card = ho.simulate(c, log=False, moves=gr.moves(c))
            with mock.patch.object(ho, "gpu_available", return_value=False):
                plain = ho.simulate(c, log=False, moves=gr.moves(c))
            self.assertIsNone(card["failed"])
            a, b = (np.array(r["rows"]) for r in (card, plain))
            self.assertGreater(b[-1, 1], 2/24)
            for x, y, name in zip(a.T, b.T, ho.COLUMNS):
                self.assertLess(abs(x-y).max(), 2e-5*abs(y).max()+1e-12, name)

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_guesses_stay_sound_when_intervals_vary_in_length(self):
        """The dot products between all past intervals must be right, and rounding in the guess must give B no divergence. The
        loss would pass that on to the momentum."""
        sim = Heavy(24, 1.2, 1., dt=.01, law="share")
        p, B = test_torque_check.TorqueTests().start(sim, .4)
        engines = HeavyGPU(sim), HeavyGPU(sim)
        for size, e in zip((1., .99), engines):
            q = [size*x for x in p]
            e.load(q, sim.momentum([size*x for x in B], fa.stiffness(sim.q(q), sim.law)))
        engines[0].follow(engines[1])
        for steps in (10, 5, 1, 10, 10, 3, 5, 10, 1, 5, 10):
            for e in engines[::-1]:
                e.go(steps)
        for e in engines:
            s, n = e.stages, sim.n
            past = e.buffers["past"].read(e.queue, np.empty((s.keep+1, 3*s.s+6, n*n, n), np.float32)).astype(float)
            rows = (np.arange(n)[:, None]*n+4*np.arange(n//4)+np.arange(n)[:, None] % 4).ravel()      # a quarter, as the card does
            slots = [q["slot"] for q in s.past]
            x = past[slots][:, 3*s.s:, rows].reshape(len(slots), -1)
            np.testing.assert_allclose(s.gram[np.ix_(slots, slots)], 4*x@x.T, rtol=1e-9, atol=1e-12*abs(s.gram).max())
            for i in range(s.s):
                b = e.buffers[f"B{i}"].read(e.queue, np.empty((3, n, n, n)))
                self.assertLess(abs(sum(np.roll(y, -1, k)-y for k, y in enumerate(b))).max(), 1e-12*abs(b).max())

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_a_charge_handed_on_in_short_steps_follows_the_archive(self):
        """Wild guesses once broke this run at 18.35 T0. The archive has it whole until 91."""
        c = dict(gr.cases())["walk/0.05/2.5"]
        moves = {k: v for k, v in gr.moves(c).items() if k <= 2000}
        r = ho.simulate(replace(c, hops=8, after=0.), log=False, moves=moves)
        old = np.array(json.loads(gr.OUT.read_text(encoding="utf-8"))["runs"]["walk/0.05/2.5"]["rows"])[:21]
        self.assertIsNone(r["failed"])
        for x, y, name in zip(np.array(r["rows"]).T, old.T, ho.COLUMNS):
            self.assertLess(abs(x-y).max(), 3e-3*abs(y).max()+1e-12, name)
        light = lambda rows: rows[:, 5]-rows[:, 7]
        self.assertLess(abs(light(np.array(r["rows"]))/light(old)-1).max(), 3e-3)

    @unittest.skipUnless(gpu_available("float64"), "needs a graphics card")
    def test_the_spectrum_of_weak_light_comes_out_the_same_on_the_card(self):
        for law, beta in (("share", 1.), ("barrier", 1.), ("barrier", .5)):
            sim = Heavy(24, 1.2, beta, law=law)
            p, B = test_torque_check.TorqueTests().start(sim, .8)
            (size, *card), (right, *plain) = (f(sim, p, B, 12) for f in (gpu_spectrum.lanczos, gr.lanczos))
            self.assertAlmostEqual(size/right, 1, delta=1e-12)
            for x, y in zip(card, plain):
                np.testing.assert_allclose(x, y, rtol=1e-6)

    def test_an_inner_solve_never_stops_short_in_silence(self):
        sim = Heavy(16, .8, 1., dt=.01)
        p, B = test_torque_check.TorqueTests().start(sim, .9)
        G = fa.stiffness(sim.q(p), sim.law)
        Pi = sim.momentum(B, G)
        self.assertWarns(RuntimeWarning, sim.field, Pi, G, tolerance=0.)
        if gpu_available("float64"):
            card = HeavyGPU(sim, rounds=2)
            self.assertWarns(RuntimeWarning, card.advance, p, Pi, 1)
            card.plan = card.plan[:1]
            with mock.patch.object(card, "tune"):
                self.assertRaises(RuntimeError, card.solved)


if __name__ == "__main__":
    unittest.main()
