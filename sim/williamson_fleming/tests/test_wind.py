import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import wind as w


class WindTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_light_goes_at_light_speed_next_to_the_aether(self):
        # The room goes at half of light speed, so ahead light gains on it at 1 − v, and behind at 1 + v
        room = w.Room(.5, (1., 1., 1.), h=1/24)
        x = (np.arange(len(room.u))+.5-len(room.u)/2)*room.h
        crest = lambda: [abs(x[k][np.abs(room.u[k, len(x)//2]).argmax()]) for k in (x > 0, x < 0)]
        # Long enough after the flash that we can tell the crests apart, and before they get to a mirror
        room.advance(2.2)
        ahead, behind = crest()
        room.advance(2.7)
        go = [(b-a)/.5 for a, b in zip((ahead, behind), crest())]
        self.assertAlmostEqual(go[0], .5, delta=.09)
        self.assertAlmostEqual(go[1], 1.5, delta=.09)

    def test_a_trip_in_straight_lines(self):
        # Go there and back in small steps, at light speed next to the aether
        for kind, v, turn in (("kept", .6, 0.), ("kept", .3, .7), ("passed", .5, 1.1), ("alone", .2, .4)):
            long, wide, _ = w.shape(kind, v)
            d = np.array([w.ROOM*long*math.cos(turn), w.ROOM*wide*math.sin(turn)])
            each = lambda d: next(t for t in np.arange(0, 20, .0005) if math.hypot(d[0]+v*t, d[1]) <= t)
            self.assertAlmostEqual(w.trip(kind, v, turn), each(d)+each(-d), delta=.002)

    def test_a_room_that_gets_shorter_by_the_rule_has_the_same_time_every_way(self):
        for v in w.SPEEDS["passed"]:
            for turn in np.linspace(0, math.pi, 9):
                self.assertAlmostEqual(w.trip("passed", v, turn)*w.shape("passed", v)[2], 2*w.ROOM, 9)

    def test_slow_clocks_alone_leave_the_arms_apart(self):
        v = .4
        self.assertAlmostEqual(w.trip("kept", v)/w.trip("kept", v, math.pi/2), 1/math.sqrt(1-v*v), 9)
        # Turned halfway, both arms are late by as much: they agree with each other, but not with a room at rest
        halfway = [w.trip("kept", v, a)*w.shape("kept", v)[2] for a in (math.pi/4, 3*math.pi/4)]
        self.assertAlmostEqual(*halfway, 9)
        self.assertGreater(halfway[0], 2*w.ROOM+.2)

    def test_the_mean_of_the_speeds_is_light_speed_but_the_trip_takes_longer(self):
        v = .4
        self.assertAlmostEqual(((1-v)+(1+v))/2, 1)
        self.assertAlmostEqual(w.ROOM/(1-v)+w.ROOM/(1+v), w.trip("kept", v), 9)
        self.assertGreater(w.trip("kept", v), 2*w.ROOM)

    def test_the_swimmer(self):
        # A stream half as fast as you swim. Up and back takes 2 minutes 40, and across and back 2 minutes 19.
        self.assertEqual(round(60*(1/(1-.5)+1/(1+.5))), 160)
        self.assertEqual(round(60*2/math.sqrt(1-.25)), 139)

    def test_the_flash_comes_back_as_at_rest(self):
        at = lambda kind, v: w.echo(kind, v, h=1/16)
        rest, passed, kept = at("kept", 0.), at("passed", .5), at("kept", .5)
        self.assertAlmostEqual(passed["high"]/rest["high"], 1, delta=.02)
        self.assertAlmostEqual(passed["back"]*math.sqrt(.75), rest["back"], delta=.03)
        self.assertLess(kept["high"]/rest["high"], .5)

    def test_the_lamp_can_flash_all_at_once(self):
        room = lambda **how: w.Room(.6, w.shape("passed", .6), h=1/16, **how).late
        self.assertGreater(np.abs(room()).max(), 1)
        self.assertEqual(np.abs(room(lag=False)).max(), 0)
        self.assertEqual(np.abs(w.Room(.6, w.shape("kept", .6), h=1/16).late).max(), 0)

    def test_the_shapes_that_our_patches_had_are_close_to_the_rule(self):
        for v in w.patches():
            for a, b in zip(w.shape("patch", v), w.shape("passed", v)):
                self.assertAlmostEqual(a, b, delta=.01)

    def test_every_number_is_packed_and_they_hold(self):
        w.check(self.data)

    def test_the_study_gives_the_numbers(self):
        text = (w.OUT.parents[1]/"wind.md").read_text(encoding="utf-8")
        for kind, rows in self.data["rows"].items():
            for v, *_, high in rows:
                self.assertIn(f"{high:.0%} |", text, (kind, v))
        rows = [r for q in self.data["rows"].values() for r in q]
        table = [line for line in text.splitlines() if line.startswith("|") and line.count("|") == 8 and "% |" in line]
        self.assertEqual(len(table), len(rows))
        shapes = [self.data["shapes"][f"{k}/{r[0]}"] for k, q in self.data["rows"].items() for r in q]
        for line, (v, a, b, c, d, high), (_, _, pace) in zip(table, rows, shapes):
            self.assertTrue(line.endswith(f"| {v:.0%} | "+" | ".join(f"{t*pace:.2f}" for t in (a, b, c, d))+f" | {high:.0%} |"), line)

    def test_damaged_results_are_refused(self):
        def damage(change):
            q = copy.deepcopy(self.data)
            change(q)
            with self.assertRaises(ValueError):
                w.check(q)
        damage(lambda q: q.pop("arms"))
        damage(lambda q: q["rows"].pop("alone"))
        damage(lambda q: q["rows"]["passed"].pop())
        damage(lambda q: q["rows"]["kept"][2].__setitem__(1, 6.29))
        damage(lambda q: q["rows"]["passed"][5].__setitem__(5, .8))
        damage(lambda q: q["rows"]["kept"][5].__setitem__(5, 1.))
        damage(lambda q: q["arms"]["kept"][1].__setitem__(1, float("nan")))
        damage(lambda q: q["arms"]["passed"][3].__setitem__(1, 6.5))
        damage(lambda q: q["shapes"].__setitem__("alone/0.3", [1., 1., 1.]))
        damage(lambda q: q["seen"].__setitem__("rest/two", []))
        damage(lambda q: q["fine"]["kept"].__setitem__(0, 7.4))
        damage(lambda q: q.__setitem__("turned", .5))
        damage(lambda q: q["rows"]["kept"][5].__setitem__(5, -.3))
        damage(lambda q: q["rows"]["kept"][5].__setitem__(2, 9.3))
        damage(lambda q: q["rows"].__setitem__("kept", None))
        damage(lambda q: q.__setitem__("rows", []))
        damage(lambda q: q.__setitem__("arms", 3))
        damage(lambda q: q["arms"]["kept"].pop())
        damage(lambda q: q["arms"]["kept"][0].__setitem__(1, 6.6))
        damage(lambda q: q["arms"]["passed"][12].__setitem__(2, 6.3))
        damage(lambda q: q["seen"].__setitem__("rest/all", [[t, 0.] for t, _ in q["seen"]["rest/all"]]))
        damage(lambda q: q["seen"]["rest/all"].reverse())
        damage(lambda q: q["seen"].__setitem__("rest/all", [[t, 2*u] for t, u in q["seen"]["rest/all"]]))
        damage(lambda q: q.pop("peaks"))
        damage(lambda q: q["tried"].pop("prompt"))
        damage(lambda q: q["tried"]["patch"][1].__setitem__(5, .8))
        damage(lambda q: q["fine"].__setitem__("kept", 1.))
        for whole in (None, [], 3, "wind"):
            with self.assertRaises(ValueError):
                w.check(whole)


if __name__ == "__main__":
    unittest.main()
