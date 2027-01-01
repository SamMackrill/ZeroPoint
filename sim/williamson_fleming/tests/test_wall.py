import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import wall


class WallTests(unittest.TestCase):
    def test_a_whole_turn_twists_light_by_one_part_in_137_however_thick_the_wall(self):
        for wide in (.05, .6, 4.):
            twist, much = wall.cross(1., wide, steps=1500)
            self.assertAlmostEqual(twist*137.036, 1, places=3)
            self.assertAlmostEqual(much, 1, places=3)
        self.assertAlmostEqual(wall.cross(-.5, .3, steps=1500)[0]*137.036, -.5, places=3)
        # What was read in Tokyo: half a turn on a base of indium phosphide
        self.assertAlmostEqual(1e3*wall.film(.5, wall.READ["index"]), wall.READ["half"], delta=.05)
        self.assertAlmostEqual(1e3*wall.film(1, wall.READ["index"]), 3.27, places=2)

    def test_each_line_of_a_magnet_holds_one_charge_and_only_on_the_lowest_rung(self):
        for turns in (1, 2):
            self.assertAlmostEqual(wall.charge(wall.sea(0, 1., 2., length=40, turns=turns)), turns, delta=2e-3)
        for level, field in ((1, .5), (2, 3.)):
            energies = wall.sea(level, field, .7)
            np.testing.assert_allclose(energies, -energies[::-1], atol=1e-10)   # they come in twos
            self.assertAlmostEqual(wall.charge(energies), 0, places=9)
            self.assertGreater(abs(energies).min(), math.sqrt(2*level*field))
        # If the wall is too sharp, no wave comes down. The edge is at half of hbar/mc, the radius of Williamson's loop
        self.assertAlmostEqual(abs(wall.sea(0, 1., .5)).min(), 0, places=8)
        self.assertAlmostEqual(wall.charge(wall.sea(0, 1., .2)), 0, delta=5e-3)

    def test_a_slow_turn_lifts_the_lowest_rung_and_that_makes_the_charge(self):
        # Dials that turn evenly add half of their slope to the energy. Counted with fast waves left out more and more, that is slope/2pi for each length
        q, k = .2, np.linspace(-400, 400, 2_000_001)
        energies = np.r_[q/2+np.hypot(k, 1), q/2-np.hypot(k, 1)]
        density = -.5*(np.sign(energies)*np.exp(-(energies/40)**2)).sum()*(k[1]-k[0])/2/math.pi
        self.assertAlmostEqual(density/(q/2/math.pi), 1, places=2)

    def test_where_dials_turn_evenly_the_higher_rungs_stay_even(self):
        # The browser draws the rungs with this formula
        k, side, q = .6, math.sqrt(2*2*1.3), .8
        h = np.array([[k+q/2, side, 1, 0], [side, -k-q/2, 0, 1], [1, 0, -k+q/2, -side], [0, 1, -side, k-q/2]])
        e = math.hypot(k, 1)
        a, b = math.hypot(side, e+q/2), math.hypot(side, e-q/2)
        np.testing.assert_allclose(np.linalg.eigvalsh(h), [-a, -b, b, a], atol=1e-12)

    def test_light_alone_turns_the_dials_only_if_two_flashes_swing_crosswise(self):
        for way, swing in (((0, 0, 1), (1, 0, 0)), ((1, 2, 3), (0, 1, 1))):
            self.assertAlmostEqual(wall.lined(wall.flash(way, swing)), 0, places=12)
        one = wall.flash((0, 0, 1), (1, 0, 0))
        for angle in (0, .4, math.pi/2):
            other = wall.flash((0, 0, -1), (math.cos(angle), math.sin(angle), 0))
            self.assertAlmostEqual(abs(wall.lined(one, other)), 2*math.sin(angle), places=12)
        # Side by side they don't do it either
        self.assertAlmostEqual(wall.lined(one, wall.flash((0, 0, 1), (0, 1, 0))), 0, places=12)

    def test_the_pion_is_as_read(self):
        value, off = wall.READ["pion"]
        self.assertLess(abs(wall.pion()-value), off)
        self.assertAlmostEqual(wall.pion(), 7.75, places=2)

    def test_a_ring_has_the_field_that_a_thin_wire_has(self):
        for thin in (1e-6, 1e-4, 1e-3):
            self.assertAlmostEqual(wall.through(thin), math.log(8/thin)-2, delta=4*thin*math.log(8/thin))
        # Added up along the ring, step by step
        a = (np.arange(200_000)+.5)/200_000*2*math.pi
        r = .8
        self.assertAlmostEqual(wall.through(.2), (r*np.cos(a)/np.sqrt(1+r*r-2*r*np.cos(a))).mean()*math.pi, places=6)

    def test_an_electron_cannot_pay_for_a_whole_line(self):
        for thin in (1e-6, .01, .3):
            # A current that makes the magnet of an electron, times what goes through
            charge = math.sqrt(4*math.pi*wall.ALPHA)
            for radius in (.02, .5, 7):
                current = charge/2/(math.pi*radius**2)
                self.assertAlmostEqual(current*radius*wall.through(thin)*charge/(2*math.pi)/wall.own(radius, thin), 1, places=9)
            # On a circle of hbar/mc that is one charge which goes round at light speed
            self.assertAlmostEqual(charge/(2*math.pi)*wall.through(thin)*charge/(2*math.pi)/wall.own(1, thin), 1, places=9)
            self.assertLess(wall.own(.5, thin), .07)
            # A ring small enough for one whole line weighs hundreds of electrons or more
            self.assertAlmostEqual(wall.own(wall.full(thin), thin), 1, places=9)
            self.assertGreater(wall.price(wall.full(thin), thin), 400)
            self.assertGreater(wall.price(.5, thin), 30)
            self.assertAlmostEqual(wall.price(1, thin)*2, wall.price(.5, thin), places=6)

    def test_in_a_magnet_any_pull_tips_the_pairs(self):
        for strength in (.03, wall.ALPHA):
            # With no pairs round the charge, others found exp(-pi/2 sqrt(pi/2a)), and with them exp(-pi/(a log(C/a))) with a C of 1.8 or so
            self.assertAlmostEqual(wall.tipped(strength, 0), -math.pi/2*math.sqrt(math.pi/2/strength), delta=.15)
            lined = wall.tipped(strength, 1)
            self.assertTrue(1.3 < math.exp(-math.pi/strength/lined)*strength < 1.9)
            # Where the wave begins and how fine the steps are doesn't matter
            self.assertAlmostEqual(wall.tipped(strength, 1, start=-8., h=.01), lined, delta=.02)
            self.assertAlmostEqual(wall.tipped(strength, 0, start=-8., h=.01), wall.tipped(strength, 0), delta=.02)
            self.assertLess(wall.tipped(strength, 3), lined)

    def test_the_pull_that_the_lowest_rung_feels(self):
        # Far out it fades with the distance squared, as in full space, and a heavy carrier makes it fade much faster (tables: K0(1) = 0.42102, K0(5) = 0.0036911)
        self.assertAlmostEqual(float(wall.fades(1.)), .42102444, places=7)
        self.assertAlmostEqual(float(wall.fades(5.)), .0036910983, places=9)

    def test_only_with_protons_does_it_reach_an_electron(self):
        real = math.log10(wall.SET["electron"])
        for name in ("electrons", "light", "all"):
            self.assertLess(wall.heavy(wall.PLANCK, name)[2], -3)
        self.assertGreater(wall.heavy(wall.PLANCK, "both")[2], 9)
        self.assertAlmostEqual(wall.heavy(9.6*wall.PLANCK, "both")[2], real, delta=.05)
        self.assertGreater(wall.heavy(wall.PLANCK, "electrons")[3], real+10)

    def test_the_archive_is_whole_and_damage_is_noticed(self):
        data = json.loads(wall.OUT.read_text(encoding="utf-8"))
        wall.check(data)

        def spoil(key, row, place, value):
            def change(d):
                d[key][row][place] = value
            return change
        changes = [spoil("light", 3, 2, .02), spoil("light", 0, 3, .9), spoil("rungs", 0, 2, .9), spoil("rungs", 5, 2, .1), spoil("walls", 0, 1, 1), spoil("walls", 10, 2, .3), spoil("ring", 2, 2, None), spoil("ring", 0, 3, 0), lambda d: d.pop("pion"), lambda d: d.pop("tip"), lambda d: d["tip"]["all"].pop(), lambda d: d["tip"]["both"][20].__setitem__(3, 5.), lambda d: d["tip"]["light"][7].__setitem__(1, None), lambda d: d.update(pion=9.), lambda d: d["ring"].pop(), lambda d: d["rungs"][1].pop(), lambda d: d["set"].update(pm=.4)]
        for change in changes:
            d = copy.deepcopy(data)
            change(d)
            with self.assertRaises(ValueError):
                wall.check(d)


if __name__ == "__main__":
    unittest.main()
