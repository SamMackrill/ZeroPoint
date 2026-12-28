import copy
import json
import math
import unittest
from dataclasses import replace

import numpy as np

from sim.williamson_fleming import fall
from sim.williamson_fleming.fall import Case, Sheet


class SlowTest(unittest.TestCase):
    def test_the_slope_is_the_slope_of_how_slow_light_is(self):
        d = 1e-5
        for c in (Case(heavy=.2), Case(pull=.002)):
            for x, y in ((3., 1.), (.5, -.4), (-1.3, .2)):
                at = lambda x, y: float(fall.slow(c, np.array(x), np.array(y))[0])
                _, gx, gy = fall.slow(c, np.array(x), np.array(y))
                self.assertAlmostEqual((at(x+d, y)-at(x-d, y))/2/d, float(gx), places=7)
                self.assertAlmostEqual((at(x, y+d)-at(x, y-d))/2/d, float(gy), places=7)

    def test_nothing_jumps_at_the_edge_of_the_ball(self):
        c = Case(heavy=.2)
        a, b = (fall.slow(c, np.array(c.radius+d), np.array(0.)) for d in (-1e-9, 1e-9))
        for u, v in zip(a, b):
            self.assertAlmostEqual(float(u), float(v), places=7)
        self.assertAlmostEqual(float(b[0]), 2*c.heavy/c.radius, places=7)


class RayTest(unittest.TestCase):
    def test_a_ray_keeps_its_rate_and_how_much_it_goes_round(self):
        for shrink in (0., 1.):
            c = Case(heavy=.2, shrink=shrink, at=(4., 0.), speed=(0., .23))
            q = np.array([*c.at, *fall.launch(c)])
            keeps = lambda q: (float(fall.rate(c, np.exp(fall.slow(c, q[0], q[1])[0]), q[2]**2+q[3]**2)), q[0]*q[3]-q[1]*q[2])
            for a, b in zip(keeps(q), keeps(fall.ray(c, q, 40.))):
                self.assertAlmostEqual(b/a, 1, delta=1e-7)

    def test_it_starts_at_the_speed_it_is_given(self):
        # Speeds are next to light speed there, which is 1/K
        c = Case(heavy=.2, at=(4., 0.), speed=(.1, .3))
        q = np.array([*c.at, *fall.launch(c)])
        K = math.exp(2*c.heavy/4)
        np.testing.assert_allclose(fall.onward(c, q)[:2]*K, c.speed, atol=1e-12)

    def test_from_rest_it_falls_as_much_as_its_clock_slows(self):
        for shrink in fall.SHRINKS:
            c = Case(pull=.0001, shrink=shrink)
            fell = -fall.ray(c, [0., 0., *fall.launch(c)], 20.)[1]
            self.assertAlmostEqual(fell/(c.pull*200), fall.falls(shrink), delta=.002)
            slows = 1-fall.clock(1+1e-6, shrink)
            self.assertAlmostEqual(slows/5e-7, fall.falls(shrink), delta=1e-5)

    def test_going_across_makes_up_for_sizes_that_shrink(self):
        for shrink in (0., 1.):
            for v in (.3, .8, .99):
                c = Case(pull=.0001, shrink=shrink, speed=(v, 0.))
                self.assertAlmostEqual(-fall.ray(c, [0., 0., *fall.launch(c)], 20.)[1]/(c.pull*200), fall.falls(shrink, v), delta=.003)
        self.assertEqual(fall.falls(1., 1.), 2)

    def test_a_weak_pull_bends_light_by_four_of_them(self):
        c = Case(heavy=.001, trap=0., at=(-8., 5.))
        self.assertAlmostEqual(fall.bent(c)/(4*c.heavy/5), 1, delta=.003)

    def test_paths_turn_on_as_the_sum_says(self):
        for shrink in (0., 1.):
            self.assertAlmostEqual(fall.orbit(.001, 4., 6., shrink)/(fall.ahead(shrink)*.001/fall.width(4., 6.)), 1, delta=.003)

    def test_mercury(self):
        self.assertAlmostEqual(fall.mercury(1.), 42.98, delta=.02)
        self.assertAlmostEqual(fall.mercury(0.)*3, fall.mercury(1.), places=9)


