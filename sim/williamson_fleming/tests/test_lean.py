"""Many charges at once: how far the pairs lean round a nucleus, what a falling muon shows of it, and when a field tears them out."""
import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import lean as w


class EvenFieldTests(unittest.TestCase):
    def test_the_two_parts_make_up_what_heisenberg_and_euler_found(self):
        stiffer, driven = w.split()
        self.assertAlmostEqual(stiffer, -2/7, places=6)
        self.assertAlmostEqual(driven, 9/7, places=6)
        self.assertAlmostEqual(w.magnet(), 5, delta=.01)

    def test_a_field_tears_pairs_out_as_often_as_it_should(self):
        for f in (.7, 1.5, 3.):
            self.assertAlmostEqual(w.torn(f)/math.exp(-math.pi/f), 1, delta=2e-3)


class NucleusTests(unittest.TestCase):
    def test_a_nucleus_has_the_right_size_and_charge(self):
        z, _, radius = w.METALS["Pb"]
        pull = w.soft(z, radius)
        self.assertAlmostEqual(sum(pull.much), 1, places=12)
        self.assertAlmostEqual(math.sqrt(sum(k*3/5*a*a for a, k in zip(pull.wide, pull.much)))*w.FM, radius, delta=.02)
        self.assertAlmostEqual(float(pull(np.array([1.]))[0]), -z*w.ALPHA, places=9)

    def test_waves_are_followed_as_a_free_one_goes(self):
        # With nothing in the way, a wave with one unit of turning dies off as exp(-kr)(1+1/kr)
        r = np.geomspace(.01, 30, 500)
        energy = .3
        k = math.sqrt(1-energy**2)
        _, back = w.follow(r, lambda x: 0*x, np.array([[-1.]]), np.array([[energy+0j]]))
        self.assertTrue(np.allclose(back[0, :400, 0, 0].real, -(1+1/(k*r[:400]))*k/(1+energy), rtol=2e-3))

    def test_what_the_pairs_bring_in_they_leave_further_out(self):
        _, even, more = w.nucleus("Pb")
        grown = np.cumsum(more*w.weights(w.R))
        self.assertLess(abs(grown[-1]), .01*abs(grown.min()))
        self.assertAlmostEqual(grown.min(), -.0042, delta=2e-4)
        self.assertTrue(40 < w.R[grown.argmin()]*w.FM < 80)
        self.assertGreater(-even[0], 0)                          # the pairs in proportion pull an electron in

    def test_a_muon_sees_it_in_lead(self):
        point, wide, even, more = w.line("Pb", "5g9/2-4f7/2")
        # A table of 1977 has 429,344, -4, 2106 and -45, with a muon that weighed a bit more
        self.assertAlmostEqual(point, 429338.5, delta=1)
        self.assertAlmostEqual(wide, -4, delta=1)
        self.assertAlmostEqual(even, 2106, delta=2)
        self.assertAlmostEqual(more, -45, delta=2.5)

    def test_orbits_round_a_point_are_sommerfelds(self):
        point = w.balls(20, [1e-3/w.FM], [1.])
        e = w.bare(1, -1, 20)
        self.assertAlmostEqual(w.level(point, -1, e)[0]/e, 1, places=4)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_the_archive_passes_its_own_check(self):
        w.check(self.data)

    def test_the_heavy_metals_tell_the_two_apart(self):
        rows = [q for q in self.data["shares"] if q[0] > 60]
        plain, ours = (sum(((read-says(q))/off)**2 for q in rows for _, read, off, _ in [q]) for says in (lambda q: 1, lambda q: q[3]))
        self.assertGreater(plain, 35)
        self.assertLess(ours, 15)
        self.assertAlmostEqual(self.data["heavy"][0], .984, delta=.001)

    def test_it_grows_about_with_the_cube_of_the_protons(self):
        most = {int(z): -min(q[1]) for z, q in self.data["clouds"].items()}
        for z in (20, 40, 82):
            self.assertAlmostEqual(most[z]/most[1]/z**3, 1, delta=.08)

    def test_uranium_is_as_others_found_it(self):
        for ours, theirs in zip(self.data["uranium"][1:], (198.51, -93.58, 4.97)):
            self.assertAlmostEqual(ours, theirs, delta=.06)

    def test_the_innermost_place_meets_the_sea_at_170(self):
        self.assertAlmostEqual(self.data["meets"], 170, delta=1)

    def test_damaged_archives_are_turned_away(self):
        def spoil(change):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                w.check(data)
        spoil(lambda d: d.pop("dive"))
        spoil(lambda d: d["clouds"].pop("82"))
        spoil(lambda d: d["clouds"]["82"][1].__setitem__(-1, .01))
        spoil(lambda d: d["lines"][9].__setitem__(5, 43.))
        spoil(lambda d: d["shares"][3].__setitem__(1, .9))
        spoil(lambda d: d["heavy"].__setitem__(0, .98))
        spoil(lambda d: d["dive"][5].__setitem__(1, float("nan")))
        spoil(lambda d: d["set"].__setitem__("alpha", 1/67))
        spoil(lambda d: d["torn"][2].__setitem__(1, .2))


if __name__ == "__main__":
    unittest.main()
