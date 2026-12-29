import copy
import json
import math
import unittest

from unittest.mock import patch

import torch

from sim.williamson_fleming import apart as a
from sim.williamson_fleming import both as b


class ApartTests(unittest.TestCase):
    REACH, STRONG = 5, 8                                          # in steps, and next to Planck's constant and light speed

    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.data = json.loads(a.OUT.read_text(encoding="utf-8"))
        cls.one = a.Matter(36, .5, strong=cls.STRONG, reach=cls.REACH).mix(1, 2.5).settle(2)       # a small one, with a strong electric charge
        cls.r, cls.look = cls.one.report(), a.looks(cls.one)

    def two(self, other, apart=16, size=(44, 28, 28), strong=STRONG):
        s = a.Apart(self.look, size, .5, .5, .5*b.HOLD, [dict(), other], apart, magnet=self.r["magnet"]/.5, off=self.r["off"]/.5, strong=strong, reach=self.REACH, weighs=self.r["energy"])
        s.card = None
        return s

    def says(self, apart):
        """What two such charges add to each other's energy, by the law for a field that fades beyond `reach`"""
        return self.STRONG*a.whole_push(self.look, 1/self.REACH)**2*math.exp(-apart/self.REACH)/4/math.pi/apart

    def test_without_strength_it_is_the_electron_that_we_know(self):
        plain = b.Thing(24, .5).mix(1, 2.5).settle(2, tol=1e-4).report()
        same = a.Matter(24, .5, strong=1e-9, reach=5).mix(1, 2.5).settle(2, tol=1e-4).report()
        self.assertAlmostEqual(same["energy"]/plain["energy"], 1, delta=1e-4)
        pushed = a.Matter(24, .5, strong=self.STRONG, reach=self.REACH).mix(1, 2.5).settle(2, tol=1e-4).report()       # its wave pushes itself apart, and that takes energy
        self.assertGreater(pushed["energy"], plain["energy"]*1.01)
        self.assertGreater(pushed["size"], plain["size"]*1.01)

    def test_the_count_is_the_charge(self):
        self.assertAlmostEqual(a.whole_push(self.look, 1e-6), 4, delta=.05)       # twice the spin
        for other, count in ((dict(), 8), (dict(q=-1), 8), (dict(turns=-1), 0), (dict(q=-1, turns=-1), 0), (dict(over=True), 8)):
            s = self.two(other)
            self.assertAlmostEqual(float(s.count().sum()), count, delta=.25, msg=str(other))
            self.assertLess(float(s.off_count()[2:-2, 2:-2, 2:-2].abs().max()), 1e-6, msg=str(other))       # the field begins and ends at the count and nowhere else

    def test_alike_push_and_opposite_pull_as_the_law_says(self):
        near, far = ({t: self.two(dict(turns=t), apart=d).second() for t in (1, -1)} for d in (14, 20))
        for t in (1, -1):
            self.assertAlmostEqual((near[t]-far[t])/t/(self.says(14)-self.says(20)), 1, delta=.15)

    def test_it_goes_on_without_losing_count_or_energy(self):
        s = self.two(dict(over=True), apart=12, size=(36, 28, 28))
        s.go(1)                                                   # leapfrog steps: from here on the energy is looked at in the same way
        count, energy, off = float(s.count().sum()), s.energy(), s.off_count()
        s.go(12)
        self.assertAlmostEqual(float(s.count().sum())/count, 1, delta=.002)
        self.assertAlmostEqual(s.energy()/energy, 1, delta=.02)
        self.assertLess(float((s.off_count()-off)[8:-8, 8:-8, 8:-8].abs().max()), 1e-6)

    def test_the_push_moves_them(self):
        gap = {}
        for t in (1, -1):
            s = self.two(dict(turns=t), apart=14, size=(40, 28, 28))
            s.go(24)
            x = s.places()
            gap[t] = float(x[1][0]-x[0][0])
        self.assertGreater(gap[1], gap[-1]+.3)

    def test_the_field_is_not_torn_when_the_grid_moves(self):
        s = self.two(dict())
        s.x_ = s.x_+80*s.r_                                       # as after a long time: x_ and t are large, and only their differences count
        s.t = [t-80*(b.cut(s.r_, k, 3)-b.cut(s.r_, k, 3, 1)) for k, t in enumerate(s.t)]
        before = s.second()
        for a_, ahead in ((2, True), (0, False), (1, True)):
            k = a_+1
            s.move_more(lambda f: torch.cat([f.narrow(k, 1, f.shape[k]-1), f.narrow(k, f.shape[k]-1, 1)] if ahead else [f.narrow(k, 0, 1), f.narrow(k, 0, f.shape[k]-1)], k), a_, ahead)
            self.assertAlmostEqual(s.second()/before, 1, delta=.01)

    def test_a_knock_sends_them_towards_each_other(self):
        gap = []
        for push in (0, .3):
            s = self.two(dict(turns=-1), apart=16)
            if push:
                s.press(push)
            s.go(12)
            x = s.places()
            gap.append(float(x[1][0]-x[0][0]))
        self.assertLess(gap[1], gap[0]-1.5)

    def test_the_lab_has_everything(self):
        a.check(self.data)
        for spoil in (lambda d: d.pop("map"), lambda d: d["films"].pop("electron/1/0.1"), lambda d: d["films"]["electron/1400/0.1"]["rows"][3].pop(), lambda d: d["map"][0].pop("tried"),
                      lambda d: d["films"]["electron/1400/0.1"]["sheets"].__setitem__(0, "AAAA"), lambda d: d["set"].__setitem__("reach", 3)):
            broken = copy.deepcopy(self.data)
            spoil(broken)
            with self.assertRaises(ValueError):
                a.check(broken)
        with self.assertRaises(ValueError):
            a.check([])


