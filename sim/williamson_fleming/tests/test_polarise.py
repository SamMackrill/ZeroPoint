import copy
import json
import math
import unittest
from functools import cached_property

import numpy as np
import torch

from sim.williamson_fleming import polarise as p


class StillTests(unittest.TestCase):
    @cached_property
    def usual(self):
        return p.Still()

    def test_it_fits_to_its_hole(self):
        s = self.usual
        self.assertLess(s.newton(), 1e-9)
        self.assertAlmostEqual((s.u@s.u+s.w@s.w)*s.dr, 1, places=9)
        r = s.report()
        self.assertLess(r["energy"], .93)                       # held: it would weigh 1 if it ran free
        self.assertAlmostEqual(r["energy"], .92395, places=4)
        self.assertAlmostEqual(r["pm"], 1.2056, places=3)
        self.assertAlmostEqual(r["g"], 2.3061, places=3)

    def test_the_steps_hardly_matter(self):
        one, two = p.Still(n=240).report(), p.Still(n=640, reach=32).report()
        for k in ("energy", "g", "pm"):
            self.assertAlmostEqual(one[k], two[k], delta=5e-4)

    def test_what_it_weighs_changes_with_its_charge_as_its_field_says(self):
        # Hellmann and Feynman: the slope of the energy with e squared is the energy of the field, over e squared
        a, b, c = (p.Still(charge=math.sqrt(q)).report() for q in (15, 16, 17))
        self.assertAlmostEqual((c["energy"]-a["energy"])/2, b["field"]*b["energy"]/16, delta=2e-6)

    def test_energies_balance(self):
        # Squeeze it a little and the energy must not change: the parts that go as 1/size, as size and as size cubed balance
        s = self.usual
        r, dr = s.r, s.dr
        w, p1 = s.at_steps(), np.append(s.p, 1)
        slope = 4*math.pi/s.pull**2*((np.diff(p1)/dr)**2/2*(r+dr/2)**2).sum()*dr
        firm = 4*math.pi/s.pull**2*(s.firm**2/8*(s.p**2-1)**2*r**2).sum()*dr
        field = ((s.u**2+w**2)*s.v).sum()*dr/2
        move = s.rate-2*field-((s.u**2-w**2)*s.p).sum()*dr      # what is left of the rate is the wave's own motion
        self.assertAlmostEqual(move+field, slope+3*firm, delta=2e-3)

    def test_a_loosely_held_one_is_nearly_a_true_electrons_magnet(self):
        loose = p.Still(3.6, .1, reach=40., n=600).report()
        self.assertTrue(2.05 < loose["g"] < 2.1 and p.held(loose))

    def test_nothing_holds_if_the_wave_and_the_pairs_hardly_touch(self):
        try:
            self.assertFalse(p.held(p.Still(3.).report()))
        except ArithmeticError:
            pass


class FreeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(4)
        cls.look = p.Still()

    def one(self, **more):
        return p.Free(self.look, **{**dict(n=40, box=24.), **more})

    def test_it_is_the_same_one_in_full_space(self):
        s = self.one(up=(.6, 0, .8))
        r, still = s.report(), self.look.report()
        self.assertAlmostEqual(r["energy"], still["energy"]*(1-still["field"]), delta=2e-3)
        self.assertAlmostEqual(math.hypot(*r["sizes"]), still["size"], delta=.02)
        for a, b in zip(r["spin"], (.3, 0, .4)):
            self.assertAlmostEqual(a, b, places=4)

    def test_it_lasts(self):
        s = self.one()
        before = s.report()
        for _ in range(100):
            s.step()
        after = s.report()
        for k in ("energy", "count"):
            self.assertAlmostEqual(before[k], after[k], delta=1e-3)
        self.assertAlmostEqual(after["spin"][2], .5, delta=3e-4)
        self.assertAlmostEqual(math.hypot(*after["sizes"]), math.hypot(*before["sizes"]), delta=.08)

    def test_an_even_push_moves_it_as_einstein_says(self):
        s = self.one()
        weight, push, total = s.report()["weight"], .1, 0.
        for k in range(120):
            f = push*math.sin(math.pi*(k+.5)*s.dt/p.FOR)**2
            s.step(-f*s.x[0])
            total += f*s.dt
            if k % 20 == 19:
                s.follow()
        r = s.report()
        self.assertAlmostEqual(r["weight"], weight, delta=.01)
        self.assertAlmostEqual(r["speed"][0], total/math.hypot(total, weight), delta=.005)
        self.assertAlmostEqual(r["energy"], math.hypot(total, weight), delta=.01)
        self.assertAlmostEqual(math.hypot(*r["spin"]), .5, delta=.002)

    def test_spin_as_one_who_goes_along_sees_it(self):
        # Pushed across its spin, it still has all of it, and about the same axis
        s = self.one(up=(0, 1., 0))
        for k in range(120):
            s.step(-.08*math.sin(math.pi*(k+.5)*s.dt/p.FOR)**2*s.x[0])
        for a, b in zip(s.report()["spin"], (0, .5, 0)):
            self.assertAlmostEqual(a, b, delta=.003)

    def test_a_wave_far_from_any_hole_goes_as_it_should(self):
        # Where all pairs agree, a wave of length 2 pi/k turns at the rate sqrt(1 + k^2)
        s = self.one(n=32, box=16.)
        k = 2*math.pi/16*3
        rate = math.hypot(1, k)
        phase = torch.exp(1j*k*s.x[2])
        up, low = math.sqrt((rate+1)/2/rate), k/math.sqrt(2*rate*(rate+1))
        s.right, s.left = torch.stack([(up+low)*phase, 0*phase])/math.sqrt(2), torch.stack([(up-low)*phase, 0*phase])/math.sqrt(2)
        s.p, s.q, s.pull = torch.ones_like(s.p), torch.zeros_like(s.p), 0.
        s.soak = torch.ones_like(s.soak)
        first = s.right.clone()
        for _ in range(20):
            s.step()
        turned = torch.angle((first.conj()*s.right).sum())
        self.assertAlmostEqual(float(turned), -rate*2, delta=.005)


class KeptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(p.OUT.read_text(encoding="utf-8"))

    def test_the_results_are_whole(self):
        p.check(self.data)

    def test_damage_is_found(self):
        def cut(d):
            d["films"]["half"]["rows"].pop()

        def torn(d):
            d["films"]["even"]["sheets"][0] = d["films"]["even"]["sheets"][0][:200]

        def other(d):
            d["lines"][3]["pull"] = 3.

        def short(d):
            d["still"]["rows"].pop()

        def lost(d):
            del d["pushes"][2]["count"]

        def rest(d):
            d["rest"]["count"] = .9

        def nameless(d):
            for q in d["strong"]:
                del q["pull"]

        def skipped(d):
            del d["strong"][4]
        for harm in (cut, torn, other, short, lost, rest, nameless, skipped, lambda d: d["still"].pop("energy"), lambda d: d["still"].pop("rate"), lambda d: d.pop("strong"), lambda d: d["checks"].pop()):
            data = copy.deepcopy(self.data)
            harm(data)
            with self.assertRaises(ValueError):
                p.check(data)

    def test_the_kept_one_is_what_the_solver_gives(self):
        now, kept = p.Still(n=240).report(), self.data["still"]
        for k in ("energy", "rate", "g", "pm"):
            self.assertAlmostEqual(now[k], kept[k], delta=1e-3*abs(now[k]))

    def test_our_usual_one_lasts_and_tight_ones_dont(self):
        # Those whose pairs have turned over in the middle give their energy away by themselves.
        last = {(q["pull"], q["firm"]): q["lasts"] >= 400-1e-6 and q["left"] > .95 for q in self.data["lines"]}
        self.assertTrue(last[p.PULL, p.FIRM])
        for q in self.data["lines"]:
            if abs(q["least"]) > .1:
                self.assertEqual(last[q["pull"], q["firm"]], q["least"] > 0, q)
        for firm, pulls in p.LINES.items():                   # the tighter the hold, the worse
            held = [last[pull, firm] for pull in sorted(pulls)]
            self.assertEqual(held, sorted(held, reverse=True))


if __name__ == "__main__":
    unittest.main()
