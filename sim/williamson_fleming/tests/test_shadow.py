import copy
import json
import math
import unittest
from dataclasses import replace

import numpy as np

from sim.williamson_fleming import shadow
from sim.williamson_fleming.shadow import EVEN, KEEPS, MIRROR, Body, Case, Sheet

RATES = (3., 6.28, 12.)


class RoundWaveTest(unittest.TestCase):
    def test_known_values(self):
        h = shadow.hankel(3, 2.5)
        np.testing.assert_allclose(h.real, (-.0483837765, .4970941025, .4460590584, .2166003910), atol=1e-9)
        np.testing.assert_allclose(h.imag[:2], (.4980703596, .1459181380), atol=1e-9)
        self.assertAlmostEqual(shadow.bessel(0, 1j)[0].real, 1.2660658778, places=9)

    def test_waves_that_go_out_carry_as_much_at_any_distance(self):
        for x in (.4, 3., 17., 90.):
            h = shadow.hankel(20, x)
            np.testing.assert_allclose((h.real[1:]*h.imag[:-1]-h.real[:-1]*h.imag[1:])*math.pi*x/2, 1, atol=1e-8)


class BodyTest(unittest.TestCase):
    def test_a_mirror_sends_everything_on_and_a_body_that_takes_does_not(self):
        for w in RATES:
            np.testing.assert_allclose(np.abs(1+2*shadow.answer(MIRROR, w, 9)), 1, atol=1e-9)
            self.assertLess(np.abs(1+2*shadow.answer(KEEPS, w, 9)).min(), .3)
            self.assertLessEqual(np.abs(1+2*shadow.answer(KEEPS, w, 9)).max(), 1)

    def test_a_thin_body_takes_what_passes_through_it(self):
        thin = Body(takes=.001)
        for w in RATES:
            self.assertAlmostEqual(shadow.sums(thin, thin, 6., w)["round"][2]/(2*.001*math.pi*thin.radius**2), 1, delta=.01)


class PushTest(unittest.TestCase):
    def test_thin_bodies_are_pushed_as_shadows_say(self):
        # Each hides a share of the sky, and the other misses that much of the push
        a, b, apart = Body(takes=.002), Body(takes=.003), 7.
        took = [2*q.takes*math.pi*q.radius**2 for q in (a, b)]
        for w in RATES:
            left, right = shadow.sums(a, b, apart, w)["round"][:2]
            self.assertAlmostEqual(left/(took[0]*took[1]/2/math.pi/apart), 1, delta=.03)
            self.assertAlmostEqual(right/left, -1, delta=1e-3)

    def test_when_all_give_back_as_much_nothing_heats_up_and_pushes_are_equal(self):
        for w in RATES:
            for pair in ((EVEN, EVEN), (EVEN, MIRROR), (EVEN, replace(EVEN, takes=.3))):
                whole = sum(shadow.sums(*pair, 2.7, w).values())
                np.testing.assert_allclose(whole[2:], 0, atol=1e-9)
                self.assertAlmostEqual(whole[0]+whole[1], 0, delta=1e-6)

    def test_it_does_not_matter_which_is_on_the_left(self):
        thin = replace(KEEPS, takes=.2)
        for w in RATES:
            a, b = shadow.sums(KEEPS, thin, 3., w), shadow.sums(thin, KEEPS, 3., w)
            for one, other in (("round", "round"), ("left", "right"), ("right", "left")):
                np.testing.assert_allclose(a[one], b[other][[1, 0, 3, 2]]*(-1, -1, 1, 1), atol=1e-9)

    def test_what_keeps_light_is_pushed_and_what_gives_it_back_is_not(self):
        rates = shadow.RATES[::4]
        keep, even, one = (shadow.expected(*shadow.KINDS[k], 4., rates) for k in ("keep", "even", "one"))
        self.assertAlmostEqual(keep[0], .106, delta=.002)
        self.assertLess(abs(even[0]), .001)
        # The one that gives back is pushed towards the one that keeps, and not the other way
        self.assertAlmostEqual(one[0]/keep[0], 1, delta=.01)
        self.assertLess(abs(one[1]), .01*keep[0])


