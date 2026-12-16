import unittest

import numpy as np
import torch

from sim.williamson_fleming.pair_ensemble import EnsembleSim
from sim.williamson_fleming.run_convergence import check_mesh
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim


class TestConvergence(unittest.TestCase):
    def test_density_integrates_to_solver_energy(self):
        for cls, pairs in ((TrapSim, 1), (EnsembleSim, 3)):
            with self.subTest(pairs=pairs):
                sim = cls(TrapConfig(n=12, pairs=pairs, zeta=0.85, dtype="float64",
                                     continuum_peak=True, lifetime=0.001 if pairs > 1 else 0))
                for _ in range(4):
                    sim.step()
                density = sim.yee_energy_density()
                self.assertTrue(np.all(density >= 0))
                self.assertAlmostEqual(density.sum() * sim.h**3, sim.energy(), delta=1e-9)

    def test_opposite_velocities_survive_averaging(self):
        sim = EnsembleSim(TrapConfig(n=12, pairs=2, amplitude=0, dtype="float64"))
        sim.u[0][0].fill_(1)
        sim.u[0][1].fill_(-1)
        sim._sync()
        np.testing.assert_allclose(sim.yee_energy_density(), 1 / (2 * sim.g))

    def test_continuum_seed_refines_at_second_order(self):
        # At x=z=0, y=size, the z edge carries the peak of curl(b e_x).
        errors = []
        for n in (16, 32):
            sim = TrapSim(TrapConfig(n=n, size=0.3, amplitude=1, continuum_peak=True))
            # z is half a step off the midplane on z edges.
            errors.append(abs(1 - abs(float(sim.p[2][n//2, 5*n//8, n//2]))))
        self.assertTrue(3.5 < errors[0] / errors[1] < 4.5)

    def test_mesh_requires_two_small_changes(self):
        rows = [dict(n=n, yee_core_end=u, turns_per_own_period=0.07)
                for n, u in [(40, 0.71), (56, 0.76), (72, 0.761)]]
        self.assertEqual(check_mesh(rows), {"yee_core_end": False, "turns_per_own_period": True})
        with self.assertRaises(ValueError):
            check_mesh(rows[:2])
