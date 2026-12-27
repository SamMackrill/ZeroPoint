from dataclasses import asdict
import json
import math
import unittest

import numpy as np
import torch

from sim.williamson_fleming import charge_torque as ct, handover as ho, moving_light as ml, torque_check as tc
from sim.williamson_fleming.torque_check import Heavy


class StepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sim = Heavy(32, 2., 1., dt=.01, law="share")
        cls.p0, _ = ct.settle(cls.sim, ct.Held(1., n=32, align=.5))

    def test_a_step_moves_the_charge_and_touches_only_the_field_along_it(self):
        for axis in (0, 2):
            charge = ho.Charge(self.p0, self.sim.h, axis)
            p = charge.step(self.p0, 0., .1)
            self.assertLess(float((charge.divergence(p)-charge.at(.1)).abs().max()), 1e-10)
            # By whole cells the charge must be the same one, only further along.
            q = charge.step(self.p0, 0., 2*self.sim.h)
            moved = torch.roll(charge.divergence(self.p0), 2, axis)
            self.assertLess(float((charge.divergence(q)-moved).abs().max()), 1e-10)
            for i in {0, 1, 2}-{axis}:
                self.assertTrue(torch.equal(p[i], self.p0[i]))
            # The spread-out opposite charge goes along, so no uniform field is left behind.
            self.assertAlmostEqual(float((p[axis]-self.p0[axis]).mean()), 0, places=14)
            back = charge.step(p, .1, 0.)
            self.assertLess(max(float((a-b).abs().max()) for a, b in zip(back, self.p0)), 1e-12)

    def test_a_step_works_on_an_odd_grid(self):
        p = [torch.rand((9, 9, 9), dtype=torch.float64) for _ in range(3)]
        for axis in range(3):
            charge = ho.Charge(p, .1, axis)
            q = charge.step(p, 0., .2)
            moved = torch.roll(charge.divergence(p), 2, axis)
            self.assertLess(float((charge.divergence(q)-moved).abs().max()), 1e-10)

    def test_schedule_follows_the_smooth_path(self):
        c = ho.Carry(.01, periods=30.)
        self.assertAlmostEqual(ho.travelled(c, 10.), .05)
        self.assertAlmostEqual(ho.travelled(c, 30.), .25)
        steps = ho.places(c, 3000)
        self.assertEqual(len(steps), 300)
        # Midway between handovers, when the measuring is done, the charge is on the path.
        for i, x in steps[::50]:
            self.assertAlmostEqual(x, ho.travelled(c, (i+c.tick/2)*c.step))
        long = ho.places(ho.Carry(.01, jump=.02, periods=30.), 3000)
        self.assertEqual([round(x/.02) for _, x in long], list(range(1, len(long)+1)))
        for i, x in long:
            self.assertLess(abs(x-.01-ho.travelled(c, i*.01)), .002)

    def test_momentum_agrees_with_the_other_definition(self):
        sim, p, B, w, edges, k2 = ml.launch(ml.Move(pulse=6.))
        Pi = sim.momentum(B, torch.ones((sim.n,)*3, dtype=torch.float64))
        self.assertAlmostEqual(ho.momentum(p, Pi, 0, sim.h)/ml.momentum(sim, p, Pi, k2, 0), 1, delta=.03)

    def test_top_speed_is_where_a_wave_can_first_keep_step(self):
        """At that speed one wave has the light's frequency, and at any lower speed none has."""
        f = ct.fa.heavier_shape(1.)[0]
        k = torch.linspace(.01, 60, 20001, dtype=torch.float64)
        wave = ct.fa.W0*k/torch.sqrt(ct.fa.W0**2+k*k+(.06*k*k)**2)
        u = ho.limit(1.)
        self.assertAlmostEqual(u, .0357, places=4)
        self.assertAlmostEqual(float((wave+u*k).max())/(math.tau*f), 1, places=6)
        self.assertLess(float((wave+.99*u*k).max()), math.tau*f)
        self.assertEqual(ho.limit(2.), 0.)

    def test_a_stronger_charge_allows_shorter_steps(self):
        weak, strong = (ho.largest_step(a, n=32) for a in (.5, .8))
        self.assertGreater(weak, 2*strong)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ho.OUT.read_text(encoding="utf-8"))
        cls.runs = cls.data["runs"]
        cls.rows = {k: {c: np.array(r["rows"])[:, i] for i, c in enumerate(ho.COLUMNS)} for k, r in cls.runs.items()}
        cls.smooth = [k for k, r in cls.runs.items() if not r["config"]["jump"]]

    def kept(self, name):
        near = self.rows[name]["near"]
        return near[-1]/near[0]

    def share(self, name, since=None):
        """The light's momentum over its energy, over the last 30 T0 or from a given time."""
        a = self.rows[name]
        late = a["t"] >= (a["t"][-1]-30 if since is None else since)
        return float((a["momentum"]-a["bare_momentum"])[late].sum()/(a["energy"]-a["bare_energy"])[late].sum())

    def test_archive_matches_the_code(self):
        self.assertEqual({k: r["config"] for k, r in self.runs.items()}, {k: asdict(c) for k, c in ho.cases()})
        self.assertTrue(all(tc.stands(r["solver"], r["config"]) for r in self.runs.values()))
        self.assertEqual(tuple(self.data["columns"]), ho.COLUMNS)
        for r in self.runs.values():
            c = r["config"]
            self.assertAlmostEqual(r["limit"], ho.limit(c["beta"], c["law"], c["align"], c["width"]))

    def test_light_stays_well_below_the_limit_and_leaves_above_it(self):
        for name in self.smooth:
            self.assertIsNone(self.runs[name]["failed"])
            part = self.runs[name]["config"]["speed"]/self.runs[name]["limit"]
            if part < .32:
                self.assertGreater(self.kept(name), .955)
            if part > .97:
                self.assertLess(self.kept(name), .335)
        for name in ("check/fine", "check/step", "slow/0.02"):
            self.assertAlmostEqual(self.kept(name), self.kept("glide/0.02"), delta=.01)
        for name, same in (("check/wide", "glide/0.03"), ("slow/0.03", "glide/0.03"), ("check/fine4", "glide/0.04"), ("slow/0.04", "glide/0.04")):
            self.assertAlmostEqual(self.kept(name), self.kept(same), delta=.1)
        self.assertAlmostEqual(self.kept("half/0.03x"), self.kept("half/0.03y"), delta=.01)

    def test_long_steps_break_the_pairs(self):
        broke = {k: r["handovers"] for k, r in self.runs.items() if r["failed"]}
        self.assertEqual(broke, {"jump/0.005": 8, "jump/0.01": 1, "jump/0.02": 1, "jump/0.03": 1,
                                 "hop/0.02": 16, "hop/0.03": 4, "hop/0.04": 1})
        a = self.rows["hop/0.005"]
        self.assertGreater(a["bare_energy"].max()/a["energy"][0], 50)

    def test_trade_between_speed_and_step(self):
        for law in ("share", "barrier"):
            speeds, steps = zip(*[(u, d) for l, _, u, d in self.data["trade"] if l == law])
            self.assertEqual(list(speeds), sorted(speeds))
            self.assertEqual(list(steps), sorted(steps, reverse=True))

    def test_the_charge_has_ordinary_inertia_and_the_light_does_not(self):
        def mass(name):
            a, c = self.rows[name], self.runs[name]["config"]
            steady = a["t"] >= c["ramp"]+5
            self.assertLess(np.ptp(a["bare_energy"][steady])/a["bare_energy"][-1], .01 if c["law"] == "share" else .025)
            return a["bare_momentum"][steady].mean()/c["speed"]
        first = mass("glide/0.005")
        for name in ("glide/0.01", "glide/0.02", "glide/0.03", "glide/0.04", "glide/0.06"):
            self.assertAlmostEqual(mass(name)/first, 1, delta=.005)
        self.assertAlmostEqual(first/self.runs["glide/0.005"]["rest"], 1.4, delta=.05)
        self.assertAlmostEqual(mass("mass/0.01+")/self.runs["mass/0.01+"]["rest"], 1.4, delta=.05)
        self.assertAlmostEqual(mass("stiff/0.1")/self.runs["stiff/0.1"]["rest"], 1.2, delta=.05)
        for name in ("glide/0.005", "glide/0.01", "mass/0.01+", "hop/0"):
            c = self.runs[name]["config"]
            self.assertTrue(6 < self.share(name, c["ramp"]+5)/c["speed"] < 42, name)
        for name in ("glide/0.03", "slow/0.035", "check/fine4", "plain/0.09", "stiff/0.15"):
            self.assertLess(self.share(name), -.7)


if __name__ == "__main__":
    unittest.main()
