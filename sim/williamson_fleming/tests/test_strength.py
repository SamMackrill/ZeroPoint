"""How strong a charge is: one pair in a field, all of them together, and what instruments read."""
import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import strength as w


class PairTests(unittest.TestCase):
    def test_a_pair_strays_as_far_as_the_loop_is_wide(self):
        for p in (0., .7, 3., 20.):
            e = math.hypot(1, p)
            self.assertTrue(np.allclose(w.reach([0, 0, p]), [1/(2*e)**2, 1/(2*e)**2, 1/(2*e*e)**2], rtol=1e-9))
        self.assertAlmostEqual(math.sqrt(w.reach([0, 0, 0])[0])*w.PM, .1931, places=4)

    def test_it_doesnt_matter_which_way_the_wave_goes(self):
        self.assertAlmostEqual(w.reach([1, 2, 3]).sum(), w.reach([0, 0, math.sqrt(14)]).sum(), places=12)

    def test_a_field_that_comes_on_slowly_moves_it_and_a_jerk_shakes_it(self):
        gentle, sudden = (np.array(w.switch(slow=slow)) for slow in (4*math.pi, 0.))
        self.assertAlmostEqual(gentle[-1, 2]/.002, 1/4, delta=.005)
        self.assertAlmostEqual(sudden[:, 2].max()/.002, 1/2, delta=.005)
        self.assertGreater(sudden[:, 2].min()/.002, -.01)


class TogetherTests(unittest.TestCase):
    def test_adding_up_all_pairs_gives_the_known_function(self):
        for d in (1., .2, .01):
            self.assertAlmostEqual(w.added(d), float(w.total(d)), places=6)

    def test_a_charge_in_a_small_space_moves_as_much_as_the_pairs_say(self):
        for _, counted, pairs in w.box(9):
            self.assertAlmostEqual(counted/pairs, 1, places=5)

    def test_what_comes_out_tells_how_far_a_field_pulls(self):
        # How often a pair of electrons comes out, next to how often it would if it weighed nothing. Summed over the energy it is the same as adding up all pairs.
        for d in (1., .1, 1e-3, w.PLANCK):
            u = np.linspace(0, math.asinh(1/d), 100001)
            energy = 2*np.cosh(u)
            often = np.sqrt(1-4/energy**2)*(1+2/energy**2)*np.tanh(u)
            self.assertAlmostEqual(2/(3*math.pi)*float(((often[1:]+often[:-1])/2).sum()*(u[1]-u[0])), float(w.total(d)), places=5)

    def test_a_fine_scan_keeps_its_peak(self):
        # Hundreds of readings go over the note at 1.02 GeV, closer together than one part in a thousand
        rows, x, _, _, _ = w.counted()
        energies = rows[rows[:, 0] <= w.LAST, 0]
        self.assertTrue(all(q[-1] <= q[0]*1.001 for q in np.split(energies, w.bunches(energies))))
        near = rows[(rows[:, 0] > 1.015) & (rows[:, 0] < 1.025)]
        a, b = (2*w.MEV/1e3/e for e in (1., 1.04))
        self.assertGreater(near[:, 1].max(), 20)
        self.assertGreater(w.heavier(b)-w.heavier(a), .06)

    def test_finer_pairs_and_more_kinds_make_it_weaker(self):
        for name in w.SETS:
            sums = [w.kinds(d, name) for d in w.LENGTHS]
            self.assertTrue(all(b > a-1e-12 for a, b in zip(sums, sums[1:])))
        electrons, light, heavy, both = (w.kinds(w.PLANCK, name) for name in ("electrons", "light", "all", "both"))
        self.assertTrue(10.8 < electrons < 11 and 29.7 < light < 30 and 66 < heavy < 68 and 112 < both < 115 < 1/w.ALPHA)

    def test_the_heavy_family_is_the_light_one_1836_times_as_heavy(self):
        d = 1e-9
        self.assertAlmostEqual(w.kinds(d, "both")-w.kinds(d, "all"), w.kinds(d*w.PROTON, "all")-w.kinds(d*w.PROTON, "electrons"), places=9)
        # So far away that only light pairs matter, there is nothing of it
        self.assertAlmostEqual(w.kinds(1e-3, "both"), w.kinds(1e-3, "all"), places=3)