class ApartCardTests(unittest.TestCase):
    REACH, STRONG = 5, 8

    def test_second_card_diagnostics_press_and_shot(self):
        context = a.gpu_both.card()
        if not context or not context.has_fp64:
            self.skipTest("needs a card with doubles")
        torch.set_num_threads(2)
        one = a.Matter(32, .5, strong=self.STRONG, reach=self.REACH).mix(1, 2.5).settle(2, tol=1e-4)
        r, look = one.report(), a.looks(one)
        s = a.Apart(look, (36, 26, 24), .5, .5, .5*b.HOLD, [dict(), dict(over=True)], 12,
                    magnet=r["magnet"]/.5, off=r["off"]/.5, strong=self.STRONG, reach=self.REACH, weighs=r["energy"])
        s.rate = r["rate"]*.5/2
        # Give non-zero t and x_ so second() exercises all terms
        s.x_ = s.x_+2.5*s.r_
        s.t = [t-2.5*(b.cut(s.r_, k, 3)-b.cut(s.r_, k, 3, 1)) for k, t in enumerate(s.t)]
        s.card.load(s)
        s.card.save(s)
        s.card.load(s)
        e, cnt, pl, waves, sec, btw = s.card.measure_row(s)
        self.assertAlmostEqual(e, s.energy(), delta=1e-6*abs(e))
        self.assertAlmostEqual(sec, s.second(), delta=1e-6*max(1., abs(sec)))
        self.assertAlmostEqual(cnt, float(s.count().sum()), delta=1e-6*max(1., abs(cnt)))
        self.assertAlmostEqual(btw, a.between(s), delta=1e-7)
        for gp, cp in zip(pl, s.places()):
            torch.testing.assert_close(gp, cp, rtol=1e-10, atol=1e-10)
        # GPU shot matches CPU shot
        full = float(b.square(s.s).max())
        with patch.object(a, "SHOWN", (12, 8)):
            cpu_shot = a.shot(s, full, a.TOP*.5)
            s._card_loaded = True
            try:
                gpu_shot = a.shot(s, full, a.TOP*.5)
            finally:
                s._card_loaded = False
        self.assertEqual(gpu_shot, cpu_shot)
        # GPU press matches CPU press
        s_ref = s.s.clone(), s.v.clone()
        s.press(.15)
        cpu_s, cpu_v = s.s.clone(), s.v.clone()
        s.s, s.v = s_ref
        s.card.load(s)
        s._card_loaded = True
        try:
            s.press(.15)
        finally:
            s._card_loaded = False
        s.card.save(s)
        torch.testing.assert_close(s.s, cpu_s, rtol=1e-5, atol=1e-6)
        torch.testing.assert_close(s.v, cpu_v, rtol=1e-5, atol=1e-6)
        # Like-charge resident stepping exercises GPU _follow_on_card and walls_two
        with s.resident(save=True):
            s.go(4., .25)
        self.assertEqual(s.looks, 2)


if __name__ == "__main__":
    unittest.main()
