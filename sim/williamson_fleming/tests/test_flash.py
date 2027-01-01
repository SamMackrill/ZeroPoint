import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import flash


class FlashTests(unittest.TestCase):
    def test_a_pair_in_a_flash_is_as_common_as_the_formula_says(self):
        for u, k in ((.2, .5), (.5, 2), (.7, 1)):
            for light in (flash.RIGHT, flash.LEFT):
                found = sum(abs(v)**2 for v in flash.pair(u, k, light=light).values())
                self.assertAlmostEqual(found/flash.share(u, k), 1, places=3)

    def test_the_two_go_round_each_other_the_way_the_light_turns(self):
        for light, way in ((flash.RIGHT, 1), (flash.LEFT, -1)):
            a, b = (flash.pair(.3, 2, angle=q, light=light) for q in (0, .4))
            for spins, much in a.items():
                turn = np.angle(b[spins]/much) if abs(much) > 1e-9 else 0
                if spins[0]+spins[1] == 0:                        # the spins cancel, so all of the light's turning is in the way they go round
                    self.assertAlmostEqual(turn, .4*way, places=4)
            # If both spins point the way that the light turns, nothing is left for going round
            self.assertGreater(abs(a[way, way]), 100*abs(a[-way, -way]))
        # The half that spins as the light turns gets more of the energy: the squares of the shares
        found = flash.pair(.3, 2)
        self.assertAlmostEqual(abs(found[1, -1]/found[-1, 1])**2, (.3/.7)**2, places=3)

    def test_in_light_that_swings_straight_they_open_across_the_swing_more_often(self):
        straight = (flash.LEFT-flash.RIGHT)/math.sqrt(2)          # along x
        for u in (.5, .3, .1):
            for angle in (0, .7, math.pi/2):
                found = flash.pair(u, 2, angle=angle, light=straight)
                free = flash.ALPHA/(2*math.pi**2)/25
                self.assertAlmostEqual((abs(found[1, -1])**2+abs(found[-1, 1])**2)/free/4, (1-2*u)**2*math.cos(angle)**2+math.sin(angle)**2, places=4)
                self.assertAlmostEqual((abs(found[1, 1])**2+abs(found[-1, -1])**2)/free, 1, places=4)

    def test_added_up_over_all_pairs_it_is_as_much_of_the_flash_as_we_say(self):
        u, k = (np.arange(400)+.5)/400, np.geomspace(1e-3, 50, 4001)
        many = np.array([flash.share(q, k)*2*math.pi*k*k for q in u]).mean(0)
        self.assertAlmostEqual(np.trapezoid(many, np.log(k))/flash.pairs(50), 1, places=2)
        # And over all widths: for small ones the same for each step, and hardly any above half of hbar/mc
        self.assertAlmostEqual(flash.sideways(.01), flash.ALPHA/math.pi*2/3, delta=1e-5)
        self.assertGreater(flash.sideways(.5)/flash.sideways(.01), .95)
        self.assertLess(flash.sideways(2)/flash.sideways(.01), .2)

    def test_the_whole_encounter_agrees_with_the_printed_formula_for_free_light(self):
        for u, sharp in ((.1, 3.), (.5, 13.4), (.9, 130.)):
            self.assertAlmostEqual(flash.held(u, sharp, 1e-9, flash.MUON)/flash.formula(u, sharp, flash.MUON), 1, places=3)
        # Light that isn't quite free holds fewer: 1.4 times fewer, as the review says
        self.assertAlmostEqual(flash.held(.5, 5.4, 1e-9, flash.MUON)/flash.held(.5, 5.4, .05, flash.MUON), 1.4, delta=.05)

    def test_the_readings_bear_it_out(self):
        data = json.loads(flash.OUT.read_text(encoding="utf-8"))
        self.assertLess(flash.off(data["real"]), 36)              # 24 readings
        best, down, up, _ = flash.fits(data["table"])
        self.assertLess(abs(best-flash.MUON), max(down, up))
        self.assertLess(max(down, up), .015)
        # Pairs without weight, or none at all, don't fit
        self.assertGreater(flash.off(data["table"][0]), flash.off(data["real"])+40)
        self.assertGreater(flash.off([[0]*len(flash.SHARES)]*3), 1000)

    def test_the_archive_is_whole_and_damage_is_noticed(self):
        data = json.loads(flash.OUT.read_text(encoding="utf-8"))
        flash.check(data)

        def spoilt(change):
            bad = copy.deepcopy(data)
            change(bad)
            with self.assertRaises(ValueError):
                flash.check(bad)
        spoilt(lambda d: d.pop("fit"))
        spoilt(lambda d: d["counted"][0].__setitem__(2, .1))
        spoilt(lambda d: d["free"][1].__setitem__(2, None))
        spoilt(lambda d: d["table"][4][1].__setitem__(9, "much"))
        spoilt(lambda d: d["table"].reverse())
        spoilt(lambda d: d["real"][0].__setitem__(20, 2.))
        spoilt(lambda d: d["fit"].__setitem__(0, .15))
        spoilt(lambda d: d["table"].__setitem__(0, copy.deepcopy(d["real"])))
        spoilt(lambda d: d["size"][3].__setitem__(1, 0))
        spoilt(lambda d: d["set"].__setitem__("muon", .1))


if __name__ == "__main__":
    unittest.main()