class WaveTest(unittest.TestCase):
    def test_with_no_pull_the_patch_stays_or_coasts_and_keeps_its_light(self):
        for v in (0., .3):
            c = Case(speed=(v, 0.), at=(-1.5*v, 0.), time=3., looks=1, box=(10., 8.))
            s = Sheet(c)
            s.step(1)
            a = s.look()
            s.step(240)
            b = s.look()
            self.assertAlmostEqual((b[1]-a[1])/(b[0]-a[0]), v, delta=.002)
            self.assertAlmostEqual(b[2], 0, delta=1e-3)
            self.assertAlmostEqual(b[5]/a[5], 1, delta=1e-3)

    def test_the_wave_equation_is_the_one_we_say(self):
        # Slopes taken straight from the light, next to what a step makes of it
        c = Case(heavy=.2, shrink=.7, trap=6., at=(3., .5), speed=(0., .2), box=(8., 6.), middle=(3., 0.), step=.002)
        s = Sheet(c)
        u, last, h = s.now.numpy().copy(), s.last.numpy().copy(), c.cell
        s.rim = s.rim*0+1
        s.step(1)
        K, new = s.K.numpy(), s.now.numpy()
        slope = lambda q, d: sum(fall.FIRST[j]*(np.roll(q, -j, d)-np.roll(q, j, d)) for j in (1, 2, 3))/h
        want = sum(slope(slope(u, d)/K, d) for d in (0, 1))-c.trap**2*u/K**(1-c.shrink)
        got = K*(new-2*u+last)/c.step**2
        middle = np.s_[20:-20, 20:-20]
        self.assertLess(np.abs((got-want)[middle]).max(), .01*np.abs(want[middle]).max())

    def test_waves_fall_as_rays_do(self):
        c = Case(pull=.006, time=12., looks=3, box=(9., 9.), middle=(0., -.4))
        q = fall.run(c)
        fell, ray = -q["seen"][-1][2], -q["rays"][-1][2]
        self.assertGreater(ray, .35)
        self.assertAlmostEqual(fell/ray, 1, delta=.01)
        self.assertLess(abs(q["lost"]), .001)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(fall.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        fall.check(self.data)

    def test_damage_is_found(self):
        for change in (lambda d: d["runs"].pop("free"), lambda d: d["runs"]["drop/1"].update(fell=1.5), lambda d: d["runs"]["drop/0"].update(says=1.7, fell=1.7), lambda d: d["runs"]["past/0.1/3"].update(turned=5.),
                       lambda d: d["runs"]["past/0.2/4"].update(late=-1.), lambda d: d["runs"]["ball/1"]["seen"].pop(), lambda d: d["runs"]["round"]["seen"][5].__setitem__(1, 9.), lambda d: d["runs"]["ball/0"].pop("stone"),
                       lambda d: d["ours"].update(trap=30.), lambda d: d["turns"]["1"][0].__setitem__(1, .3), lambda d: d["mercury"].update({"1": 14.}), lambda d: d.update(edge=.88), lambda d: d.pop("turns")):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                fall.check(data)

    def test_the_study_gives_the_numbers_of_the_runs(self):
        text = (fall.OUT.parents[1]/"fall.md").read_text(encoding="utf-8")
        for name, q in self.data["runs"].items():
            wanted = [f"{q['fell']:.3f} λ₀"] if "fell" in q and not name.startswith(("thrown", "free")) else [f"{q['fell']/q['stone']:.2f} ×"] if "fell" in q else [f"{q['turned']:.1f}°", f"{q['far']:.1f}°", f"{q['late']:.2f} λ₀"] if "turned" in q else []
            for w in wanted:
                self.assertIn(w, text, name)

    def test_a_run_is_kept_under_its_own_name(self):
        self.assertEqual(len({fall.cached(c).name for c in fall.cases().values()}), len(set(fall.cases().values())))
        self.assertNotEqual(fall.cached(Case()), fall.cached(replace(Case(), shrink=.5)))


if __name__ == "__main__":
    unittest.main()