class ReadingTests(unittest.TestCase):
    def test_every_reading_is_there(self):
        rows, _, rate, grown, level = w.counted()
        self.assertEqual(rows.shape, (1400, 3))
        self.assertTrue((rows > 0).all() and (np.diff(rows[:, 0]) >= 0).all())
        self.assertTrue(rows[0, 0] == .3 and rows[-1, 0] == 188.7)
        self.assertTrue((rate >= 0).all() and (np.diff(grown) >= 0).all())
        self.assertAlmostEqual(level, 3.9, delta=.05)

    def test_only_all_pairs_together_fit(self):
        falls, looks = w.expected()
        off = np.array([[abs(v-r[-2])/r[-1] for v in q] for name, got in (("falls", falls), ("looks", looks)) for q, r in zip(got, w.READ[name])])
        self.assertEqual((off <= 2).sum(0).tolist(), [0, 1, 5])
        self.assertLess(off[:, 2].max(), 1)

    def test_a_soft_hit_finds_the_usual_strength(self):
        for name in w.WAYS:
            self.assertAlmostEqual(w.closer(.001, name), 1/w.ALPHA, places=5)

    def test_atoms(self):
        levels = w.atoms()
        self.assertAlmostEqual(levels["muon"], 205.0074, places=3)
        self.assertAlmostEqual(levels["hydrogen"], 26.84, places=1)
        # What is left comes from the size of the proton: 5.2275 meV for each fm², with a radius of .84 fm
        self.assertAlmostEqual(levels["muon"]+w.READ["twice"]-w.READ["muon"], 5.2275*.8409**2, delta=.7)

    def test_a_full_aether_keeps_the_electron_light(self):
        self.assertGreater(w.own(w.PLANCK, False), 1e19)
        self.assertAlmostEqual(w.own(w.PLANCK), .12, places=2)
        self.assertAlmostEqual(w.own(.0101), w.own(.0099), places=4)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_it_is_whole(self):
        w.check(self.data)

    def test_a_run_made_again_comes_out_the_same(self):
        def numbers(q):
            return [q] if isinstance(q, (int, float)) else [v for k in (q.values() if isinstance(q, dict) else q) if not isinstance(k, str) for v in numbers(k)]
        again = json.loads(json.dumps(w.make()))
        w.check(again)
        self.assertTrue(np.allclose(numbers(again), numbers(self.data), rtol=2e-3, atol=2e-6))

    def test_damage_is_noticed(self):
        for change in (
                lambda d: d.pop("near"),
                lambda d: d["set"].update(planck=1e-20),
                lambda d: d["rates"].pop(),
                lambda d: d["rates"][700].__setitem__(1, 9.),
                lambda d: d["heavy"].__setitem__(200, 9.),
                lambda d: d.update(level=math.nan),
                lambda d: d["pairs"][2].__setitem__(1, .2),
                lambda d: d["sudden"].pop(),
                lambda d: d["gentle"][-1].__setitem__(2, .5),
                lambda d: d["added"][1].__setitem__(1, .4),
                lambda d: d["box"][0][1][1].__setitem__(1, .2),
                lambda d: d["box"][2].__setitem__(2, math.nan),
                lambda d: d["lengths"].__setitem__(-1, 5e-13),
                lambda d: d["own"][-1].__setitem__(0, 5e-13),
                lambda d: d["sums"].pop("both"),
                lambda d: d["sums"]["all"].__setitem__(50, 1.),
                lambda d: d["ends"].update(all=137.),
                lambda d: d["near"][40].__setitem__(3, None),
                lambda d: d["falls"][0].__setitem__(2, .3),
                lambda d: d["looks"].pop(),
                lambda d: d["looks"][1].__setitem__(0, math.nan),
                lambda d: d["atoms"].update(muon=202.),
                lambda d: d["own"][3].__setitem__(1, math.inf),
                lambda d: d.update(last=None)):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                w.check(data)


if __name__ == "__main__":
    unittest.main()
