import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import beat as w


class TrembleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.small = dict(n=40, dx=.7)

    def test_the_start_is_half_above_zero_and_half_below_and_runs_at_light_speed(self):
        for push in (0., 1.5):
            u = w.rounder(push)
            energy = w.SWAP+push*w.RUN[2]
            self.assertAlmostEqual(np.vdot(u, u).real, 1)
            self.assertAlmostEqual(np.vdot(u, energy@u).real, 0)
            self.assertAlmostEqual(np.vdot(u, w.RUN[0]@u).real, 1)
        above, below = (w.rounder()+s*w.SWAP@w.rounder() for s in (1, -1))
        for part, spin in ((above, 1), (below, -1)):
            self.assertAlmostEqual((np.vdot(part, w.TURN[2]@part)/np.vdot(part, part)).real, spin)

    def test_its_middle_goes_round_and_fits_after_two_rounds(self):
        q = w.tremble(3., long=2*math.pi, steps=32, **self.small)
        rows = np.array(q["rows"])
        self.assertAlmostEqual(w.radius(q["rows"]), .4606, delta=.001)
        # A quarter of a round later it is a radius forwards and a radius to the left, so it goes round anticlockwise
        self.assertAlmostEqual(rows[4, 1], .48, delta=.03)
        self.assertAlmostEqual(rows[4, 2], .48, delta=.03)
        self.assertLess(abs(rows[:, 3]).max(), 1e-9)
        self.assertLess(rows[16, 4], -.98)
        self.assertGreater(rows[32, 4], .94)

    def test_the_more_momentum_the_smaller_its_circle_but_it_stays_where_it_is(self):
        for push in (.5, 1.5):
            energy = math.hypot(1, push)
            rows = np.array(w.tremble(4., push=push, long=math.pi/energy, steps=16, **self.small)["rows"])
            self.assertAlmostEqual(np.hypot(*(rows[:, 1:3]-rows[0, 1:3]).T).max()*energy, 1, delta=.06)
            self.assertLess(abs(rows[:, 3]).max(), 1e-6)

    def test_waves_above_zero_travel(self):
        rows = np.array(w.tremble(3., above=True, push=1., long=2., steps=2, **self.small)["rows"])
        self.assertAlmostEqual(rows[-1, 3]/2, math.sqrt(.5), delta=.05)

    def test_a_cloud_that_travels_makes_a_corkscrew_that_gets_narrower_still(self):
        for push in (0., .5, 1., 3.):
            energy, size = w.corkscrew(push)
            self.assertAlmostEqual(energy, math.hypot(1, push))
            self.assertAlmostEqual(size*2*energy**2, 1, delta=.02)

    def test_a_wave_above_zero_stays_and_is_a_magnet(self):
        magnets = []
        for wide in (2., 3., 4.):
            q = w.tremble(wide, above=True, steps=6, **self.small)
            self.assertLess(abs(np.array(q["rows"])[:, 1:4]).max(), 1e-9)
            magnets.append(q["magnet"])
        self.assertEqual(magnets, sorted(magnets))
        self.assertTrue(.89 < magnets[0] < magnets[2] < 1)

    def test_the_flat_world_does_the_same(self):
        rows = np.array(w.flat(4., long=2*math.pi, steps=16)["rows"])
        self.assertAlmostEqual(w.radius(rows.tolist()), .5, delta=.03)
        self.assertLess(rows[8, 3], -.98)
        self.assertGreater(rows[16, 3], .95)


class SeaTests(unittest.TestCase):
    def test_bessel(self):
        for n, x, y in ((0, 1., .4210244382407083), (1, 1., .6019072301972346), (2, .5, 7.550183551240869), (1, 5., .004044613445452164)):
            self.assertAlmostEqual(float(w.bessel_k(n, x))/y, 1, places=9)
        many = np.linspace(.1, 9, 9001)
        some = w.bessel_k(1, many)                      # worked out in parts, and put together again
        self.assertEqual(some.shape, many.shape)
        for k in (0, 3000, 5999, 9000):
            self.assertAlmostEqual(some[k]/float(w.bessel_k(1, many[k])), 1, places=12)

    def test_all_of_the_charge_is_one_and_half_of_it_is_close(self):
        self.assertAlmostEqual(w.within(20.), 1, places=3)
        self.assertAlmostEqual(w.within(.942), .5, places=3)

    def test_the_formula_agrees_with_the_rule_that_no_two_waves_share_a_place(self):
        for n, long in ((3, 4.), (5, 8.)):
            apart, size = w.lattice(n, long)
            self.assertLess(apart, 1e-12)
            self.assertGreater(size, .1)
        with self.assertRaises(ValueError):
            w.lattice(4)

    def test_the_charge_goes_round_faster_than_light_near_by_and_at_light_speed_far_out(self):
        speeds = [float(w.speed(r)) for r in (.1, 1., 5., 60.)]
        self.assertEqual(speeds, sorted(speeds, reverse=True))
        self.assertGreater(speeds[0], 15)
        self.assertAlmostEqual(speeds[-1], 1, delta=.03)
        # The current is the curl of the cloud's spin, so its speed is how steeply the cloud falls off, next to how much there is
        for r in (.3, 1., 3.):
            f = lambda q: float(w.bessel_k(1, q))/q
            self.assertAlmostEqual(-(f(r*1.001)-f(r*.999))/(.002*r)/f(r), float(w.speed(r)), delta=1e-4)

    def test_from_the_spot_the_magnet_is_twice_what_dirac_says(self):
        r = (np.arange(60000)+.5)*5e-4
        shell = 4*math.pi*r*r*w.cloud(r)*5e-4
        # Half of r x j, over all directions: two thirds of the speed on the equator, times the distance
        self.assertAlmostEqual(float((shell*r*w.speed(r)).sum())/3/.5, 2, delta=.01)

    def test_a_sea_that_fills_up_goes_from_a_point_to_the_cloud(self):
        self.assertAlmostEqual(w.filled(1., .01), 1, places=5)
        for r in (.5, 2.):
            self.assertAlmostEqual(w.filled(r, 60.), w.within(r), delta=.003)


