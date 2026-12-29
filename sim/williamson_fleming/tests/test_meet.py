import copy
import json
import math
import unittest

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

    def apart(self, s):
        return float(s.ones[1]["x"][0]-s.ones[0]["x"][0])

    def test_two_next_to_each_other_weigh_what_both_do(self):
        for other, count in ((dict(), 4), (dict(q=-1), 4), (dict(q=-1, turns=-1), 0), (dict(round=1.), 4), (dict(over=True), 4)):
            s = self.two(dict(), other)
            self.assertAlmostEqual(s.energy()/.5/2/self.r["energy"], 1, delta=.04, msg=str(other))
            self.assertAlmostEqual(s.spin()[2], count, delta=.12, msg=str(other))
            q, x = s.charges()
            self.assertEqual([int(v) for v in q[x[0].argsort()]], [1, other.get("q", 1)])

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
        for spoil in (lambda d: d.pop("films"), lambda d: d["runs"].pop("far/alike"), lambda d: d["runs"]["alike"].update(apart=9), lambda d: d["runs"]["stay"]["rows"].__delitem__(slice(3, None)),
                      lambda d: d["runs"]["vanish"]["rows"][2].__setitem__(1, math.nan), lambda d: d["films"]["vanish"]["sheets"].__setitem__(1, "AAAA"), lambda d: d["films"]["stay"].update(count=3)):
            d = copy.deepcopy(self.data)
            spoil(d)
            with self.assertRaises(ValueError):
                a.check(d)


if __name__ == "__main__":
    unittest.main()
