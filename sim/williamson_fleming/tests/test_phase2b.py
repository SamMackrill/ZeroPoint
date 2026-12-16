"""Tests for the Phase 2b seed gate, trapped-state solver and phase-locked renewal."""
import math
import unittest

import torch

from sim.williamson_fleming.seed_gate import loop_limit
from sim.williamson_fleming.trapped_states import TAU, TrapConfig, TrapSim, run_trap

torch.set_num_threads(4)


class TestLoopLimit(unittest.TestCase):
    def test_limit_is_far_below_two_and_grid_independent(self):
        coarse, fine = loop_limit(box=6.0, n=30), loop_limit(box=6.0, n=48)
        self.assertAlmostEqual(coarse["max_turns_per_period"], fine["max_turns_per_period"], delta=0.002)
        self.assertLess(fine["max_turns_per_period"], 0.35)
        self.assertGreater(fine["max_turns_per_period"], 0.28)


class TestTrapSolver(unittest.TestCase):
    def test_energy_is_conserved_in_a_closed_box(self):
        for zeta in (0.0, 0.85, -3.0):
            sim = TrapSim(TrapConfig(n=20, zeta=zeta, amplitude=3.0, absorber=0.0, dtype="float64"))
            u0 = sim.energy()
            for _ in range(int(2.0 / sim.dt)):
                sim.step()
            self.assertLess(abs(sim.energy() / u0 - 1.0), 5e-3, msg=f"zeta={zeta}")

    def test_linear_modes_carry_angular_momentum_m(self):
        for seed, m in (("vortex0", 0), ("vortex1", 1), ("vortex2", 2)):
            r = run_trap(TrapConfig(seed=seed, size=0.2, n=32, zeta=0.0, amplitude=1.0, f_seed=0.67, periods=4.0))
            self.assertAlmostEqual(r["Omega_Jz_over_U"], m, delta=0.2, msg=seed)


class TestPhaseLockedRenewal(unittest.TestCase):
    CFG = dict(n=20, zeta=0.85, amplitude=8.0, f_seed=0.5, dtype="float64", periods=3.0)

    def _final(self, **kw):
        sim = TrapSim(TrapConfig(**{**self.CFG, **kw}))
        for _ in range(int(3.0 / sim.dt)):
            sim.step()
        return sim

    def test_carry_is_identical_to_no_renewal(self):
        a, b = self._final(direction="none"), self._final(direction="carry")
        self.assertGreater(b.events, 1000)
        for x, y in zip(a.p + a.B, b.p + b.B):
            self.assertTrue(torch.equal(x, y))

    def test_renewal_at_zero_separation_conserves_energy(self):
        for direction in ("induced", "random", "counter"):
            sim = self._final(direction=direction)
            self.assertGreater(sim.events, 1000)
            self.assertLess(abs(sim.renewal_work) / sim.energy(), 0.02, msg=direction)

    def test_successor_direction_comes_from_the_field_not_the_old_pair(self):
        # Reverse the surrounding field and the successors must reverse with it.
        sim = TrapSim(TrapConfig(**self.CFG, direction="induced"))
        for _ in range(int(0.8 / sim.dt)):
            sim.step()
        sim.B = [-b for b in sim.B]
        # The components that are nearly closed have "just crossed zero". (Ending wide-open pairs would ask the
        # successors for more energy than they hold, and the step would rightly be undone.)
        pmax = max(float(x.abs().max()) for x in sim.p)
        picked = [inside & (x.abs() < 1e-3 * pmax) for x, inside in zip(sim.p, sim.inside)]
        before = [torch.where(m, -x, x) for x, m in zip(sim.p, picked)]
        old_v = [v.clone() for v in sim.v]
        kept0, renewed0, undone0 = sim.kept_direction, sim.renewed_energy, sim.rolled_back
        sim._renew(before)
        self.assertEqual(sim.rolled_back, undone0)
        share = (sim.kept_direction - kept0) / (sim.renewed_energy - renewed0)
        self.assertLess(share, 0.5)
        self.assertFalse(all(torch.equal(a, b) for a, b in zip(old_v, sim.v)))


if __name__ == "__main__":
    unittest.main()
