import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import current as c


class CurrentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(c.OUT.read_text(encoding="utf-8"))

    def test_the_push_of_a_row_is_that_of_its_charges(self):
        self.assertAlmostEqual(float(c.bessel(0, 1.)), .4210244, places=6)
        self.assertAlmostEqual(float(c.bessel(1, 1.)), .6019072, places=6)
        length, xs = 20, c.row("random", 20, 4)
        for b in (.5, 2.):
            for beam in (False, True):
                ex, ey = c.push_of_row(xs, length, b, 1024, beam)
                for k in (0, 300, 777):
                    x = k/1024*length
                    # Many copies of the row, and evenly spread charge of the other sign over the same stretch
                    d = np.concatenate([(x-xs+length/2) % length-length/2+m*length for m in range(-60, 61)])
                    r3, half = (d*d+b*b)**1.5, 60.5*length
                    self.assertAlmostEqual(ex[k], np.sum(d/r3), delta=2e-3)
                    self.assertAlmostEqual(ey[k], np.sum(b/r3)-(0 if beam else 2*half/(b*math.hypot(half, b))), delta=2e-3)

    def test_a_pair_follows_a_slow_charge_and_not_a_quick_one(self):
        for pull, low, high in ((8., 165, 185), (.25, 0, 60)):
            q = c.passing(pull, far=60.)
            turned = math.degrees(np.interp(6, q[:, 0], q[:, 1]))
            self.assertTrue(low < turned < high, turned)

    def test_the_sign_of_the_charges_changes_nothing(self):
        a, b = c.passing(1., far=30.), c.passing(1., -1, far=30.)
        np.testing.assert_allclose(a, b, atol=1e-6)
        self.assertAlmostEqual(c.beside("random", "wire", 1., many=60, length=40)[0], c.beside("random", "wire", 1., sign=-1, many=60, length=40)[0], delta=.01)
        for spin in (.5, 2.):
            np.testing.assert_allclose(c.sweep(spin, phases=60, rows=2), c.sweep(spin, -1, phases=60, rows=2), atol=1e-6)

    def test_pairs_that_spin_the_other_way_sweep_to_the_other_side(self):
        a, b = c.sweep(1., phases=60, rows=2), c.sweep(-1., phases=60, rows=2)
        self.assertAlmostEqual(a[0], b[0], places=6)
        self.assertAlmostEqual(a[1], -b[1], places=6)

    def test_what_the_pairs_gain_the_charge_loses(self):
        # The push along the way does work, and all of it goes into the pairs' turning
        for spin in (.5, 2.):
            (along, _), gain = c.sweep(spin, phases=90, rows=2, work=True)
            self.assertAlmostEqual(gain, -along*1.4**2, delta=.01*max(1, abs(gain)))

    def test_a_row_that_does_not_feel_the_wire_only_moves_with_its_neighbours(self):
        for chi in (0., 4.):
            net, spin = c.neighbours(chi, "random", time=12., high=3, driven=1)
            self.assertEqual(spin[1] > 1, chi > 0)
            self.assertLess(abs(net[1]), .6)

    def test_counting_pairs_by_their_nearer_end(self):
        for b in (.5, 2.):
            self.assertAlmostEqual(c.counted(b)*b*b, math.pi/2, delta=.01)       # a quarter at twice the distance
            self.assertAlmostEqual(c.counted(b, 1)*b, 2, delta=.01)              # as a compass

    def test_maxwells_wheels_spin_as_a_compass_says(self):
        for sign in (1, -1):
            r, spin, compass = c.wheels(sign, length=4, high=40, time=16.)
            self.assertTrue(np.all(np.abs(spin[:30]/compass[:30]-1) < .03))
            self.assertTrue(np.all(np.sign(spin) == sign))

    def test_how_fast_a_real_pair_can_follow(self):
        # κ² = 2ke²/(m s) for an electron and a positron a length s apart
        k, e, m, light = 8.9875518e9, 1.602177e-19, 9.109384e-31, 2.99792458e8
        self.assertAlmostEqual(math.sqrt(2*k*e*e/(m*c.LAMBDA*1e-15))/light, c.REACH, delta=1e-4)

    def test_the_kept_numbers_pass_and_broken_ones_do_not(self):
        c.check(self.data)
        def broken(change):
            d = copy.deepcopy(self.data)
            change(d)
            with self.assertRaises(ValueError):
                c.check(d)
        broken(lambda d: d.pop("wheels"))
        broken(lambda d: d["passing"]["8"].__setitem__("turned", 1.))
        broken(lambda d: d["passing"]["1"]["trace"].pop())
        broken(lambda d: d["beside"]["random/wire"][3].__setitem__(0, 1.))
        broken(lambda d: d["beside"]["even/wire"][3].__setitem__(0, 1.))
        broken(lambda d: d["minus"].__setitem__(2, -1.))
        broken(lambda d: d["neighbours"]["4"].__setitem__(0, 3.))
        broken(lambda d: d["dragged"]["4"].__setitem__(4, 1.))
        broken(lambda d: d["first"]["4"][0].__setitem__(2, 1.))
        broken(lambda d: d["first"]["4"][1].__setitem__(2, 0.))
        broken(lambda d: d["sweep"]["1"]["minus"].__setitem__(1, -5.))
        broken(lambda d: d["wheels"]["spin"].__setitem__(1, 0.))
        broken(lambda d: d["set"].__setitem__("pull", 0.))


if __name__ == "__main__":
    unittest.main()
