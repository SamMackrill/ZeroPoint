import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import full_aether as fa, mixed_pairs as mp


class MixedPairs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.f, cls.y = mp.trap()

    def test_alike_pairs_give_back_the_known_light(self):
        e = np.linalg.eigvals(mp.matrix(*mp.mix(0, 1), self.y))
        self.assertAlmostEqual(abs(e.imag).max()/math.tau, self.f, places=9)
        self.assertAlmostEqual(mp.ceiling(0), fa.band_top(.06), places=9)
        self.assertGreater(mp.follow(*mp.mix(0, 1), self.y, 20).min(), .999)

    def test_the_light_keeps_its_shape_at_every_radius(self):
        for spread, life, keep in ((.6, None, "energy"), (.3, .5, "energy"), (.3, .5, "spin"), (.3, .08, "speed")):
            with self.subTest(spread=spread, life=life, keep=keep):
                u, w = mp.mix(spread, 20)
                every, strayed = mp.radial(u, w, periods=3, life=life, keep=keep, points=120)
                self.assertLess(abs(strayed), 1e-10)
                np.testing.assert_allclose(every, mp.follow(u, w, self.y, 3, life, keep, .0025), atol=1e-3)

    def test_lasting_pairs_keep_the_total_energy(self):
        u, w = mp.mix(.6, 30)
        M = mp.matrix(u, w, self.y)
        self.assertLess(abs(np.linalg.eigvals(M).real).max(), 1e-7)

    def test_held_light_is_slower_than_every_pair(self):
        for law in ("share", "barrier"):
            y = mp.trap(law)[1]
            for d in (.2, .5, .8):
                self.assertLess(mp.ceiling(d), mp.RATE*(1-d))
                self.assertLess(mp.below(d, y), mp.RATE*(1-d))
                self.assertGreaterEqual(mp.below(d, y), mp.ceiling(d))
        # The slowest swing of many separate kinds is the same light.
        e = np.linalg.eigvals(mp.matrix(*mp.mix(.4, 300), self.y)).imag/math.tau
        self.assertAlmostEqual(e[e > .1].min(), mp.below(.4, self.y), places=3)

    def test_slow_pairs_soak_the_light_up_at_the_rate_worked_out(self):
        share, n = .02, 1500
        slow = mp.RATE*(np.arange(n)+.5)/n
        rates, shares = np.append(slow, mp.RATE), np.append(np.full(n, share/n), 1-share)
        left = mp.follow(rates, shares, self.y, 30)
        loss = -math.log(left[-1]/left[9])/20
        self.assertAlmostEqual(loss/(-math.tau*mp.slow_pairs(self.y, share, self.f).imag), 1, delta=.03)
        # Weak soaking up grows in step with the number of slow pairs, for held and for ordinary light.
        a, b = (mp.slow_pairs(self.y, q, self.f).imag for q in (1e-6, 1e-5))
        self.assertAlmostEqual(b/a, 10, places=2)
        self.assertAlmostEqual(mp.dimming(1e-6)/mp.dimming(1e-5), 10, places=2)
        s = 1e-5
        r, w = mp.response(1+0j, 1e-12, mp.RATE), math.tau
        self.assertAlmostEqual(r.imag, math.pi/2/mp.RATE, places=9)      # pi/2 x rate x share per unit rate
        k = w*math.sqrt(1/(1-1/mp.RATE**2))
        self.assertAlmostEqual(mp.dimming(s)*(2*math.pi*s*r.imag*w*w/k/k)/math.log(2), 1, delta=.1)

    def test_what_a_new_pair_takes_over(self):
        u, w = mp.mix(.2, 80)
        for life in (.5, .08):
            spin, speed, energy = (mp.fading(u, w, self.y, life, k) for k in ("spin", "speed", "energy"))
            self.assertAlmostEqual(spin[1], speed[1], places=7)
            self.assertGreater(energy[1], spin[1])
            self.assertGreater(mp.heating(u, w, life, "spin", spin[0]), spin[1])
            self.assertAlmostEqual(mp.heating(u, w, life, "energy", energy[0]), 0, places=8)
            for keep, (f, lost) in (("spin", spin), ("energy", energy)):
                left = mp.follow(u, w, self.y, 20, life, keep)
                self.assertAlmostEqual((1-(left[-1]/left[4])**(2/(15*f)))/lost, 1, delta=.02)
        # Pairs that are all alike can come and go freely.
        self.assertAlmostEqual(mp.fading(*mp.mix(0, 2), self.y, .08, "spin")[1], 0, places=8)

    def test_torque_within_one_kind_leaks(self):
        pair = lambda d: mp.RATE*np.array([1-d, 1+d])
        same = mp.own_kind(pair(.1), (.5, .5), 0., points=300)
        self.assertLess(abs(same.imag), 1e-6)
        rates, y = pair(.1), self.y
        e = np.linalg.eigvals(mp.matrix(rates, np.array([.5, .5]), y)).imag/math.tau
        self.assertAlmostEqual(same.real, e[e > 0].min(), places=2)
        apart = mp.own_kind(pair(.1), (.5, .5), 1., points=300)
        self.assertLess(apart.imag, 100*-abs(same.imag))

    def test_the_lab_refuses_incomplete_results(self):
        data = json.loads(mp.OUT.read_text(encoding="utf-8"))
        mp.check(data)
        for damage in (lambda d: d.pop("slow"), lambda d: d["lasting"].pop(), lambda d: d["brief"][0].pop(), lambda d: d["slow"].pop(2),
                       lambda d: d.pop("rate"), lambda d: d.update(rate=math.nan), lambda d: d.update(rate=0.), lambda d: d.pop("laws"),
                       lambda d: d["laws"].update(share=None), lambda d: d["laws"]["barrier"].pop(), lambda d: d["laws"]["share"].__setitem__(1, -.3),
                       lambda d: d["lasting"][3].__setitem__(5, None), lambda d: d["brief"][2].__setitem__(4, "0.1"),
                       lambda d: d["apart"][1].__setitem__(0, "other")):
            broken = copy.deepcopy(data)
            damage(broken)
            with self.assertRaises(ValueError):
                mp.check(broken)

    def test_packed_results_match_the_code(self):
        data = json.loads(mp.OUT.read_text(encoding="utf-8"))
        for law, (f, y) in data["laws"].items():
            np.testing.assert_allclose(mp.trap(law), (f, y), rtol=1e-9)
        row = next(r for r in data["lasting"] if r[:2] == ["share", .5])
        self.assertAlmostEqual(mp.follow(*mp.mix(.5, 2400), self.y, 100.)[-10:].max(), row[5], places=6)


if __name__ == "__main__":
    unittest.main()
