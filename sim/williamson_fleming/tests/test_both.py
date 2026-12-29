import copy
import json
import math
import unittest

import torch

from sim.williamson_fleming import both as b


class BothTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.data = json.loads(b.OUT.read_text(encoding="utf-8"))

    def space(self, name="small", **more):
        s = self.data["states"][name]
        return b.Space(b.look(s), s["size"][0], s["m"], s["h"], s["hold"], **more)

    def test_a_charge_without_a_wave_weighs_what_others_found(self):
        # Kirkman and Zachos (1981) and many since: 4 pi m times 1.238 if h = m
        t = b.Thing(24, .5).settle(0)
        self.assertAlmostEqual(t.report()["energy"]/(4*math.pi*1.238), 1, delta=.02)

    def test_turning_the_pairs_and_all_that_goes_with_them_changes_nothing(self):
        s = self.space()
        e, j = s.energy(), s.spin()
        torch.manual_seed(2)
        g = torch.randn(4, s.n, s.n, s.n, dtype=b.F)
        g = g/torch.sqrt(b.square(g))
        s.p, s.w, s.s, s.v = b.turn(g, s.p), b.turn(g, s.w), b.times(g, s.s), b.times(g, s.v)
        for a in range(3):
            s.u[a] = b.times(b.times(b.cut(g, a, 3), s.u[a]), b.undo(b.cut(g, a, 3, 1)))
            s.e[a] = b.turn(b.cut(g, a, 3), s.e[a])
        self.assertAlmostEqual(s.energy()/e, 1, places=9)
        for x, y in zip(s.spin(), j):
            self.assertAlmostEqual(x, y, places=9)

    def test_it_lasts_and_the_energy_that_runs_round_is_its_spin(self):
        s = self.space()
        spin, size, energy = s.spin()[2], s.size(), s.energy()
        self.assertAlmostEqual(spin/2, 1, delta=.03)
        self.assertAlmostEqual(s.around()/spin, 1, delta=.09)
        s.go(20)
        self.assertAlmostEqual(s.spin()[2]/spin, 1, places=4)
        self.assertAlmostEqual(s.size()/size, 1, delta=.04)
        self.assertAlmostEqual(s.energy()/energy, 1, delta=.02)
        self.assertAlmostEqual(s.around()/spin, 1, delta=.1)
        self.assertAlmostEqual(s.whole(), 1, delta=.01)

    def test_it_starts_out_even_so_that_nothing_moves_it_to_one_side(self):
        s = self.space()
        s.go(6)
        for f in (s.p, s.s):
            f = b.square(f)
            self.assertLess(float((f-torch.rot90(f, 1, (0, 1))).abs().max()/f.max()), .01)
        self.assertLess(float(s.middle()[:2].abs().max()), .01)

    def test_the_grid_goes_along_with_the_charge(self):
        s = self.space()
        was, spin = s.p.clone(), s.spin()
        for a, d in ((0, 2), (2, -1)):                            # put everything off the middle
            s.p, s.w, s.s, s.v = (torch.roll(f, d, a+1) for f in (s.p, s.w, s.s, s.v))
            s.u, s.e = [torch.roll(f, d, a+1) for f in s.u], [torch.roll(f, d, a+1) for f in s.e]
        for _ in range(3):
            s.follow()
        self.assertEqual(s.slid, [2, 0, -1])
        inside = (slice(None), *[slice(3, -3)]*3)
        self.assertTrue(torch.equal(s.p[inside], was[inside]))
        for x, y in zip(s.spin(), spin):
            self.assertAlmostEqual(x, y, places=3)

    def test_without_the_charge_the_same_wave_has_no_spin(self):
        s = self.space(charge=False)
        self.assertAlmostEqual(s.spin()[2]/2, 1, delta=.03)
        self.assertLess(abs(s.around()), .004)

    def test_after_one_round_the_wave_is_upside_down_and_after_two_it_fits(self):
        s = self.space()
        c, r = (s.n-1)/2, 2.5
        i, half = round(c+r), math.cos(math.pi/4)
        quarter = torch.tensor([half, 0, 0, -half], dtype=b.F)    # what somebody has turned who has gone a quarter of the way round, undone
        seen, turned = [], torch.tensor([1., 0, 0, 0], dtype=b.F)
        a, k = i, s.n-1-i
        up = s.n//2
        for x, y in 2*[(a, up), (s.n-1-up, a), (k, s.n-1-up), (up, k)]:
            seen.append(b.times(turned, s.s[:, x, y, up]))
            turned = b.times(quarter, turned)
        first = seen[0]
        same = [float((first*q).sum()/b.square(first)) for q in seen]
        self.assertAlmostEqual(same[4], -1, places=2)
        self.assertAlmostEqual(same[2], 0, places=2)
        self.assertAlmostEqual(float((first*b.times(turned, s.s[:, a, up, up])).sum()/b.square(first)), 1, places=2)

    def test_what_we_say_about_it(self):
        spins, electron = self.data["spins"], self.data["spins"][-1]
        self.assertAlmostEqual(electron["spin"], 2*math.pi*137.036, places=0)
        self.assertTrue(1.8 < electron["wide"]*b.COMPTON < 2.4)
        self.assertAlmostEqual(electron["g"]/2.002, 3, delta=.3)
        self.assertTrue(1.6 < spins[0]["g"] < 2.4)
        self.assertGreater(spins[0]["shares"][2], .6)             # a strong charge has most of the spin in the crossed fields
        self.assertGreater(electron["shares"][0], .6)             # an electron's has it in the wave
        self.assertAlmostEqual(electron["shares"][2], .25, delta=.05)

    def test_a_weak_charge_sits_at_one_end_of_its_wave(self):
        for r in self.data["spins"]:
            self.assertEqual(abs(r["off"]) > .5*r["size"], r["spin"] > 100, r["spin"])
        for r in self.data["rules"]:                              # in pm
            self.assertAlmostEqual(abs(r["off"])*r["energy"]/b.HBAR*b.COMPTON, 3.3, delta=.4)
        t = b.Thing(30, 1.)
        t.settle(0)
        self.assertAlmostEqual(t.off(), 0, delta=.02)            # with no wave it is in the middle, and we find it again if we move it
        moved = b.Thing(30, 1.)
        moved.p, moved.s, moved.H, *moved.u = [torch.cat([f[..., :1].expand(*f.shape[:-1], 3), f[..., :-3]], -1) for f in t.fields()]
        moved.height = lambda: 0.                                 # the wave would still be where it was
        self.assertAlmostEqual(moved.off(), 3, delta=.4)

    def test_the_magnet_depends_on_the_rules_and_the_size_does_not(self):
        rules = self.data["rules"]
        size = [r["wide"]*b.COMPTON for r in rules]
        self.assertLess(max(size)/min(size), 1.12)
        g = {(r["h"], r["hold"]): r["g"] for r in rules}
        for h in b.FIRM:
            self.assertGreater(g[h, 3], g[h, 8])
            self.assertGreater(g[h, 8], g[h, 20])
        self.assertAlmostEqual(g[6, 8]/2.002, 1, delta=.12)

    def test_a_wave_that_is_held_harder_is_found_again_from_another_start(self):
        t = b.Thing(28, .5, .5, 4.).mix(3, 3).settle(40).centred()
        u = b.Thing(28, .5, .5, 4.).mix(4, 4).settle(40).centred()
        self.assertAlmostEqual(t.report()["energy"]/u.report()["energy"], 1, places=4)

    def test_a_damaged_file_stops_the_build(self):
        b.check(self.data)
        for spoil in (lambda d: d.pop("last"), lambda d: d["spins"].pop(), lambda d: d["spins"][0].update(g=math.nan), lambda d: d["spins"][-1].update(off=0.), lambda d: d["even"].pop(), lambda d: d["states"]["small"].pop("off"), lambda d: d["states"]["small"]["rows"].pop("p"),
                      lambda d: d["last"]["small/0/alone"]["rows"][0].__setitem__(6, 1.), lambda d: d["states"]["small"]["rows"]["s"].update(v="AAAA"), lambda d: d["states"]["small"]["magnet"].__setitem__(2, "bad")):
            d = copy.deepcopy(self.data)
            spoil(d)
            with self.assertRaises(ValueError):
                b.check(d)


if __name__ == "__main__":
    unittest.main()
