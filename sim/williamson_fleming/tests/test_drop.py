import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import drop as d


class DropTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(d.OUT.read_text(encoding="utf-8"))

    def test_patches_solve_their_equations(self):
        for kind, turns in d.MID.items():
            w, r, P, dP, f, df = d.patch(kind, turns)
            soft = 1-d.SOFT+d.SOFT/(1+P*P)
            q, dq = (P, dP) if kind == "passed" else (f, df)
            bend = np.gradient(dq, r)+2*dq/np.maximum(r, 1e-9)
            want = -(w*w-d.W0**2*soft)*P if kind == "passed" else -w*w*(d.S*f-P)
            some = (r > .02) & (r < .3)
            self.assertLess(np.abs(bend-want)[some].max(), .004*np.abs(want).max(), kind)

    def test_the_pull_is_the_share_of_its_energy_that_the_pace_says(self):
        for kind, turns in d.MID.items():
            for pace in (0., .3, .5, 1.):
                self.assertAlmostEqual(d.sums(kind, turns, pace)["pull"], pace, 3)

    def test_energy_is_inertia_only_if_the_swing_is_handed_on(self):
        for x in d.STRONG["passed"]:
            self.assertAlmostEqual(d.sums("passed", x)["push"], 1., 3)
        push = [d.sums("alone", x)["push"] for x in d.STRONG["alone"]]
        self.assertTrue(.7 < push[2] < push[1]-.03 < push[0]-.06 < .82)

    def test_a_patch_at_rest_stays_and_keeps_its_shape(self):
        # It breathes a little at first, because our cells aren't endlessly small
        for (kind, turns), wobble in zip(d.MID.items(), (.045, .015)):
            q = d.Patch(kind, turns, h=.02, box=(1.2, .6), at=.6)
            e = q.energy()
            q.advance(200)
            s = q.see()
            self.assertLess(abs(s["at"]), 1e-6)
            self.assertAlmostEqual(s["long"]/q.begin["long"], 1, delta=wobble)
            self.assertAlmostEqual(q.energy()/e, 1, delta=.002)

    def test_the_energy_on_the_grid_is_the_sum(self):
        # The live box holds a quarter, and energy() counts all four
        for kind, turns in d.MID.items():
            self.assertAlmostEqual(d.Patch(kind, turns, h=.02, box=(1.2, .6), at=.6).energy()/d.sums(kind, turns)["energy"], 1, delta=.01)

    def test_a_push(self):
        # It gives a patch as much speed as its inertia says, whichever way it began
        for kind, turns in d.MID.items():
            q = d.sums(kind, turns)
            p = d.Patch(kind, turns, h=.025, box=(1.6, .55), at=.8, round_=True)
            p.push(.05*q["energy"]*q["push"]/q["spin"], 0.)
            p.advance(round(2/p.dt))
            self.assertAlmostEqual(p.see()["at"]/p.time, .05, delta=.003)

    def test_a_stone(self):
        self.assertAlmostEqual(d.stone(1e-4, 10.), .005, 6)
        # It never gets to light speed, which is 1/K down there
        self.assertLess((d.stone(.2, 6.01)-d.stone(.2, 6.))/.01, math.exp(-2*.2*d.stone(.2, 6.)))

    def test_a_short_fall(self):
        # From the start, both kinds go as the sums say
        for kind, turns in d.MID.items():
            q = d.sums(kind, turns)
            out = d.fall(kind, turns, slope=.02, h=.03, time=4, box=(1.6, .6))
            self.assertAlmostEqual(out["ratio"]/(2*q["pull"]/q["push"]), 1, delta=.03)

    def test_every_run_is_packed_and_the_results_hold(self):
        d.check(self.data)
        for k, x in d.MID.items():
            self.assertAlmostEqual(self.data["sums"][f"{k}/{x}"][1], d.sums(k, x)["push"], 3)

    def test_spin_stays_the_same(self):
        # What the pairs lose, the light between them gets
        for kind, turns in d.MID.items():
            q = d.Patch(kind, turns, h=.03, box=(1.2, .6), at=.6, round_=True)
            whole = d.spin(q, 9., 0.)
            self.assertAlmostEqual(whole/d.sums(kind, turns)["spin"], 1, delta=.02)
            q.push(3., 0.)
            q.advance(100)
            self.assertAlmostEqual(d.spin(q, 9., 0.)/whole, 1, 9)

    def test_damaged_results_are_refused(self):
        d.check(self.data)

        def damage(change):
            q = copy.deepcopy(self.data)
            change(q)
            with self.assertRaises(ValueError):
                d.check(q)
        damage(lambda q: q["runs"].pop("rush/alone"))
        damage(lambda q: q["runs"]["fall/passed/0.3"].__setitem__("ratio", 1.2))
        damage(lambda q: q["runs"]["fall/alone/1.85"].__setitem__("ratio", float("nan")))
        damage(lambda q: q["runs"]["lower/alone/0.5"][-1].__setitem__(1, .9))
        damage(lambda q: q["runs"]["rush/passed"][1].__setitem__(2, 1.))
        damage(lambda q: q["runs"]["rush/alone"][-1].__setitem__(2, 1.))
        damage(lambda q: q["runs"]["rush/alone"][0].__setitem__(0, .12))
        damage(lambda q: q["runs"]["rush/alone/coarse"][2].__setitem__(2, 1.4))
        damage(lambda q: q["runs"]["rush/passed"][0].__setitem__(1, .6))
        damage(lambda q: q["runs"]["rush/alone/on"][-1].__setitem__(6, .9))
        damage(lambda q: q["runs"]["jolt/alone/1.85"][-1].__setitem__(1, .9))
        # A run that was cut short is no good, whichever kind it is
        for name in self.data["runs"]:
            damage(lambda q: (q["runs"][name]["rows"] if isinstance(q["runs"][name], dict) else q["runs"][name]).pop())
            damage(lambda q: (q["runs"][name]["rows"] if isinstance(q["runs"][name], dict) else q["runs"][name]).__delitem__(slice(2, None)))
        damage(lambda q: q["runs"]["fall/passed/0.5"]["rows"][6].__setitem__(0, 9.))
        damage(lambda q: q["runs"]["fall/passed/0.5"]["rows"][13].__setitem__(1, .1))
        damage(lambda q: q["shapes"]["alone/1.9"].__setitem__("far", [0.]*150))
        damage(lambda q: q["shapes"]["passed/0.5"].pop("heavy"))
        damage(lambda q: q["runs"]["jolt/passed/0.5"][-1].__setitem__(1, .1))
        damage(lambda q: q["shapes"]["passed/0.5"]["far"].pop())
        damage(lambda q: q["sums"].pop("alone/1.9"))
        damage(lambda q: q.__setitem__("deep", 3.))


if __name__ == "__main__":
    unittest.main()