class CollisionTests(unittest.TestCase):
    def test_a_point_gives_all_back_and_a_lump_less_and_less(self):
        kicks = np.array([0., .5, 1., 2.])
        self.assertTrue(np.allclose(w.looks([[1e-9, 1.]], kicks), 1))
        r = np.arange(1, 800)*.02
        lump = w.looks(np.stack([r, r*r*np.exp(-r*r/2)], 1), kicks)       # a bell curve gives back exp(-q²)
        self.assertTrue(np.allclose(lump, np.exp(-kicks**2), atol=1e-6))

    def test_the_loop_is_always_smaller_than_what_a_hit_can_show(self):
        for p in (.01, 1., 50., 1e4):
            self.assertLess(1/2/math.hypot(1, p), 1/2/p)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_it_is_whole(self):
        w.check(self.data)

    def test_a_run_made_again_comes_out_the_same(self):
        q = w.tremble(3., long=math.pi, steps=4)
        for a, b in zip(q["rows"], self.data["free"][3]["rows"][::4]):
            self.assertTrue(np.allclose(a, b, atol=1e-3))
        self.assertAlmostEqual(w.tremble(2., above=True, long=1., steps=1)["magnet"], self.data["still"][2]["magnet"], places=3)

    def test_hydrogen(self):
        # The lift of an s level: alpha^4 m c² / 2n³
        self.assertAlmostEqual(self.data["hydrogen"]["one"], 510998.95*1e3/137.036**4/2, places=3)
        self.assertAlmostEqual(self.data["hydrogen"]["two"]*4.135667696e-3, self.data["hydrogen"]["one"]/8, places=3)

    def test_damage_is_noticed(self):
        def other(change):
            data = copy.deepcopy(self.data)
            change(data)
            return data
        for change in (
                lambda d: d.pop("sea"),
                lambda d: d["set"].update(alpha=.1),
                lambda d: d["free"].pop(),
                lambda d: d["free"][2]["rows"].pop(),
                lambda d: d["free"][4].update(radius=.4),
                lambda d: d["free"][4]["rows"][16].__setitem__(4, .9),
                lambda d: d["free"][1]["rows"][7].__setitem__(1, None),
                lambda d: d["still"][0]["rows"][3].__setitem__(2, .1),
                lambda d: d["still"][-1].update(magnet=1.2),
                lambda d: d["fast"][1].__setitem__(2, .5),
                lambda d: d["fast"][0].__setitem__(1, math.nan),
                lambda d: d["past"][2].__setitem__(2, .2),
                lambda d: d["past"].pop(),
                lambda d: d["fine"][2].__setitem__(1, .47),
                lambda d: d["fine"][1].__setitem__(1, math.nan),
                lambda d: d["still"][1].update(magnet=math.nan),
                lambda d: d["sea"]["rows"][20].__setitem__(1, .9),
                lambda d: d["sea"]["filled"][0][1].pop(),
                lambda d: d["sea"].update(lattice=[.01, .4]),
                lambda d: d["sea"].update(lattice=[-math.inf, math.inf]),
                lambda d: d["sea"].update(mean=math.nan),
                lambda d: d["sea"].update(half=1.),
                lambda d: d["lumps"]["rows"][5].__setitem__(1, math.nan),
                lambda d: d["hydrogen"].update(two=1.),
                lambda d: d["flat"][0]["rows"].pop(),
                lambda d: d.update(fine=None)):
            with self.assertRaises(ValueError):
                w.check(other(change))


if __name__ == "__main__":
    unittest.main()
