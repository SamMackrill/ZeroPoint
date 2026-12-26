import copy
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import one_way as ow


class OneWay(unittest.TestCase):
    def test_neighbours_never_pass_on_all_their_turning(self):
        for x in (.01, .1, 1., 10.):
            self.assertLess(ow.passed_on(x), 1)
        for drag in (.1, 1., 20.):
            self.assertLess(max(ow.dragged(1., drag, [.5, 2., 5.])), 1)
            self.assertLess(max(ow.dragged(1., drag, [1., 2., 5.], moving=1.)), 1-1e-5)
        # With no pull, a pair from rest reaches W(1 - exp(-drag t)).
        for life, share in zip((1., 3.), ow.dragged(0., 1., [1., 3.])):
            self.assertAlmostEqual(share, 1-(1-math.exp(-life))/life, places=6)

    def test_strong_drag_gives_the_exact_answer(self):
        # Drag 40 swamps the inertia, which then matters for only the first 1/40 of a unit of time.
        for life, share in zip((20., 60.), ow.dragged(1., 40., [20., 60.], pairs=201)):
            self.assertAlmostEqual(share, ow.passed_on(life/80), delta=2e-3)
        # Fast turning gets closer, but never there.
        self.assertLess(max(ow.dragged(1., 20., [2., 10.], W=1.)), 1)

    def test_swapping_a_pairs_ends_reverses_the_force(self):
        for length in (.1, .5, .8):
            T = ow.electric(length)
            np.testing.assert_allclose(np.roll(T, ow.ANGLES//2, 1), -T, atol=1e-12)
            np.testing.assert_allclose(np.roll(T, ow.ANGLES//2, 2), -T, atol=1e-12)
            # Mirrored pairs feel mirrored forces, from the neighbour on the other side.
            flip = -np.arange(ow.ANGLES) % ow.ANGLES
            np.testing.assert_allclose(T[0][flip][:, flip], -T[1], atol=1e-12)

    def test_short_pairs_feel_the_textbook_dipole_force(self):
        T, a = ow.electric(.02, near=0.).sum(0), np.arange(ow.ANGLES)/ow.ANGLES*math.tau
        # U = cos a cos b - 2 sin a sin b, twice over
        want = np.sin(a)[:, None]*np.cos(a)+2*np.cos(a)[:, None]*np.sin(a)
        np.testing.assert_allclose(T, want/abs(want).max(), atol=2e-3)

    def test_pairs_may_lean_but_dont_turn(self):
        T = ow.electric(.5)
        lean, lined, turning = ow.settle(T, 1., 3., 2.)
        self.assertGreater(lean, .5)
        self.assertGreater(lined, .05)
        self.assertLess(abs(turning), 1e-9)
        # A weak push leaves them pointing at the charge.
        self.assertLess(abs(ow.settle(T, 1., .3, 2.)[0]), 1e-9)

    def test_net_turning_is_down_to_chance(self):
        few, many = (np.sqrt((ow.ring(n, rings=4096//n, time=60., drag=1., push=1., torque=ow.electric(.5))[0][20:]**2).mean()) for n in (32, 512))
        self.assertAlmostEqual(few/many, 4, delta=.6)

    def test_shared_turning_fades_unless_pairs_carry_on(self):
        rest, turning = (ow.ring(20000, start=1., life=.3, birth=b, time=31.)[0][:, 0] for b in ("rest", "turning"))
        self.assertLess(abs(rest[10]), .03)
        self.assertGreater(turning[10], .7)
        self.assertLess(turning[30], turning[10]-.1)

    def test_the_lab_refuses_incomplete_results(self):
        data = json.loads(ow.OUT.read_text(encoding="utf-8"))
        ow.check(data)
        for damage in (lambda d: d["dragged"][0][1].pop(), lambda d: d["sizes"][0][2].pop(), lambda d: d["fading"].pop("same"), lambda d: d.pop("lives"), lambda d: d.pop("joined"),
                       lambda d: d["lives"].__setitem__(0, None), lambda d: d["joined"][1][1].__setitem__(2, "0.9"), lambda d: d["dragged"][0].__setitem__(1, None),
                       lambda d: d["sizes"][0][2].__setitem__(0, None), lambda d: d["sizes"][0].__setitem__(1, math.nan), lambda d: d["leaning"][0].pop(),
                       lambda d: d["fading"]["rest"].__setitem__(50, None), lambda d: d.update(fading=None)):
            broken = copy.deepcopy(data)
            damage(broken)
            with self.assertRaises(ValueError):
                ow.check(broken)


if __name__ == "__main__":
    unittest.main()
