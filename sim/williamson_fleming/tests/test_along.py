import base64
import copy
import json
import math
import unittest

import numpy as np
import torch

from sim.williamson_fleming import along as a
from sim.williamson_fleming import both as b


class AlongTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(2)
        cls.data = json.loads(a.OUT.read_text(encoding="utf-8"))
        cls.states = json.loads(b.OUT.read_text(encoding="utf-8"))["states"]

    def moving(self, name="small", card=False):
        s = self.states[name]
        m = a.Moving(b.look(s), s["size"][0], s["m"], s["h"], s["hold"], magnet=s["magnet"][2], off=s["off"])
        if not card:
            m.card = None
        return m

    def test_the_plates_give_it_what_their_field_says(self):
        s, field, time = self.moving(), .02*.25, 100
        s.plates = torch.tensor([field, 0., 0.], dtype=b.F)
        s.go(time)
        s.plates = torch.zeros(3, dtype=b.F)
        s.go(20)
        given = 4*math.pi*field*time
        self.assertAlmostEqual(s.runs()[0][0]/given, .95, delta=.12)
        v = given/math.hypot(given, 24.05*s.m)
        self.assertAlmostEqual(float(s.speed[0])/v, 1, delta=.1)
        self.assertGreater(s.slid[0], 2)                          # the grid has gone along with it
        self.assertLess(float(s.middle().abs().max()), 1.2)

    def test_the_graphics_card_does_the_same_steps(self):
        s, t = self.moving(card=True), self.moving()
        if s.card is None:
            self.skipTest("there is no graphics card here")
        for q in (s, t):
            q.plates = torch.tensor([0., 0., .01], dtype=b.F)
            q.go(12)
        for name in ("p", "w", "s", "v"):
            x, y = getattr(s, name), getattr(t, name)
            self.assertLess(float((x-y).abs().max()/y.abs().max()), 1e-3, name)

    def test_the_clock_is_found_again_when_we_turn_the_wave_ourselves(self):
        s = self.moving()
        first, lag, sure = s.clock()
        still = lag
        self.assertLess(max(map(abs, lag)), .01)
        self.assertGreater(sure, .99)
        turned = .7+.15*s.x[0]-.08*s.x[2]                         # the pairs at x have turned by so much more, and the wave counts that by halves
        zero = torch.zeros_like(turned)
        s.s = b.times(s.s, torch.stack([torch.cos(turned/2), zero, zero, torch.sin(turned/2)]))
        now, lag, sure = s.clock()
        way = math.copysign(1, lag[0])
        for x, y, want in zip(lag, still, (.15, 0, -.08)):
            self.assertAlmostEqual(way*(x-y), want, delta=.004)
        k = now@first.T
        self.assertAlmostEqual(abs(math.atan2(float(k[0, 1]-k[1, 0]), float(k[0, 0]+k[1, 1]))), .7, delta=.02)

    def test_things_that_go_along_have_shorter_fields(self):
        s = self.moving()
        s.speed = torch.tensor([.6, 0., 0.], dtype=b.F)
        far = s.from_there(torch.tensor([[2., 0.], [0., 3.], [0., 0.]], dtype=b.F))
        self.assertAlmostEqual(float(far[0, 0]), 2/.8)
        self.assertAlmostEqual(float(far[1, 1]), 3)
        s.off, s.up = 5., torch.tensor([1., 0., 0.], dtype=b.F)
        self.assertAlmostEqual(float((s.source()-s.middle())[0]), 4, places=6)

    def test_a_picture_shows_where_the_wave_is_in_its_swing(self):
        c, m, v, lag = np.arange(80)-39.5, .5, .4, .7
        x, y = np.meshgrid(c, c, indexing="ij")
        def cut_(squeeze, mid, turned):                           # pairs that give way in the middle, all turned a little more on one side even at rest
            r = np.hypot((x-mid[0])*squeeze, y-mid[1])
            return [np.exp(-r**2/150), turned+.3*np.sin((y-mid[1])/6), .5+.5*np.tanh((r-14)/3)]
        rest, now = cut_(1, (0, 0), 1.1), cut_(1/math.sqrt(1-v*v), (3, -2), .4+lag*m*(x-3))
        now[1] = np.where(now[2] > 1e-3, now[1], np.random.default_rng(1).uniform(-3, 3, x.shape))   # nothing to tell it by in the middle
        found, sure = a.stripes(now, rest, v, m)
        self.assertAlmostEqual(found, lag, delta=.01)
        self.assertGreater(sure, .98)
        self.assertEqual(a.stripes(rest, rest, 0, m), (0, 1))
        q = a.picture(now, rest, v, m)
        read = lambda k: np.frombuffer(base64.b64decode(q[k]), dtype="u1").reshape(q["n"], q["n"]).astype(float)
        i, j = (round(k) for k in q["middle"])
        self.assertGreater(read("much")[j, i], 240)
        self.assertLess(read("agree")[j, i], 20)
        step = np.diff(read("swing")[j, i-15:i+16])/256*math.tau  # the wave swings once while its pairs turn twice
        self.assertAlmostEqual(float(np.mean((step+math.pi) % math.tau-math.pi)), -lag*m/2, delta=.005)

    def test_what_we_say_about_it(self):
        for name, r in self.data["runs"].items():
            for lot in r["lots"]:
                g = 1/math.sqrt(1-lot["v"]**2)
                self.assertAlmostEqual(lot["pace"]*g, 1, delta=.02, msg=name)
                self.assertAlmostEqual(lot["energy"]/g, 1, delta=.03, msg=name)
                self.assertGreater(lot["last"]/lot["first"], .97, name)
        e = self.data["runs"]["electron"]
        says = 2*e["spin"]                                        # Planck's constant over 2 pi
        for lot in e["lots"]:                                     # how many stripes our wave has, next to de Broglie's
            many = says*lot["lag"]/(lot["v"]/math.sqrt(1-lot["v"]**2)*e["start_energy"])
            self.assertTrue(.85 < many < .95, many)
        # The table in along.md: speed, how many of its radii it went, and how much of its speed it kept
        said = [[float(v.strip(" %")) for v in line.split("|")[3:6]] for line in a.OUT.parents[1].joinpath("along.md").read_text(encoding="utf-8").splitlines() if line.startswith("|") and "spin |" in line or "| across |" in line]
        runs = self.data["runs"]
        for v, far, kept in said:
            self.assertTrue(any(abs(100*lot["v"]-v) < .06 and round(lot["far"]/r["start_size"]) == far and abs(100*lot["last"]/lot["first"]-kept) < .06 for r in runs.values() for lot in r["lots"]), (v, far, kept))
        self.assertEqual(len(said), 11)

    def test_a_damaged_file_stops_the_build(self):
        a.check(self.data)
        for spoil in (lambda d: d.pop("tipped"), lambda d: d["runs"].pop("small/up"), lambda d: d["runs"]["electron"]["lots"].pop(), lambda d: d["runs"]["electron"]["lots"][0].update(pace=math.nan),
                      lambda d: d["cuts"][1].update(much="AAAA"), lambda d: d["cuts"].pop(), lambda d: d["runs"]["middle/up"].update(m=.5)):
            d = copy.deepcopy(self.data)
            spoil(d)
            with self.assertRaises(ValueError):
                a.check(d)


if __name__ == "__main__":
    unittest.main()
