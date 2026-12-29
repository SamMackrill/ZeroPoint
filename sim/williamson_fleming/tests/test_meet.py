import copy
import json
import math
import unittest
from unittest.mock import patch

import torch

from sim.williamson_fleming import both as b
from sim.williamson_fleming import meet as a


class MeetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.data = json.loads(a.OUT.read_text(encoding="utf-8"))
        t = b.Thing(40, .5).mix(1, 2.5).settle(2).centred()       # a small one, with a strong charge
        cls.r, cls.look = t.report(), b.seen(t)

    def two(self, *ones, apart=16, size=(44, 28, 28)):
        s = a.Two(self.look, size, .5, .5, .5*b.HOLD, ones, apart, magnet=self.r["magnet"]/.5, off=self.r["off"]/.5)
        s.card = None
        return s

    def test_mend_on_card_matches_torch(self):
        context = a.gpu_both.card()
        if not context or not context.has_fp64:
            self.skipTest("needs a card with doubles")
        # Unequal lengths and a partial final workgroup exercise all six boundaries.
        args = dict(size=(38, 26, 30))
        with patch.object(a.gpu_both, "card", return_value=None):
            cpu = self.two({}, dict(q=-1, turns=-1), **args)
        gpu = self.two({}, dict(q=-1, turns=-1), **args)
        for x, y in zip([cpu.v, cpu.w, *cpu.e], [gpu.v, gpu.w, *gpu.e]):
            torch.testing.assert_close(x, y, rtol=1e-9, atol=1e-11)

    def test_card_diagnostics_walls_charges_and_slide(self):
        context = a.gpu_both.card()
        if not context or not context.has_fp64:
            self.skipTest("needs a card with doubles")
        # Asymmetric opposite-charge pair on a non-cubic grid with nonzero velocity and over=True
        s = a.Two(self.look, (44, 30, 28), .5, .5, .5*b.HOLD, [dict(), dict(q=-1, turns=-1, over=True)], 14,
                  magnet=self.r["magnet"]/.5, off=self.r["off"]/.5)
        s.rate = self.r["rate"]*.5/2
        s.ones[0]["v"] = torch.tensor([.12, -.05, .03], dtype=b.F)
        s.ones[1]["v"] = torch.tensor([-.09, .04, -.02], dtype=b.F)
        s.card.load(s)
        # Round-trip through card so both paths evaluate the exact same float32-quantized fields
        s.card.save(s)
        s.card.load(s)
        e, cnt, pl, waves, sec, _ = s.card.measure_row(s)
        self.assertAlmostEqual(e, s.energy(), delta=1e-6*abs(e))
        self.assertAlmostEqual(cnt/2, s.spin()[2], delta=1e-6)
        self.assertEqual(sec, 0.)
        for gp, cp in zip(pl, s.places()):
            torch.testing.assert_close(gp, cp, rtol=1e-10, atol=1e-10)
        ss = b.square(s.s)
        for gw, side in zip(waves, s.sides()):
            self.assertAlmostEqual(gw, float((ss*side).sum()), delta=1e-7*gw)
        # Charges left of middle
        q_c, x_c = s.charges()
        mid_x = float(s.middle()[0])
        self.assertEqual(s.card.charges_left(mid_x), float(((x_c[0] < mid_x)*q_c).sum()))
        # Walls and wind on GPU vs CPU beyond()+walls()
        s.beyond()
        s.card.walls(s)
        w_cpu = s.card.read("wall", four=True).clone()
        v_cpu = s.card.read("wind", four=True).clone()
        s.card.walls_two(s)
        torch.testing.assert_close(s.card.read("wall", four=True), w_cpu, rtol=1e-5, atol=1e-6)
        torch.testing.assert_close(s.card.read("wind", four=True), v_cpu, rtol=1e-5, atol=1e-6)
        # Shot slice bit-identical (and bounds check rejects slices larger than the grid)
        self.assertFalse(s.card.can_shot((s.card.size[0]+2, 8)))
        full = float(ss.max())
        with patch.object(a, "SHOWN", (12, 8)):
            cpu_shot = a.shot(s, full)
            s._card_loaded = True
            try:
                gpu_shot = a.shot(s, full)
            finally:
                s._card_loaded = False
        self.assertEqual(gpu_shot, cpu_shot)
        # Grid slide: first block uses unrounded CPU follow, second exercises resident card slide
        for name in ("p", "w", "s", "v"):
            setattr(s, name, torch.roll(getattr(s, name), 2, 2))
        for k in "ue":
            setattr(s, k, [torch.roll(f, 2, 2) for f in getattr(s, k)])
        with s.resident(save=True):
            s.go(4., .25)
        self.assertEqual(s.slid[1], 2)

    def test_screened_field_on_card_matches_torch(self):
        from sim.williamson_fleming.apart import Apart
        context = a.gpu_both.card()
        if not context or not context.has_fp64:
            self.skipTest("needs a card with doubles")
        box = Apart.__new__(Apart)
        box.reach = 5.
        want = torch.arange(9*10*11, dtype=b.F).reshape(9, 10, 11).sin()
        for outside in (None, {(0, 1): want[0], (1, 0): want[:, 0]}):
            with patch.object(a.gpu_both, "card", return_value=None):
                cpu = box.fits(want, 1e-12, outside)
            torch.testing.assert_close(box.fits(want, 1e-12, outside), cpu, rtol=1e-9, atol=1e-11)

    def outside(self, q, apart, half):
        """How much energy the field of two points holds outside a box, in units of m"""
        z = (torch.arange(1000, dtype=torch.float64)+.5)/500-1
        a, r = torch.arange(1000)*math.pi*(3-5**.5), torch.sqrt(1-z*z)
        way = torch.stack([r*torch.cos(a), r*torch.sin(a), z])
        wall = (torch.tensor(half)[:, None]/way.abs()).amin(0)
        u = (torch.arange(64, dtype=torch.float64)+.5)/64
        far = wall[:, None]/u
        x, off = way[:, :, None]*far, torch.tensor([apart/2, 0, 0], dtype=torch.float64)[:, None, None]
        field = sum(s*(x-w*off)/((x-w*off)**2).sum(0)**1.5 for s, w in ((1, -1), (q, 1)))
        return float((field**2).sum(0).mul(far**2*wall[:, None]/u**2).mean())*2*math.pi

    def apart(self, s):
        return float(s.ones[1]["x"][0]-s.ones[0]["x"][0])

    def test_two_next_to_each_other_weigh_what_both_do_and_what_their_charges_add(self):
        for other, count in ((dict(), 4), (dict(q=-1), 4), (dict(q=-1, turns=-1), 0), (dict(round=1.), 4), (dict(over=True), 4)):
            s = self.two(dict(), other)
            q = other.get("q", 1)                                 # each by itself, what Coulomb's law says of the two, and what their field holds outside the box
            both = 2*self.r["energy"]+q*4*math.pi/8-self.outside(q, 8, (11, 7, 7))
            self.assertAlmostEqual(s.energy()/.5/both, 1, delta=.01, msg=str(other))
            self.assertAlmostEqual(s.spin()[2], count, delta=.12, msg=str(other))
            q, x = s.charges()
            self.assertEqual([int(v) for v in q[x[0].argsort()]], [1, other.get("q", 1)])

    def test_looking_where_they_are_changes_nothing_and_needs_no_wait(self):
        s = self.two(dict(), dict())
        self.assertAlmostEqual(float(s.places()[1][0]-s.places()[0][0]), 16, delta=.2)
        s.go(16)                                                  # `follow` last looked eight steps before the end
        kept = s.looks, s.last, [(one["x"].clone(), one["v"].clone()) for one in s.ones]
        now = s.places()
        q = (1-(s.p*s.p).sum(0)).clamp(0)**2*s.sides()[1]
        q = q*(q > 1e-3)
        self.assertAlmostEqual(float(now[1][0]), float((s.x[0]*q).sum()/q.sum()), delta=1e-9)
        self.assertGreater(float(now[1][0]), float(s.ones[1]["x"][0]))
        self.assertEqual(kept[:2], (s.looks, s.last))
        self.assertTrue(all(torch.equal(a, one["x"]) and torch.equal(b_, one["v"]) for (a, b_), one in zip(kept[2], s.ones)))

    def test_a_closed_box_keeps_its_waves(self):
        """With `open` off no wave is slowed down at the walls, also if there is a graphics card, whose steps always do that"""
        s = self.two(dict(), dict(), apart=12, size=(32, 24, 24))
        seen, step = [], s.step
        s.step = lambda dt, slow: (seen.append(float(slow.min())), step(dt, slow))
        for open_, card in ((True, None), (False, None), (False, object())):
            s.card = card                                         # an object without any steps, so it must not be used
            s.go(.5, open=open_)
        self.assertLess(max(seen[:2]), 1)
        self.assertEqual(seen[2:], [1]*4)

    def test_two_alike_push_and_a_plus_and_a_minus_vanish(self):
        s = self.two(dict(), dict())
        count = s.spin()[2]
        s.go(40)
        self.assertGreater(self.apart(s), 17)
        self.assertAlmostEqual(s.spin()[2]/count, 1, delta=.01)
        self.assertEqual(s.share, 1)
        s = self.two(dict(), dict(q=-1, turns=-1), apart=12)
        begun = s.energy()
        s.go(24)
        self.assertLess(self.apart(s), 11.5)
        s.go(80)
        self.assertEqual(len(s.charges()[0]), 0)
        self.assertEqual(s.share, 0)
        self.assertEqual(s.sources(), [])
        self.assertLess(s.energy()/begun, .5)

    def test_the_grid_goes_along_if_both_go_off(self):
        s = self.two(dict(), dict())
        s.follow()
        before = [one["x"].clone() for one in s.ones]
        for name in ("p", "w", "s", "v"):
            setattr(s, name, torch.roll(getattr(s, name), 2, 2))
        for k in "ue":
            setattr(s, k, [torch.roll(f, 2, 2) for f in getattr(s, k)])
        s.follow()
        s.follow()
        self.assertEqual(s.slid, [0, 2, 0])
        for one, x in zip(s.ones, before):
            self.assertLess(float((one["x"]-x).abs().max()), .1)

    def test_what_we_say_about_it(self):
        rows = {k: r["rows"] for k, r in self.data["runs"].items()}
        left = {k: q[-1][a.AT["energy"]]/q[0][a.AT["energy"]] for k, q in rows.items()}
        self.assertLess(left["vanish"], .12)
        for k in ("alike", "alike/round", "alike/over", "alike/coarse"):
            self.assertGreater(left[k], .75, k)
        for k, way in (("far/alike", 1), ("far/vanish", -1)):     # from far off, as Coulomb's law says
            should, did = a.says(self.data["runs"][k], way)
            self.assertAlmostEqual(did/should, 1, delta=.12, msg=k)
        in_, out = [[a.RUNS[k][1] for k, q in rows.items() if k.startswith("near/2") and (a.gaps(q)[1][-1] < a.gaps(q)[1][0]) == way] for way in (True, False)]
        self.assertLess(max(in_), min(out))                       # nearer than this, two alike pull each other in
        self.assertEqual(round((max(in_)+min(out))/2*b.COMPTON*self.data["runs"]["far/alike"]["start"]["energy"]/b.HBAR), 9)

    def test_a_damaged_file_stops_the_build(self):
        a.check(self.data)
        for spoil in (lambda d: d.pop("films"), lambda d: d["runs"].pop("far/alike"), lambda d: d["runs"]["alike"].update(apart=9), lambda d: d["runs"]["stay"]["rows"].__delitem__(slice(3, None)), lambda d: d["runs"]["alike"]["rows"].__delitem__(slice(0, -1)),
                      lambda d: d["runs"]["vanish"]["rows"][2].__setitem__(1, math.nan), lambda d: d["films"]["vanish"]["sheets"].__setitem__(1, "AAAA"), lambda d: d["films"]["stay"].update(count=3),
                      lambda d: d["films"]["stay"].update(step=0), lambda d: d["films"]["stay"].update(count=d["films"]["stay"]["count"]+a.COLS)):
            d = copy.deepcopy(self.data)
            spoil(d)
            with self.assertRaises(ValueError):
                a.check(d)


if __name__ == "__main__":
    unittest.main()
