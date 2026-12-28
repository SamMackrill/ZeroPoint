import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import belt as w


class BeltTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_the_least_twist_by_geometry(self):
        for turns, want in ((.25, (.0625, .0625, .0625)), (.5, (.25, .25, .25)), (.75, (.5625, .0625, .5625)), (1, (1, 0, 1)), (1.5, (2.25, .25, .25)), (2, (4, 0, 0)), (3, (9, 0, 1))):
            for kind, v in zip(w.KINDS, want):
                self.assertAlmostEqual(w.lowest(kind, turns), v, msg=f"{kind} after {turns}")

    def test_a_ball_at_rest_with_no_shaking_stays_so(self):
        for kind in w.KINDS:
            s = w.Aether(kind, shake=0)
            for _ in range(200):
                s.step()
            self.assertEqual((s.at, s.energy(), s.pull()), (0, 0, 0))

    def test_a_small_turn_costs_all_kinds_the_same(self):
        for kind in w.KINDS:
            s, held, _ = w.wind(kind, .05, .3, seed=1)
            self.assertAlmostEqual(held/.09, 1, delta=.06, msg=kind)
            self.assertLess(s.pull(), 0)                     # it pulls the ball back

    def test_the_pull_is_how_the_twist_grows_with_the_turn(self):
        for kind in ("flat", "hold"):
            s = w.Aether(kind, shake=0)
            while s.at < 2:
                s.step(.05)
            for _ in range(1500):
                s.step(0.)
            self.assertAlmostEqual(s.pull(), -s.at, delta=.02*s.at)    # flat pairs at rest hold ½a², over 4π

    def test_pairs_stay_as_long_as_they_are(self):
        for kind in ("line", "hold"):
            s, _, _ = w.wind(kind, .1, 1.5, seed=3)
            np.testing.assert_allclose(np.sum(s.u**2, 1), 1, atol=1e-9)

    def test_nothing_goes_faster_than_light(self):
        s = w.Aether("flat")
        while s.time < 6:
            s.step(.2)
        self.assertGreater(abs(s.u[np.searchsorted(s.r, 4), 0]), 1e-3)
        self.assertLess(abs(s.u[np.searchsorted(s.r, 10), 0]), 1e-3*abs(s.at))

    def test_where_a_ball_ends_up(self):
        for kind, turns, end in (("flat", .75, 0), ("line", .75, 1), ("hold", .75, 0), ("hold", 1.25, 2)):
            self.assertAlmostEqual(w.let_go(kind, turns, speed=.2, wait=60, after=90, seed=8)[0], end, delta=.06, msg=f"{kind} after {turns}")

    def test_the_waves_carry_off_the_work_put_in(self):
        _, _, (work, gone, _) = w.wind("line", .4, 24, seed=6)
        self.assertAlmostEqual(sum(gone[8:])/sum(work[8:]), 1, delta=.06)

    def test_it_says_when_neighbours_are_turned_too_differently(self):
        self.assertLess(w.wind("line", .2, 3, seed=1)[0].strain(), .6)
        self.assertGreater(w.wind("line", .4, 3, shake=0)[0].strain(), 1)

    def test_without_shaking_pairs_never_tip_over(self):
        _, held, _ = w.wind("hold", .1, 1.8, shake=0)
        self.assertGreater(held, 3)

    def test_the_kept_numbers_pass_and_broken_ones_do_not(self):
        w.check(self.data)
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                w.check(d)
        broken(lambda d: d.pop("fine"))
        broken(lambda d: d["traces"].pop("line"))
        broken(lambda d: d["traces"]["hold"].__setitem__(40, 1.))
        broken(lambda d: d["traces"]["hold"].__setitem__(20, .2))
        broken(lambda d: d["traces"]["flat"].__setitem__(3, math.nan))
        broken(lambda d: d["costs"]["hold"][0].__setitem__(0, 0.))
        broken(lambda d: d["costs"]["hold"][3].__setitem__(1, 1.5))
        broken(lambda d: d["costs"]["line"].pop())
        broken(lambda d: d["free"]["hold"][5].__setitem__(0, 1.))
        broken(lambda d: d["free"]["flat"][7].__setitem__(0, 2.))
        broken(lambda d: d["calm"].pop())
        broken(lambda d: d["set"].__setitem__("seeds", 5))


if __name__ == "__main__":
    unittest.main()
