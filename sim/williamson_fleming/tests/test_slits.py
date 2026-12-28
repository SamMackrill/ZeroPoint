import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import slits as s


class SlitsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(s.OUT.read_text(encoding="utf-8"))
        cls.leave = cls.data["leave"]

    def test_the_wave_goes_at_light_speed_and_as_fast_sideways_as_we_ask(self):
        # From the middle of the pulse at the lamp to the middle of what goes past a place 5 waves away
        for side in (1., 1.5):
            w = s.world(half=12., side=side, cells=16, wall=False)
            i, j = round((-s.FROM-w["x"][0])*16), len(w["y"])//2
            a, b, seen = np.zeros(w["black"].shape), np.zeros(w["black"].shape), []
            for k in range(round(18/w["dt"])):
                c = s.step(a, b, w, k*w["dt"], i, j)
                a, b = c, a
                seen.append((a[i+48, j]**2, a[i+128, j]**2, a[i, j+48]**2, a[i, j+128]**2))
            when = np.array(seen).T@np.arange(len(seen))*w["dt"]/np.sum(seen, 0)
            self.assertAlmostEqual(5/(when[1]-when[0]), 1, delta=.02)
            self.assertAlmostEqual(5/(when[3]-when[2]), side, delta=.03)

    def test_energy_is_neither_made_nor_lost_between_black_things(self):
        w = s.world(half=9., cells=16, wall=False)
        i, j = round((-s.FROM-w["x"][0])*16), len(w["y"])//2
        a, b, all_ = np.zeros(w["black"].shape), np.zeros(w["black"].shape), {}
        for k in range(round(18/w["dt"])):
            c = s.step(a, b, w, k*w["dt"], i, j)
            u, sx, sy, lost = s.flows(a, b, c, w)
            self.assertTrue(np.all(np.hypot(sx, sy) <= u*(1+1e-9)+1e-60))
            all_[k] = (float(u.sum()), float(lost.sum())*w["dt"])
            a, b = c, a
        # The lamp is off by then. What goes missing is what black things have taken.
        first, last = round(14/w["dt"]), round(17.5/w["dt"])
        self.assertAlmostEqual((all_[last][0]+sum(all_[k][1] for k in range(first, last)))/all_[first][0], 1, delta=.01)

    def test_with_nothing_in_the_way_centres_go_straight_and_at_light_speed(self):
        q = s.shine(photons=300, leave=self.leave, wall=False, cells=16)
        # They start out within 40° of the middle, and the screen is 29° high each way
        self.assertAlmostEqual(q["ends"][2]/300, math.atan(9/16)/math.radians(40), delta=.09)
        self.assertLessEqual(q["fastest"], 1+1e-6)
        self.assertGreater(q["fastest"], .99)

    def test_a_short_run_puts_the_dots_where_the_light_is(self):
        q = s.shine(photons=20000, leave=self.leave, cells=16, seed=2)
        off, chance, _ = s.astray(q)
        self.assertLess(off, 1.7*chance)
        self.assertEqual(q["crossed"], 0)
        self.assertAlmostEqual(s.places(q)[1], s.places(self.data["runs"]["flow"])[1], delta=.06)

    def test_two_slits_give_as_much_light_as_each_alone_but_in_other_places(self):
        r = {k: np.array(self.data["runs"][k]["light"]) for k in ("flow", "upper", "lower")}
        both = r["upper"]+r["lower"]
        self.assertAlmostEqual(r["flow"].sum()/both.sum(), 1, delta=.03)
        np.testing.assert_allclose(r["upper"], r["lower"][::-1], rtol=1e-3, atol=1e-6)
        # In the middle the two waves are in step and the light is twice as strong as both alone together. In the dark place next to it there is next to none.
        self.assertAlmostEqual(r["flow"][36]/both[36], 2, delta=.1)
        self.assertLess(min(r["flow"][36:46]/both[36:46]), .12)
        self.assertIsNone(s.places(None, both.tolist())[1])

    def test_glass_moves_the_fringes_by_as_much_as_it_holds_the_light_up(self):
        first = lambda k: np.array(self.data["runs"][k]["light"])[36:46]
        self.assertGreater(first("flow")[0], 10*first("flow").min())
        half = np.array(self.data["runs"]["glass/0.5"]["light"])
        self.assertLess(half[34:38].max(), .75*half.max())
        self.assertGreater(s.dark(half), 5*s.dark(self.data["runs"]["flow"]["light"]))

    def test_the_kept_numbers_pass_and_broken_ones_do_not(self):
        s.check(self.data)
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                s.check(d)
        broken(lambda d: d["runs"].pop("hop/0.5"))
        broken(lambda d: d["runs"]["flow"]["light"].__setitem__(3, math.nan))
        broken(lambda d: d["runs"]["flow"].__setitem__("fastest", 1.2))
        broken(lambda d: d["runs"]["flow"].__setitem__("crossed", 5))
        broken(lambda d: d["runs"]["flow"]["ends"].__setitem__(1, 5))
        broken(lambda d: d["runs"].__setitem__("side/1.5", d["runs"]["side/1"]))
        broken(lambda d: d["astray"].__setitem__("flow", [.01, .02, .03]))
        broken(lambda d: d["set"].__setitem__("screen", 20.))
        broken(lambda d: d["leave"].pop())
        broken(lambda d: d.__setitem__("leave", [100.]*101))
        broken(lambda d: d["runs"]["open"].__setitem__("back", 22.6))


if __name__ == "__main__":
    unittest.main()
