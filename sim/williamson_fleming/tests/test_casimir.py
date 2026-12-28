import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import casimir as c


class CasimirTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(c.OUT.read_text(encoding="utf-8"))

    def test_bessels_functions(self):
        # Orders ½ and 1½ are known in full, and I K' − I' K is −1/z for all of them
        for z in (.01, .7, 5., 60.):
            i, k, di, dk = c.bessel(z, 40)
            self.assertAlmostEqual(math.exp(i[0]+k[0]), -math.expm1(-2*z)/2/z, delta=1e-12/z)
            self.assertAlmostEqual(math.exp(k[1]-k[0]), 1+1/z, delta=1e-12/z)
            self.assertAlmostEqual(math.exp(i[1]-i[0]), 1/math.tanh(z)-1/z, delta=1e-9)
            np.testing.assert_allclose(np.exp(i+k)*(di-dk), 1, rtol=1e-9)

    def test_the_places_give_sums_exactly(self):
        for n in (5, 60, 210):
            y, w = c.spots(n)
            for power in (0, 1, 4, 9):
                self.assertAlmostEqual(np.sum(np.exp(w+power*np.log(y)))/math.factorial(power), 1, delta=1e-9)

    def test_far_apart_mirrors_pull_as_the_known_sum_says(self):
        for gap in (20., 100.):
            energy, pull = c.pull(gap)
            self.assertAlmostEqual(energy/c.afar(2+gap), 1, delta=1e-3 if gap > 50 else 5e-3)
            self.assertAlmostEqual(pull*(2+gap)/-energy, 7, delta=.05)

    def test_the_pull_is_how_fast_the_energy_changes(self):
        for gap, w in ((1., math.inf), (.5, 7.), (2., .1)):
            h = 1e-3*gap
            slope = (c.pull(gap+h, w, 30)[0]-c.pull(gap-h, w, 30)[0])/2/h
            self.assertAlmostEqual(slope/c.pull(gap, w, 30)[1], 1, delta=1e-4)

    def test_clear_shells_pull_less_and_a_good_mirror_is_nearly_perfect(self):
        pulls = [c.pull(1., w)[1] for w in (math.inf, 1e6, 10., 1., .1)]
        self.assertAlmostEqual(pulls[1]/pulls[0], 1, delta=1e-4)
        self.assertEqual(pulls, sorted(pulls, reverse=True))

    def test_shells_turn_and_stretch_as_thin_shells_of_free_charges_do(self):
        # Far apart only two things count. An electric field pulls the charges of any such shell apart as in a mirror, and a magnetic one is kept out by 1/(1 + 3/w) as well.
        d = 200.
        for w in (30., 3., .5):
            turn = -.5/(1+3/w)
            self.assertAlmostEqual(c.pull(d-2, w)[0]*-4*math.pi*d**7/(23*(1+turn**2)-14*turn), 1, delta=5e-3, msg=w)

    def test_nearly_touching_shells_pull_as_flat_sheets_do(self):
        # Each piece of one ball sees the piece across from it. A flat sheet turns back w/(w + 2κ) of a magnetic wave, and w κ/(w κ + 2 p²) of an electric one, where p is the pitch.
        x, wx = np.polynomial.legendre.leggauss(60)
        def flat(gap, w):
            k, cos = (1+x)/(1-x)/gap, (1+x)/2                # κ and p/κ
            k, wk, t, wt = k[:, None], (2*wx/(1-x)**2/gap)[:, None], cos[None], wx[None]/2
            part = lambda r: np.sum(wk*wt*k*k*np.log1p(-r*r*np.exp(-2*k*gap)))/4/math.pi**2
            return part(w/(w+2*k))+part(w/(w+2*k*t*t))
        self.assertAlmostEqual(flat(.05, 1e12)*math.pi/-c.shortcut(.05)[1], 1, delta=1e-3)
        for w in (math.inf, 30., 8.):
            off = [1-c.pull(gap, w)[1]/-(flat(gap, min(w, 1e12))*math.pi) for gap in (.2, .1)]
            self.assertTrue(0 < off[1] < .65*off[0] < .17, (w, off))   # half the gap, about half as far off

    def test_pairs_far_apart_pull_as_the_known_sum_says(self):
        # Waves of pairs that can't get into the balls: E = −1/(4π d³) far apart, and less by a known factor if the pairs swing by themselves
        self.assertAlmostEqual(c.pull(298., simple=True)[0]*-4*math.pi*300.**3, 1, delta=5e-3)
        for slow in (.005, .02):
            d = 200.
            k, wk = np.polynomial.legendre.leggauss(200)
            k, wk = .15*(1+k)/2, wk*.075
            pitch = np.hypot(k, slow)                        # each ball sends back −sinh κ e^κ/κ of a round wave
            known = np.sum(wk*np.log1p(-(np.sinh(pitch)*np.exp(pitch)*np.exp(-pitch*d)/pitch/d)**2))/2/math.pi
            self.assertAlmostEqual(c.pull(d-2, simple=True, slow=slow)[0]/known, 1, delta=5e-3)

    def test_light_is_given_time_to_build_up(self):
        # What still builds up when we start to count, between the best mirrors that we tried, is well below what chance leaves
        for name, (gap, g, quick, step) in c.PLATES.items():
            f = (np.arange(30000)+.5)*4*quick/30000
            r = -g/(g-2j/step*np.tan(f*step/2))
            z, k = r*r*np.exp(2j*f*gap), 2*c.spectrum(f, quick)*c.inside(f, gap, g, step)*(f[1]-f[0])
            late = max(abs(np.sum(k*(np.abs(1-z**n)**2-1))) for n in range(c.wait(g)//2, c.wait(g)//2+4))
            self.assertLess(late*c.wait(g)*gap/8192, .1*self.data["plates"][name]["sure"], name)

    def test_flemings_formula_gives_his_numbers(self):
        # In newtons, from his paper, at gaps in fm
        for gap, force in ((.2, 66800), (.5, 3707), (1., 379), (2., 34.8), (2.7, 11.9), (3., 8.1)):
            r = c.HIS_RADIUS
            self.assertAlmostEqual(c.his(gap/r)*c.HBARC/r/r*c.NEWTON/force, 1, delta=.02)

    def test_light_goes_past_the_films_without_loss(self):
        # What the films turn back and what they let through add up, so on average as much goes in as comes out
        f = np.linspace(.01, 60, 2000)
        r = -6/(6-1j*2*32*np.tan(f/64))
        np.testing.assert_allclose(abs(r)**2+abs(1+r)**2, 1, atol=1e-12)
        # The light between them is the light outside, spread otherwise over the pitches: over one round of the gap the average is 1
        some = np.linspace(20, 20+math.pi, 200001)[:-1]
        k = 6/(6-1j*20.)
        self.assertAlmostEqual(float(np.mean((1-abs(k)**4)/abs(1-k*k*np.exp(2j*some))**2)), 1, places=6)

    def test_the_sum_for_plates_comes_near_casimirs(self):
        # In a flat world two perfect mirrors are pushed with π/24 gap²
        self.assertAlmostEqual(c.endless(1., 1e5)*24/math.pi, 1, delta=1e-3)
        self.assertAlmostEqual(c.meant(1., 6., 40., 1/256)/c.endless(1., 6.), 1, delta=5e-3)

    def test_a_short_run_pushes_the_plates_together(self):
        q = c.plates("gap/0.5", worlds=48, long=1024, rounds=2)
        self.assertGreater(q["push"], 5*q["sure"])
        self.assertAlmostEqual(q["push"], c.meant(*c.PLATES["gap/0.5"]), delta=4*q["sure"])

    def test_every_number_is_packed_and_they_hold(self):
        c.check(self.data)

    def test_the_study_gives_the_numbers(self):
        text = (c.OUT.parents[1]/"casimir.md").read_text(encoding="utf-8")
        for name, q in self.data["plates"].items():
            self.assertIn(f"{q['push']:.3f} ± {2*q['sure']:.3f}", text, name)

    def test_damaged_results_are_refused(self):
        def damage(change):
            q = copy.deepcopy(self.data)
            change(q)
            with self.assertRaises(ValueError):
                c.check(q)
        damage(lambda q: q.pop("more"))
        damage(lambda q: q["balls"].pop("10"))
        damage(lambda q: q["balls"]["10"].pop())
        damage(lambda q: q["balls"]["10"][4].__setitem__(1, float("nan")))
        damage(lambda q: q["balls"]["10"][4].__setitem__(1, 9e9))
        damage(lambda q: q["balls"]["10"][4].__setitem__(0, 1.))
        damage(lambda q: q["balls"].__setitem__("3", copy.deepcopy(q["balls"]["10"])))
        damage(lambda q: q["gaps"].__setitem__(3, .5))
        damage(lambda q: q["clear"].reverse())
        damage(lambda q: q["protons"].__setitem__("stretch", .5))
        damage(lambda q: q["more"]["check/afar"].__setitem__(0, -1.))
        damage(lambda q: q["more"]["check/near"].__setitem__(0, -1.))
        damage(lambda q: q["more"]["simple/1"].__setitem__(0, -1.))
        damage(lambda q: q.pop("pairs"))
        damage(lambda q: q["pairs"].pop("15"))
        damage(lambda q: q["pairs"]["15"].pop())
        damage(lambda q: q["pairs"]["15"][2].pop())
        damage(lambda q: q["pairs"]["15"][2][8].__setitem__(1, None))
        damage(lambda q: q["pairs"]["15"][2][8].__setitem__(1, 9e9))
        damage(lambda q: q["pairs"]["15"].reverse())
        damage(lambda q: q["pairs"].__setitem__("3", copy.deepcopy(q["pairs"]["15"])))
        damage(lambda q: q["slow"].__setitem__(3, .2))
        damage(lambda q: q["plates"].pop("usual"))
        damage(lambda q: q["plates"]["usual"].__setitem__("push", 0.))
        damage(lambda q: q["plates"]["usual"].__setitem__("sum", .2))
        damage(lambda q: q["plates"]["usual"].__setitem__("sure", 0.))
        damage(lambda q: q["plates"]["usual"].__setitem__("outside", 7.))


if __name__ == "__main__":
    unittest.main()
