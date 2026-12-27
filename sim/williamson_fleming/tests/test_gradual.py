import json
import math
import pathlib
import tempfile
import unittest

import numpy as np
import torch

from sim.williamson_fleming import charge_torque as ct, full_aether as fa, gradual as gr, handover as ho
from sim.williamson_fleming.solver_3d import _yee_curl_B
from sim.williamson_fleming.torque_check import SOLVER, Heavy


class ScheduleTests(unittest.TestCase):
    def test_each_step_is_handed_on_whole_and_in_small_instalments(self):
        for c in (gr.Relay(.2, 5., 3), gr.Relay(.3, 1.), gr.Relay(.0005, .1, 4), gr.Relay(.2, 5., step=.005)):
            moves = gr.moves(c)
            self.assertEqual(list(moves), sorted(moves))
            self.assertLess(max(moves)*c.step, c.hops*c.fade)
            for hop in range(c.hops):
                a, b = hop*c.jump, (hop+1)*c.jump
                mine = {i: m for i, m in moves.items() if m[:2] == (a, b)}
                self.assertAlmostEqual(sum(m[2] for m in mine.values()), 1)
                quickest = 1.5*c.jump*c.step/c.fade          # what a single solver step hands on, midway
                self.assertTrue(all(0 < m[2]*c.jump <= max(gr.FINEST, quickest)*1.001 for m in mine.values()))
                self.assertTrue(all(hop*c.fade <= i*c.step <= (hop+1)*c.fade for i in mine))
                # It counts as being at the new place from the instalment that brings it halfway.
                gone = 0.
                for m in mine.values():
                    self.assertEqual(m[3], b if gone+m[2]/2 > .5-1e-9 else a)
                    gone += m[2]

    def test_a_step_that_does_not_fit_the_solver_is_refused(self):
        for c in (gr.Relay(.2, .105, 20), gr.Relay(.2, .004), gr.Relay(.2, 0.), gr.Uneven(.001, .01, 4, seed=0)):
            with self.assertRaises(ValueError):
                gr.moves(c)
        for _, c in gr.cases():
            self.assertAlmostEqual(sum(m[2] for m in gr.moves(c).values()), c.hops)

    def test_uneven_steps_vary_but_take_the_same_time_in_all(self):
        even, uneven = gr.Relay(.05, 2.5, 40), [gr.Uneven(.05, 2.5, 40, seed=seed) for seed in (1, 1, 2)]
        self.assertEqual(gr.lasts(even), [250]*40)
        a, again, b = map(gr.lasts, uneven)
        self.assertEqual(a, again)
        self.assertNotEqual(a, b)
        for c, took in zip(uneven[1:], (a, b)):
            self.assertEqual(sum(took), 40*250)
            self.assertEqual(c.periods, even.periods)
            # Half to one and a half times the average, give or take what makes the total come out right.
            self.assertLess(min(took), .7*250)
            self.assertGreater(max(took), 1.3*250)
            self.assertTrue(all(.4*250 < x < 1.6*250 for x in took))
            begun = np.cumsum([0, *took])
            for i, (start, _, _, _) in gr.moves(c).items():
                hop = round(start/c.jump)
                self.assertTrue(begun[hop] <= i < begun[hop+1])

    def test_instalments_come_too_fast_to_feed_the_light(self):
        """Anything handed on f times a T0 can pump up two swings whose rates add up to f."""
        for law, fastest in (("share", 3.4), ("barrier", 6.3)):
            for c in (gr.Relay(.2, 10., 2, law=law), gr.Relay(.05, 40., law=law), gr.Relay(.001, .1, 50, law=law)):
                steps = list(gr.moves(c))
                self.assertGreater(1/(max(np.diff(steps))*c.step), 2*fastest)

    def test_instalments_add_up_to_the_sudden_step(self):
        sim = Heavy(24, 2., 1., law="share")
        p0, _ = ct.settle(sim, ct.Held(1., n=24, align=.5))
        charge = ho.Charge(p0, sim.h, 0)
        p = p0
        for a, b, share, _ in gr.moves(gr.Relay(.1, 1., 2)).values():
            p = charge.step(p, a, b, share)
        q = charge.step(p0, 0., .2)
        self.assertLess(max(float((x-y).abs().max()) for x, y in zip(p, q)), 1e-12)

    def test_pairs_that_break_at_once_leave_no_light_to_judge(self):
        c = gr.Relay(.2, .01, after=.05, n=24)
        r = ho.simulate(c, log=False, moves={0: (0., .2, 1., .2)}, judge=lambda *_: self.fail("There is no light yet"))
        self.assertEqual((r["failed"], r["held"], r["rows"]), (0., None, []))


