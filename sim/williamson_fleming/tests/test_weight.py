"""Weight: waves that turn over, pairs that hold each other tipped, and what it costs to put an electron in."""
import copy
import json
import math
import unittest

from sim.williamson_fleming import weight as w


class TurningOverTests(unittest.TestCase):
    def test_a_wave_flies_as_fast_as_its_two_parts_make(self):
        for v in (0., .3, .8):
            speed, ahead = w.flight(v)
            self.assertAlmostEqual(speed, v, delta=.004)
            self.assertAlmostEqual(ahead, (1+v)/2, delta=.002)

    def test_a_pion_gives_an_electron_as_seldom_as_was_read(self):
        value, off = w.READ["pion"]
        self.assertLess(abs(w.pion()*(1+w.READ["light"])-value), off)
        self.assertEqual(w.pion(0.), 0)
        # It is found turned over (1-v/c)/2 of the time, and the rest is how much room there is
        e, m, p = w.WEIGHTS["electron"], w.WEIGHTS["muon"], w.PION
        over = [q*q/(p*p+q*q) for q in (e, m)]
        room = [(p*p-q*q)**2*(p*p+q*q) for q in (e, m)]
        self.assertAlmostEqual(over[0]*room[0]/(over[1]*room[1])/w.pion(), 1, places=9)
        self.assertAlmostEqual(1/over[0], 74600, delta=100)


class TippingTests(unittest.TestCase):
    def test_nothing_tips_below_the_edge(self):
        self.assertEqual(w.weight(.99), 0)
        self.assertEqual(w.weight(1.), 0)
        self.assertAlmostEqual(w.weight(1.1), .2334666, places=6)
        # The weight has to keep itself up
        for pull in (1.01, 1.5, 3):
            m, n = w.weight(pull), 20000
            self.assertAlmostEqual(2*pull*sum(p*p/math.hypot(p, m) for p in ((k+.5)/n for k in range(n)))/n, 1, places=5)

    def test_taking_a_pair_out_costs_the_weight(self):
        few, more = w.taken(4, 1.), w.taken(12, 1.)
        self.assertLess(abs(more[2]/more[3]-1), .45*abs(few[2]/few[3]-1))
        self.assertLess(abs(more[2]/more[3]-1), .02)

    def test_the_sum_over_few_sticks_is_right(self):
        # Two sticks that don't feel their own wave make one spin of 1, and the lowest energy is that of the middle state
        self.assertAlmostEqual(w.exact([0., 0.], [1, 1], 1., 2), -2., places=9)


class FarPullTests(unittest.TestCase):
    def test_a_weak_pull_gives_no_weight(self):
        self.assertIsNone(w.far(.98*w.EDGE, h=.02))
        self.assertAlmostEqual(w.far(1.5*w.EDGE, h=.01), w.far(1.5*w.EDGE, h=.004), places=4)

    def test_close_to_the_edge_it_goes_as_one_over_the_root(self):
        near, far = (w.far(w.EDGE*(1+x), h=.01) for x in (.004, .016))
        self.assertAlmostEqual((near-far)/(math.pi/math.sqrt(.004)-math.pi/math.sqrt(.016)), 1, delta=.02)

    def test_an_electron_needs_a_third_of_a_percent(self):
        self.assertAlmostEqual(w.needed(w.WEIGHTS["electron"]), 1.0034926, delta=2e-6)


class ReadingTests(unittest.TestCase):
    def test_tin_and_indium_fit_and_lead_takes_more(self):
        ratio = w.metal()
        self.assertAlmostEqual(ratio, 3.5278, delta=2e-3)
        for name, heat, read, off in w.READ["metals"]:
            gap = (read-ratio*w.BOLTZMANN*heat)/off
            (self.assertGreater if name == "lead" else self.assertLess)(gap, 5 if name == "lead" else 1)

    def test_flemings_sum(self):
        self.assertAlmostEqual(w.shell(.8775), 1162, delta=1)
        self.assertAlmostEqual(w.shells()[2][2], .8406, places=3)

    def test_heavier_things_come_more_often(self):
        (_, e, most), (_, m, muon, down, _), (_, t, tau, *_) = w.READ["higgs"]
        self.assertLess(abs(tau*(m/t)**2-muon), down)
        self.assertLess(tau*(e/t)**2, most)
        self.assertGreater((tau-muon)/down, 100)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        w.check(self.data)

    def test_damage_is_noticed(self):
        def lose(d):
            del d["far"]

        def edge(d):
            d["edge"][12][1] *= 1.01

        def heavier(d):
            d["need"]["electron"] = 1.2

        def few(d):
            d["few"][-1][2] = 1.4

        def blank(d):
            d["flights"][2][1] = None

        def turned(d):
            d["far"].reverse()

        def world(d):
            d["set"]["read"]["higgs"][1][2] = .06
        def none(d):
            d["few"][0][3] = 0

        def short(d):
            d["shells"][0] = d["shells"][0][:1]
        for spoil in (lose, edge, heavier, few, blank, turned, world, none, short):
            with self.subTest(spoil.__name__):
                data = copy.deepcopy(self.data)
                spoil(data)
                with self.assertRaises(ValueError):
                    w.check(data)


if __name__ == "__main__":
    unittest.main()
