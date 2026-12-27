import json
import math
import unittest

import numpy as np
import torch

from sim.williamson_fleming import charge_torque as ct, full_aether as fa, gradual as gr, handover as ho, own_light as ol
from sim.williamson_fleming.torque_check import SOLVER, Heavy


class ScheduleTests(unittest.TestCase):
    def test_waits_and_rests(self):
        c = ol.Birth(1., 2., 3, rest=3., before=1.)
        moves = ol.moves(c)
        self.assertEqual(list(moves), sorted(moves))
        self.assertEqual(list(moves.values()), list(gr.moves(c).values()))
        for hop in range(3):
            mine = [i*c.step for i, m in moves.items() if m[0] == hop]
            self.assertGreaterEqual(min(mine), 1+5*hop-1e-9)
            self.assertLessEqual(max(mine), 3+5*hop+1e-9)
        self.assertEqual(c.periods, 1+3*2+2*3+c.after)

    def test_every_case_can_be_run(self):
        names = [k for k, _ in ol.cases()]
        self.assertEqual(len(names), len(set(names)))
        for _, c in ol.cases():
            moves = ol.moves(c)
            self.assertAlmostEqual(sum(m[2] for m in moves.values()), c.hops)
            self.assertLess(max(moves)*c.step, c.periods-c.after+1e-9)
            self.assertLessEqual(c.hops*c.jump, c.length-1)      # it never comes round to where it began

    def test_light_cannot_fall_in_and_be_out_of_step(self):
        for change in (dict(late=.5), dict(seed=1)):
            with self.assertRaises(ValueError):
                ol.moves(ol.Birth(1., 2., follow=True, **change))

    def test_new_light_cannot_match_a_half(self):
        for part in "xy":
            with self.assertRaises(ValueError):
                ol.moves(ol.Birth(1., 2., part=part))

    def test_random_steps_can_be_repeated(self):
        c = ol.Birth(1., 2., hops=5, seed=1)
        self.assertEqual(list(ol.lateness(c)), list(ol.lateness(c)))
        self.assertEqual(len({*ol.lateness(c)}), 5)
        self.assertEqual(list(ol.lateness(ol.Birth(1., 2., hops=2, late=.25))), [.25, .25])


