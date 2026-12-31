import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import whole as w


class RowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.row = w.Row(200, .25, **w.RULES)

    def test_a_turn_gathers_as_much_of_a_charge_as_it_is_of_a_turn(self):
        for turns in (-1, .25, .5, 1):
            self.assertAlmostEqual(self.row.twist(turns, 2.5).fill().near(0, 16), turns, places=4)
        self.assertAlmostEqual(self.row.twist(-.3, 2.5).fill().near(0, 16), -.3, delta=.005)             # our grid isn't quite the same for all ways that a dial can point

    def test_two_turns_need_twice_the_room(self):
        self.assertEqual([abs(round(self.row.twist(2, wide).fill().near(0, 16), 3)) for wide in (.9, 2., 3.)], [0, 1, 2])

    def test_a_turn_too_sharp_gathers_none(self):
        for wide in (.2, .5, .8):
            self.assertAlmostEqual(self.row.twist(1, wide).fill().near(0, 16), 0, places=9)

    def test_the_sinking_place_crosses_zero_as_the_charge_appears(self):
        levels = [min(self.row.twist(1, wide).fill().levels, key=abs) for wide in (.8, .9, 1., 1.2)]
        self.assertTrue(levels[1] > 0 > levels[2])
        self.assertEqual([round(self.row.twist(1, wide).fill().near(0, 16)) for wide in (.8, .9, 1., 1.2)], [0, 0, 1, 1])

    def test_pairs_that_are_all_alike_stay_as_they_are(self):
        r = w.Row(120, .25, **{**w.RULES, "lean": 0.})
        for turns in (0, .25):                               # in between, our grid tells the ways apart by a little
            F = r.point(0*r.x+turns).fill().force()
            self.assertLess(max(abs(F[0]).max(), abs(F[1]).max()), 1e-8)

    def test_a_free_wave_weighs_one(self):
        r = w.Row(400, .1, **w.RULES).fill()
        self.assertAlmostEqual(min(abs(r.levels)), 1, delta=.002)
        self.assertEqual((r.levels < 0).sum(), 200)

    def test_nothing_is_lost_as_time_goes_by(self):
        r = self.row.twist(1, 2).fill()
        much, energy = r.much().sum(), r.energy()
        w.Row.run(r, 200)
        self.assertAlmostEqual(r.much().sum(), much, places=9)
        self.assertAlmostEqual(r.energy(), energy, delta=.01)
        self.assertAlmostEqual(r.turns(), 1, places=9)
        self.assertLess(abs(r.middle()), 1e-9)                 # it starts even on both sides, and stays so

    def test_the_force_is_how_the_energy_changes(self):
        r = self.row.twist(1, 1.6).fill()
        many, F = r.f.shape[1], r.force()
        for name, f, i in (("sig", F[0], 97), ("sig", F[0], 103), ("pi", F[1], 95), ("pi", F[1], 108)):
            both = []
            for s in (1e-4, -1e-4):
                q = w.copy(r)
                getattr(q, name)[i] += s
                both.append(q.fill(many).energy())
            slope = -(both[0]-both[1])/2e-4*r.pull**2/r.dx
            self.assertAlmostEqual(slope, f[i], delta=2e-3*max(1, abs(f[i])))

    def test_a_wave_in_a_hole_can_lose_some(self):
        r = w.Row(200, .25, **w.HOLE)
        r.sig = 1-.4*np.exp(-r.x**2/4)
        r.settle()
        self.assertAlmostEqual(r.energy(), .906, delta=.003)
        self.assertAlmostEqual(r.near(), 1, places=3)
        self.assertEqual(float(abs(r.pi).max()), 0)


class BallTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ball = w.Ball(wide=12., fast=6., top=14, n=240)

    def test_waves_in_a_ball_of_pairs_in_step(self):
        k = self.ball.k[0][0]
        self.assertAlmostEqual(k*self.ball.wide, math.pi, places=9)
        levels = self.ball.free[0][0]
        self.assertAlmostEqual(min(levels[levels > 0]), math.sqrt(1+k*k), places=9)

    def test_one_place_sinks_and_then_the_charge_is_one_by_itself(self):
        for size, count in ((1., 0), (1.7, 1)):
            levels, much = self.ball.waves(*self.ball.turned(size), density=True)
            self.assertAlmostEqual(float(much@self.ball.w), count, delta=.01)
            self.assertEqual(sum((2*K+1)*int((p < 0).sum()-(q < 0).sum()) for K, (a, b) in enumerate(zip(levels, self.ball.free)) for p, q in zip(a, b)), count)

    def test_the_sea_holds_the_pairs_in_step(self):
        weigh = [self.ball.sea(self.ball.waves(*self.ball.turned(size)), 1.2) for size in (.3, .8, 1.4, 2.)]
        self.assertTrue(0 < weigh[0] < weigh[1] < weigh[2] < weigh[3])

    def test_bessel(self):
        x = np.array([.3, 2., 9.])
        j = w.bessel(3, x)
        np.testing.assert_allclose(w.bessel(0, x)[0], np.sin(x)/x, rtol=1e-12)                        # also if we ask for no other
        np.testing.assert_allclose(w.bessel(1, x), j[:2], rtol=1e-12)
        np.testing.assert_allclose(j[0], np.sin(x)/x, rtol=1e-12)
        np.testing.assert_allclose(j[2], (3/x**2-1)*np.sin(x)/x-3*np.cos(x)/x**2, rtol=1e-9)


class KeptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_the_results_are_whole(self):
        w.check(self.data)

    def test_damage_is_found(self):
        def torn(d):
            d["pushes"][3]["left"] = .8

        def short(d):
            d["one"]["sig"].pop()

        def part(d):
            d["sharp"][4][1] = .4

        def lost(d):
            del d["ball"]["rows"][3]["much"]

        def nameless(d):
            del d["others"][2]["pull"]

        def nothing(d):
            d["gaps"][2]["alike"]["weighs"] = None
        for harm in (torn, short, part, lost, nameless, nothing, lambda d: d.pop("films"), lambda d: d["ball"].update(at=[None]*len(d["ball"]["at"])), lambda d: d["ball"]["at"].reverse(), lambda d: d["checks"].pop(), lambda d: d["ball"]["checks"].pop(), lambda d: d["films"]["near"].pop(3).pop() and d["films"]["near"][3].pop()):
            data = copy.deepcopy(self.data)
            harm(data)
            with self.assertRaises(ValueError):
                w.check(data)

    def test_the_kept_one_is_at_rest(self):
        r = w.Row(**w.RULES)
        r.sig, r.pi = (np.array(self.data["one"][k]) for k in ("sig", "pi"))
        F = r.fill().force()
        self.assertEqual(r.f.shape[1], w.N//2+1)
        self.assertLess(max(abs(F[0]).max(), abs(F[1]).max()), 5e-3)
        self.assertAlmostEqual(r.energy()-float(w.empty().sum()), self.data["one"]["weighs"], delta=1e-4)


if __name__ == "__main__":
    unittest.main()
