import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import swap


class SwapTests(unittest.TestCase):
    def test_turns_add_up_and_a_whole_one_is_upside_down(self):
        half = swap.turn((0, 0, 1), math.pi)
        whole = swap.mul(half, half)
        np.testing.assert_allclose(whole, [-1, 0, 0, 0], atol=1e-12)
        np.testing.assert_allclose(swap.mul(whole, whole), [1, 0, 0, 0], atol=1e-12)
        # A quarter turn about y takes up to along x
        np.testing.assert_allclose(swap.way(swap.turn((0, 1, 0), math.pi/2)[None]), [[1, 0, 0]], atol=1e-12)

    def test_a_row_that_just_hangs_there(self):
        row = swap.Row()
        self.assertAlmostEqual(row.held(), .25, places=9)           # half a turn, spread evenly
        row.step(6000)
        self.assertLess(row.gap, 1e-9)
        t = swap.way(row.q)
        np.testing.assert_allclose((t[:-1]+t[1:]).sum(0)/2/row.MANY, [row.SPAN, 0, 0], atol=1e-6)
        np.testing.assert_allclose(np.linalg.norm(row.q, axis=1), 1, atol=1e-9)
        self.assertEqual(row.wave(), 1)

    def test_changing_places_is_the_same_as_one_whole_turn(self):
        free, swapped, turned = (swap.Row().move(*q).settle().held() for q in ((0, 0), (1, 0), (0, 1)))
        self.assertAlmostEqual(swapped, turned, places=5)
        self.assertGreater(swapped, free+.9)
        # Do both, or either of them twice, and the row comes free
        for both in ((1, 1), (2, 0), (0, 2)):
            row = swap.Row().move(*both).settle()
            self.assertAlmostEqual(row.held(), free, places=5)
            self.assertEqual(row.wave(), 1)
        self.assertEqual(swap.Row().move(-1).settle().wave(), -1)
        # Shaking alone never undoes one
        self.assertAlmostEqual(swap.Row().move(1).settle(seed=5, much=.4, kicks=20).held(), swapped, places=4)

    def test_the_sums_over_all_places(self):
        # exp(-a r)exp(-b s)/(r s d) added up over all places is 16 pi² / (a b (a+b))
        self.assertAlmostEqual(float(swap.piece(5., 2., 3., 0, 0, 0)), 16*math.pi**2/30, places=9)
        # Two electrons that don't notice each other, each in a hydrogen atom
        same, energy = swap.blocks(np.array([[1., 1., 0.]]), np.array([[1., 1., 0.]]), 1.)
        self.assertAlmostEqual(float(same[0, 0]), math.pi**2, places=9)
        self.assertAlmostEqual(float(energy[0, 0]/same[0, 0]), -1+5/8, places=9)
        # The best single wave for helium has a pull of 27/16, and gives -(27/16)² (Hylleraas's first step)
        k = 27/16
        same, energy = swap.blocks(np.array([[k, k, 0.]]), np.array([[k, k, 0.]]), 2.)
        self.assertAlmostEqual(float(energy[0, 0]/same[0, 0]), -k*k, places=9)
        self.assertAlmostEqual(swap.crowd(2, 2)/swap.HARTREE, -k*k, places=12)

    def test_helium_is_where_it_was_found(self):
        data = json.loads(swap.OUT.read_text(encoding="utf-8"))
        # Others got these with far more waves (Pekeris 1959): -2.903724, -2.175229 and -2.145974 hartree. Ours can only lie above them.
        for name, best, level in (("bottom", -2.9037244, 0), ("alike", -2.1752294, 0), ("opposite", -2.1459740, 1)):
            waves = np.array(data["waves"][name])[:, :3]
            energy = swap.levels(waves, -1 if name == "alike" else 1, 2)[0][level]
            self.assertGreater(energy, best-1e-7)
            self.assertLess(energy, best+1e-4)
        for z, found in data["levels"].items():
            for ours, read in zip(found, swap.READ["levels"][z]):
                self.assertLess(abs(ours/read-1), 1.2e-4)

    def test_two_with_spins_alike_are_never_in_the_same_place(self):
        data = json.loads(swap.OUT.read_text(encoding="utf-8"))
        waves = {name: np.array(q) for name, q in data["waves"].items()}
        w = waves["alike"]
        for r in (.3, 1., 4.):
            self.assertAlmostEqual(float(swap.wave(w[:, :3], w[:, 3], -1, r, r, 0.)), 0, places=12)
            self.assertAlmostEqual(float(swap.wave(w[:, :3], w[:, 3], -1, r, 1.2*r, .5*r)+swap.wave(w[:, :3], w[:, 3], -1, 1.2*r, r, .5*r)), 0, places=12)
        # How far apart they are on average, next to what others found (Accad, Pekeris and Schiff 1971)
        for name, far in (("bottom", 1.42207), ("alike", 4.44753), ("opposite", 5.26969)):
            w, sign = waves[name], -1 if name == "alike" else 1
            d = np.linspace(.05, 39.95, 400)
            p = np.array([swap.apart(w[:, :3], w[:, 3], sign, q) for q in d])
            self.assertAlmostEqual(p.sum()*.1, 1, delta=.002)
            self.assertAlmostEqual((p*d).sum()*.1/far, 1, delta=.006)

    def test_the_archive_is_whole_and_damage_is_noticed(self):
        data = json.loads(swap.OUT.read_text(encoding="utf-8"))
        swap.check(data)

        def spoil(*path):
            def change(d):
                *way, last, value = path
                for k in way:
                    d = d[k]
                d[last] = value
            return change
        changes = [spoil("moves", 1, 3, .3), spoil("moves", 2, 4, 1), spoil("moves", 0, 2, None), spoil("levels", "2", 0, 19.), spoil("levels", "3", [1.]), spoil("waves", "alike", 0, 3, 9.), spoil("waves", "bottom", 2, 0, -5.), spoil("gaps", "alike", 5, .1), spoil("gaps", "opposite", []), spoil("out", 4, 8.), spoil("set", "span", .5), lambda d: d.pop("out"), lambda d: d["moves"].pop(), lambda d: d["waves"]["opposite"][3].pop()]
        for change in changes:
            d = copy.deepcopy(data)
            change(d)
            with self.assertRaises(ValueError):
                swap.check(d)


if __name__ == "__main__":
    unittest.main()
