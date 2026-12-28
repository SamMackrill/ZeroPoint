import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import passing as p


class PassingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(p.OUT.read_text(encoding="utf-8"))

    def test_the_sum_for_a_star_at_rest_and_on_the_move(self):
        still = lambda t: ((0., 0.), (0., 0.))
        self.assertAlmostEqual(p.exact((3., 4., 0.), 7., still, 2.), .4, 9)
        # A star that has always gone at one speed has a dent that is flattened along the way, round where it is now
        for v in (.2, .6):
            go = lambda t, v=v: ((v*t, 0.), (v, 0.))
            for x, y, z in ((5., 0., 0.), (-3., 4., 0.), (0., 6., 2.)):
                self.assertAlmostEqual(p.exact((x+v*4, y, z), 4., go), 1/math.sqrt(x*x+(1-v*v)*(y*y+z*z)), 6)
            side = p.pull((v*4, 9., 0.), 4., go)
            self.assertLess(abs(side[0]), 1e-6)
            self.assertLess(side[1], 0.)

    def test_a_star_that_stays_put_keeps_its_dent(self):
        w = p.Well((40, 40, 20))
        for _ in range(120):
            w.advance()
        for r in (6, 9, 12):
            slow, pull = w.feel(r, 0.)
            self.assertAlmostEqual(slow*r, 1., delta=.02)
            self.assertAlmostEqual(-pull[0]*r*r, 1., delta=.06)
            self.assertLess(abs(pull[1]), 1e-6)

    def test_a_star_does_not_pull_itself_along(self):
        # Wherever it is on the grid
        for at in ((0., 0.), (.3, .1), (.45, -.2)):
            w = p.Well((30, 30, 15), at=at)
            for _ in range(20):
                w.advance()
            self.assertLess(np.abs(w.feel(*at)[1]).max(), 2e-5)

    def test_news_goes_at_light_speed_and_not_faster(self):
        w = p.Well((60, 60, 30), settled=False)
        while w.time < 15:
            w.advance()
        self.assertGreater(w.feel(9., 0.)[0]*9, .9)
        self.assertLess(abs(w.feel(22., 0.)[0])*22, .01)

    def test_a_thrown_pull_comes_from_where_light_left(self):
        # Something that goes along x at .4 is now at 0, and we are at (0, 9). Light left it when it was .4·t back, with t² = 81 + (.4t)²
        back = [np.array([.4*(n-400)*.5, 0.]) for n in range(401)]
        t = 9/math.sqrt(1-.16)
        self.assertAlmostEqual(p.came(np.array([0., 9.]), back, .5)[0], -.4*t, 6)

    def test_a_moving_star_keeps_its_dent_round_it(self):
        w = p.Well((60, 60, 30))
        for _ in range(240):
            w.advance((w.at[0]+.2*w.step, 0.))
            w.follow()
        self.assertAlmostEqual(w.at[0]+w.moved, .2*w.time, 9)
        f = w.feel(w.at[0], 12.)[1]
        self.assertLess(abs(f[0]/f[1]*12), .15)               # next to 2.4 for where it was

    def test_averages_forget_which_way_things_change(self):
        # One generation of averages: what is in one cell is shared among its six neighbours
        w = p.Well((20, 20, 10), waves=False, settled=False, heavy=0.)
        w.now[10, 10, 4] = 6.
        w.advance()
        u = w.now
        self.assertAlmostEqual(float(u[10, 10, 4]), 0., 12)
        for spot in ((9, 10, 4), (11, 10, 4), (10, 9, 4), (10, 11, 4), (10, 10, 3), (10, 10, 5)):
            self.assertAlmostEqual(float(u[spot]), 1., 12)

    def test_the_waves_of_slow_stars_carry_off_what_theory_says(self):
        # Four times as much shrinking for each doubling of speed would be 2⁴; for these waves it is 2⁵
        a, b = p.waves(.02), p.waves(.04)
        self.assertAlmostEqual(math.log2(b/a), 5, delta=.05)

    def test_a_planet_pulled_as_it_would_have_been(self):
        for v in (.02, .04):
            self.assertAlmostEqual(p.old_place(v)*v, (math.sqrt(2)-1)/2/math.pi, delta=.004)

    def test_the_numbers_for_earth(self):
        e = p.earth()
        self.assertAlmostEqual(e["late"]/60, 8.32, 1)
        self.assertAlmostEqual(e["speed"]*2.99792458e5, 29.8, 0)
        self.assertAlmostEqual(e["double"], 1200, delta=5)
        # Averages get news to 1 cell in 6/(4·.4769²) generations, to twice as far in four times as many. Light goes half a cell in each.
        far = 499.005/2/p.LASTS                              # in cells
        self.assertAlmostEqual(e["average"]/(far**2*6/4/.476936**2*p.LASTS/p.YEAR), 1, 3)

    def test_every_run_is_packed_and_the_results_hold(self):
        p.check(self.data)
        r = self.data["runs"]
        # Two stars that don't feel their own dents drift apart a little, but far less than Eddington's
        self.assertGreater(r["circle/other"][-1][1], r["circle/0.15"][-1][1]+5)
        # Smaller cells give nearly the same
        a, b = (np.interp(4.5, [q[0] for q in r[k]], [q[1] for q in r[k]]) for k in ("circle/0.15", "circle/fine"))
        self.assertLess(abs(a/b-1), .02)
        # So does a box half as big again, and there the edge can't have helped the news of a star that appears
        wide = r["circle/wide"][-1]
        self.assertLess(abs(wide[1]/np.interp(wide[0], [q[0] for q in r["circle/0.15"]], [q[1] for q in r["circle/0.15"]])-1), .005)
        # What it takes to keep two stars going at a steady speed goes out through a box around them
        for v in p.ORBITS:
            out, work, says = r[f"flow/{v}"]
            self.assertLess(abs(out/work-1), .06)
            self.assertLess(abs(work/says-1), .015)
        # A planet keeps its distance from a star, and does so too when both rush through space
        still, rush = (np.array(r[k])[:, 1] for k in ("planet/0", "planet/0.2"))
        self.assertLess(np.ptp(still), .5)
        self.assertLess(np.ptp(rush), 1.)
        self.assertLess(abs(r["rush"][-1][1]/r["circle/0.1"][-1][1]-1), .01)

    def test_forgetting_makes_the_reach_finite(self):
        w = p.Well((44, 44, 22), reach=8.)
        for _ in range(100):
            w.advance()
        for r in (6, 10, 15):
            self.assertAlmostEqual(w.feel(r, 0.)[0]*r*math.exp(r/8), 1., delta=.07)

    def test_damaged_results_are_refused(self):
        def damage(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                p.check(d)
        damage(lambda d: d["runs"].pop("stopped"))
        damage(lambda d: d["runs"]["forget/10"][5].__setitem__(1, .1))
        damage(lambda d: d["runs"]["grow"]["half"][0].__setitem__(1, 5.))
        damage(lambda d: d["runs"]["circle/0.15"][-1].__setitem__(1, 60.))
        damage(lambda d: d["runs"]["old/0.1"][-1].__setitem__(1, 20.))
        damage(lambda d: d["runs"]["moving/0.3"][0].__setitem__(2, -3.))
        damage(lambda d: d["runs"]["rush"][-1].__setitem__(1, 30.))
        damage(lambda d: d["runs"]["flow/0.15"].__setitem__(0, .02))
        damage(lambda d: d["runs"]["front"][0].__setitem__(1, .5))
        damage(lambda d: d["runs"]["circle/wide"][-1].__setitem__(1, 21.))
        damage(lambda d: d["shrink"][0].__setitem__(0, float("nan")))
        damage(lambda d: d["earth"].__setitem__("double", 12.))
        damage(lambda d: d["earth"].__setitem__("speed", 1.1e-4))
        damage(lambda d: d.__setitem__("sides", [1, 2, 3]))


if __name__ == "__main__":
    unittest.main()
