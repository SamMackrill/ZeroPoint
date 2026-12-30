import base64
import copy
import json
import math
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch

from sim.williamson_fleming import both as b
from sim.williamson_fleming import topple as t


def square(f):
    return (f*f).sum()


class ToppleTests(unittest.TestCase):
    N, M, SPIN = 40, .5, 2                                       # a small one, with a strong electric charge

    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        one = b.Thing(cls.N//2+14, cls.M).mix(1, 2.5).settle(cls.SPIN, tol=1e-4).centred(tol=1e-4)
        cls.r, cls.look = one.report(), b.seen(one)
        cls.fresh = t.Loose(cls.look, cls.N, cls.M, cls.M, b.HOLD*cls.M, magnet=cls.r["magnet"]/cls.M, off=cls.r["off"]/cls.M, ways=cls.SPIN)
        cls.card, cls.fresh.card = cls.fresh.card, None
        cls.fresh.mend()

    def one(self, **more):
        s = copy.deepcopy(self.fresh)
        for k, v in more.items():
            setattr(s, k, v)
        return s

    def spin(self, s):
        return torch.tensor(s.runs()[1], dtype=b.F)

    def test_what_it_looks_like_from_far_off(self):
        (charge, ends, left), (none, magnet, _) = self.fresh.outside()
        self.assertAlmostEqual(charge, 1, delta=.01)
        self.assertLess(left, .02)
        self.assertLess(abs(none), .01)                          # there is no magnetic charge
        self.assertAlmostEqual(float(ends[2]), self.fresh.off, delta=.1)
        self.assertAlmostEqual(-4*math.pi*float(magnet[2])/(self.r["magnet"]/self.M), 1, delta=.1)
        self.assertLess(float(ends[:2].abs().max()), .05)

    def test_the_walls_are_told_what_is_there(self):
        s = self.one()
        for where in (lambda: None, s.look_far):                  # as it begins, and once it has looked for itself
            where()
            s.beyond()
            told = there = both = 0.
            for a, f in enumerate(s.through()[1]):
                f = torch.nn.functional.pad(f[None], [0, 0]*(2-a)+[0, 1]).flatten()[s.edge]
                told, there, both = told+float(square(s.wind[a])), there+float(square(f)), both+float(s.wind[a]@f)
            self.assertGreater(both/math.sqrt(told*there), .5)

    def test_the_energy_at_each_place_adds_up(self):
        self.assertAlmostEqual(float(self.fresh.thick().sum())/self.fresh.energy(), 1, delta=1e-9)

    def test_the_field_is_not_torn_when_the_grid_moves(self):
        s = self.one()
        # After a long time the wheels have turned far, each about its own axis. That alone changes nothing.
        angle = 4*torch.sin(.7*s.x[0]+1.1*s.x[1]-.9*s.x[2])*s.rim
        way = s.p/torch.sqrt(b.square(s.p)).clamp(1e-9)
        far = torch.cat([torch.cos(angle)[None], torch.sin(angle)*way])
        s.s, s.v, s.w = b.times(far, s.s), b.times(far, s.v), b.turn(far, s.w)
        for a in range(3):
            here, there = b.cut(far, a, 3), b.cut(far, a, 3, 1)
            s.u[a], s.e[a] = b.times(b.times(here, s.u[a]), b.undo(there)), b.turn(here, s.e[a])
        before = s.energy()
        self.assertAlmostEqual(before/self.fresh.energy(), 1, delta=1e-9)
        torn = copy.deepcopy(s)
        for place in ([2.3, 0, 0], [0, -2.3, 0], [0, 0, 2.3]):
            for one, follow in ((s, t.Loose.follow), (torn, b.Space.follow)):
                one.middle = lambda: torch.tensor(place, dtype=b.F)
                follow(one)
        self.assertEqual(s.slid, [1, -1, 1])
        self.assertAlmostEqual(s.energy()/before, 1, delta=.01)
        self.assertGreater(torn.energy()/before, 1.2)

    def test_a_knock_keeps_the_count_and_leaves_no_stray_charge(self):
        s = self.one()
        count = s.count()
        s.knock(.4)
        self.assertAlmostEqual(s.count()/count, 1, delta=1e-3)
        self.assertGreater(s.energy()/self.fresh.energy(), 1.001)
        inside = slice(2, -2), slice(2, -2), slice(2, -2)
        self.assertLess(float(s.misfit()[(slice(None), *inside)].abs().max()), 1e-8)
        ss = b.square(s.s)
        self.assertGreater(float((s.x[1]*ss).sum()/ss.sum()), .1)

    def test_rubbing_takes_energy_and_no_count(self):
        free, rubs = self.one(), self.one(rub=.3)
        for s in (free, rubs):
            s.w = s.w+.03*s.p                                     # the hole begins to breathe
            s.go(8)
        self.assertLess(rubs.energy(), free.energy()*(1-1e-4))
        self.assertAlmostEqual(rubs.count()/free.count(), 1, delta=1e-3)

    def test_it_goes_on_without_losing_count_or_spin(self):
        s = self.one()
        s.go(1)                                                   # leapfrog steps: from here on the energy is looked at in the same way
        before = s.row(self.r["rate"])
        s.go(20)
        after = s.row(self.r["rate"])
        self.assertAlmostEqual(after[t.AT["time"]]-before[t.AT["time"]], 20*self.M, delta=1e-9)
        self.assertAlmostEqual(after[t.AT["energy"]]/before[t.AT["energy"]], 1, delta=.005)
        self.assertAlmostEqual(after[t.AT["count"]]/before[t.AT["count"]], 1, delta=.002)
        self.assertAlmostEqual(t.turns(after)/t.turns(before), 1, delta=.02)

    def test_a_picture_in_three_dimensions(self):
        s, n = self.one(), t.PLACES
        f = np.frombuffer(base64.b64decode(t.shot(s, float(b.square(s.s).max()), float(s.thick().max()))), "u1").reshape(4, n, n, n)/255
        self.assertGreater(f[0, 7:9, 7:9, 7:9].min(), .4)
        self.assertLess(f[0, 0].max(), .1)
        fast = 2*f[1:]-1
        self.assertGreater(fast[1, 9, 7:9, 7:9].min(), .05)       # to the right of the axis it runs away from us, and to the left it comes back
        self.assertLess(fast[1, 6, 7:9, 7:9].max(), -.05)

    def test_the_card_reads_the_same_fields(self):
        if not self.card:
            self.skipTest("no graphics card")
        s = self.one()
        s.knock(.3)
        self.card.load(s)
        rings, mid = s.rings(), self.card.middle()
        for a, c in zip(mid, s.middle()):
            self.assertAlmostEqual(float(a), float(c), delta=1e-5)
        mine = torch.cat([f.flatten()[some] for field, ring in zip(s.through(), rings) for f, (some, _, _) in zip(field, ring)])
        self.assertLess(float((self.card.field_at(s._where)-mine).abs().max()), 1e-6)

    def test_the_grid_moves_on_the_card_as_well(self):
        if not self.card:
            self.skipTest("no graphics card")
        for a in range(3):
            for ahead in (True, False):
                s = self.one()
                s.knock(.3)
                s.go(1.)
                self.card.load(s)
                self.card.slide(a, ahead)
                quick = copy.copy(s)
                self.card.save(quick)
                s.middle = lambda: torch.eye(3, dtype=b.F)[a]*(2.5 if ahead else -2.5)
                s.follow()
                for k in "pswv":
                    self.assertLess(float((getattr(s, k)-getattr(quick, k)).abs().max()), 1e-5)
                for k in "ue":
                    self.assertLess(max(float((x-y).abs().max()) for x, y in zip(getattr(s, k), getattr(quick, k))), 1e-5)

    def test_the_card_reads_the_same_numbers_and_takes_the_same_picture(self):
        if not self.card:
            self.skipTest("no graphics card")
        s = self.one(card=self.card)
        full, top = float(b.square(s.s).max()), float(s.thick().max())
        s.knock(.4)
        s.go(20, back=False)
        self.assertTrue(s.away)
        quick, picture = s.row(self.r["rate"]), t.shot(s, full, top)
        s.fetch()
        self.assertFalse(s.away)
        slow, other = s.row(self.r["rate"]), t.shot(s, full, top)
        for k, x, y in zip(t.WHAT, slow, quick):
            same = -1 if k in ("ax", "ay", "az") and slow[t.AT["ax"]]*quick[t.AT["ax"]] < 0 else 1       # an axis has no front
            self.assertAlmostEqual(x, same*y, delta=1e-5*max(1, abs(x)), msg=k)
        one, two = (np.frombuffer(base64.b64decode(q), "u1").astype(int) for q in (picture, other))
        self.assertLessEqual(abs(one-two).max(), 1)

    def test_the_card_does_the_same(self):
        if not self.card:
            self.skipTest("no graphics card")
        slow, quick = self.one(rub=.1), self.one(rub=.1, card=self.card)
        for s in (slow, quick):
            s.knock(.3)
            s.go(16)
        a, c = slow.row(self.r["rate"]), quick.row(self.r["rate"])
        for k in ("energy", "count", "jx", "jy", "jz", "x", "y", "z", "long"):
            self.assertAlmostEqual(a[t.AT[k]], c[t.AT[k]], delta=2e-3*max(1, abs(a[t.AT[k]])), msg=k)


class RunTests(unittest.TestCase):
    """The runs that the lab and the study draw on"""

    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(t.OUT.read_text(encoding="utf-8"))

    def test_the_lab_has_everything(self):
        t.check(self.data)
        for spoil in (lambda d: d.pop("slow"), lambda d: d["films"].pop("rubbed"), lambda d: d["films"]["hard"]["rows"][3].pop(), lambda d: d["films"]["hard"]["rows"].pop(),
                      lambda d: d["films"]["light"]["sheets"].__setitem__(0, "AAAA"), lambda d: d["knocks"].pop(), lambda d: d["knocks"][2].__setitem__("left", math.nan), lambda d: d["charges"][0].pop("lies"),
                      lambda d: d["checks"][-2].__setitem__("slips", None), lambda d: d["slow"]["rows"][4].__setitem__(1, None), lambda d: d["knocks"][1].pop("m"), lambda d: d["set"].__setitem__("places", 3)):
            broken = copy.deepcopy(self.data)
            spoil(broken)
            with self.assertRaises(ValueError):
                t.check(broken)
        with self.assertRaises(ValueError):
            t.check([])

    def test_runs_by_older_rules_are_not_mixed_in(self):
        with tempfile.TemporaryDirectory() as folder:
            raw = Path(folder)/"runs.json"
            raw.write_text(json.dumps(dict(runs={})))
            with self.assertRaisesRegex(ValueError, "older rules"):
                t.run(raw)

    def test_a_light_knock_leaves_it_upright_and_a_hard_one_topples_it(self):
        for q in self.data["knocks"]:
            self.assertGreater(q["left"], .88 if q["knock"] < .45 else .5)
            if q["knock"] and q["knock"] < .45:
                self.assertLess(q["lies"], 30, q["knock"])
            if q["knock"] > .45:
                self.assertGreater(q["lies"], 60, q["knock"])
                self.assertLess(q["left"], .85, q["knock"])

    def test_one_that_topples_weighs_less_and_least_of_all_without_spin(self):
        hard, rubbed = (self.data["films"][k]["rows"][-1][t.AT["energy"]]/self.data["films"][k]["before"][t.AT["energy"]] for k in ("hard", "rubbed"))
        self.assertLess(hard, .995)
        self.assertLess(rubbed, hard)
        self.assertLess(self.data["slow"]["rows"][-1][1], .15)

    def test_the_finer_the_grid_the_less_spin_it_loses(self):
        by = {q["name"]: q for q in self.data["checks"]}
        self.assertGreater(by["wide"]["slips"], by["fine"]["slips"])
        self.assertGreater(by["fine"]["slips"], 1.5*by["finest"]["slips"])
        self.assertAlmostEqual(by["wide"]["rows"][-1][1], by["narrow"]["rows"][-1][1], delta=.05)  # the size of the box doesn't matter


if __name__ == "__main__":
    unittest.main()
