import unittest

import numpy as np
import torch

from sim.williamson_fleming.pair_ensemble import EnsembleSim
from sim.williamson_fleming.run_convergence import check_mesh, grid_config, late_window
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, _yee_div_B, _yee_div_E
from sim.williamson_fleming.trapped_states import TAU, TrapConfig, TrapSim, _maxwell_start, run_trap


class TestConvergence(unittest.TestCase):
    def test_box_scan_keeps_probes_registered(self):
        base = TrapConfig(n=40)
        a = TrapSim(base)
        b = TrapSim(grid_config(base, 56, 40))
        self.assertAlmostEqual(a.h, b.h)
        self.assertAlmostEqual(a.dt, b.dt)
        np.testing.assert_allclose(a.R[a.probe.numpy()], b.R[b.probe.numpy()], atol=1e-14)
        with self.assertRaises(ValueError):
            grid_config(base, 58, 56)

    def test_padding_keeps_original_ramp_and_extends_peak_damping(self):
        base = TrapConfig(n=24, dtype="float64")
        a = TrapSim(base)
        b = TrapSim(grid_config(base, 32, 24, pad_absorber=True))
        for old, new in zip(a.damp_e + a.damp_b, b.damp_e + b.damp_b):
            torch.testing.assert_close(old, new[4:-4, 4:-4, 4:-4], atol=1e-14, rtol=0)
            self.assertAlmostEqual(float(new[0, 16, 16]), np.exp(-20 * a.dt))
        with self.assertRaises(ValueError):
            grid_config(base, 32, None, pad_absorber=True)
        with self.assertRaises(ValueError):
            grid_config(TrapConfig(absorber=0), 32, 24, pad_absorber=True)

    def test_maxwell_start_satisfies_discrete_curls_and_divergences(self):
        for n in (15, 16):
            sim = TrapSim(TrapConfig(n=n, f_seed=0.27, match_maxwell=True, dtype="float64"))
            # Advance the prescribed harmonic source analytically by a quarter cycle.
            w = TAU * sim.cfg.f_seed
            d90, b90 = _maxwell_start([v / w for v in sim.v], [-w * p for p in sim.p], sim.h, sim.s, w)
            for curl, d in zip(_yee_curl_B(*sim.B, sim.ih), d90):
                torch.testing.assert_close(curl, w * d, atol=1e-11, rtol=1e-11)
            for curl, b in zip(_yee_curl_E(*sim.E(), sim.ih), b90):
                torch.testing.assert_close(curl, -w * b, atol=1e-11, rtol=1e-11)
            self.assertLess(float(_yee_div_B(*sim.B, sim.ih).abs().max()), 1e-11)
            self.assertLess(float(_yee_div_E(*sim.D, sim.ih).abs().max()), 1e-11)

    def test_maxwell_start_rejects_resonant_box_and_charged_seed(self):
        for kw in (dict(f_seed=1.1), dict(charge=0.1)):
            with self.assertRaises(ValueError):
                TrapSim(TrapConfig(n=16, match_maxwell=True, **kw))

    def test_tracking_and_matching_do_not_inject_energy_after_release(self):
        cfg = TrapConfig(n=16, periods=1, f_seed=0.27, zeta=0.85, absorber=0,
                         match_maxwell=True, dtype="float64")
        result = run_trap(cfg, audit_energy=True, track_energy=True, initial_energy=5.3)
        self.assertAlmostEqual(result["release_energy"], 5.3, delta=5.3e-6)
        self.assertEqual(result["energy_added_while_held"], 0)
        self.assertAlmostEqual(result["solver_total_end"], 1, delta=0.002)
        self.assertAlmostEqual(result["yee_core_end"], result["yee_series"][-1]["core"])
        with self.assertRaises(ValueError):
            late_window(result)

    def test_late_screen_excludes_launch_transient(self):
        series = [dict(t=i, core=0.7, rms=1, turns_per_T0=0.1) for i in range(26)]
        series[4]["core"] = 0
        series[8]["rms"] = 1.08
        stats = late_window(dict(yee_series=series, f_own=0.5))
        self.assertEqual(stats["window_start"], 5)
        self.assertEqual(stats["yee_core_min_window"], 0.7)
        self.assertAlmostEqual(stats["rms_drift_window"], 0.08)
        self.assertAlmostEqual(stats["yee_turns_window"], 0.2)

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
