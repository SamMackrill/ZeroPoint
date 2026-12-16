"""Tests for several pairs per cell with fixed lifetimes (Phase 2d)."""
import unittest

import torch

from sim.williamson_fleming.pair_ensemble import EnsembleSim
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim

torch.set_num_threads(4)
BASE = dict(n=16, zeta=0.85, amplitude=8.0, f_seed=0.5, dtype="float64", absorber=0.0, half_cycle=2.27)


def _run(sim, periods):
    for _ in range(int(periods / sim.dt)):
        sim.step()
    return sim


class TestEnsemble(unittest.TestCase):
    def test_pairs_in_step_reproduce_one_pair(self):
        one, four = _run(TrapSim(TrapConfig(**BASE)), 1.5), _run(EnsembleSim(TrapConfig(**BASE, pairs=4)), 1.5)
        self.assertLess(max(float((a - b).abs().max()) for a, b in zip(one.p, four.p)), 1e-12)
        self.assertAlmostEqual(one.energy(), four.energy(), delta=1e-10)

    def test_closure_ends_pairs_as_their_ends_meet_and_conserves_energy(self):
        sim = EnsembleSim(TrapConfig(**BASE, pairs=4, lifetime=2.27, death="closure"))
        u0 = sim.energy()
        _run(sim, 3.0)
        self.assertGreater(sim.deaths, 1000)
        self.assertLess(sim.stats()["death_phase"], 0.02)
        self.assertLess(abs(sim.energy() / u0 - 1.0), 2e-3)

    def test_gate_handover_is_exact_and_drift_is_small(self):
        sim = EnsembleSim(TrapConfig(**BASE, pairs=4, lifetime=2.27, death="gate"))
        u0 = sim.energy()
        _run(sim, 2.0)
        self.assertGreater(sim.deaths, 1000)
        self.assertLess(abs(sim.renewal_work) / u0, 1e-9)
        self.assertLess(abs(sim.energy() / u0 - 1.0), 1e-2)  # integrator drift, shrinking as dt^2

    def test_unaffordable_handovers_are_undone_completely(self):
        class Costly(EnsembleSim):  # every birth appears to cost far more than the newborns can pay
            def energy(self, raw=False):
                return super().energy(raw) + 1e6 * self.deaths

        sim = Costly(TrapConfig(**BASE, pairs=4, lifetime=2.27, death="gate"))
        _run(sim, 0.2)
        for a in sim.age:
            a.fill_(sim.tau)  # every pair is due
        q0, u0 = [q.clone() for q in sim.q], [u.clone() for u in sim.u]
        undone, deaths = sim.rolled_back, sim.deaths
        sim._expire([q.clone() for q in sim.q])
        self.assertEqual((sim.rolled_back, sim.deaths), (undone + 1, deaths))
        for a, b in zip(sim.q + sim.u, q0 + u0):
            self.assertIsInstance(a, torch.Tensor)
            self.assertTrue(torch.equal(a, b))
        sim.step()  # the restored state still steps

    def test_window_limits_the_phase_at_which_pairs_end(self):
        sim = _run(EnsembleSim(TrapConfig(**BASE, pairs=4, lifetime=2.27, death="gate", death_window=0.05)), 3.0)
        self.assertGreater(sim.deaths, 100)
        self.assertLess(sim.stats()["death_phase"], 0.05)

    def test_vanishing_pairs_take_their_energy(self):
        sim = _run(EnsembleSim(TrapConfig(**BASE, pairs=4, lifetime=2.27, death="vanish")), 1.0)
        self.assertGreater(sim.deaths, 100)
        self.assertGreater(sim.lost, 0.0)


if __name__ == "__main__":
    unittest.main()
