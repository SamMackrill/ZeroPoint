import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import atom


class SolverTest(unittest.TestCase):
    def test_the_inertia_is_that_of_open_space(self):
        # Without the pairs' own share it is 1/(6 pi^1.5 width)
        k, w, g = atom.waves(.12)
        self.assertAlmostEqual((g/k**2).sum()*6*math.pi**1.5*.12, 1, places=6)
        self.assertGreater(atom.inertia(), (g/k**2).sum())

    def test_what_is_left_of_a_jump_is_found_closely(self):
        _, w, g = atom.waves(.12)
        z, c = atom.echo()
        self.assertTrue((z.real > 0).all())
        for t in (0., .013, .3, 2.7, 20.):
            self.assertAlmostEqual(float((c*np.exp(-z*t)).sum().real), float((g*np.cos(w*t)).sum()), delta=2e-4*g.sum())
        # Those the browser has are one of each pair
        half = np.array(atom.swings())
        self.assertAlmostEqual(2*half[:, 2].sum(), g.sum(), delta=1e-4*g.sum())

    def test_the_random_light_is_as_strong_as_it_should_be_every_way(self):
        c = atom.Case(quantum=.002, atoms=600)
        light = atom.Light(c, np.random.default_rng(3))
        pull, slope = light.next(np.zeros((3, c.atoms)))
        k, w, g = atom.waves(c.width)
        np.testing.assert_allclose((pull**2).mean(1), (g*w).sum()*c.quantum/2, rtol=.2)
        self.assertLess(abs(slope[0, 0]+slope[1, 1]+slope[2, 2]).max(), 1e-9)       # waves pull across the way they go
        move = 1e-5*np.random.default_rng(4).standard_normal((3, c.atoms))
        light.on = np.ones_like(light.on)
        np.testing.assert_allclose(light.next(move)[0]-pull, np.einsum("abe,be->ae", slope, move), atol=1e-7)

    def test_the_nucleus_pulls_as_it_should(self):
        c = atom.Case()
        r = np.array([1., 1.5])
        np.testing.assert_allclose(atom.hold(c, r)*r**3*4*math.pi, c.nucleus, rtol=1e-5)
        inside = c.nucleus/(4*math.pi*6*math.sqrt(math.pi)*c.width**3)
        self.assertAlmostEqual(float(atom.hold(c, np.zeros(1))[0]), inside, places=9)
        below, above = atom.hold(c, np.array([.0047999, .0048001]))              # where one formula takes over from the other
        self.assertAlmostEqual(below/above, 1, places=5)

    def test_a_pushed_electron_keeps_going_at_the_speed_it_was_given(self):
        path = np.array(atom.run(atom.Case(nucleus=0., throw=.2, atoms=1, time=30., rest=29.))["drift"])
        speed = np.diff(path[:, 1])/np.diff(path[:, 0])
        np.testing.assert_allclose(speed[path[1:, 0] > 8], .2, rtol=5e-3)

    def test_an_electron_on_a_spring_does_what_quantum_mechanics_says(self):
        c = atom.Case(spring=2., quantum=.0002, even=True, time=80., rest=20.)
        q = atom.run(c)
        exact = 1.5*atom.natural(c)**2*atom.light_adds(c)**2
        self.assertLess(abs(q["square"]/exact-1), max(.03, 3*q["wobble"]/exact))
        self.assertEqual(q["rough"], 0)

    def test_quantum_mechanics_of_a_spring_is_right(self):
        c = atom.Case(spring=.54, quantum=.001)
        q, size = atom.ground_state(c), atom.natural(c)
        self.assertAlmostEqual(q["square"]/(1.5*size**2), 1, places=3)
        self.assertAlmostEqual(q["mean"]/(2*size/math.sqrt(math.pi)), 1, places=3)
        self.assertAlmostEqual(sum(q["spread"]), 1, places=9)

    def test_light_adds_little_to_a_very_weak_spring(self):
        # The electron then swings so slowly that it sheds next to no light.
        weak, usual = (atom.light_adds(atom.Case(nucleus=z)) for z in (1e-5, .125))
        self.assertLess(abs(weak-1), abs(usual-1))

    def test_the_first_steps_of_a_recorded_run_come_out_again(self):
        data = json.loads(atom.OUT.read_text(encoding="utf-8"))
        path = atom.run(atom.replace(atom.cases()["fall"], time=16., rest=1.))["path"]
        self.assertEqual(len(path), 81)
        np.testing.assert_allclose(path, data["track"][:81], atol=1e-3)

    def test_a_run_with_an_unsolved_jump_is_refused(self):
        with self.assertRaisesRegex(ValueError, "never solved"):
            atom.pack({"light/0.00005": dict(rough=1)})

    def test_its_own_trail_only_matters_once_it_has_moved(self):
        c = atom.Case(own=True)
        trail, rng = atom.Trail(c), np.random.default_rng(1)
        for _ in range(5):
            trail.jumped(np.zeros((3, 4)), rng.standard_normal((3, 4)))
        self.assertLess(abs(trail.pull(np.zeros((3, 4)))).max(), 1e-6)
        # From straight ahead and from the side it is what the sum over waves gives
        k, w, g = atom.waves(c.width, 40000)
        for way, share in (([.3, 0, 0], lambda x: 3*(np.sin(x)/x-np.cos(x))/x**2), ([0, .3, 0], lambda x: 1.5*(np.sin(x)/x-(np.sin(x)/x-np.cos(x))/x**2))):
            trail.jumps = [(np.zeros((3, 1)), np.array([[1.], [0], [0]]))]
            self.assertAlmostEqual(float(trail.pull(np.array(way)[:, None])[0, 0]), -float((g*(share(.3*k)-1)*np.cos(w*c.wait)).sum()), delta=2e-3*g.sum())


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(atom.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        atom.check(self.data)

    def test_a_damaged_archive_is_refused(self):
        def lose(d): d["runs"].pop("width/0.18")
        def other(d): d["ours"]["width"] = .1
        def nothing(d): d["runs"]["light/0.0002"]["mean"] = None
        def wide(d): d["runs"]["light/0.00002"]["mean"] *= 1.1
        def fewer(d): d["runs"]["later"]["atoms"] = 3
        def up(d): d["falls"][""][-1][1] = .5
        def cut(d): d["falls"]["any"].pop()
        def stops(d): d["free"]["pull"] = d["free"]["any"]
        def spring(d): d["springs"][0][1] *= 1.2
        def lost(d): d["track"][40][1] += .1
        def few(d): d["free"]["any"].reverse()
        def adds(d): d["adds"].pop()
        def echo(d): d["echo"][0][0] = -1.
        for harm in (lose, other, nothing, wide, fewer, up, cut, stops, spring, lost, few, adds, echo):
            data = copy.deepcopy(self.data)
            harm(data)
            with self.subTest(harm.__name__), self.assertRaises(ValueError):
                atom.check(data)


if __name__ == "__main__":
    unittest.main()
