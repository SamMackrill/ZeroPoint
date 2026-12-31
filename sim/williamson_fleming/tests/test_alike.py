import copy
import json
import math
import unittest

import numpy as np
import torch

from sim.williamson_fleming import alike as a
from sim.williamson_fleming import both as b
from sim.williamson_fleming import topple as t


class AlikeTests(unittest.TestCase):
    N, M, SPIN = 40, .5, 2                                       # a small one, with a strong electric charge
    RULE = dict(rate=.05, least=.2, enough=1.5)

    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        one = b.Thing(cls.N//2+14, cls.M).mix(1, 2.5).settle(cls.SPIN, tol=1e-4).centred(tol=1e-4)
        cls.r, cls.look = one.report(), b.seen(one)

    def one(self, card=False, knock=0., **more):
        s = a.Fed(self.look, self.N, self.M, self.M, b.HOLD*self.M, magnet=self.r["magnet"]/self.M, off=self.r["off"]/self.M, ways=self.SPIN, **{**self.RULE, **more})
        if not card:
            s.card = None
        elif not s.card:
            self.skipTest("no graphics card")
        s.mend()
        return s.knock(knock) if knock else s

    def test_the_card_does_the_same(self):
        for waves in (False, True):
            slow, quick = self.one(knock=.3, waves=waves), self.one(card=True, knock=.3, waves=waves)
            before = slow.row(self.r["rate"])
            for s in (slow, quick):
                s.go(16)
            one, two = slow.row(self.r["rate"]), quick.row(self.r["rate"])
            self.assertGreater(abs(one[t.AT["count"]]/before[t.AT["count"]]-1), .004)
            for k in ("energy", "count", "jx", "jy", "jz", "x", "y", "z", "long"):
                self.assertAlmostEqual(one[t.AT[k]], two[t.AT[k]], delta=2e-3*max(1, abs(one[t.AT[k]])), msg=k)

    def test_the_card_jostles_it_in_the_same_way(self):
        new = lambda: a.Jostled(self.look, self.N, self.M, self.M, b.HOLD*self.M, magnet=self.r["magnet"]/self.M, off=self.r["off"]/self.M, ways=self.SPIN, rub=.05, warm=1., lag=2.)
        slow, quick = new(), new()
        if not quick.card:
            self.skipTest("no graphics card")
        slow.card = None
        for s in (slow, quick):
            s.mend()
            s.go(16)
        one, two = slow.row(self.r["rate"]), quick.row(self.r["rate"])
        self.assertGreater(float(slow.middle().norm()), .02)
        for x, y in zip(slow.middle(), quick.middle()):
            self.assertAlmostEqual(float(x), float(y), delta=2e-3)
        for k in ("energy", "count", "jx", "jy", "jz", "x", "y", "z", "long"):
            self.assertAlmostEqual(one[t.AT[k]], two[t.AT[k]], delta=2e-3*max(1, abs(one[t.AT[k]])), msg=k)

    def test_pushes_bring_in_the_energy_that_they_should(self):
        s = a.Jostled(self.look, self.N, self.M, self.M, b.HOLD*self.M, magnet=self.r["magnet"]/self.M, off=self.r["off"]/self.M, ways=self.SPIN, rub=.05, warm=4.)
        s.card, dt, many = None, .25, 400
        got = np.array([s.next(dt) for _ in range(many)])
        self.assertAlmostEqual(float((got**2).mean())*s.heavy/2/(s.rub*dt*4*s.m), 1, delta=.15)      # each way gets half of `warm` in the time in which rubbing takes half of what it has

    def test_without_the_rule_it_is_one_that_is_left_alone(self):
        s, alone = self.one(rate=0, knock=.3), t.Loose(self.look, self.N, self.M, self.M, b.HOLD*self.M, magnet=self.r["magnet"]/self.M, off=self.r["off"]/self.M, ways=self.SPIN)
        alone.card = None
        alone.mend()
        alone.knock(.3)
        for q in (s, alone):
            q.go(8)
        self.assertEqual(s.row(self.r["rate"]), alone.row(self.r["rate"]))

    def test_the_fields_go_on_fitting_to_the_wave(self):
        without = self.one(knock=.3)
        without.fit = lambda dt: None
        without.go(40)
        for waves in (False, True):
            s = self.one(knock=.3, waves=waves)
            s.go(40)
            self.assertLess(float(s.misfit().abs().max()), .1*float(without.misfit().abs().max()))

    def test_the_waves_that_come_in_go_along_with_the_grid(self):
        slow, quick = self.one(knock=.3, waves=True), self.one(card=True, knock=.3, waves=True)
        for s in (slow, quick):
            s.go(16)
        coming = lambda: np.moveaxis(quick.card._fed[1].read(quick.card.queue, np.empty((self.N**3, 4), np.float32)).reshape(self.N, self.N, self.N, 4)[..., :3], -1, 0)
        for a, ahead in ((0, True), (2, False)):
            before = slow.coming.clone()
            self.assertGreater(float(before.abs().max()), 1e-6)
            np.testing.assert_allclose(coming(), before, atol=.02*float(before.abs().max()))
            slow.p = torch.roll(slow.p, 3 if ahead else -3, a+1)       # the charge has got to where the grid must follow
            slow.follow()
            quick.card.slide_flow(a, ahead)
            np.testing.assert_allclose(slow.coming.narrow(a+1, 0 if ahead else 1, self.N-1), before.narrow(a+1, 1 if ahead else 0, self.N-1))
            np.testing.assert_allclose(coming(), slow.coming, atol=.02*float(before.abs().max()))


class RunTests(unittest.TestCase):
    """The runs that the lab and the study draw on"""

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(a.OUT.read_text(encoding="utf-8"))

    def test_the_lab_has_everything(self):
        a.check(self.data)
        for spoil in (lambda d: d.pop("fine"), lambda d: d["films"].pop("2"), lambda d: d["films"]["1"]["rows"][3].pop(), lambda d: d["films"]["2"]["sheets"].__setitem__(0, "AAAA"),
                      lambda d: d["films"]["1"].__setitem__("part", 2), lambda d: d["knocks"]["hard"].pop("lies"), lambda d: d["rules"].pop(), lambda d: d["rules"][1].__setitem__("ends", math.nan), lambda d: d["rules"][2].pop("sways"),
                      lambda d: d["jostled"]["slow"]["rows"][4].__setitem__(1, None), lambda d: d["jostled"]["slow"].pop("warm"), lambda d: d["jostled"]["quick"].__setitem__("warm", -1), lambda d: d["coast"]["fed"]["rows"][2].pop(), lambda d: d["set"].__setitem__("least", 3)):
            broken = copy.deepcopy(self.data)
            spoil(broken)
            with self.assertRaises(ValueError):
                a.check(broken)
        with self.assertRaises(ValueError):
            a.check([])

    def test_they_all_end_alike_or_there_is_nothing_left(self):
        films = self.data["films"]
        self.assertLess(films["0.02"]["ends"], .02)
        last = [r["ends"] for k, r in films.items() if k != "0.02"]
        self.assertLess(max(last)/min(last), 1.04)
        for r in films.values():
            if r["ends"] > .1:
                self.assertAlmostEqual(r["spin"]/r["ends"], 1, delta=.03)          # a spin of ½ for each quantum

    def test_the_rule_shifts_where_they_end(self):
        last = [next(r["ends"] for r in self.data["rules"] if (r["rate"], r["least"], r["enough"]) == (a.RATE, .8, enough)) for enough in (2.25, 2.29, 2.31, 2.33, 2.4)]
        self.assertEqual(last, sorted(last))
        self.assertLess(last[0], .5)
        self.assertGreater(last[-1], 1.2)

    def test_a_toppled_one_does_not_get_up_again(self):
        self.assertGreater(self.data["knocks"]["light"]["spin"], .7)
        self.assertLess(self.data["knocks"]["hard"]["spin"], .1)

    def test_the_aether_that_gives_and_takes_slows_down_what_moves(self):
        speed = {k: (r["rows"][0][1], r["rows"][-1][1]) for k, r in self.data["coast"].items()}
        for k in ("alone", "waves"):
            self.assertAlmostEqual(speed[k][1]/speed[k][0], 1, delta=.03, msg=k)
        for k in ("fed", "fed_up", "fed_down", "waves_up"):
            self.assertLess(speed[k][1]/speed[k][0], .65, msg=k)
        self.assertLess(abs(speed["rest"][1]), .02)
        wide, usual = (self.data["coast"][k]["rows"] for k in ("fed_up_wide", "fed_up"))       # and it isn't the walls that do it
        for q in wide:
            self.assertAlmostEqual(q[1], min(usual, key=lambda p: abs(p[0]-q[0]))[1], delta=.01)

    def test_with_waves_they_do_not_settle(self):
        rows = [q[1] for q in self.data["waves"]["rows"] if q[0] > 8000]
        self.assertGreater(max(rows)/min(rows), 1.2)

    def test_random_pushes_make_no_steps(self):
        none, slow, toppled, quick = (self.data["jostled"][k]["spin"] for k in ("none", "slow", "toppled", "quick"))
        self.assertGreater(none, .98)
        self.assertGreater(slow, .9)
        self.assertLess(toppled, .1)
        self.assertLess(quick, .2)


if __name__ == "__main__":
    unittest.main()
