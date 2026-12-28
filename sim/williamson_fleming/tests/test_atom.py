import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import atom


class SolverTest(unittest.TestCase):
    def test_the_waves_lie_across_their_own_direction(self):
        w = atom.Waves(atom.Case(finest=8.))
        for k in range(2):
            self.assertLess(abs((w.across[k]*w.kay).sum(0)).max(), 1e-12)
            self.assertLess(abs((w.across[k]**2).sum(0)-1).max(), 1e-12)
        self.assertLess(abs((w.across[0]*w.across[1]).sum(0)).max(), 1e-12)

    def test_the_inertia_comes_near_that_of_open_space(self):
        # Without the pairs' own share, and with room all round, it is 1/(6 pi^1.5 width)
        w = atom.Waves(atom.Case(box=8., finest=20.))
        bare = 4/3*(w.shape**2/w.k**2).sum()/w.room
        self.assertAlmostEqual(bare/(1/(6*math.pi**1.5*.12)), 1, delta=.09)          # the box leaves out the longest waves
        self.assertGreater(w.inertia, bare)

    def test_the_nucleus_pulls_as_it_should(self):
        c = atom.Case()
        r = np.array([1., 1.5])
        np.testing.assert_allclose(atom.hold(c, r)*r**3*4*math.pi, c.nucleus, rtol=1e-5)
        inside = c.nucleus/(4*math.pi*6*math.sqrt(math.pi)*c.width**3)
        self.assertAlmostEqual(float(atom.hold(c, np.zeros(1))[0]), inside, places=9)
        below, above = atom.hold(c, np.array([.0047999, .0048001]))              # where one formula takes over from the other
        self.assertAlmostEqual(below/above, 1, places=5)

    def test_jumps_keep_the_energy(self):
        r = np.linspace(0, 3, 30001)
        for stray in (False, True):
            c = atom.Case(quantum=.002, time=8., rest=2., loss=0., atoms=3, stray=stray, finest=12.)
            w, energy = atom.Waves(c), []
            middle = (r[1:]+r[:-1])/2
            depth = np.concatenate([[0], np.cumsum(atom.hold(c, middle)*middle)*1e-4])
            q = atom.run(c, watch=lambda t, x, P, Q: energy.append((abs(P)**2+abs(Q)**2).sum((0, 1))/w.room+np.interp(np.sqrt((x**2).sum(0)), r, depth)))
            energy = np.array(energy)
            self.assertLess(abs(energy-energy[0]).max(), 2e-4)                   # the electron's own share is about .009
            self.assertEqual(q["rough"], 0)

    def test_quantum_mechanics_of_a_spring_is_right(self):
        c, inertia = atom.Case(spring=.54, quantum=.001), .23
        size = c.quantum/math.sqrt(c.spring*inertia)
        q = atom.ground_state(c, inertia)
        self.assertAlmostEqual(q["square"]/(1.5*size), 1, places=3)
        self.assertAlmostEqual(q["mean"]/(2*math.sqrt(size/math.pi)), 1, places=3)
        self.assertAlmostEqual(sum(q["spread"]), 1, places=9)

    def test_the_first_steps_of_a_recorded_run_come_out_again(self):
        data = json.loads(atom.OUT.read_text(encoding="utf-8"))
        c = atom.cases()["fall"]
        path = atom.run(atom.replace(c, time=6., rest=1.))["path"]
        self.assertEqual(len(path), 31)
        np.testing.assert_allclose(path, data["track"][:31], atol=1e-3)

    def test_the_answer_for_a_spring_settles_as_the_jumps_come_more_often(self):
        c = atom.cases()["spring"]
        usual, often = (atom.on_a_spring(atom.replace(c, wait=t)) for t in (.02, .01))
        self.assertAlmostEqual(often/usual, 1, delta=.002)

    def test_shaken_slowly_its_inertia_is_that_of_a_slow_push(self):
        # Far below the slowest wave in the box, its inertia is that of a slow push.
        c = atom.Case(nucleus=1e-4, loss=0.)
        self.assertAlmostEqual(atom.heavier(c)[1], 1, delta=2e-3)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(atom.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        atom.check(self.data)

    def test_a_damaged_archive_is_refused(self):
        def lose(d): d["runs"].pop("any/check/box/7")
        def other(d): d["ours"]["short"] = 1.
        def swap(d): d["quantum"].reverse()
        def nothing(d): d["runs"]["pull/light/0.002"]["mean"] = None
        def up(d): d["falls"][""][-1][1] = .5
        def cut(d): d["falls"]["any"].pop()
        def stops(d): d["free"]["pull"] = d["free"]["any"]
        def spring(d): d["springs"][0][0] *= 1.2
        def lost(d): d["track"][40][1] += .1
        def light(d): d["heavier"][1] = .9
        def few(d): d["free"]["any"].reverse()
        def exact(d): d["spring"].pop()
        for harm in (lose, other, swap, nothing, up, cut, stops, spring, lost, light, few, exact):
            data = copy.deepcopy(self.data)
            harm(data)
            with self.subTest(harm.__name__), self.assertRaises(ValueError):
                atom.check(data)


if __name__ == "__main__":
    unittest.main()
