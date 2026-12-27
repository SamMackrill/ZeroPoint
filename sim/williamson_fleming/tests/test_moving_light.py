from dataclasses import asdict
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import full_aether as fa, moving_light as ml, torque_check as tc


def pulse(k0, h, a=.06, size=.5):
    """(speed, momentum over energy) of the control pulse: the wave formula averaged over the waves in it.

    On the grid a wave along x with wavenumber k acts as 2 sin(k h/2)/h."""
    q = np.linspace(-5/size, 5/size, 121)
    along = k0+q[:, None, None]
    bent = 2*np.sin(along*h/2)/h
    k = np.sqrt(bent**2+q[None, :, None]**2+q[None, None, :]**2)+1e-9
    D = fa.W0**2+k**2+(a*k*k)**2
    weight = np.exp(-size**2*((along-k0)**2+q[None, :, None]**2+q[None, None, :]**2))
    speed = fa.W0*(fa.W0**2-(a*k*k)**2)/D**1.5*bent/k*np.cos(along*h/2)
    slope = along/(fa.W0*k/D**.5)
    return tuple(float((weight*x).sum()/weight.sum()) for x in (speed, slope))


class LaunchTests(unittest.TestCase):
    def test_pulse_momentum_matches_the_wave_formula(self):
        for k in (6., 12.):
            sim, p, B, w, edges, k2 = ml.launch(ml.Move(pulse=k))
            Pi = sim.momentum(B, ml.torch.ones((sim.n,)*3, dtype=ml.torch.float64))
            ratio = ml.momentum(sim, p, Pi, k2, 0)/sim.energy(p, Pi)[0]
            self.assertAlmostEqual(ratio/pulse(k, sim.h)[1], 1, delta=.05)

    def test_ceiling_rises_with_speed_and_no_weak_wave_is_above_it(self):
        sim = fa.Aether(fa.Run(n=60, length=10/3, bare=True, law="barrier"))
        tops = []
        for speed in (0., .02, .05):
            k2, along, weight, top = ml.symbols(sim, 0, speed)
            tops.append(top)
            self.assertGreater(float(((top*1.0001+speed*along)**2*weight).min()), 0)
            self.assertLessEqual(float((weight**-.5-speed*along).max()), top)
        self.assertAlmostEqual(tops[0]/math.tau, 5/math.sqrt(1+2*.06*fa.W0), delta=2e-3)
        self.assertEqual(tops, sorted(tops))
        with self.assertRaises(ValueError):
            ml.symbols(sim, 0, .2)

    def test_slope_is_a_true_shift(self):
        x = ml.torch.arange(12, dtype=ml.torch.float64)*.1
        y = ml.torch.cos(math.tau*4*x/1.2).reshape(12, 1, 1)
        exact = -math.tau*4/1.2*ml.torch.sin(math.tau*4*x/1.2).reshape(12, 1, 1)
        self.assertLess(float((ml.slope(y, 0, .1)-exact).abs().max()), 1e-10)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ml.OUT.read_text(encoding="utf-8"))
        cls.runs = {k: np.array(r["rows"]) for k, r in cls.data["runs"].items()}
        cls.failed = {k: r["failed"] for k, r in cls.data["runs"].items()}

    def test_archive_matches_the_code(self):
        self.assertEqual({k: r["config"] for k, r in self.data["runs"].items()}, {k: asdict(c) for k, c in ml.cases()})
        self.assertTrue(all(tc.stands(r["solver"], r["config"]) for r in self.data["runs"].values()))
        self.assertEqual(tuple(self.data["columns"]), ml.COLUMNS)

    def test_control_pulses_move_as_the_wave_formula_says(self):
        for k in (6, 12):
            speed = ml.speeds(self.data["runs"][f"pulse/{k}"])[1]
            self.assertAlmostEqual(speed/pulse(k, 1/18)[0], 1, delta=.02)

    def test_momentum_does_not_move_the_resting_patch(self):
        for name, a in self.runs.items():
            if name.startswith(("kick", "speed")) or name == "both/1":
                self.assertIsNone(self.failed[name])
                self.assertLess(abs(a[:, 2]).max(), .09)
                if name != "kick/0":
                    would = abs(a[0, 3]/a[0, 1]*a[-1, 0])
                    self.assertGreater(would, 1.5)
        self.assertGreater(self.runs["kick/4"][-1, 4], 5*self.runs["kick/4"][0, 4])

    def test_shapes_that_move_do_not_last(self):
        for name in ("0.01", "0.02", "0.03", "0.05", "0.05fine", "0.05step"):
            name = "found/"+name
            a, speed = self.runs[name], self.data["runs"][name]["config"]["speed"]
            self.assertAlmostEqual(float(np.polyfit(a[:3, 0], a[:3, 2], 1)[0])/speed, 1, delta=.02)
            self.assertLess(a[0, 3], 0)                         # momentum against the motion
            self.assertLess(a[:, 4].min(), .75*a[0, 4])         # they all shrink
            if name in ("found/0.02", "found/0.03"):            # then stop and spread
                self.assertIsNone(self.failed[name])
                self.assertLess(np.ptp(a[a[:, 0] >= 48, 2]), .1)
                self.assertGreater(a[:, 4].max(), 2.5*a[0, 4])
                self.assertLess(a[-1, 1], .68*a[0, 1])
            else:                                               # or break
                self.assertTrue(20 < self.failed[name] < 63)
        weak = self.runs["found/0.05weak"]
        at = lambda t: float(weak[weak[:, 0] >= t][0, 2])
        self.assertAlmostEqual(at(39.9), 2., delta=.1)
        self.assertLess(weak[-1, 2]-at(60), .1)
        self.assertGreater(self.runs["found/0.05tight"][5, 4], 1.9*self.runs["found/0.05tight"][0, 4])

    def test_equal_growth_moves_but_spreads(self):
        a = self.runs["both/0.05"]
        self.assertIsNone(self.failed["both/0.05"])
        self.assertAlmostEqual(a[-1, 2], 8.8, delta=.1)
        self.assertGreater(a[-1, 4], 3.9*a[0, 4])


if __name__ == "__main__":
    unittest.main()
