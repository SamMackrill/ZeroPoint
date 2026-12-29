import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import twist as w


class TwistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_pairs_that_all_agree_stay_so(self):
        s = w.World((60., 50.)).go(10)
        np.testing.assert_allclose(s.p, 1, atol=1e-12)
        self.assertEqual((s.charges, s.energy()), ([], 0))

    def test_a_charge_at_rest_stays_and_the_turn_round_it_is_whole(self):
        s = w.World((60., 50.)).put(1, .2, -.3).go(30)
        (q, x, y, vx, vy), = s.charges
        self.assertEqual(q, 1)
        self.assertLess(math.hypot(x-.2, y+.3), .1)
        self.assertLess(math.hypot(vx, vy), .01)
        loop = np.angle(np.concatenate([s.p[30, 30:90], s.p[30:70, 90], s.p[70, 90:30:-1], s.p[70:30:-1, 30]]))
        self.assertAlmostEqual(np.sum(w.wrap(np.diff(np.append(loop, loop[0]))))/2/math.pi, 1)

    def test_a_charge_keeps_its_speed(self):
        self.assertAlmostEqual(w.coast(.5, 30), .5, delta=.012)

    def test_the_grid_lets_a_charge_go_any_way(self):
        s = w.World((60., 60.)).put(-1, -5, -4, .4, .3).go(20)
        _, x, y, _, _ = s.charges[0]
        self.assertLess(math.hypot(x-3, y-2), .4)

    def test_unlike_pull_and_alike_push(self):
        for q, closer in ((-1, True), (1, False)):
            s = w.World((70., 60.)).put(1, -8, 0).put(q, 8, 0).go(10)
            self.assertEqual(abs(s.charges[0][1]-s.charges[1][1]) < 16, closer)

    def test_light_goes_at_light_speed_and_leaves_no_charge(self):
        s = w.World((100., 60.)).light(.4, -20)
        where = lambda: float(np.sum(np.abs(s.v)**2*s.x)/np.sum(np.abs(s.v)**2))
        a = where()
        s.go(20)
        self.assertAlmostEqual((where()-a)/20, 1, delta=.04)
        self.assertEqual(s.charges, [])

    def test_a_beam_without_sides_leaves_the_pairs_agreeing(self):
        off = []                                             # it goes to nothing as the grid gets finer
        for step in (.5, .25):
            s = w.World((100., 20.), step=step, open=False).light(1.3, 0, wide=1e6).go(15)
            off.append(float(np.max(np.abs(np.abs(s.p[np.abs(s.x) < 40])-1))))
        self.assertLess(off[0], .08)
        self.assertLess(off[1], .6*off[0])

    def test_two_that_do_not_meet_are_not_counted_as_meeting(self):
        with self.assertRaises(ValueError):
            w.circle(30., .95)

    def test_nothing_is_lost_if_the_edges_are_shut(self):
        s = w.World((60., 50.), open=False).put(1, -9, 0).put(-1, 9, 0)
        e = s.energy()
        s.go(10)
        self.assertAlmostEqual(s.energy()/e, 1, delta=.01)

    def test_a_push_goes_the_other_way_for_a_minus(self):
        for q in (1, -1):
            s = w.World((80., 60.), (0., .06)).put(q, 0, 0).go(8)
            self.assertGreater(s.charges[0][3]*q, .2)

    def test_a_charge_leaves_through_an_edge_with_hardly_a_ripple(self):
        s = w.World((60., 50.)).put(1, 10, 0, .8).go(60)
        self.assertEqual((s.charges, len(s.gone)), ([], 1))
        _, x, y, vx, vy = s.gone[0]
        inside = (np.abs(s.x) < 20) & (np.abs(s.y) < 15)
        self.assertLess(float(np.max(np.abs(np.angle(s.p/w.around(1, s.x-x, s.y-y, vx, vy)[0]))[inside])), .1)   # as in open space, to a few degrees

    def test_the_kept_numbers_pass_and_broken_ones_do_not(self):
        w.check(self.data)
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                w.check(d)
        broken(lambda d: d.pop("fine"))
        broken(lambda d: d["held"][2].__setitem__(1, 30.))
        broken(lambda d: d["coast"].__setitem__(1, .2))
        broken(lambda d: d["side"].__setitem__(3, 15.))
        broken(lambda d: d["pushed"][0].__setitem__(-1, 1.1))
        broken(lambda d: d["pushed"].pop())
        broken(lambda d: d["led"]["minus"][0].__setitem__(0, 2.8))
        broken(lambda d: d["meet"].__setitem__("after", 10.))
        broken(lambda d: d["two"].__setitem__(2, [-1, -1, 0]))
        broken(lambda d: d["two"].__setitem__(2, [.5, .5, 0]))
        broken(lambda d: d["shapes"].__setitem__("usual", [7., 7., 0]))
        broken(lambda d: d["round"].__setitem__(1, 3.))
        broken(lambda d: d["roundwide"].pop())
        broken(lambda d: d["shapes"].pop("finer"))
        broken(lambda d: d["narrow"][1].__setitem__(0, 0))
        broken(lambda d: d["meet"].__setitem__("light", .5))
        broken(lambda d: d["two"][5].__setitem__(0, 5))
        broken(lambda d: d["one"][7].__setitem__(1, 1))
        broken(lambda d: d["one"][7].__setitem__(1, math.nan))
        broken(lambda d: d["set"].__setitem__("grid", 1))


if __name__ == "__main__":
    unittest.main()