class HeldLightTests(unittest.TestCase):
    """The share of light that turns faster than any wave in open space can."""

    @classmethod
    def setUpClass(cls):
        cls.sim = Heavy(32, 2., 1., law="share")
        cls.p0, _, P, cls.f, _, B = ct.start(cls.sim, ct.Held(1., n=32))
        cls.light = P[0], [math.tau*cls.f*x for x in P[1]]
        cls.sim.B = [torch.zeros_like(x) for x in cls.p0]
        rest = cls.sim.energy(cls.p0, cls.sim.B)[0]
        cls.sim.B = None
        p = [a+b for a, b in zip(cls.p0, P[0])]
        cls.energy = cls.sim.energy(p, cls.sim.momentum(B, fa.stiffness(cls.sim.q(p), "share")))[0]-rest
        cls.sim.B = None

    def test_launched_light_is_held(self):
        self.assertAlmostEqual(gr.held(self.sim, self.p0, *self.light)["held"]/self.energy, 1, delta=.02)

    def test_nothing_is_held_without_a_charge(self):
        self.assertEqual(gr.held(self.sim, [torch.zeros_like(x) for x in self.p0], *self.light)["held"], 0)

    def test_a_ripple_away_from_the_charge_is_not_held(self):
        loop = []
        for i, e in enumerate(self.sim.base.edges()):
            x, y, z = np.meshgrid(*e, indexing="ij")
            loop.append(torch.from_numpy((i+1)*np.cos(20*x)*np.exp(-((x-.8)**2+(y-.8)**2+(z-.8)**2)/(2*.1**2))))
        ripple = _yee_curl_B(*loop, 1/self.sim.h)
        most = max(float(x.abs().max()) for x in ripple)
        ripple = [.01/most*x for x in ripple]
        self.sim.B = still = [torch.zeros_like(x) for x in ripple]
        energy = self.sim.energy(ripple, still)[0]
        self.sim.B = None
        self.assertLess(gr.held(self.sim, self.p0, ripple, [1e-9*x for x in ripple])["held"], .02*energy)

    def test_the_charge_rings_at_two_rates_of_its_own(self):
        apart, slow, _, fast, _ = gr.ringing(n=40, length=2.)
        self.assertEqual(apart, 0)
        self.assertGreater(slow, 1.02*fa.band_top(self.sim.a))
        self.assertAlmostEqual(slow, 2.45, delta=.03)
        self.assertAlmostEqual(fast, 2.81, delta=.05)
        self.assertAlmostEqual(min(gr.ringing(law="barrier", n=40, length=2.)[1::2], key=lambda f: abs(f-3.2)), 3.21, delta=.02)

    def test_light_turns_more_slowly_with_the_charge_split(self):
        alike = gr.halfway(.1, n=32)[:2]
        self.assertGreater(min(alike), fa.band_top(self.sim.a))
        self.assertLess(max(alike), self.f)


class RateTests(unittest.TestCase):
    def test_a_swing_shared_between_two_rates_goes_by_the_slower(self):
        rate = lambda *share: gr.main_rate(np.array([2.30, 2.32, 2.33]), np.array(share))
        self.assertEqual(rate(.05, .28, .29), 2.32)     # near enough equal
        self.assertEqual(rate(.05, .29, .28), 2.32)
        self.assertEqual(rate(.05, .25, .29), 2.33)     # one is clearly the larger
        self.assertEqual(rate(.05, .29, .25), 2.32)


