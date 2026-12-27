"""Pairs that let go when they are turned too far: charge only moves, and the light decides where."""
import copy
import json
import math
import unittest
from dataclasses import replace
from unittest.mock import patch

import numpy as np

from sim.williamson_fleming import flat_light as fl, full_aether as fa, letting_go as lg


def after(periods=2.5, n=64, step=.02, **ring):
    w = lg.LetGo(.8, n=n, length=4.)
    w.ring(**{"strength": .72, **ring})
    for _ in range(round(periods/step)):
        w.step(step)
    return w


class LettingGoTest(unittest.TestCase):
    def test_pairs_come_back_to_the_limit(self):
        w = lg.LetGo(.5, n=32, length=2.)
        x = np.exp(-(w.x**2+w.y**2)/.1)
        p, u, gone = w.held_back(np.array([.8*x, 0*x]), .3*x)
        size = np.sqrt((p**2).sum(0)+u*u)
        self.assertLess(size.max(), .53)                    # the parts left out are small
        np.testing.assert_allclose(u[size > .1]/p[0][size > .1], .375, rtol=.15)
        self.assertGreater(gone.max(), .3)
        far = np.hypot(w.x, w.y) > .7
        self.assertEqual(gone[far].max(), 0)
        same = w.held_back(np.array([.4*x, 0*x]), 0*x)
        np.testing.assert_array_equal(same[0][0], .4*x)

    def test_a_ring_closes_in(self):
        w = lg.LetGo(9., n=64, length=4.)
        w.ring(.02)
        near = np.hypot(w.x, w.y) < .4
        share = lambda: float((sum(w.energy())[near]).sum()/sum(w.energy()).sum())
        self.assertLess(share(), .03)
        for _ in range(60):
            w.step(.02)
        self.assertGreater(share(), .25)
        self.assertLess(abs(w.rho()).max(), 1e-9)           # weak light never makes charge

    def test_charge_only_moves(self):
        w = after()
        rho = w.rho()
        self.assertLess(abs(rho.sum()), 1e-9*abs(rho).sum())
        plus, lean, still = w.left()
        self.assertGreater(plus, .2)
        self.assertGreater(still, .35)
        w.step(.02)
        np.testing.assert_allclose(w.left(), (plus, lean, still), atol=1e-12)       # the light has gone by, so it stays

    def test_upside_down_swaps_the_charges(self):
        a, b = after(turn=90.).rho(), after(turn=270.).rho()
        np.testing.assert_allclose(a, -b, atol=1e-6*abs(a).max())

    def test_strong_light_breaks_a_charge_up(self):
        c = replace(lg.cases()["hit"], n=64, periods=2.5)
        got, rho = lg.run(c)
        first, last = got["rows"][0], got["rows"][-1]
        self.assertAlmostEqual(first[6], 1, delta=.02)
        self.assertLess(last[6], .6)
        self.assertGreater(last[1], .2)
        w = lg.LetGo(n=64, length=4.)
        self.assertLess(abs(rho.sum()), 1e-9*abs(rho).sum())
        weak, still = lg.run(replace(c, strength=.16, periods=1.5))
        self.assertAlmostEqual(weak["rows"][-1][6], 1, places=9)
        np.testing.assert_allclose(still, w.charge(0, -lg.NEAR, .4), atol=1e-6*abs(still).max())

    def test_a_whole_charge_stays_whole(self):
        c = replace(lg.cases()["whole"], n=64, rings=1, periods=2.5, count=True)
        got, rho = lg.run(c)
        w = lg.Whole(n=64, length=4.)
        there = got["after"][-1]
        want = w.charge(*there, .4)
        np.testing.assert_allclose(rho, want, atol=3e-3*abs(want).max())        # no bits left elsewhere
        self.assertLess(math.hypot(*there), .57)
        self.assertGreater(got["freed"], 0)
        self.assertLess(got["freed"], .1*got["sent"])
        steps = [math.dist(p, q) for p, q in zip(got["path"], got["path"][1:])]
        self.assertGreater(len(steps), 5)
        np.testing.assert_allclose(steps, lg.HOP, atol=2e-5)
        mirror = lg.run(replace(c, turn=270.))[0]["after"][-1]
        np.testing.assert_allclose(mirror, [-there[0], there[1]], atol=1e-4)
        self.assertEqual(lg.run(replace(c, strength=.24, periods=1.5))[0]["path"], [[0, -lg.NEAR]])

    def test_pairs_settle_without_leaving_ends(self):
        w = lg.Whole(n=48, length=4.)
        w.put(0, -.6, .4)
        x = np.exp(-(w.x**2+w.y**2)/.2)
        p = w.p+np.array([w.d(.45*x, w.ky), -w.d(.45*x, w.kx)])
        self.assertGreater(np.sqrt((p**2).sum(0)).max(), .85)
        q, u, gone = w.held_back(p, 0*x)
        self.assertLess(np.sqrt((q**2).sum(0)).max(), 1.011*w.limit)
        ends = lambda p: w.d(p[0], w.kx)+w.d(p[1], w.ky)
        np.testing.assert_allclose(ends(q), ends(p), atol=1e-9*abs(ends(p)).max())
        self.assertGreater(gone.max(), 0)

    def test_no_charge_to_keep_whole(self):
        got, rho = lg.run(lg.Case(n=48, whole=True, periods=2.))
        self.assertGreater(got["rows"][-1][5], .1)              # pairs let go, but leave nothing
        self.assertLess(abs(rho).max(), 1e-9)
        with self.assertRaises(ValueError):                     # the charge alone lines pairs up too near the limit
            lg.run(lg.Case(n=32, whole=True, charge=.6, limit=.7))

    def test_wiping_rings_get_weaker_and_turn_over(self):
        sent = []
        class Quiet(lg.LetGo):
            def ring(self, strength, turn, *a):
                sent.append((round(strength, 4), turn % 360))
        with patch.object(lg, "LetGo", Quiet):
            lg.run(lg.Case(n=16, rings=5, periods=.02, wipe=True))
        self.assertEqual([q[1] for q in sent], [90., 270., 90., 270., 90.])
        self.assertEqual(sent[0][0], .72)
        self.assertAlmostEqual(sent[-1][0], .72*lg.FADE, places=4)
        self.assertEqual(sorted(sent, reverse=True, key=lambda q: q[0]), sent)

    def test_light_that_goes_round_leaves_none(self):
        w = after(m=0, n=96)
        self.assertGreater(w.passed, .2)
        self.assertLess(w.left()[0], .015)

    def test_what_a_charge_can_hold(self):
        for align in (.5, .9):
            round_one = max(fl.held(align, m)[0] for m in range(9))
            self.assertAlmostEqual(lg.can_hold(lg.lone(align))[0], round_one, delta=.02)
        self.assertLess(lg.can_hold(lg.lone(.01))[0], fa.band_top(.06)+1e-3)

    def test_the_still_field(self):
        """One round charge is at rest as it is. Beside its opposite the field gives way until its energy is least."""
        w = lg.LetGo(n=64, length=4.)
        one = w.charge(0, 0, .7)
        np.testing.assert_allclose(w.at_rest(one), w.settled(one), atol=.004)
        pair = w.charge(0, -.2, .4)-w.charge(0, .2, .4)
        a, b = w.settled(pair), w.at_rest(pair)
        energy = lambda p: float(fa.potential((p**2).sum(0), "share").sum())
        self.assertLess(energy(b), energy(a))
        rng = np.random.default_rng(1)
        for _ in range(3):              # any other field with this charge has more
            psi = np.fft.ifft2(np.fft.fft2(rng.normal(size=(64, 64)))*np.exp(-w.k2*.2**2/2)).real
            nudge = np.array([w.d(psi, w.ky), -w.d(psi, w.kx)])
            nudge *= .01/abs(nudge).max()
            self.assertGreater(energy(b+nudge), energy(b))


class PackedTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(lg.OUT.read_text(encoding="utf-8"))

    def test_checks_pass(self):
        lg.check(self.data)

    def test_damage_is_caught(self):
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                lg.check(d)
        broken(lambda d: d["runs"].pop("base"))
        broken(lambda d: d["runs"]["turn/0"].__setitem__(1, .5))
        broken(lambda d: d["runs"]["strength/0.2"].__setitem__(0, .1))
        broken(lambda d: d["runs"]["base"].__setitem__(3, math.nan))
        broken(lambda d: d.pop("long"))
        broken(lambda d: d["budget"].__setitem__("spent", 1.2))
        broken(lambda d: d["holds"].__setitem__(0, 2.))
        broken(lambda d: d["whole"]["after"].pop("far"))
        broken(lambda d: d["whole"]["after"]["base"].__setitem__(-1, [.5, 0]))
        broken(lambda d: d["whole"]["paths"][1][1].pop(5))
        broken(lambda d: d["whole"].__setitem__("freed", 0))

    def test_what_the_lab_says(self):
        """The page's words hold for the runs behind them."""
        runs = self.data["runs"]
        base = runs["base"]
        for k, _ in lg.CHECKS:
            self.assertLess(abs(runs[k][0]/base[0]-1), .08, k)
            self.assertLess(abs(runs[k][3]/base[3]-1), .08, k)
        strengths = [runs[f"strength/{s}"][0] for s in lg.SHARES]
        self.assertEqual(strengths, sorted(strengths))
        self.assertEqual(strengths[0], 0)
        self.assertLess(runs["shape/0"][0], .01)
        self.assertGreater(runs["shape/0"][2], .1)
        length, gone, plus, aside = zip(*self.data["long"])
        self.assertEqual(list(gone), sorted(gone))
        self.assertGreater(min(plus), .1)
        self.assertEqual(list(aside[1:]), sorted(aside[1:], reverse=True))
        self.assertLess(aside[3], .1*aside[1])
        plus = [q[0] for q in self.data["again"]]
        self.assertLess(plus[0], plus[4])
        self.assertLess(abs(plus[7]/plus[4]-1), .1)


    def test_what_the_lab_says_of_a_whole_charge(self):
        after = self.data["whole"]["after"]
        far = lambda k, i=2: math.hypot(*after[k][i])
        by_ring = [math.hypot(*p) for p in after["base"]]
        self.assertEqual(by_ring[:6], sorted(by_ring[:6], reverse=True))            # nearer with every ring
        self.assertLess(max(by_ring[6:]), .1)                                       # and there it stays
        self.assertGreater(far("across"), .55)
        self.assertGreater(far("four"), .55)
        self.assertGreater(far("check/near"), .58)
        self.assertLess(far("check/wide"), .15)
        self.assertLess(far("far", 9), .9)
        for k in ("turn", "light", "close"):
            self.assertLess(far(k, 5), .15, k)
        self.assertLess(far("heavy", 5), .3)


if __name__ == "__main__":
    unittest.main()
