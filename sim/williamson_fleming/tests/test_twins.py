import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import twins as w


class TwinsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_filters_let_through_what_the_wave_says(self):
        r = np.random.default_rng(1)
        for plane, angle, odds in ((0, 0, 1), (0, 90, 0), (30, 90, .25), (170, 20, .75), (45, 0, .5)):
            self.assertAlmostEqual(w.split(np.full(40000, float(plane)), angle, r).mean(), odds, delta=.01)

    def test_twins_agree_as_the_sums_say(self):
        n = 60000
        for turn in (0., 22.5, 45., 60., 90.):
            c = math.cos(2*math.radians(turn))
            a, b = np.zeros(n), np.full(n, turn)
            for rule, more, want in (("chance", {}, .5+c/4), ("told", {}, .5+c/2), ("told", dict(in_time=False), .5+c/4), ("nearest", {}, 1-turn/90)):
                x, y = w.pairs(rule, a, b, 3, **more)
                self.assertAlmostEqual(np.mean(x == y), want, delta=.01, msg=f"{rule} at {turn}")

    def test_it_does_not_matter_who_is_first(self):
        n = 60000
        got = [np.mean(np.equal(*w.pairs("told", np.zeros(n), np.full(n, 60.), 4, first=q))) for q in (True, False)]
        self.assertAlmostEqual(got[0], got[1], delta=.01)

    def test_nearest_is_a_way_to_deal_the_six_mixed_cards(self):
        n = 90000
        plane = np.random.default_rng([11, 5]).uniform(0, 180, n)
        said = sum((np.cos(2*np.radians(plane-q)) > 0).astype(int)*v for q, v in zip(w.ANGLES, (4, 2, 1)))
        np.testing.assert_allclose(np.bincount(said, minlength=8)/n, [0]+[1/6]*6+[0], atol=.006)

    def test_every_card_has_two_marks_alike(self):
        for c in w.CARDS:
            self.assertGreaterEqual(sum(c[i] == c[j] for i, j in ((0, 1), (0, 2), (1, 2))), 1)
        q = w.search(20000, 9)
        self.assertGreaterEqual(q["other"], 1/3-1e-12)
        self.assertTrue(8000 < q["cards"] < 12000)
        w.search(1, 1)                                       # a search too small for any cards doesn't fall over
        self.assertLessEqual(q["bell"], 2+1e-12)

    def test_the_speed_that_word_needs(self):
        # Work it out again in the aether's own frame: two places L apart that measure at once by clocks that go along with them
        for wind, tilt, minute, off in ((370., -7., 0., 0.), (3000., 40., 200., 0.), (30., 0., 359., 0.), (3000., 20., 700., .004), (370., -7., 360., 5e-6)):
            b = wind/w.LIGHT
            g = 1/math.sqrt(1-b*b)
            c = math.cos(math.radians(tilt))*math.cos(2*math.pi*minute/1440)
            along, across = c, math.sqrt(1-c*c)
            events = [(0., 0., 0.), (g*(off+b*along), g*(along+b*off), across)]    # t, x and y in the aether, with one at t′ = 0 and the other at t′ = off
            t, x, y = (q-p for p, q in zip(*events))
            self.assertAlmostEqual(math.hypot(x, y)/abs(t)/float(w.needed(minute, wind, tilt, off)), 1, delta=1e-9)

    def test_how_long_word_is_late(self):
        m = np.arange(0, 1440, .05)
        for v, wind in ((1e3, 370.), (1e4, 370.), (1e4, 3000.)):
            self.assertAlmostEqual(np.mean(w.needed(m, wind) > v)*1440, w.late(v, wind), delta=.3)
        self.assertEqual(w.late(100., 370.), 1440)
        self.assertAlmostEqual(w.late(1e6, 370.)/w.late(1e7, 370.), 10, delta=.01)

    def test_no_word_is_fast_enough_when_the_line_stands_square(self):
        for minute, tilt in ((360., -7.), (1080., 40.), (0., 90.), (500., 90.)):
            self.assertEqual(float(w.needed(minute, 370., tilt)), math.inf)
        self.assertEqual(w.late(2e10, 370., 90.), 1440)
        self.assertEqual(float(w.needed(500., 0.)), math.inf)

    def test_photons_out_of_step_hide_fast_word(self):
        off = np.random.default_rng(6).normal(0, w.SPREAD, 400000)
        for v in (1e5, 1e6):
            self.assertAlmostEqual(np.mean(w.needed(360., off=off) > v), w.lost(v), delta=.003)
        self.assertLess(w.lost(2e10), 1e-5)
        self.assertGreater(w.lost(1e4), .999)

    def test_the_kept_numbers_pass_and_broken_ones_do_not(self):
        w.check(self.data)
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                w.check(d)
        broken(lambda d: d.pop("search"))
        broken(lambda d: d["rules"].pop("told"))
        broken(lambda d: d["rules"]["told"].__setitem__("other", .3))
        broken(lambda d: d["rules"]["told"].__setitem__("bell", 2.5))
        broken(lambda d: d["rules"]["late"]["through"].__setitem__(1, .6))
        broken(lambda d: d["deck"]["010"].__setitem__("other", .2))
        broken(lambda d: d["search"].__setitem__("bell", 2.2))
        broken(lambda d: d["late"]["370"].__setitem__(3, 2000.))
        broken(lambda d: d["days"]["10000"].pop())
        broken(lambda d: d["lost"].__setitem__(-1, .5))
        broken(lambda d: d["set"].__setitem__("spread", 0.))
        broken(lambda d: d["set"].__setitem__("wind", 0.))


if __name__ == "__main__":
    unittest.main()
