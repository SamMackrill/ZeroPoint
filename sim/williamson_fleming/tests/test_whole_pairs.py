import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import letting_go as lg, whole_pairs as wp


class FreeTest(unittest.TestCase):
    def test_a_charge_must_fit_under_the_limit(self):
        with self.assertRaises(ValueError):
            wp.Free(limit=.5, unit=.4)

    def test_strong_light_frees_one_of_each(self):
        w = wp.Free(n=64, length=4.)
        w.ring(.72, 90., 1)
        while w.t < 1.5-1e-9:
            w.step(.02)
        self.assertEqual([c["sign"] for c in w.charges], [1, -1])
        a, b = (c["at"] for c in w.charges)
        np.testing.assert_allclose(a, -b, atol=1e-5)             # one each side of the middle
        # The field round them is that of two whole charges, with no bits left over.
        bits = w.d(w.p[0], w.kx)+w.d(w.p[1], w.ky)-sum(w.d(q[0], w.kx)+w.d(q[1], w.ky) for q in [w.settled(sum(w.charge(*c["at"], c["sign"]*w.unit) for c in w.charges))])
        self.assertLess(abs(bits).max(), 2e-3*abs(w.charge(0, 0, w.unit)).max())
        self.assertAlmostEqual(w.waiting.mean(), 0, places=9)

    def test_ends_that_are_too_few_pair_up_again(self):
        w = wp.Free(n=64, length=4.)
        w.waiting = .9*w.charge(0, -.5, w.unit)-.9*w.charge(0, .5, w.unit)
        self.assertFalse(w.make(False))
        self.assertGreater(w.nearest, .7)
        self.assertLess(w.nearest, .9)
        before = abs(w.waiting).max()
        for _ in range(50):
            w.step(.02)
        self.assertAlmostEqual(abs(w.waiting).max()/before, math.exp(-1), places=6)
        self.assertEqual(w.charges, [])

    def test_enough_ends_make_whole_charges_where_they_are(self):
        w = wp.Free(n=64, length=4.)
        w.waiting = 1.5*w.charge(.1, -.5, w.unit)-1.5*w.charge(0, .5, w.unit)
        there = w.waiting.sum()
        self.assertTrue(w.make(False))
        self.assertFalse(w.make(False))                          # what is left is not enough for more
        np.testing.assert_allclose([c["at"] for c in w.charges], [[.1, -.5], [0, .5]], atol=.02)
        self.assertAlmostEqual(w.waiting.sum(), there, places=6)

    def test_unlike_charges_that_meet_cancel(self):
        w = wp.Free(n=64, length=4.)
        w.charges = [dict(sign=s, at=np.array([x, 0.]), owed=np.zeros(2), born=0., path=[[0., x, 0.]]) for s, x in ((1, 0.), (-1, .04), (1, .5), (-1, 1.))]
        w.p = w.settled(sum(w.charge(*c["at"], c["sign"]*w.unit) for c in w.charges))
        w.cancel()
        self.assertEqual([c["at"][0] for c in w.charges], [.5, 1.])
        np.testing.assert_allclose(w.p, w.settled(w.charge(.5, 0, w.unit)-w.charge(1., 0, w.unit)), atol=1e-9)
        self.assertEqual([e[1] for e in w.events], ["cancel"])

    def test_the_grid_does_not_tell_where_a_charge_is(self):
        """Moving everything moves the answer along with it, over the edge of the box too."""
        def freed(x):
            w = wp.Free(n=64, length=4.)
            w.waiting = 1.5*w.charge(x, -.5, w.unit)-1.5*w.charge(x, .5, w.unit)
            w.make(False)
            return w.charges[0]["at"]
        a, b = freed(0.), freed(1.99)
        self.assertAlmostEqual(abs(b[0]), 1.99, delta=.02)
        self.assertAlmostEqual(a[1], b[1], delta=.005)


class PackedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(wp.OUT.read_text(encoding="utf-8"))

    def test_checks_pass(self):
        wp.check(self.data)

    def test_damage_is_caught(self):
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                wp.check(d)
        broken(lambda d: d["runs"].pop("meet"))
        broken(lambda d: d["runs"]["strength/0.5"].__setitem__(0, 1))
        broken(lambda d: d["runs"]["small/1"].__setitem__(3, math.nan))
        broken(lambda d: d["runs"]["check/fine"].__setitem__(2, .1))
        broken(lambda d: d["ours"].__setitem__("unit", .2))
        broken(lambda d: d["way"].__setitem__("0", [.5, True]))
        broken(lambda d: d["tracks"]["round"].pop())
        broken(lambda d: d["tracks"]["base"][0][2].reverse())
        broken(lambda d: d["events"]["meet"].pop())
        broken(lambda d: d["budget"].__setitem__("birth", .9))

    def test_what_the_lab_says(self):
        """The page's words hold for the runs behind them."""
        runs, tracks, events = self.data["runs"], self.data["tracks"], self.data["events"]
        self.assertEqual([runs[f"strength/{s:g}"][0] for s in wp.STRENGTHS], [0]*3+[1]*8)
        self.assertEqual([runs[f"small/{s:g}"][0] for s in wp.STRENGTHS], [0]*2+[1]*6+[2]*3)
        self.assertEqual([runs[f"unit/{q}"][0] for q in (.15, .2, .3, .4)], [1, 1, 1, 0])
        self.assertEqual([runs[f"shape/{m}"][0] for m in range(4)], [0, 1, 0, 0])
        self.assertLess(runs["shape/0"][3], .01)
        self.assertEqual([e[1] for e in events["again"]], ["free", "free"])
        self.assertEqual([e[1] for e in events["round"]], ["free", "cancel"])
        self.assertEqual(runs["back"][:2], [2, 1])
        # Every ring like the first pushes the first two further apart.
        high = lambda t: next(abs(q[2]) for q in reversed(tracks["again"][0][2]) if q[0] <= t)
        self.assertEqual([high(t) for t in (4, 8, 12, 16)], sorted(high(t) for t in (4, 8, 12, 16)))
        self.assertGreater(high(16), 1.4*high(4))
        self.assertEqual([there for _, there in (self.data["way"][str(t)] for t in range(0, 360, 45))], [True, False, True, True]*2)


if __name__ == "__main__":
    unittest.main()
