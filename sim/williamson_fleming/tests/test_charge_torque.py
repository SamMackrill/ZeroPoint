import json
import math
import unittest
from dataclasses import asdict

from sim.williamson_fleming import charge_torque as ct, full_aether as fa, torque_check as tc
from sim.williamson_fleming.solver_3d import _yee_div_E
from sim.williamson_fleming.torque_check import Heavy


class ChargeTorqueTests(unittest.TestCase):
    def test_launched_light_turns_at_the_radial_frequency(self):
        """The 3D solver and the radial equation are separate codes for the same model."""
        c = ct.Held(1., n=32, length=1.6, step=.004)
        sim = Heavy(c.n, c.length, c.beta, dt=c.step, law=c.law, loss=False)
        p0, left, P, f, half, B = ct.start(sim, c)
        self.assertLess(left, 1e-12)
        p = [a+b for a, b in zip(p0, P[0])]
        Pi = sim.momentum(B, fa.stiffness(sim.q(p), c.law)**c.beta)
        steps = round(.1/c.step)
        out, _ = sim.advance(p, Pi, steps)
        dot = lambda a, b: sum(float((x*y).sum()) for x, y in zip(a, b))
        off = [a-b for a, b in zip(out, p0)]
        angle = math.atan2(dot(off, P[1])/dot(P[1], P[1]), dot(off, P[0])/dot(P[0], P[0]))
        self.assertAlmostEqual(angle/math.tau/(steps*c.step)/f, 1, delta=.03)

    def test_light_leaves_the_charge_untouched(self):
        c = ct.Held(1., n=24, length=1.6, push=.3)
        sim = Heavy(c.n, c.length, c.beta, dt=c.step, law=c.law)
        p0, _, P, *_ = ct.start(sim, c)
        charge = _yee_div_E(*p0, 1/sim.h)
        moved = _yee_div_E(*(a+b for a, b in zip(p0, P[0])), 1/sim.h)
        self.assertLess(float((moved-charge).abs().max()), 1e-9*float(charge.abs().max()))

    def test_prediction_for_weak_light(self):
        f = [fa.heavier_shape(b)[0] for b in (0., .5, 1., 1.5)]
        self.assertEqual(f, sorted(f, reverse=True))
        self.assertAlmostEqual(f[0], fa.mode().f, places=6)
        self.assertTrue(fa.heavier_mode(1.5)[2])
        self.assertFalse(fa.heavier_mode(1.75)[2])


class ArchiveTests(unittest.TestCase):
    def test_archive_and_the_claims(self):
        data = json.loads(ct.OUT.read_text(encoding="utf-8"))
        runs = data["runs"]
        self.assertTrue(all(tc.stands(r["solver"], r["config"]) for r in runs.values()))
        self.assertEqual({k: r["config"] for k, r in runs.items()}, {k: asdict(c) for k, c in ct.cases()})
        energy, wave = data["columns"].index("energy"), data["columns"].index("wave")
        left = lambda k, i: runs[k]["rows"][-1][i]/runs[k]["rows"][0][i]
        for k in ("hold/1", "hold/fine", "hold/step", "hold/wide", "hold/barrier"):
            self.assertGreater(left(k, energy), .98)
            self.assertGreater(left(k, wave), .97)
        for k in ("push/1", "push/fine"):
            self.assertEqual(runs[k]["rows"][-1][0], 400)
            self.assertGreater(left(k, wave), .9)
        for k in ("hold/1.75", "hold/2", "hold/bare"):
            self.assertLess(left(k, energy), .2)
        # Matched pairs of strong light: every one that broke lasted longer with the extra resistance.
        ends = lambda k: runs[k]["failed"] or math.inf
        for k in ("0.2fine", "0.2push", "0.3", "0.3fine"):
            self.assertGreater(ends("strong/"+k), ends("plain/"+k))


if __name__ == "__main__":
    unittest.main()
