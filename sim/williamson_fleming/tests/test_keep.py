import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import keep as k, knots


class KeepTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(k.OUT.read_text(encoding="utf-8"))

    def test_the_push_is_how_the_energy_changes(self):
        rng = np.random.default_rng(3)
        for spins in (None, .4):
            s = k.Held((8., 7.6, 7.2), .4, .6).ring(a=1, b=1, size=1.2)
            s.spins, s.p = spins, s.p.astype(np.float64)
            g, way = s.push()[2]*s.h**3, rng.standard_normal(s.p.shape)
            for a in range(3):
                way[k.cut(a, 0)] = way[k.cut(a, -1)] = 0
            way -= k.dot(way, s.p)*s.p
            p, e, d = s.p, [], 1e-5
            for q in (d, -d):
                s.p = p+q*way
                s.p /= np.sqrt(k.dot(s.p, s.p))
                e.append(s.energy()*k.UNIT)
            self.assertAlmostEqual((e[0]-e[1])/2/d/float(-(g*way).sum()), 1, places=4)

    def test_a_small_wave_has_the_rate_that_it_should(self):
        # It leans most in the middle, and not at all at the edges.
        for hold in (0., .8):
            s = k.Held(6., .3, hold)
            n, tilt = s.p.shape[1], .01
            row = np.sin(math.pi*np.arange(n)/(n-1))
            lean = tilt*row[:, None, None]*row[None, :, None]*row[None, None, :]
            s.p = np.stack([lean, 0*lean, np.sqrt(1-lean**2)]).astype(np.float32)
            s.v, s.time = 0*s.p, 0.
            rate = math.sqrt(hold**2+3*(2/s.h*math.sin(math.pi/2/(n-1)))**2)
            mid = (0,)+(n//2,)*3
            while s.time < 1.:
                s.swing()
            self.assertAlmostEqual(float(s.p[mid])/tilt/float(row[n//2])**3, math.cos(rate*s.time), delta=.01)

    def test_energy_and_spin_are_kept_whatever_the_ring_does(self):
        s = k.Held(12., .3, .4).ring(**k.KINDS["one"])
        s.rest(0, 150)
        s.turned(.5, 4).time = 0
        e, j = s.energy()+s.moving(), s.spin()
        for _ in range(40):
            s.swing()
        self.assertAlmostEqual((s.energy()+s.moving())/e, 1, delta=.001)
        self.assertAlmostEqual(s.spin()/j, 1, delta=.001)
        self.assertEqual(s.charges(), 0)

    def test_a_ring_that_settled_while_it_turned_turns_steadily(self):
        s = k.Held(12., .3, .4).ring(**k.KINDS["one"])
        s.rest(.3, 250)
        self.assertAlmostEqual(s.spin()/.3, 1, delta=.03)
        self.assertAlmostEqual(s.rate, self.data["rest"]["0.4"][3]["rate"], delta=.02)
        size, near, at, s.time = k.radius(s), s.spin(k.NEAR), s.facing(), 0
        while s.time < 5:
            s.swing()
        self.assertAlmostEqual(k.radius(s)/size, 1, delta=.03)
        self.assertAlmostEqual(s.spin(k.NEAR)/near, 1, delta=.05)
        self.assertAlmostEqual((s.facing()-at) % (2*math.pi)/s.time, s.rate, delta=.03)

    def test_the_most_spin_is_where_the_rates_meet(self):
        rows = [dict(spin=s, rate=r) for s, r in ((0, 0), (.2, .3), (.4, .5))]
        self.assertAlmostEqual(k.most(rows, .4), .3)
        with self.assertRaises(ValueError):
            k.most(rows, .6)

    def test_the_saved_runs_say_what_the_lab_says(self):
        k.check(self.data)

    def test_damage_is_found(self):
        def spoil(d, *at, to=None):
            for key in at[:-1]:
                d = d[key]
            if to is None:
                del d[at[-1]]
            else:
                d[at[-1]] = to
        for at, to in ((("long",), None), (("most",), None), (("spun", "0.4/0.8"), None), (("spun", "0.4/0.3", "spin", 4), "much"), (("spun", "0.4/0.3", "spin", -1), .01), (("spun", "0.0/0.3", "energy", 5), 9.),
                       (("rest", "0.4", 2, "rate"), None), (("rest", "0.8", 5, "rate"), .1), (("rest", "0.4", 1, "still"), .1), (("most", "0.4"), .5), (("long", "turned"), []), (("long", "charges"), 2), (("long", "spin", 0), 0), (("double", "spin", 0), 0), (("spun", "0.4/0.3", "spin", 0), 0), (("double", "fell"), 0),
                       (("double", "rounds"), [[1], [1]]), (("double", "became"), [[2], [2]]), (("double", "end"), 2.4), (("set", "hbar"), 1.), (("rest",), 3)):
            with self.subTest(at=at):
                d = copy.deepcopy(self.data)
                spoil(d, *at, to=to)
                with self.assertRaises(ValueError):
                    k.check(d)


if __name__ == "__main__":
    unittest.main()
