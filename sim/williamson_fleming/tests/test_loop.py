import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import loop as w


class FlatTests(unittest.TestCase):
    def test_a_wave_stays_on_the_edge_one_way_only(self):
        left = {way: w.flat_run(way, 40.)[-1][2] for way in w.WAYS}
        self.assertGreater(left["along"], .94)
        self.assertLess(left["against"], .1)
        self.assertLess(left["step"], .1)

    def test_it_goes_round_at_light_speed(self):
        rows = w.flat_run("along", 20.)
        turns = sum((b[3]-a[3]+.5) % 1-.5 for a, b in zip(rows, rows[1:]))
        self.assertAlmostEqual(turns*2*math.pi*7/20, 1, delta=.02)

    def test_energies_are_halves(self):
        e = np.sort(abs(w.Flat().levels(5., 6)))*5
        self.assertTrue(np.allclose(e, [.5, .5, 1.5, 1.5, 2.5, 2.5], atol=.05))

    def test_nothing_is_lost_away_from_the_wall(self):
        s = w.Flat().ring(5.).put(5., 0., math.pi/2)
        s.soak = 1.
        self.assertAlmostEqual(float(s.run(50).much().sum()), 1, places=10)


class CanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.can = w.Can(.5)

    def test_bessel(self):
        for l, x, y in ((0, 0., 1.), (0, 2.404825557695773, 0.), (1, 1., .4400505857449335), (3, 5., .364831230613667), (2, 40., -.0010649746823580)):
            self.assertAlmostEqual(float(w.bessel(l, np.array([x]))[0]), y, places=7)

    def test_all_waves_in_step_weigh_one_or_more(self):
        for j in (.5, 1.5):
            c = w.Can(j)
            e = np.linalg.eigvalsh(c.matrix(np.ones((len(c.r), c.nz), complex)))
            e = e[abs(e) < 50]
            self.assertGreater(abs(e).min(), 1-1e-9)
            self.assertAlmostEqual(float(e.sum()), 0, places=6)
            self.assertLess(abs(e).min(), 1.03)          # with a wave that rises towards the wall among them

    def test_the_ways_to_swing_are_square_to_each_other(self):
        for c in (self.can, w.Can(2.5)):
            for f in (c.up, c.down[1:]):
                self.assertTrue(np.allclose((f*c.w)@f.T, np.eye(len(f)), atol=1e-9))

    def test_the_dials_go_round_once(self):
        a = np.linspace(0, 2*math.pi, 200)
        for size, far in ((1.5, .3), (3., 1.)):
            q = np.unwrap(np.angle(w.dials(size+far*np.cos(a), far*np.sin(a), size)))
            self.assertAlmostEqual((q[-1]-q[0])/2/math.pi, 1, places=9)
            z = np.linspace(-9, 9, 400)
            q = np.unwrap(np.angle(w.dials(0*z, z, size)))
            self.assertAlmostEqual(abs(q[-1]-q[0])/2/math.pi, 1, delta=.05)

    def test_a_wave_fits_after_two_rounds(self):
        q = w.spin_round(5., (.5, 1.5, 2.5), wide=11., long=22., many=20, nr=150, nz=128)
        self.assertEqual([j for j, _ in q], [.5, 1.5, 2.5])
        for j, e in q:
            self.assertAlmostEqual(e*5, j, delta=.1)

    def test_a_ring_the_other_way_up_turns_the_energies_over(self):
        pairs = self.can.ring(2.)
        up, down = (np.linalg.eigvalsh(self.can.matrix(q)) for q in (pairs, pairs.conj()))
        near = lambda e: e[abs(e) < .9]
        self.assertTrue(near(up).max() < 0 < near(down).min())


