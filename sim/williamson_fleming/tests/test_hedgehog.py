import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import hedgehog as w


class HedgehogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_pairs_that_all_agree_stay_so(self):
        for wheels in (True, False):
            s = w.World((18, 16, 14), wheels=wheels).go(7)
            self.assertEqual(s.charges, [])
            self.assertAlmostEqual(s.energy(), 0, places=9)

    def test_a_charge_at_rest_stays_and_is_whole(self):
        for q in (1, -1):
            s = w.World((26, 26, 26)).fill([(q, .3, 0., -.2)]).settle(14, 7)
            (k, x, v), = s.charges
            self.assertEqual(k, q)
            self.assertLess(float(np.linalg.norm(x-(.3, 0, -.2))), .8)
            self.assertEqual(int(np.abs(s.whole()).sum()), 1)
            self.assertLess(float(np.linalg.norm(v)), .02)

    def test_turning_a_pair_and_its_wheels_to_match_changes_nothing(self):
        s = w.World((18, 18, 18)).fill([(1, 0., 0., 0.)]).settle(7)
        rng = np.random.default_rng(3)
        t = rng.standard_normal((4, *s.n))
        t /= np.sqrt((t*t).sum(0))
        e, q, b, f = s.energy(), s.whole(), s.turning(), s.electric()
        for a in range(3):
            s.u[a] = np.where(s.edges[a] > 0, w.times(w.times(t, s.u[a]), w.undo(w.along(t, a))), s.u[a])
            s.e[a] = w.turn(t, s.e[a])
        s.p = w.turn(t, s.p)
        self.assertAlmostEqual(s.energy()/e, 1, places=4)
        np.testing.assert_array_equal(s.whole(), q)
        np.testing.assert_allclose(s.turning(), b, atol=1e-5)
        np.testing.assert_allclose(s.electric(), f, atol=1e-5)

    def test_unlike_pull_and_alike_push(self):
        for q, closer in ((-1, True), (1, False)):
            s = w.World((36, 26, 26)).fill([(1, -5., 0., 0.), (q, 5., 0., 0.)]).settle(14)
            d = float(np.linalg.norm(s.charges[0][1]-s.charges[1][1]))
            s.go(8.4)
            self.assertEqual(float(np.linalg.norm(s.charges[0][1]-s.charges[1][1])) < d, closer)

    def test_plates_push_a_minus_the_other_way(self):
        for q in (1, -1):
            s = w.World((32, 26, 26), field=(.04, 0, 0)).fill([(q, 0., 0., 0.)]).settle(14)
            x = float(s.charges[0][1][0])
            s.go(11.2)
            self.assertGreater(q*(float(s.charges[0][1][0])-x), .8)

    def test_nothing_is_lost_if_the_edges_are_shut(self):
        s = w.World((32, 24, 24), open=False).fill([(1, -4., 0., 0.), (-1, 4., 0., 0.)]).settle(14)
        e = s.energy()
        s.go(14)
        self.assertAlmostEqual(s.energy()/e, 1, delta=.02)

    def test_the_flux_of_a_charge_through_a_box_is_the_whole_sky(self):
        line = np.arange(-3, 3)
        c, total = [[1, np.array([.3, -.2, .1]), np.array([.5, .2, 0])]], 0.
        for a in range(3):
            one, two = np.zeros((3, 1, 1)), np.zeros((3, 1, 1))
            one[(a+1) % 3], two[(a+2) % 3] = 1, 1
            y, z = np.meshgrid(line, line, indexing="ij")
            for side in (-3, 3):
                x = np.stack([v for _, v in sorted(zip(((a % 3), (a+1) % 3, (a+2) % 3), (np.full_like(y, side), y, z)), key=lambda t: t[0])]).astype(float)
                total += (1 if side > 0 else -1)*float(w.flux([x, x+one, x+one+two, x+two], c).sum())
        self.assertAlmostEqual(total, 4*math.pi, places=9)

    def test_the_kept_numbers_pass_and_broken_ones_do_not(self):
        w.check(self.data)
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                w.check(d)
        broken(lambda d: d.pop("finest"))
        broken(lambda d: d["alone"]["field"].__setitem__(9, .1))
        broken(lambda d: d["fine"].__setitem__("energy", 6.))
        broken(lambda d: d["held"][2][1].__setitem__(1, 17.))
        broken(lambda d: d["drop"][1].__setitem__(1, 13.))
        broken(lambda d: d["thrown"][1][1].__setitem__(4, .1))
        broken(lambda d: d["pushed"][-1].__setitem__(1, 1.1))
        broken(lambda d: d["led"][0][1][1].__setitem__(1, 1.5))
        broken(lambda d: d["led"].pop())
        broken(lambda d: d["meet"].__setitem__("left", 1))
        broken(lambda d: d["meet"].__setitem__("after", 12.))
        broken(lambda d: d["one"][5][1].__setitem__(0, 1))
        broken(lambda d: d["two"][0][1].__setitem__(1, 1))
        broken(lambda d: d["shapes"].pop())
        broken(lambda d: d["calm"].__setitem__(0, math.nan))
        broken(lambda d: d["set"].__setitem__("m", 1))


if __name__ == "__main__":
    unittest.main()
