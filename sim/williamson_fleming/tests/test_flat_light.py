"""The flat world behind the live lab."""
import json
import math
import unittest

import numpy as np

from sim.williamson_fleming import flat_light as fl, full_aether as fa

DATA = json.loads(fl.OUT.read_text(encoding="utf-8"))


class FlatLight(unittest.TestCase):
    def test_the_archive_was_made_with_these_settings(self):
        self.assertEqual({k: (c["size"], c["m"], c["speed"], c["align"]) for k, c in DATA["checks"].items()}, fl.CHECKS)
        self.assertEqual({k: {x: c[x] for x in fl.PAIRS[k]} for k, c in DATA["pairs"].items()}, fl.PAIRS)
        self.assertAlmostEqual(DATA["ceiling"], fa.band_top(.06), delta=1e-5)
        light = next(l for l in DATA["lights"] if l["align"] == .9 and l["m"] == 1)
        f, half, r, u = fl.held(.9, 1)
        self.assertEqual((light["f"], light["half"]), (round(f, 5), round(half, 4)))
        self.assertAlmostEqual(light["limit"], fl.limit(.9, 1), delta=1e-5)
        np.testing.assert_allclose(light["u"][1:], np.interp(DATA["apart"]*np.arange(1, 166), r, u), atol=2e-3)

    def test_held_light_does_not_depend_on_the_sampling(self):
        self.assertAlmostEqual(fl.held(.9, 1, points=600)[0], fl.held(.9, 1, points=300)[0], delta=.005)

    def test_energy_is_kept_when_nothing_soaks_it_up(self):
        world = fl.Flat(n=32, length=2., damp=0.)
        world.p = world.settled(world.charge(0, 0, .8))
        world.shine(0, 0, .1, .8)
        first = [e.sum() for e in world.energy()]
        for _ in range(50):
            world.advance(.02)
        last = [e.sum() for e in world.energy()]
        self.assertAlmostEqual(sum(last)/sum(first), 1, delta=1e-5)

    def test_the_held_light_turns_at_its_own_rate_and_stays_the_right_way_round(self):
        world = fl.Flat(n=64, length=3.)
        world.p = world.settled(world.charge(0, 0, .9))
        f = world.shine(0, 0, .01, .9)
        before, w = world.u.copy(), math.tau*f
        side = lambda u, turn: (u*np.cos(np.arctan2(world.y, world.x)-turn)*(np.hypot(world.x, world.y) < .5)).sum()
        for _ in range(100):
            world.advance(.02)
        # u = shape × cos(angle - w t), so looking for it turned on by w t finds all of it.
        self.assertAlmostEqual(side(world.u, w*2.)/side(before, 0), 1, delta=.03)
        self.assertLess(abs(side(world.u, w*2.+math.pi/2)), .1*abs(side(before, 0)))

    def test_a_charge_handed_on_is_the_same_charge_further_along(self):
        world = fl.Flat(n=64, length=3.)
        world.p = world.settled(world.charge(0, 0, .8))
        world.hand_on(0, .04, .8)
        spread = world.d(world.p[0], world.kx)+world.d(world.p[1], world.ky)
        np.testing.assert_allclose(spread, world.charge(.04, 0, .8), atol=.02*world.charge(0, 0, .8).max())

    def test_pairs_past_full_alignment_stop_the_run(self):
        world = fl.Flat(n=32, length=2.)
        with self.assertRaises(FloatingPointError):
            world.stiff(np.full((2, 32, 32), .8), np.zeros((32, 32)))


if __name__ == "__main__":
    unittest.main()
