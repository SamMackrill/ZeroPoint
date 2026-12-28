import copy
import json
import math
import unittest
from dataclasses import replace

import numpy as np

from sim.williamson_fleming import glass
from sim.williamson_fleming.glass import Case, Strip


def small(**more):
    return Case(rows=12, **more)


class SolverTest(unittest.TestCase):
    def pushed(self, c):
        """A strip with a wave on its way, and nothing soaked up at the ends"""
        s = Strip(c)
        s.rim = 1.
        s.u += (np.exp(-(s.x-s.face+.6)**2/.1)*np.cos(6*s.x))[:, None]
        return s

    def test_the_energy_stays_the_same(self):
        for c in (small(), small(hold=0.), small(wide=3, seed=1), small(wait=.05)):
            s = self.pushed(c)
            before = s.energy()
            for _ in range(200):
                s.step()
            self.assertGreater(abs(s.w).max(), 1e-3)
            self.assertAlmostEqual(s.energy()/before, 1, delta=1e-10)

    def test_half_way_along_its_jump_each_electron_is_pulled_as_hard_both_ways(self):
        for c in (small(), small(wide=3, seed=2)):
            s = self.pushed(c)
            for _ in range(60):
                s.step()
            pull = lambda u: (u.ravel()[s.cells]*s.blur).sum(1)*s.h**2
            C, S, D = s.turn
            U, V = np.fft.rfft2(s.u), np.fft.rfft2(s.v)
            before, spring = pull(np.fft.irfft2(C*U+S*V, s.u.shape)), s.w.copy()
            s.step()
            np.testing.assert_allclose((before+pull(s.u))/2, c.hold*(spring+s.w)/2, atol=1e-12)

    def test_the_tilt_is_only_shared_out(self):
        # What the electrons take over, the pairs lose
        s = self.pushed(small())
        whole = lambda: s.u.sum()*s.h**2+s.w.sum()
        before = whole()
        for _ in range(100):
            s.step()
        self.assertAlmostEqual(whole(), before, delta=1e-12)

    def test_light_goes_as_fast_as_the_sum_says(self):
        for c in (Case(rows=20), Case(rows=20, colour=1.6, hold=60.), Case(rows=20, wait=.05)):
            q = glass.run(c)
            self.assertAlmostEqual(q["slower"]/glass.slower(c), 1, delta=1e-3)
            self.assertAlmostEqual(q["through"]+q["back"], 1, delta=.005)

    def test_stiff_springs_leave_the_light_alone_and_cut_ones_send_it_back(self):
        stiff, cut = glass.run(small(hold=1e7)), glass.run(small(hold=0.))
        self.assertAlmostEqual(stiff["through"], 1, delta=1e-4)
        self.assertLess(stiff["back"], 1e-5)
        self.assertLess(cut["through"], 1e-3)
        self.assertGreater(cut["back"], .99)


class SumTest(unittest.TestCase):
    def test_with_long_waves_and_atoms_run_into_one_only_their_number_and_springs_count(self):
        c = Case(colour=4., spacing=.04, hold=400., wait=0.)
        self.assertAlmostEqual(glass.slower(c)/glass.simple(c), 1, delta=.01)

    def test_shorter_waits_draw_the_sum_to_that_for_no_waits(self):
        still = glass.slower(Case(wait=0.))
        off = [glass.slower(Case(wait=w))-still for w in (.04, .02, .01)]
        for a, b in zip(off, off[1:]):
            self.assertAlmostEqual(a/b, 4, delta=.1)

    def test_a_slant_makes_no_difference_to_the_speed(self):
        straight = glass.slower(Case())
        for v in glass.WIDE:
            self.assertAlmostEqual(glass.slower(Case(wide=v, tilt=True))/straight, 1, delta=.002)

    def test_light_that_is_too_slow_does_not_get_through(self):
        self.assertIsNone(glass.slower(Case(hold=8., colour=.7)))

    def test_what_a_plain_blocks_face_sends_back(self):
        self.assertAlmostEqual(glass.face(1.5), .04)

    def test_faces_finds_the_share_it_is_given(self):
        turn, r = 2*math.pi*glass.slower(Case())*Case().spacing, .06
        blocks = [(replace(Case(), rows=n), dict(back=4*r*math.sin(turn*n+.7)**2/((1-r)**2+4*r*math.sin(turn*n+.7)**2))) for n in glass.ROWS]
        self.assertAlmostEqual(glass.faces(blocks), r, delta=.001)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(glass.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        glass.check(self.data)

    def test_damage_is_found(self):
        def spoil(change):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                glass.check(data)
        for change in (lambda d: d["runs"].pop("cut"), lambda d: d["runs"]["colour/1"].update(slower=1.6), lambda d: d["runs"]["slant/9"].update(through=.5), lambda d: d["runs"]["slant/9"].pop("angle"), lambda d: d["runs"]["hold/60"].update(left=.5),
                       lambda d: d["runs"]["cut"].update(through=.2), lambda d: d["runs"]["random/1/2"].update(back=.99), lambda d: d["ours"].update(hold=30.), lambda d: d["curves"]["hold"].pop(),
                       lambda d: d["live"]["slower"][3].pop(), lambda d: d["face"].update(fine=.02), lambda d: d["sudden"]["glass"].pop(), lambda d: d["sudden"].update(glass=d["sudden"]["clear"]), lambda d: d.pop("live")):
            spoil(change)

    def test_the_live_table_covers_the_sliders(self):
        live = self.data["live"]
        self.assertEqual(live["colours"], [round(.7+.1*i, 1) for i in range(14)])
        self.assertIn(Case().hold, live["holds"])
        for wanted, hold in ((1.33, 45.), (1.5, 26.), (1.67, 18.)):
            self.assertAlmostEqual(live["slower"][live["holds"].index(hold)][live["colours"].index(1.)], wanted, delta=.02)

    def test_a_run_is_kept_under_its_own_name(self):
        names = {glass.cached(c).name for c in glass.cases().values()}
        self.assertEqual(len(names), len(set(glass.cases().values())))


if __name__ == "__main__":
    unittest.main()
