import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import kinds
from sim.williamson_fleming.kinds import SPOT, ball, charges, ends, energy, forces


class TwoPairsTest(unittest.TestCase):
    def test_the_kinds_are_flemings(self):
        # Matter end first: an electron is matter and negative, and a proton is matter and positive
        self.assertEqual(charges(-1), ((-1, 1), (1, -1)))
        self.assertEqual(charges(1), ((1, -1), (1, -1)))

    def test_one_of_each_kind_do_not_feel_each_other(self):
        dice = np.random.default_rng(1)
        for _ in range(20):
            a, b, c, d = dice.uniform(-1.5, 1.5, 4)
            electric, matter, push = forces(ends(a, b), ends(c, d, (dice.uniform(1, 5), .3, -.2)), (-1, 1))
            np.testing.assert_allclose(electric+matter, 0, atol=1e-12)
            self.assertGreater(push, 0)

    def test_two_of_a_kind_feel_both_forces_alike(self):
        for kind in (-1, 1):
            electric, matter, _ = forces(ends(.3, .2), ends(1.2, -.4, (2., 0., 0.)), (kind, kind))
            np.testing.assert_allclose(electric, matter, atol=1e-12)

    def test_the_push_reaches_as_gravity_does_and_the_whole_force_does_not(self):
        at = lambda d: forces(ends(.3, .2), ends(1.2, -.4, (d, 0., 0.)), (-1, -1))
        near, far = at(20.), at(40.)
        self.assertAlmostEqual(near[2]/far[2], 4, delta=.02)
        self.assertAlmostEqual(np.linalg.norm(near[0]+near[1])/np.linalg.norm(far[0]+far[1]), 16, delta=.1)


class LatticeTest(unittest.TestCase):
    def test_splitting_the_sum_elsewhere_changes_nothing(self):
        k = np.array([[.3, -.7, 1.9], [math.pi, 0, 0], [.05, .02, -.01]])
        np.testing.assert_allclose(kinds.ewald(k, 5, 1.9), kinds.ewald(k, 4, 2.4), atol=1e-4)

    def test_it_is_the_plain_sum(self):
        # Waves that turn over from place to place add up without help
        g = np.arange(-24, 25)
        r = np.array(np.meshgrid(g, g, g, indexing="ij")).reshape(3, -1).T
        d = np.sqrt((r**2).sum(1))
        r, d = r[(d > 0)], d[(d > 0)]
        fade = np.exp(-(d/12)**2)*(-1.)**r[:, 0]/d**3
        plain = (fade[:, None, None]*(np.eye(3)-3*r[:, :, None]*r[:, None, :]/d[:, None, None]**2)).sum(0)
        np.testing.assert_allclose(kinds.ewald(np.array([[math.pi, 0, 0]]))[0], plain, atol=.08)

    def test_nothing_runs_away(self):
        for matter in kinds.MATTER:
            self.assertGreater(np.linalg.eigvalsh(kinds.holds(kinds.EASE, matter, 16)).min(), .5)


class SeaTest(unittest.TestCase):
    def test_a_body_takes_as_many_of_one_kind_as_of_the_other(self):
        b = ball()
        self.assertEqual(len(b), 32)
        self.assertEqual(((-1.)**b.sum(1)).sum(), 0)

    def test_adding_up_waves_and_adding_up_pairs_agree(self):
        for matter in (0., .6):
            waves = energy(.08, matter, SPOT, range(1, 4), 6)
            pairs = kinds.mixed(.08, matter, range(1, 4), 6, take_turns=True).sum(1)
            np.testing.assert_allclose(waves, pairs, rtol=1e-6)

    def test_two_pairs_alone(self):
        # Far apart it is London's force: −¾ of a quantum times ease²/d⁶
        self.assertAlmostEqual(kinds.alone(.08, 10.)/(-.75*.08**2/1e6), 1, places=4)
        # In a sea of pairs that hardly lean, two missing ones are held together as two lone ones are
        thin = energy(.001, 0., SPOT, (3,), 24)[0]
        self.assertAlmostEqual(thin/kinds.alone(.001, 3.), 1, delta=.02)

    def test_with_both_forces_as_strong_each_kind_only_feels_its_own(self):
        e = energy(.08, 1., SPOT, range(1, 5), 16)
        np.testing.assert_allclose(e[[0, 2]], 0, atol=1e-12)
        self.assertLess(e[1], 0)
        rough = kinds.mixed(.08, 1., (1, 2), 6, seed=3)
        np.testing.assert_allclose(rough[:, 1], 0, atol=1e-12)
        self.assertLess(rough[0, 0], 0)

    def test_the_hold_goes_down_as_one_over_the_sixth_power(self):
        for matter in (0., 1.):
            e = energy(.02, matter, SPOT, (6, 8), 48)
            self.assertAlmostEqual(kinds.power((6, 8), e)[0], 6, delta=.15)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(kinds.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        kinds.check(self.data)

    def test_damage_is_found(self):
        for change in (lambda d: d["balls"].pop("0.5"), lambda d: d["balls"]["1.0"].pop(), lambda d: d["balls"]["1.0"].__setitem__(5, .1), lambda d: d["balls"].update({"0.0": [-.1/a for a in kinds.APART]}), lambda d: d["ease"]["0.02"].__setitem__(0, math.nan),
                       lambda d: d["ours"].update(ease=.1), lambda d: d["spots"]["1.0"].__setitem__(2, -.001), lambda d: d["mixed"]["1"][0].__setitem__(1, -.02), lambda d: d["mixed"].clear(), lambda d: d["mixed"].pop("2"), lambda d: d["mixed"]["1"].__setitem__(0, -.1), lambda d: d["box"]["48"].__setitem__(1, -.1), lambda d: d.pop("box")):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                kinds.check(data)

    def test_the_study_gives_the_numbers(self):
        text = (kinds.OUT.parents[1]/"kinds.md").read_text(encoding="utf-8")
        for m, e in self.data["balls"].items():
            self.assertIn(f"{e[4]/e[12]:.0f} times", text, m)


if __name__ == "__main__":
    unittest.main()