class NewbornTests(unittest.TestCase):
    """What the new pair does to the light, before anything has time to move."""

    @classmethod
    def setUpClass(cls):
        cls.sim = Heavy(32, 2., 1., law="share")
        cls.p0, _, cls.P, f, _, cls.B = ct.start(cls.sim, ct.Held(1., n=32))
        cls.w = math.tau*f

    def lit(self, phase=0., x=0.):
        """The settled field and light at x, and how fast the pairs line up there."""
        s, c = math.sin(phase), math.cos(phase)
        put = lambda y: ho.shifted(y, x, self.sim.h, 0)
        first, second = ol.Newborn(ol.Birth(1., 2.), self.sim, self.P, self.w).B
        p = [put(a+c*u+s*v) for a, u, v in zip(self.p0, *self.P)]
        return p, [put(self.w*(c*v-s*u)) for u, v in zip(first, second)]

    def after(self, phase=0., **change):
        """The lit state once a pair has taken over the whole charge at 0.4."""
        c = ol.Birth(.4, .01, whole=True, **change)
        new = ol.Newborn(c, self.sim, self.P, self.w)
        settled = [(self.p0, [torch.zeros_like(x) for x in self.p0])]
        p, B = self.lit(phase)
        states = [(p, self.sim.momentum(B, new.stiff(p))), *settled]
        charge = ho.Charge(self.p0, self.sim.h, 0, True)
        lit, settled = [(charge.step(q, 0., .4), Pi) for q, Pi in states]
        return new, new(100, 0., .4, 1., states, lit), settled

    def gap(self, a, b):
        return max(float((x-y).abs().max()) for x, y in zip(a, b))/max(float(x.abs().max()) for x in b)

    def test_light_patterns_turn_as_launched(self):
        self.assertLess(self.gap(ol.Newborn(ol.Birth(1., 2.), self.sim, self.P, self.w).B[1], [x/self.w for x in self.B]), .02)

    def test_a_pair_in_step_moves_everything_across(self):
        for phase in (0., 1.):
            new, (p, Pi), _ = self.after(phase)
            there, B = self.lit(phase, .4)
            self.assertLess(self.gap(p, there), 1e-3)
            self.assertLess(self.gap(Pi, self.sim.momentum(B, new.stiff(there))), 1e-3)

    def test_phase_is_read_from_the_light(self):
        for phase in (-2., 0., 1., 3.):
            new, lit, settled = self.after(phase)
            self.assertAlmostEqual(new.find([new.at(.4)], [lit, settled])[0], phase, delta=.03)

    def test_a_pair_out_of_step_leaves_light_at_the_old_place(self):
        for late, times in ((0., 0.), (.25, 2.), (.5, 4.)):
            new, (p, _), (bare, _) = self.after(late=late)
            old = [a-b-c for a, b, c in zip(p, bare, [math.cos(math.tau*late)*u+math.sin(math.tau*late)*v for u, v in zip(*new.at(.4)[:2])])]
            size = lambda q: sum(float((x*x).sum()) for x in q)
            self.assertAlmostEqual(size(old)/size(self.P[0]), times, delta=.03)

    def test_without_its_mirror_image_the_old_light_stays(self):
        new, (p, _), (bare, _) = self.after(mirror=False)
        self.assertLess(self.gap([a-b for a, b in zip(p, bare)], [u+ho.shifted(u, .4, self.sim.h, 0) for u in self.P[0]]), .001)

    def test_a_settled_field_arrives_whole(self):
        p = ho.Charge(self.p0, self.sim.h, 0, True).step(self.p0, 0., .4)
        self.assertLess(self.gap(p, [ho.shifted(x, .4, self.sim.h, 0) for x in self.p0]), 1e-9)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(ol.OUT.read_text(encoding="utf-8"))
        cls.runs = cls.data["runs"]
        cls.at = {c: i for i, c in enumerate(ho.COLUMNS)}
        start = {k: r["rows"][0][cls.at["energy"]]-r["rows"][0][cls.at["bare_energy"]] for k, r in cls.runs.items()}
        cls.held, cls.rough = ({k: r[x]/start[k] for k, r in cls.runs.items() if r["failed"] is None} for x in ("held", "rough"))

    def own(self, row):
        return row[self.at["energy"]]-row[self.at["bare_energy"]]

    def column(self, name, run):
        return [row[self.at[name]] for row in self.runs[run]["rows"]]

    def light(self, run):
        """Light energy at each sample, as a share of the start."""
        rows = self.runs[run]["rows"]
        return [self.own(row)/self.own(rows[0]) for row in rows]

    def shaking(self, run):
        r = self.runs[run]
        done = r["config"]["before"]+r["config"]["fade"]-1e-6
        return max(row[self.at["bare_energy"]] for row in r["rows"] if row[0] >= done)/r["rest"]

    def test_archive_matches_the_code(self):
        ol.check(self.data)
        for change in (dict(columns=None), dict(runs={}), dict(runs={k: r for k, r in self.runs.items() if k != "walk/2"}),
                       dict(runs=dict(self.runs, **{"steady/2": dict(self.runs["steady/2"], solver=SOLVER-1)})),
                       dict(runs=dict(self.runs, **{"steady/2": dict(self.runs["steady/2"], rest=None)}))):
            with self.assertRaises(ValueError):
                ol.check(dict(self.data, **change))

    def test_only_the_quickest_build_up_breaks_the_pairs(self):
        self.assertEqual([k for k, r in self.runs.items() if r["failed"] is not None], ["steady/1"])

    def test_which_answers_cannot_be_trusted(self):
        # The light left over by a jump half a turn out turns near the ceiling, so what is held is hard to say.
        self.assertEqual({k for k in self.held if abs(self.held[k]-self.rough[k]) > .05}, {"late/2", "whole/0.5"})
        # Under the stiffest law, shaking after a quick step trades energy with the light.
        self.assertEqual({k for k in self.held if self.held[k] > 1.01*self.light(k)[-1]}, {"stiff/2"})

    def test_new_light_arrives_whatever_its_timing(self):
        for late in ("0", "0.0625", "0.125", "0.25", "0.5", "0.75"):
            kept = self.column("kept", f"whole/{late}")
            self.assertAlmostEqual(kept[-1]/kept[0], .99, delta=.005)
            light, turns = self.light(f"whole/{late}"), float(late)
            most = 1+4*math.sin(math.pi*turns)**2
            self.assertEqual(self.column("charge", f"whole/{late}")[1], 1)
            self.assertLess(light[1], most+.01)
            self.assertGreater(light[1]-1, .94*(most-1))
            self.assertLess(light[-1], light[1])
            self.assertLess(abs(self.shaking(f"whole/{late}")), 1e-9)

    def test_quicker_steps_keep_more_new_light(self):
        steady, follow = ([self.held[f"{k}/{t}"] for t in times] for k, times in (("steady", (1.5, 2, 3, 5)), ("follow", (1.5, 2, 3, 5, 10))))
        for run in (steady, follow):
            self.assertEqual(run, sorted(run, reverse=True))
        self.assertTrue(all(b > a for a, b in zip(steady, follow)))
        shaking = [self.shaking(f"follow/{t}") for t in (1.5, 2, 3, 5, 10)]
        self.assertEqual(shaking, sorted(shaking, reverse=True))

    def test_new_light_beats_passing_on_the_old(self):
        old = json.loads(gr.OUT.read_text(encoding="utf-8"))["runs"]
        for new, other in (("follow/2", "far/1/2"), ("short/0.5", "far/0.5/2"), ("short/0.3", "one/0.3/2")):
            a = old[other]["rows"][0]
            self.assertGreater(self.held[new], old[other]["held"]/self.own(a)+.1)

    def test_losses_do_not_add_up_from_jump_to_jump(self):
        self.assertAlmostEqual(self.held["walk/2"], self.held["follow/2"], delta=.02)
        kept = self.column("kept", "walk/random")
        self.assertAlmostEqual(kept[-1]/kept[0], 1, delta=.01)
        self.assertAlmostEqual(max(self.light("walk/random")), 4.8, delta=.01)

    def test_checks_agree(self):
        for name in ("fine", "wide", "step", "along"):
            self.assertAlmostEqual(self.held[f"check/{name}"], self.held["follow/2"], delta=.01, msg=name)
        # The edge of the narrow box soaks up some of the shaking while the step is under way.
        self.assertAlmostEqual(self.shaking("follow/2"), .2, delta=.01)
        self.assertAlmostEqual(self.shaking("check/wide"), .29, delta=.01)
        self.assertAlmostEqual(self.column("bare_energy", "walk/2")[3]/self.runs["walk/2"]["rest"], .3, delta=.01)


if __name__ == "__main__":
    unittest.main()
