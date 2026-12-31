import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import chime


class ChimeTests(unittest.TestCase):
    def test_nothing_happens_if_nobody_touches_it(self):
        for kind in ("aether", "metal"):
            m, off = chime.let_go(kind, 1., time=100)
            np.testing.assert_allclose(m, chime.WEIGHT, rtol=1e-9)
            self.assertLess(off, 1e-9)

    def test_it_rings_at_twice_the_weight_whatever_that_is(self):
        for heavy in (.1, .2):
            for kind in ("aether", "metal"):
                m, _ = chime.let_go(kind, .95, heavy=heavy, waves=800)
                mean, rate, swing = chime.ringing(m, heavy)
                self.assertAlmostEqual(mean, 1, places=2)
                self.assertAlmostEqual(rate, 1, places=2)
                if kind == "aether":
                    self.assertGreater(swing[2], .95*swing[1])      # it goes on
                else:
                    self.assertLess(swing[2], .8*swing[1])          # it dies away

    def test_how_it_dies_away_in_a_metal(self):
        # Anatoly Volkov and Shulim Kogan found in 1973 that it goes with one over the root of the time
        m, _ = chime.let_go("metal", .9, waves=2400, time=1200)
        z = np.abs(m-m[len(m)//2:].mean())
        one = round(math.pi/chime.WEIGHT/chime.STEP)
        early, late = (z[round(t/chime.STEP):round(t/chime.STEP)+one].max() for t in (200, 800))
        self.assertAlmostEqual(math.log(early/late)/math.log((800+one*chime.STEP/2)/(200+one*chime.STEP/2)), .5, delta=.08)

    def test_what_holds_the_ring_back(self):
        # The same sum, wave by wave
        for ring in (.3, 1.2, 1.99):
            k = np.linspace(0, 400, 4_000_001)
            e = np.hypot(k, 1)
            f = k*k/(e*(4*e*e-ring*ring))
            by_hand = ((f[1:]+f[:-1])/2).sum()*(k[1]-k[0])
            self.assertAlmostEqual(chime.leak(ring, 1., 400.)[0], by_hand, places=4)
        self.assertEqual(chime.leak(1.9, 1., 400.)[1], 0)
        self.assertGreater(chime.leak(2.1, 1., 400.)[1], 0)

    def test_the_heaviest_kind_decides(self):
        self.assertAlmostEqual(chime.several([[3., 1]])[0], 6, places=6)
        ring, lost = chime.several([[1e-3, 1], [.1, 1], [3., 1]])
        self.assertAlmostEqual(ring/6, 1, delta=1e-3)
        self.assertLess(lost, 1e-3)
        # Kinds of middling weight pull it down, but never below twice the lightest
        few, many = (chime.several([[1., 1], [.5, n]])[0] for n in (1, 100))
        self.assertTrue(1 < many < few < 2)

    def test_the_fuller_sum_of_1993(self):
        heaviest, ring = chime.fuller(*chime.SET["pulls"][0])
        self.assertAlmostEqual(heaviest, 175, delta=1)              # as they say
        self.assertGreater(ring, 180)                               # they say 125
        for finest in (1e10, 1e14):                                 # and that it hardly matters where one begins
            self.assertAlmostEqual(chime.fuller(*chime.SET["pulls"][0], finest=finest)[0], heaviest, delta=4)
        np.testing.assert_allclose(chime.fuller(*chime.SET["pulls"][0], parts=3000), [heaviest, ring], rtol=1e-5)

    def test_the_results(self):
        data = json.loads(chime.OUT.read_text(encoding="utf-8"))
        chime.check(data)
        self.assertAlmostEqual(data["real"][0][0]/chime.READ["ring"][0], 2.76, places=2)
        for spoil in (lambda d: d.pop("real"), lambda d: d["lets"].pop(), lambda d: d["lets"][3].__setitem__(3, 1.2), lambda d: d["curves"]["metal"].__setitem__(5, 9.), lambda d: d["set"]["read"].__setitem__("ring", [126, 1]),
                      lambda d: d["mixed"]["5"].__setitem__(0, None), lambda d: d.__setitem__("partner", 300.), lambda d: d["real"][0].__setitem__(0, 125.)):
            broken = copy.deepcopy(data)
            spoil(broken)
            with self.assertRaises(ValueError):
                chime.check(broken)


if __name__ == "__main__":
    unittest.main()
