import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import knots as k


class KnotTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(k.OUT.read_text(encoding="utf-8"))

    def test_pairs_that_all_point_up_stay_so(self):
        s = k.Pairs(5)
        s.settle(20)
        self.assertEqual(s.energy(), 0)
        self.assertEqual(s.charges(), 0)
        self.assertTrue((s.p[2] == 1).all())

    def test_the_push_is_how_the_energy_changes(self):
        rng = np.random.default_rng(3)
        for bare in (False, True):
            s = k.Pairs((8., 7.6, 7.2), .4, bare).ring(a=1, b=2, size=1.2)
            s.p = s.p.astype(np.float64)
            g, way = s.push()[2]*s.h**3, rng.standard_normal(s.p.shape)
            for a in range(3):
                way[k.cut(a, 0)] = way[k.cut(a, -1)] = 0
            way -= k.dot(way, s.p)*s.p
            p, e, d = s.p, [], 1e-5
            for q in (d, -d):
                s.p = p+q*way
                s.p /= np.sqrt(k.dot(s.p, s.p))
                e.append(s.energy()*k.UNIT)
            self.assertAlmostEqual((e[0]-e[1])/2/d/float(-(g*way).sum()), 1, places=5)

    def test_turning_the_grid_round_changes_nothing(self):
        s = k.Pairs(6, .3).ring(a=2, b=1, size=1.)
        e, linked = s.energy(), s.linked()
        s.p = np.moveaxis(s.p, (1, 2, 3), (2, 3, 1)).copy()
        self.assertAlmostEqual(s.energy()/e, 1, places=2)     # The squares are cut the same way after such a turn
        self.assertAlmostEqual(s.linked(), linked, places=4)

    def test_one_ring_settles_where_the_runs_say(self):
        s = k.Pairs(k.WIDE["one"], .3).ring(**k.KINDS["one"])
        track = s.settle(180)
        self.assertLess(track[-1], track[0])
        self.assertAlmostEqual(s.energy(), self.data["live"]["0.3"]["energy"], places=2)
        self.assertAlmostEqual(s.linked(), 1, delta=.03)
        self.assertEqual(s.charges(), 0)
        # The two parts weigh about the same when a knot has come to rest, as squeezing it lowers one and raises the other.
        near, sky, _ = s.push()
        self.assertAlmostEqual(near/sky, 1, delta=.12)
        a, b = (k.loops(s, k.toward(1.75, t)) for t in (.7, 3.8))
        self.assertEqual((len(a), len(b)), (1, 1))
        self.assertAlmostEqual(abs(k.link(a[0], b[0])), 1, delta=.02)

    def test_the_double_loop_goes_round_twice_and_comes_back(self):
        s = k.Pairs(k.WIDE["double"], .4).ring(**k.KINDS["double"])
        s.settle(150)
        e = s.energy()
        self.assertEqual(k.turns(s), [[2], [2]])
        s.shake(.2, 2)
        v = k.after(s, 250)
        self.assertGreater(v["start"], 1.05*e)
        self.assertAlmostEqual(v["end"]/e, 1, delta=.015)
        self.assertEqual((v["most"], v["charges"], v["rounds"]), (0, 0, [[2], [2]]))
        a, b = (k.loops(s, k.toward(1.75, t)) for t in (.7, 3.8))
        self.assertAlmostEqual(abs(k.link(a[0], b[0])), 2, delta=.03)
        self.assertEqual(k.colours(a[0]), 1)                  # It goes round twice, but it isn't knotted

    def test_the_whole_equation_keeps_energy_and_spin(self):
        s = k.Pairs(12, .3).ring(**k.KINDS["one"])
        s.settle(150)
        s.turned(.5, 4).time = 0
        e, j, near, sky, p, h = s.energy()+s.moving(), s.spin(), s.spin(k.NEAR), s.push()[1], s.p.copy(), s.h
        self.assertGreater(s.moving(), .03)
        for _ in range(50):
            s.swing()
        self.assertAlmostEqual(s.time, 50*k.SWING*h)
        self.assertGreater(float(np.abs(s.p-p).max()), .5)
        self.assertAlmostEqual((s.energy()+s.moving())/e, 1, delta=.0005)
        self.assertAlmostEqual(s.spin()/j, 1, delta=.0005)
        self.assertLess(s.spin(k.NEAR), .7*near)              # But waves carry it away

    def test_the_double_loop_falls_over_and_a_ring_comes_back(self):
        for name, ends, rounds in (("double", "two", [[1], [1]]), ("two", "two", [[1], [1]])):
            s = k.Pairs(k.WIDE[name], .3).ring(**k.KINDS[name])
            s.settle(200)
            v = k.after(s.slide(2, k.WAY), 900)
            self.assertEqual((v["most"], v["rounds"]), (0, rounds))
            self.assertAlmostEqual(v["end"]/self.data["rest"][ends]["energy"], 1, delta=.012)
            self.assertAlmostEqual(v["linked"], 2, delta=.05)

    def test_the_loops_of_a_trefoil_are_trefoils(self):
        s = k.Pairs(k.WIDE["seven"], .4).ring(**k.KINDS["seven"])
        s.settle(120)
        q, = k.loops(s, k.toward(2, .7))
        self.assertEqual((abs(k.rounds(q, k.middle(s))), k.colours(q)), (2, 3))

    def test_colours_tell_knots_apart(self):
        t = np.linspace(0, 2*math.pi, 240, endpoint=False)
        for x, says in ((np.stack([np.cos(t), np.sin(t), .3*np.sin(2*t)], 1), 1), (np.stack([np.sin(t)+2*np.sin(2*t), np.cos(t)-2*np.cos(2*t), -np.sin(3*t)], 1), 3),
                        (np.stack([(2+np.cos(2*t))*np.cos(3*t), (2+np.cos(2*t))*np.sin(3*t), np.sin(4*t)], 1), 5)):
            for turn in range(3):
                self.assertEqual(k.colours(np.roll(x, turn, 1)), says)

    def test_a_cube_with_pairs_that_all_point_outwards_is_one_charge(self):
        # Neighbours there are only 70 degrees apart.
        s = k.Pairs(2., .5)
        s.p = (s.x-.25)/np.sqrt(k.dot(s.x-.25, s.x-.25))
        self.assertEqual(s.charges(), 1)

    def test_a_tear_makes_as_many_plus_as_minus(self):
        s = k.Pairs(k.WIDE["double"], .4).ring(**k.KINDS["double"])
        s.settle(60)
        s.shake(.8, 1)
        f = s.field()
        q = np.rint(sum(np.roll(f[c], -1, c)-f[c] for c in range(3))[:-1, :-1, :-1]/4/math.pi)
        self.assertGreater(s.charges(), 0)
        self.assertEqual(q.sum(), 0)

    def test_a_ring_shrinks_away_if_a_field_costs_nothing(self):
        s = k.Pairs(6., .25, bare=True).ring(a=1, b=1, size=.8)
        for _ in range(60):
            s.step()
        self.assertFalse((s.p[2] < 0).any())

    def test_loops_and_links(self):
        t = np.linspace(0, 2*math.pi, 200, endpoint=False)
        one = np.stack([np.cos(t), np.sin(t), 0*t], 1)
        other = np.stack([1+np.cos(t), 0*t, np.sin(t)], 1)
        self.assertAlmostEqual(abs(k.link(one, other)), 1, places=2)
        self.assertAlmostEqual(k.link(one, other+[3, 0, 0]), 0, places=2)
        self.assertEqual(k.rounds(one, (0, 0, 0)), 1)
        self.assertEqual(k.rounds(one, (3, 0, 0)), 0)

    def test_the_saved_runs_say_what_the_lab_says(self):
        k.check(self.data)

    def test_damage_is_found(self):
        def spoil(d, *at, to=None):
            for key in at[:-1]:
                d = d[key]
            if to is None:
                del d[at[-1]]
            else:
                d[at[-1]] = to
        for at, to in ((("rest", "two"), None), (("rest", "two", "energy"), None), (("rest", "double", "energy"), 1.9), (("rest", "one", "sky"), -.6), (("fine", "one", "linked"), .5), (("shape", "double", "core"), -1.3),
                       (("shape", "double", "loops", 3, 1, 2), [[1, 19., 1]]), (("shape", "seven", "loops", 9, 1, 0, 0, 2), 1), (("shape", "seven", "loops", 0), None), (("bare", "one", "time"), math.nan), (("shaken", 0), None),
                       (("shaken", 0, 2, "linked"), -7.), (("shaken", 1, 2, "end"), 2.), (("shaken", 1, 2, "most"), 2), (("nudged", "double", "rounds"), [[2], [2]]), (("nudged", "one"), None), (("topple", 0, 2, "fell"), 0), (("topple", 1, 2, "fell"), 16), (("topple", 1, 2, "energy", 3), 3.), (("spun", "one", "spin", 10), 2.), (("spun", "double"), None), (("shaken", 1, 2, "last"), 3.), (("turning", "one", "speed"), .5),
                       (("above", 0, 1, "rounds"), [[1], [1]]), (("set", "above"), 5.), (("roomy",), None)):
            d = copy.deepcopy(self.data)
            spoil(d, *at, to=to)
            with self.subTest(at=at), self.assertRaises(ValueError):
                k.check(d)


if __name__ == "__main__":
    unittest.main()
