import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import nuclei as n


class NucleiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(n.OUT.read_text(encoding="utf-8"))
        cls.one = n.Pairs(7.6, .2, n.HOLD).tie(1)
        cls.one.settle(250)

    def test_pairs_that_nobody_turned_stay_so(self):
        s = n.Pairs(4, .2, n.HOLD)
        s.settle(10)
        s.swing()
        self.assertEqual((s.energy(), s.count()), (0, 0))
        self.assertTrue((s.p[0] == 1).all())

    def test_the_push_is_how_the_energy_changes(self):
        rng = np.random.default_rng(3)
        for bare in (False, True):
            s = n.Pairs((5., 4.8, 4.4), .2, .6, bare).tie(2)
            s.p = s.p.astype(np.float64)
            g, way = s.push()[3]*s.h**3, rng.standard_normal(s.p.shape)
            for a in range(3):
                way[n.cut(a, 0)] = way[n.cut(a, -1)] = 0
            way -= n.dot(way, s.p)*s.p
            p, e, d = s.p, [], 1e-5
            for q in (d, -d):
                s.p = p+q*way
                s.p /= np.sqrt(n.dot(s.p, s.p))
                e.append(s.energy()*n.UNIT)
            self.assertAlmostEqual((e[0]-e[1])/2/d/float(-(g*way).sum()), 1, places=5)

    def test_turning_adds_up_as_it_should(self):
        rng = np.random.default_rng(1)
        a, b, c = (q/np.linalg.norm(q) for q in rng.standard_normal((3, 4)))
        np.testing.assert_allclose(n.times(n.times(a, b), c), n.times(a, n.times(b, c)), atol=1e-12)
        self.assertAlmostEqual(np.linalg.norm(n.times(a, b)), 1)
        np.testing.assert_allclose(n.times(a, a*[1, -1, -1, -1]), [1, 0, 0, 0], atol=1e-12)

    def test_four_numbers_are_solved_for(self):
        rng = np.random.default_rng(2)
        u = rng.standard_normal((6, 4, 50))
        s = {(i, j): (u[:, i]*u[:, j]).sum(0) for i in range(4) for j in range(i, 4)}
        c, x = (u*u).sum((0, 1))+1, rng.standard_normal((4, 50))
        f = c*x-(u*(u*x).sum(1)[:, None]).sum(0)
        np.testing.assert_allclose(n.solve(c, s, f), x, atol=1e-9)

    def test_a_finer_grid_comes_nearer_to_one_knot_in_endless_space(self):
        true = n.alone(n.HOLD)
        self.assertAlmostEqual(true["energy"], self.data["alone"]["energy"], places=3)
        self.assertAlmostEqual(n.alone(0.)["energy"], 1.232, delta=.002)       # Others got the same, without a hold
        e = [self.data["rest"]["%s/1" % h]["energy"] for h in n.FINE]
        self.assertTrue(e[0] < e[1] < e[2] < true["energy"])
        b, c = n.FINE[1:]
        self.assertAlmostEqual((e[2]+(e[2]-e[1])*c*c/(b*b-c*c))/true["energy"], 1, delta=.004)
        self.assertAlmostEqual(self.one.energy()/e[0], 1, delta=.002)

    def test_a_knot_that_turns_has_the_spin_that_its_own_equation_gives(self):
        one = n.alone(n.HOLD)
        line, s = np.array(one["line"]), n.Pairs(7.6, .2, n.HOLD)
        r = np.sqrt(n.dot(s.x, s.x))+1e-9
        half = np.interp(r, line[:, 0], np.radians(line[:, 1])/2, right=0)
        s.p = np.concatenate([np.cos(half)[None], np.sin(half)/r*s.x]).astype(np.float32)
        s.trim().turned(.5)
        self.assertAlmostEqual(s.spin()/.5/one["heft"], 1, delta=.01)
        self.assertAlmostEqual(s.moving()/(one["heft"]*.5**2/2), 1, delta=.01)

    def test_the_scale_is_that_of_a_proton(self):
        s = self.data["alone"]["scale"]
        self.assertAlmostEqual(s["mev"]*self.data["alone"]["energy"], n.PROTON, delta=1)
        self.assertAlmostEqual(s["radius"], n.SIZE, delta=.02)
        # A pair by itself swings as fast as a pion's wave: its energy over Planck's constant
        self.assertAlmostEqual(n.HOLD/s["fm"]*n.HC, n.PION, delta=.2)
        self.assertLess(s["rate"]*math.sqrt(3), .8*n.HOLD)

    def test_the_whole_equation_keeps_energy_spin_and_knots(self):
        s = n.Pairs(8., .2, n.HOLD).put(self.one, (0, 0, 0)).turned(.5)
        e, j, q, p = s.energy()+s.moving(), s.spin(), s.count(), s.p.copy()
        while s.time < 2:
            s.swing()
        self.assertGreater(float(np.abs(s.p-p).max()), .5)
        self.assertAlmostEqual((s.energy()+s.moving())/e, 1, delta=.0005)
        self.assertAlmostEqual(s.spin()/j, 1, delta=.0005)
        self.assertAlmostEqual(s.count()/q, 1, delta=.02)

    def test_a_knot_can_be_put_anywhere_and_turned(self):
        s = n.Pairs((11., 8., 8.), .2, n.HOLD).put(self.one, (-1.4, 0, 0)).put(self.one, (1.4, 0, 0), math.pi)
        self.assertAlmostEqual(s.count()/self.one.count(), 2, delta=.03)
        self.assertLess(s.energy(), 2*self.one.energy())
        s = n.Pairs((11., 8., 8.), .2, n.HOLD).put(self.one, (-1.4, 0, 0)).put(self.one, (1.4, 0, 0), mirror=True)
        self.assertAlmostEqual(s.count(), 0, places=3)

    def test_four_knots_make_a_cube_with_six_holes(self):
        s = n.Pairs(8.4, .2, n.HOLD).tie(4)
        s.settle(250)
        self.assertEqual(n.holes(s), 6)
        x = s.spread()
        self.assertAlmostEqual(max(x)/min(x), 1, delta=.01)
        self.assertLess(s.energy(), 3.75*self.one.energy())

    def test_a_knot_gets_lost_if_a_field_costs_nothing(self):
        s = n.Pairs(6., .2, n.HOLD).put(self.one, (0, 0, 0))
        s.bare = True
        while s.time < 1.2:
            s.swing()
        self.assertLess(abs(s.count()), .15)

    def test_the_saved_runs_say_what_the_lab_says(self):
        n.check(self.data)

    def test_damage_is_found(self):
        def spoil(d, *at, to=None):
            for key in at[:-1]:
                d = d[key]
            if to is None:
                del d[at[-1]]
            else:
                d[at[-1]] = to
        for at, to in ((("wipe",), None), (("rest", "0.2/4"), None), (("rest", "0.2/4", "holes"), 5), (("rest", "0.12/2", "energy"), 3.), (("spun", "0.7/0.3", "spin", 9), "much"), (("spun", "0.7/0.3", "spin", 9), [.1, .2]), (("hit", "across/0.2/0", "spread", 3), [1., 2.]), (("alone", "scale", "fm"), 0), (("alone", "scale", "mev"), 0), (("alone", "scale", "rate"), 0), (("spun", "0.7/0.3", "spin", -1), .01), (("spun", "0.7/0.3", "spin", 0), 0),
                       (("pull", "across", 2), .1), (("pull", "same"), []), (("hit", "across/0.2/0", "spread", -1), [3., .5, .5]), (("wipe", "both", -1), 1.5), (("bare",), []), (("four", "1", "energy"), 5.2),
                       (("shaken", "4/0.5/1", "holes"), 4), (("join", "across", "holes"), 0), (("set", "hold"), 1.), (("alone", "scale", "radius"), 2.), (("rest",), 3)):
            with self.subTest(at=at):
                d = copy.deepcopy(self.data)
                spoil(d, *at, to=to)
                with self.assertRaises(ValueError):
                    n.check(d)


if __name__ == "__main__":
    unittest.main()
