import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import same


class SameTests(unittest.TestCase):
    def test_a_soft_whole_turn_is_one_electron_and_nothing_else(self):
        for turns in (1, 2):
            electrons, holes, _ = same.lone(turns, "soft")
            self.assertAlmostEqual(electrons, turns, places=9)
            self.assertLess(holes, 1e-12)
        for shape in ("round", "hard"):
            electrons, holes, _ = same.lone(1, shape)
            self.assertAlmostEqual(electrons-holes, 1, places=5)
            self.assertGreater(holes, .02)

    def test_turned_the_other_way_it_is_a_hole(self):
        electrons, holes, _ = same.count(-same.turn("soft", .02)[1])
        self.assertAlmostEqual(holes, 1, places=9)
        self.assertLess(electrons, 1e-12)

    def test_a_flash_holds_as_many_electrons_as_holes(self):
        for swing, waves in ((.1, 0), (.4, .5), (1.3, .3)):
            electrons, holes, energy = same.flash(swing, waves)
            self.assertAlmostEqual(electrons, holes, places=9)
            self.assertGreater(electrons, .02)
        # Its energy goes with the square of how far the dials swing
        self.assertAlmostEqual(same.flash(.4)[2]/same.flash(.2)[2], 4, places=6)

    def test_an_electron_beside_a_hole_is_a_flash(self):
        x = (np.arange(1 << 14)+.5)/(1 << 14)-.5
        soft = lambda at, w=.004: 2*np.arctan2(np.sin(math.pi*(x-at)), math.tanh(math.pi*w)*np.cos(math.pi*(x-at)))
        found = [same.count(soft(-d/2)-soft(d/2)) for d in (.3, .05, .01, .002, 0)]
        self.assertGreater(found[0][0], .99)
        for a, b in zip(found, found[1:]):
            self.assertGreater(a[0], b[0])
        for a in found:
            self.assertAlmostEqual(a[0], a[1], places=6)
        self.assertLess(found[-1][0], 1e-9)

    def test_parts_of_a_turn_leave_pairs_behind(self):
        rows = [same.train(q) for q in (.5, 1, 1.5, 2)]
        self.assertGreater(min(rows[0][1], rows[2][1]), .005)
        self.assertLess(max(rows[1][1], rows[3][1]), 1e-9)

    def test_the_sum_fits_the_readings(self):
        (one, two), swing = same.readings()
        read = same.READ["turns"]
        for a, (b, off) in zip(one, read[0]["electrons"]):
            self.assertLess(abs(a-b), 2*off)
        self.assertLess(abs(one[3]-read[0]["hole"][0]), read[0]["hole"][1])
        # Two turns bring two electrons, but the second was found less often than in the sum
        self.assertAlmostEqual(sum(two[:3]), sum(q[0] for q in read[1]["electrons"]), delta=.08)
        self.assertGreater(two[1]-read[1]["electrons"][1][0], .1)
        self.assertAlmostEqual(swing[0], swing[3], places=6)
        self.assertLess(abs(swing[0]-same.READ["swing"]["electron"]), .04)
        # In a cold sea it is one, and nothing else
        cold = same.warm(1, 4, .168, 1e-4)
        self.assertAlmostEqual(cold[0], 1, places=6)
        self.assertLess(max(cold[1], cold[3]), 1e-6)

    def test_an_electron_is_a_whole_turn_and_ripples(self):
        _, dials = same.turn("soft", .05)
        some, theirs, own = same.light(dials)
        self.assertAlmostEqual(some, same.held(.05)[0], places=6)
        self.assertAlmostEqual(theirs/(theirs+own), same.held(.05)[1], places=6)
        self.assertAlmostEqual(theirs+own, same.count(dials)[2], places=6)
        for k, found in enumerate(same.ripples(dials), 1):
            self.assertAlmostEqual(found, math.exp(-.2*math.pi*k)/k, places=8)

    def test_the_smallest_ripple_is_one_pair(self):
        for k in (1, 3, 8):
            found, size = same.ways(k)
            self.assertEqual(len(found), k)
            self.assertEqual(size, 1)
            self.assertTrue(all(e-h == k and h < 0 <= e for h, e, _ in found))
        self.assertAlmostEqual(same.near(1), .9028, places=3)

    def test_two_whole_turns_keep_apart(self):
        for apart in (0, 1, 4):
            self.assertAlmostEqual(same.counted(apart), same.two(apart), delta=2e-3)
        x = np.linspace(-150, 150, 3001)
        for apart in (0, 2, 6):
            much = same.chance(x[:, None], x[None, :], apart)
            self.assertAlmostEqual(much.sum()*.01, 1, delta=.02)
            self.assertEqual(np.abs(np.diag(much)).max(), 0)

    def test_the_archive_is_whole_and_damage_is_noticed(self):
        data = json.loads(same.OUT.read_text(encoding="utf-8"))
        same.check(data)

        def spoilt(change):
            bad = copy.deepcopy(data)
            change(bad)
            with self.assertRaises(ValueError):
                same.check(bad)
        spoilt(lambda d: d.pop("pair"))
        spoilt(lambda d: d["alone"]["soft"][0].__setitem__(1, .1))
        spoilt(lambda d: d["flashes"][2].__setitem__(1, .5))
        spoilt(lambda d: d["trains"]["hard"][7].__setitem__(1, None))
        spoilt(lambda d: d["chip"][0].__setitem__(0, .7))
        spoilt(lambda d: d["pair"][0].__setitem__(1, 1.5))
        spoilt(lambda d: d["ripples"][0].__setitem__(0, .1))
        spoilt(lambda d: d["held"][3].__setitem__(2, .5))
        spoilt(lambda d: d["set"]["read"].__setitem__("pairs", 1))


if __name__ == "__main__":
    unittest.main()