class RingingTests(unittest.TestCase):
    """Pushes that keep time with a swing add up."""
    ringing = [[0., 2.5, 1.], [.05, 2.5-1e-9, 1.], [.1, 2.5-4e-9, 1.]]

    def test_steps_in_time_add_up_and_others_cancel(self):
        one = gr.builds_up(gr.Relay(.05, 2., 1), self.ringing)
        self.assertAlmostEqual(gr.builds_up(gr.Relay(.05, 2., 10), self.ringing)/one, 100, places=3)
        self.assertAlmostEqual(gr.builds_up(gr.Relay(.05, 2.2, 10), self.ringing)/gr.builds_up(gr.Relay(.05, 2.2, 1), self.ringing), 1/math.sin(math.pi*5.5)**2, places=3)

    def test_a_quick_step_leaves_all_its_energy(self):
        self.assertAlmostEqual(gr.builds_up(gr.Relay(.05, .01, 1), self.ringing), .05**2, delta=.01*.05**2)

    def test_uneven_steps_spoil_the_beat(self):
        even, uneven = (gr.builds_up(c, self.ringing) for c in (gr.Relay(.05, 2., 40), gr.Uneven(.05, 2., 40)))
        self.assertLess(uneven, .2*even)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(gr.OUT.read_text(encoding="utf-8"))
        cls.runs = cls.data["runs"]
        at = {c: i for i, c in enumerate(ho.COLUMNS)}
        own = lambda row: row[at["energy"]]-row[at["bare_energy"]]
        cls.left = {k: own(r["rows"][-1])/own(r["rows"][0]) for k, r in cls.runs.items()}
        cls.held, cls.rough = ({k: r[x]/own(r["rows"][0]) for k, r in cls.runs.items() if not r["failed"]} for x in ("held", "rough"))
        cls.mixed = {k for k, v in cls.held.items() if v > 1.01*cls.left[k]}

    def test_archive_matches_the_code(self):
        gr.check(self.data)
        self.assertAlmostEqual(self.data["ceiling"], fa.band_top(.06))

    def test_results_the_lab_cannot_use_are_refused(self):
        run, broken = self.runs["one/0.1/10"], self.runs["one/0.2/1"]
        part = lambda name="one/0.1/10", **change: dict(self.runs, **{name: dict(self.runs[name], **change)})
        for change in (dict(columns=None), dict(columns=ho.COLUMNS[1:]), dict(ceiling=None), dict(halfway=None),
                       dict(halfway=self.data["halfway"][1:]), dict(halfway=[row[:7] for row in self.data["halfway"]]),
                       dict(ringing=None), dict(ringing=self.data["ringing"][1:]), dict(ringing=[row[:3] for row in self.data["ringing"]]),
                       dict(ringing_stiffest=None), dict(ringing_stiffest=self.data["ringing"]),
                       dict(runs={k: r for k, r in self.runs.items() if r is not run}), dict(runs=part(held=None)),
                       dict(runs=part(rough=None)), dict(runs=part(rows=[])),
                       dict(runs=part(rows=run["rows"][:-1])), dict(runs=part(rows=run["rows"][1:])), dict(runs=part(solver=SOLVER-1)),
                       dict(runs=part("one/0.2/1", rows=broken["rows"][:-1])), dict(runs=part(config=dict(run["config"], fade=11.)))):
            with self.assertRaises(ValueError):
                gr.check(dict(self.data, **change))
        with tempfile.TemporaryDirectory() as folder:
            file = pathlib.Path(folder)/"packed.json"
            with self.assertRaises(ValueError):
                gr.pack(file, dict(self.data, runs=part(rows=[])), gr.check)
            self.assertFalse(file.exists())
            gr.pack(file, self.data, gr.check)
            self.assertEqual(json.loads(file.read_text(encoding="utf-8")), self.data)

    def test_which_steps_break_the_pairs(self):
        self.assertEqual({k: round(r["failed"]) for k, r in self.runs.items() if r["failed"]},
                         {"one/0.2/1": 22, "one/0.3/1": 2, "walk/0.05/2.5": 90, "timed/2.87": 80, "check/growstep": 95})

    def test_ringing_matches_the_study(self):
        self.assertEqual([round(x, 2) for x in self.data["ringing"][0][1::2]], [2.45, 2.83])
        light = lambda r: r["rows"][0][5]-r["rows"][0][7]
        for name, expected, seen, held in (("timed/2.3", 0, .02, .97), ("timed/2.46", 15, .12, .97), ("walk/0.05/2.5", 7.8, None, None),
                                           ("timed/2.7", 0, .02, .93), ("timed/2.87", 28, None, None), ("timed/2.9", .5, .42, .92),
                                           ("uneven/0.05/2.5/1", 1.3, 1.8, .89), ("uneven/0.05/2.5/2", 4.1, 2.9, .79)):
            r = self.runs[name]
            most = gr.builds_up(dict(gr.cases())[name], self.data["ringing"])/light(r)
            self.assertAlmostEqual(most, expected, delta=.05+.02*expected, msg=name)
            if seen is not None:
                self.assertAlmostEqual(r["rows"][-1][7]/light(r), seen, delta=.06, msg=name)
                self.assertAlmostEqual(self.held[name], held, delta=.006, msg=name)

    def test_ringing_under_the_stiffest_law_matches_the_study(self):
        light = lambda r: r["rows"][0][5]-r["rows"][0][7]
        for name, expected, seen in (("firm/0.1/5", .027, .014), ("firm/0.1/2.5", .62, .50), ("firm/0.2/5", .038, .010),
                                     ("firm/0.0008/0.02", 6.5, 2.3), ("check/firm", .027, .41)):
            r = self.runs[name]
            self.assertAlmostEqual(gr.builds_up(dict(gr.cases())[name], self.data["ringing_stiffest"])/light(r)/expected, 1, delta=.05, msg=name)
            self.assertAlmostEqual(r["rows"][-1][7]/light(r)/seen, 1, delta=.2, msg=name)
        slow = self.runs["firm/0.2/10"]             # hardly any either way
        self.assertLess(gr.builds_up(dict(gr.cases())["firm/0.2/10"], self.data["ringing_stiffest"])/light(slow), .001)
        self.assertLess(slow["rows"][-1][7]/light(slow), .001)

    def test_which_answers_cannot_be_trusted(self):
        self.assertEqual(self.mixed, {"stiff/0.2/1", "firm/0.0008/0.02", "check/grow", "check/firm"})
        self.assertEqual({k for k in self.held if abs(self.held[k]-self.rough[k]) > .05},
                         {"far/0.5/20", "far/0.5/80", "check/far", "glide/0.003"})
        # Light ends with more than it began only where the pairs are breaking, or where it has mixed with their shaking.
        self.assertEqual({k for k, v in self.left.items() if v > 1}, {"walk/0.05/2.5", "timed/2.87", "check/growstep", "firm/0.0008/0.02", "check/grow"})

    def test_taking_longer_keeps_more(self):
        for group, step in (("one", .05), ("one", .1), ("one", .2), ("one", .3), ("stiff", .2), ("stiff", .3)):
            runs = sorted((r["config"]["fade"], self.held[k]) for k, r in self.runs.items()
                          if k.startswith(f"{group}/{step}/") and k in self.held and k not in self.mixed)
            self.assertGreater(len(runs), 1)
            for (_, a), (_, b) in zip(runs, runs[1:]):
                self.assertGreater(b, a-.01)

    def test_the_guess_marks_where_most_light_stays_for_short_steps(self):
        needed = {(law, d): 1/(min(f[:2])-self.data["ceiling"]) for law, d, _, _, *f in self.data["halfway"]}
        for k, r in self.runs.items():
            c = r["config"]
            if k.startswith("one/") and c["jump"] < .3 and c["fade"] >= needed["share", c["jump"]]:
                self.assertGreater(self.held[k], .94)
        self.assertGreater(40, needed["share", .3])         # so it was given long enough, yet
        self.assertLess(self.held["one/0.3/40"], .9)

    def test_light_is_left_behind_over_a_whole_wavelength(self):
        for fade in (2, 20, 80):
            self.assertLess(self.held[f"far/1/{fade}"], .08)
        a, b, c, d = next(row[4:] for row in self.data["halfway"] if row[1] == 1)
        self.assertLess(max(abs(a-c), abs(b-d)), .001)

    def test_shorter_steps_keep_more_at_the_same_speed(self):
        for names in (("glide/0.0005", "walk/0.1/20", "walk/0.2/40"), ("glide/0.001", "walk/0.05/5", "walk/0.1/10", "walk/0.2/20"),
                      ("glide/0.002", "timed/2.3", "timed/2.7", "timed/2.9", "walk/0.1/5"), ("firm/0.1/5", "firm/0.2/10"), ("firm/0.1/2.5", "firm/0.2/5")):
            kept = [self.held[k] for k in names]
            self.assertEqual(kept, sorted(kept, reverse=True))

    def test_checks_agree(self):
        for name, same in (("stay", "one/0.2/10"), ("narrow", "one/0.2/20"), ("fine", "check/narrow"), ("step", "check/narrow"),
                           ("along", "check/narrow"), ("wide2", "one/0.2/40"), ("narrow3", "one/0.3/40"), ("stiff", "stiff/0.3/10"),
                           ("walk1", "walk/0.1/10"), ("walk2", "walk/0.2/20"), ("walk3", "walk/0.05/5"), ("walk4", "walk/0.1/5")):
            self.assertAlmostEqual(self.held[f"check/{name}"], self.held[same], delta=.031, msg=name)

    def test_the_stiffest_law_agrees_only_on_the_pattern(self):
        kept = [self.runs[k]["rows"][-1][3]/self.runs[k]["rows"][0][3] for k in ("firm/0.1/5", "check/firm")]
        self.assertEqual([round(x, 2) for x in kept], [.77, .80])
        self.assertIn("check/firm", self.mixed)

    def test_a_narrow_box_soaks_up_light_that_goes_with_the_charge(self):
        for tight, wide in (("tight/0.1/5", "walk/0.1/5"), ("tight/firm", "firm/0.1/5")):
            self.assertLess(self.held[tight], self.held[wide]-.05)
        self.assertGreater(self.held["tight/0.05/2.5"], .89)        # where the wider box breaks the pairs


if __name__ == "__main__":
    unittest.main()
