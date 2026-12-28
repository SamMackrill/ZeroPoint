import copy
from dataclasses import replace
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import spin as s


class SpinTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(s.OUT.read_text(encoding="utf-8"))

    def test_the_light_gives_at_each_pitch_what_a_pair_gives_off_there(self):
        # The spectrum of the push is ℏ times the drag for the aether's light, and 2kT/w times the drag for warm light
        n = 2**14
        for c in (s.Case(), s.Case(light="warm"), s.Case(near=4.), s.Case(near=4., back=False), s.Case(charge=2.)):
            push = s.light(c, np.random.default_rng(1), 64, n)
            w = np.fft.rfftfreq(n, c.step)*2*math.pi
            power = (np.abs(np.fft.rfft(push.astype(float), axis=0))**2).mean((1, 2))*c.step/n
            for low, high in ((1, 3), (5, 8), (12, 20), (30, 45)):
                some = (w > low)&(w < high)
                want = s.drag(c, w[some], c.back)*(2*s.WARM/w[some] if c.light == "warm" else 1)
                self.assertAlmostEqual(power[some].mean()/want.mean(), 1, delta=.05)

    def test_a_pair_left_alone_keeps_its_spin_and_goes_round_as_it_should(self):
        c = replace(s.Case(), light="dark", charge=0., start=2., time=10., weight=.5)
        np.testing.assert_allclose(np.linalg.norm(s.batch(c, 0, 5), axis=2), 2, rtol=1e-6)

    def test_a_pair_in_the_dark_slows_as_its_drag_says(self):
        c = replace(s.Case(), light="dark", start=2., time=80.)
        got = np.linalg.norm(s.batch(c, 0, 3), axis=2)
        np.testing.assert_allclose(got, np.array(s.fading(c))[:, None]*np.ones(3), rtol=2e-3)

    def test_a_pair_that_has_all_but_stopped_is_no_trouble(self):
        # With this much drag its spin gets so small that its square is nothing to a computer
        c = replace(s.Case(), light="dark", near=4., charge=2., weight=.5, share=.1, time=160.)
        for start in (0., 3.):
            got = s.batch(replace(c, start=start), 0, 2)
            self.assertTrue(np.isfinite(got).all())
            self.assertLess(np.abs(got[-1]).max(), 1e-6)

    def test_a_spin_that_never_changes_is_not_said_to_be_forgotten_at_once(self):
        self.assertIsNone(s.run(s.Case(light="dark", charge=0, start=2, time=10, many=128))["keeps"])

    def test_how_often_each_spin_should_come_up(self):
        edges = np.linspace(0, 20, 2001)
        for flat, mean, square in ((False, 1, 1.5), (True, .5, .5)):
            each = np.array([s.often(a, b, flat) for a, b in zip(edges, edges[1:])])
            middle = (edges[1:]+edges[:-1])/2
            self.assertAlmostEqual(each.sum(), 1, 6)
            self.assertAlmostEqual((each*middle).sum(), mean, 3)
            self.assertAlmostEqual((each*middle**2).sum(), square, 3)

    def test_the_sum_does_not_care_what_a_pair_is_like_in_the_aethers_light(self):
        for c in (s.Case(), s.Case(weight=2), s.Case(charge=.5), s.Case(near=4.), s.Case(start=3.)):
            self.assertEqual(s.should(c), 1)
        self.assertAlmostEqual(s.should(s.Case(light="warm")), 1)
        self.assertAlmostEqual(s.should(s.Case(light="warm", weight=4.)), 2)
        self.assertIsNone(s.should(s.Case(near=4., back=False)))

    def test_a_short_run_settles_whichever_way_it_starts(self):
        # More charge makes it quick
        for start in (0., 3.):
            q = s.run(s.Case(charge=2., start=start, time=160., many=128))
            self.assertAlmostEqual(q["spin"], 1, delta=.12)
            self.assertAlmostEqual(q["line"], .5, delta=.08)

    def test_every_number_is_packed_and_they_hold(self):
        s.check(self.data)

    def test_the_study_gives_the_numbers(self):
        text = (s.OUT.parents[1]/"spin.md").read_text(encoding="utf-8")
        for name, q in self.data["runs"].items():
            if not name.startswith("check") and name != "dark":
                self.assertIn(f"| {q['spin']:.2f} ± {2*q['sure']:.2f} |", text, name)

    def test_damaged_results_are_refused(self):
        def damage(change):
            q = copy.deepcopy(self.data)
            change(q)
            with self.assertRaises(ValueError):
                s.check(q)
        run = lambda q, k="usual": q["runs"][k]
        damage(lambda q: q.pop("sums"))
        damage(lambda q: q["runs"].pop("near"))
        damage(lambda q: run(q).pop("line"))
        damage(lambda q: run(q)["course"].pop())
        damage(lambda q: run(q)["share"].__setitem__(5, float("nan")))
        damage(lambda q: run(q).__setitem__("spin", .9))
        damage(lambda q: run(q).__setitem__("square", 2.))
        damage(lambda q: run(q).__setitem__("line", .7))
        damage(lambda q: run(q).__setitem__("sure", 0.))
        damage(lambda q: run(q).__setitem__("keeps", 0.))
        damage(lambda q: run(q).__setitem__("keeps", 99999.))
        damage(lambda q: run(q).__setitem__("keeps", None))
        damage(lambda q: q["runs"].__setitem__("start", copy.deepcopy(run(q))))
        damage(lambda q: run(q, "warm/1").__setitem__("square", 3.9))
        damage(lambda q: run(q, "near/takes").__setitem__("sure", -2))
        damage(lambda q: (run(q)["share"].__setitem__(5, .2), run(q)["share"].__setitem__(6, 0.)))
        damage(lambda q: run(q, "dark")["course"].__setitem__(80, 1.))
        damage(lambda q: run(q, "near/takes").__setitem__("spin", 1.))
        damage(lambda q: q["sums"].__setitem__("warm/2", 1.))
        damage(lambda q: q["sums"].__setitem__("dark", 1.))
        for whole in (None, [], 3, "spin"):
            with self.assertRaises(ValueError):
                s.check(whole)


if __name__ == "__main__":
    unittest.main()