class SeaTests(unittest.TestCase):
    def test_a_loop_has_a_best_size_and_holds_itself_if_the_pairs_dont_feel_fast_waves(self):
        s = w.Sea()
        q = [s.weigh(size) for size in (.9, 1.5, 2.4)]
        all_ = np.array([np.array(p["sea"])+p["wave"] for p in q])
        self.assertTrue(all_[1, 0] < min(all_[0, 0], all_[2, 0]))
        self.assertLess(all_[1, 0], .78)
        self.assertGreater(all_[1, -1], 1)
        self.assertAlmostEqual(q[1]["count"], 1, places=9)
        self.assertTrue(q[0]["wave"] > q[1]["wave"] > q[2]["wave"])

    def test_neither_a_loop_nor_a_ball_holds_itself_if_the_sea_counts_in_full(self):
        p = w.Plain(1.3)
        q = [p.weigh(size) for size in (.5, 1., 1.5)]
        self.assertAlmostEqual(p.least, 1, places=3)
        self.assertTrue(p.least < q[0][0] < q[1][0] < q[2][0])
        self.assertTrue(1 > q[0][1] > q[1][1] > q[2][1] > 0)          # the wave on the line weighs less on a bigger loop
        ball = w.plain_ball(1.3, (.5, 1., 1.5))
        self.assertTrue(ball["least"] < ball["rows"][0][1] < ball["rows"][1][1] < ball["rows"][2][1])

    def test_pairs_dont_feel_fast_waves(self):
        q = w.felt(np.array([0., 1.3, 13.]), 1.3)
        self.assertEqual(q[0], 1)
        self.assertAlmostEqual(q[1], math.exp(-.5))
        self.assertLess(q[2], 1e-99)


class SpaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.how = dict(n=48, dx=.45, dt=.2)

    def test_a_short_wave_stays_on_the_line_one_way_only(self):
        s = w.Space(**self.how)
        start = s.report()
        on = s.run(50).report()
        self.assertGreater(on[2], .9*start[2])
        self.assertAlmostEqual(abs((on[3]-start[3]+.5) % 1-.5)*2*math.pi*4/10, 1, delta=.06)
        self.assertLess(w.Space(**self.how).back().run(75).report()[2], .15)
        self.assertLess(w.Space(**self.how).in_step().run(75).report()[2], .15)


class ArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(w.OUT.read_text(encoding="utf-8"))

    def test_the_results_are_whole(self):
        w.check(self.data)

    def test_the_results_can_be_made_again(self):
        q = w.tidy(w.Sea().weigh(1.5))
        self.assertEqual(q, next(p for p in self.data["hold"] if p["size"] == 1.5))
        self.assertTrue(np.allclose(w.flat_run("along", 10.), self.data["flat"]["runs"]["along"][:3], atol=1e-3))

    def test_a_thin_loop_that_costs_by_its_length_is_diracs_magnet(self):
        r = np.linspace(.2, 3, 28001)
        all_ = .5/r+.5*r                                      # in units of the weight and of hbar/Mc
        self.assertAlmostEqual(r[all_.argmin()], 1, places=3)
        self.assertAlmostEqual(all_.min(), 1, places=9)

    def test_damage_is_noticed(self):
        def broken(change):
            q = copy.deepcopy(self.data)
            change(q)
            with self.assertRaises(ValueError):
                w.check(q)
        broken(lambda q: q.pop("films"))
        broken(lambda q: q["films"]["along"]["film"].pop())
        broken(lambda q: q["films"]["step"]["film"].__setitem__(3, "AAAA"))
        broken(lambda q: q["films"]["against"].update(rows=q["films"]["along"]["rows"]))
        broken(lambda q: q["rounds"][-1][1][0].__setitem__(1, .2))
        broken(lambda q: q["hold"][8]["sea"].__setitem__(0, math.nan))
        broken(lambda q: q["hold"].pop())
        broken(lambda q: q["flat"]["runs"]["along"][-1].__setitem__(2, .5))
        broken(lambda q: q["set"].update(ring=5.))
        broken(lambda q: q["films"]["fine"].update(rows=[]))
        broken(lambda q: q["films"]["along"]["rows"][7].__setitem__(0, 8.))
        broken(lambda q: q["shapes"].__setitem__(1, q["shapes"][0]))
        broken(lambda q: q["shapes"][3].pop("calm"))
        broken(lambda q: q["plain"].pop("ball"))
        broken(lambda q: q["plain"]["loop"][1]["rows"].pop())
        broken(lambda q: q["plain"]["loop"][2]["rows"][8].__setitem__(1, .9))
        broken(lambda q: q["plain"]["checks"][0].__setitem__(1, 1.5))


if __name__ == "__main__":
    unittest.main()
