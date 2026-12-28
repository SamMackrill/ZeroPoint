import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import drag as d


class DragTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(d.OUT.read_text(encoding="utf-8"))

    def test_the_light_an_atom_feels_and_how_it_changes(self):
        # `ahead` and `later` are how the light changes along x and with time, so a small step should tell the same
        s = d.Swarm(1., .5, many=6, waves=80, high=2., seed=3)
        w, kx, ky, a, start = d.light(1., 80, 2., np.random.default_rng([3, 100, 200]))
        phase = s.phase.astype(float)
        u = lambda x, t: np.cos(phase+x*kx-t*w)@a
        e = 1e-4
        np.testing.assert_allclose(s.u, u(0, 0), rtol=1e-4, atol=1e-5)
        np.testing.assert_allclose(s.ahead, (u(e, 0)-u(-e, 0))/2/e, rtol=1e-3, atol=1e-4)
        np.testing.assert_allclose(s.later, (u(0, e)-u(0, -e))/2/e, rtol=1e-3, atol=1e-4)

    def test_waves_are_as_strong_as_their_kind_says(self):
        # Strength squared for each octave goes up with the pitch as pitch^power, and the waves come from every side alike
        for power in d.POWERS:
            w, kx, ky, a, _ = d.light(power, 4000, 5., np.random.default_rng(1))
            np.testing.assert_allclose(a**2/w**power, (a**2/w**power)[0], rtol=1e-9)
            self.assertLess(abs((kx/w).mean())+abs((ky/w).mean()), .002)

    def test_the_aethers_light_is_as_strong_from_every_side_at_any_speed(self):
        way = np.linspace(0, 2*math.pi, 13)
        for v in (0., .3, .9):
            np.testing.assert_allclose(d.meets(1., v, way), 1)
        self.assertAlmostEqual(float(d.meets(0., .6, 0.)), 2)
        self.assertAlmostEqual(float(d.meets(0., .6, math.pi)), .5)
        self.assertEqual(float(d.meets(1., .6, math.pi, high=1.9)), 0)

    def test_the_sum(self):
        # With every wave let in, the aether's light has no brake, and a slow atom loses about BRAKE of its speed every T₀ in warm light
        for v in (.2, .7):
            self.assertAlmostEqual(d.rate(1., v, low=0, high=math.inf), 0, 7)
        self.assertAlmostEqual(d.rate(0., .05, low=0, high=math.inf)/-.05/d.BRAKE, 1, delta=.08)
        self.assertGreater(d.rate(2., .5), 0)
        self.assertLess(d.rate(1., .75, high=2.), 5*d.rate(1., .75))
        # The more short waves, the less brake is left. Next to the front, what is left out is high in the atom's own pitch, so the sum has to go far enough up.
        left = [-1000*d.rate(1., .6, high=h) for h in (5., 10., 20.)]
        for a, b in zip(left, (.325, .144, .069)):
            self.assertAlmostEqual(a, b, delta=.002)

    def test_an_atom_in_the_dark_goes_straight_on(self):
        s = d.Swarm(0., .6, many=3, waves=40)
        s.a, s.push, s.lift = 0*s.a, 0*s.push, 0*s.lift
        s.feel()
        s.advance(5)
        np.testing.assert_allclose(np.tanh(s.eta), .6)
        np.testing.assert_allclose(s.x, 3.)
        np.testing.assert_allclose(s.own, 4.)

    def test_a_swing_fades_and_keeps_its_own_time(self):
        s = d.Swarm(0., .6, many=1, waves=40, step=.01)
        s.a, s.push, s.lift, s.q = 0*s.a, 0*s.push, 0*s.lift, np.ones(1)
        s.feel()
        s.advance(1.25)                                      # one T₀ by the atom's own clock
        turn = math.sqrt(d.OWN**2-d.LOSS**2/4)
        self.assertAlmostEqual(s.q[0], math.exp(-d.LOSS/2)*(math.cos(turn)+d.LOSS/2/turn*math.sin(turn)), delta=.002)

    def test_warm_light_slows_a_swarm_and_the_aethers_does_not(self):
        end = {p: np.concatenate([d.Swarm(p, .6, many=100, waves=300, seed=k).advance(30).eta for k in range(4)]).mean() for p in (0., 1.)}
        self.assertLess(math.tanh(end[0.]), .52)
        self.assertGreater(math.tanh(end[1.]), .56)

    def test_every_number_is_packed_and_they_hold(self):
        d.check(self.data)

    def test_the_study_gives_the_numbers(self):
        text = (d.OUT.parents[1]/"drag.md").read_text(encoding="utf-8")
        each = lambda x: f"{1000*x:.2f}".replace("-", "−")
        for name, q in self.data["runs"].items():
            if name.startswith("brake"):
                self.assertIn(f"| {q[0]:.1%} | {each(q[1])} ± {each(2*q[2])} | {each(q[3])} |", text, name)

    def test_damaged_results_are_refused(self):
        def damage(change):
            q = copy.deepcopy(self.data)
            change(q)
            with self.assertRaises(ValueError):
                d.check(q)
        runs = lambda q: q["runs"]
        damage(lambda q: q.pop("sums"))
        damage(lambda q: runs(q).pop("race/1"))
        damage(lambda q: runs(q)["race/0"].pop())
        damage(lambda q: runs(q)["race/0"][3].__setitem__(0, 7.))
        damage(lambda q: runs(q)["race/0"][30].__setitem__(1, .6))
        damage(lambda q: runs(q)["race/2"][30].__setitem__(3, 1.2))
        damage(lambda q: runs(q)["rest/0"][-1].__setitem__(5, .3))
        damage(lambda q: runs(q)["rest/1"][-1].__setitem__(5, .1))
        damage(lambda q: runs(q)["brake/1/0.6"].__setitem__(1, -.004))
        damage(lambda q: runs(q)["brake/0/0.6"].__setitem__(3, -.004))
        damage(lambda q: runs(q)["brake/0/0.6"].__setitem__(2, float("nan")))
        damage(lambda q: runs(q).__setitem__("brake/cut/0.75", None))
        damage(lambda q: runs(q)["wide/20"].__setitem__(1, -.0007))
        damage(lambda q: q["sums"]["0"].__setitem__(40, .5))
        damage(lambda q: [r.__setitem__(4, 999.) for r in runs(q)["race/0"]])
        damage(lambda q: runs(q)["race/0"][30].__setitem__(4, 0.))
        damage(lambda q: [(r.__setitem__(2, r[1]), r.__setitem__(3, r[1])) for r in runs(q)["rest/1"]])
        damage(lambda q: runs(q)["race/1"][20].__setitem__(5, 50.))
        damage(lambda q: runs(q)["rest/1"][20].__setitem__(6, .5))
        damage(lambda q: (runs(q)["race/1"][32].__setitem__(1, .63), q["sums"]["1"].__setitem__(32, .63)))
        damage(lambda q: q["sums"].__setitem__("cut", []))
        for whole in (None, [], 3, "drag"):
            with self.assertRaises(ValueError):
                d.check(whole)


if __name__ == "__main__":
    unittest.main()