class SheetTest(unittest.TestCase):
    def test_the_light_in_an_empty_sheet_is_as_strong_as_we_say(self):
        clear = Body(takes=0.)
        s = Sheet(Case(clear, clear, box=(10., 10.), apart=3.))
        for _ in range(1200):
            s.advance(look=False)
        rows = []
        for i in range(4000):
            s.advance(look=False)
            if i % 8 == 0:
                rate = ((s.now-s.last)[40:-40, 40:-40]/s.c.step).numpy()
                rows.append((rate**2).mean())
        self.assertAlmostEqual(float(np.mean(rows))/shadow.energy(), 1, delta=.08)

    def test_waves_do_to_a_body_what_the_sum_says(self):
        c = Case(box=(11., 9.), apart=3., time=100.)
        q, says = shadow.run(c), shadow.expected(c.left, c.right, c.apart, shadow.RATES[::4])
        self.assertAlmostEqual(q["took"][0]/says[2], 1, delta=.08)
        self.assertLess(abs(q["pull"][0]-says[0]), 5*q["pull"][1]+.01)

    def test_mirrors_take_nothing_in(self):
        self.assertEqual(shadow.run(Case(MIRROR, MIRROR, box=(9., 7.), apart=3., time=40.), warm=10.)["took"][0], 0)


class ArchiveTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(shadow.OUT.read_text(encoding="utf-8"))

    def test_the_archive_is_whole(self):
        shadow.check(self.data)

    def test_the_curves_are_those_of_the_sums(self):
        for kind, i, j in (("keep", 4, 4), ("one", 2, 9), ("mirror", 0, 1)):
            pair = shadow.KINDS[kind] if kind == "mirror" else [replace(b, takes=shadow.TAKES[i]) for b in shadow.KINDS[kind]]
            np.testing.assert_allclose(self.data["live"]["kinds"][kind][i][j], shadow.expected(*pair, shadow.APART[j]), atol=2e-4, rtol=2e-3)

    def test_damage_is_found(self):
        def swap(d):
            d["live"]["kinds"]["even"], d["live"]["kinds"]["keep"] = d["live"]["kinds"]["keep"], d["live"]["kinds"]["even"]
        for change in (lambda d: d["runs"].pop("wide"), lambda d: d["runs"]["keep/4"].update(pull=[.2, .001]), lambda d: d["runs"]["even/4"].update(took=[1., .001]), lambda d: d["runs"]["one/4"].update(left=[.1, -1.]),
                       lambda d: d["runs"]["keep/6"].update(left=[math.nan, .01]), lambda d: d["ours"].update(takes=1.), swap, lambda d: d["live"]["kinds"]["keep"][0].pop(), lambda d: d["live"]["apart"].pop(),
                       lambda d: d["earth"].update(power=1.), lambda d: d["earth"].pop("drag"), lambda d: d["earth"].update(days=0), lambda d: d["earth"].update(suns=-1.), lambda d: d.pop("live")):
            data = copy.deepcopy(self.data)
            change(data)
            with self.assertRaises(ValueError):
                shadow.check(data)

    def test_the_study_gives_the_numbers_of_the_runs(self):
        text = (shadow.OUT.parents[1]/"shadow.md").read_text(encoding="utf-8")
        for name, q in self.data["runs"].items():
            for side, way in (("left", 1), ("right", -1)):
                self.assertIn(f"{way*q[side][0]:.3f} ± {q[side][1]:.3f}", text, name)
            self.assertIn(f"{q['took'][0]:.2f}", text, name)

    def test_earth(self):
        e = shadow.earth()
        # The Sun is half a degree wide, so it hides about 5.4 millionths of the sky
        self.assertAlmostEqual(shadow.EARTH*shadow.FALLS*shadow.C/e["power"]*1e6, 5.41, delta=.02)
        self.assertAlmostEqual(e["power"]*e["days"]*86400/shadow.C**2/shadow.EARTH, 1, places=9)

    def test_a_run_is_kept_under_its_own_name(self):
        self.assertEqual(len({shadow.cached(c).name for c in shadow.cases().values()}), len(shadow.cases()))


if __name__ == "__main__":
    unittest.main()
