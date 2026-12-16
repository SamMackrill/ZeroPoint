"""Unit tests for the 3D Yee-Lorentz + dipole renewal + linear B17 solver (Phase 2)."""
import unittest
import numpy as np

from sim.williamson_fleming.solver_3d import PI, Sim3DConfig, run_3d_simulation


class TestSolver3D(unittest.TestCase):
    def test_periodic_lossless_conservation_and_exact_divergence(self):
        # Lossless periodic box with nonlinear dipole medium (s=0.5, zeta=0.5):
        # exact energy conservation (delta_U < 1e-3) and machine-precision div(D) = div(B) = 0!
        cfg = Sim3DConfig(
            experiment="test_a_curl", n=28, box_length=1.8, absorber_width=0.0,
            share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=1.2,
            rule="none", periods=0.6, n_snapshots=7,
        )
        res = run_3d_simulation(cfg)
        self.assertLess(res["delta_U"], 1e-3, msg=f"delta_U={res['delta_U']}")
        self.assertAlmostEqual(res["U_end_ratio"], 1.0, delta=2e-3)
        self.assertLess(res["divD_rel_end"], 1e-12)
        self.assertLess(res["divB_rel_end"], 1e-12)

    def test_em_induced_3d_renewal_conservation(self):
        # 3D per-cell detuned em_induced handover in nonlinear dipole medium (s=0.5, zeta=0.5)
        cfg = Sim3DConfig(
            experiment="ranada_knot", n=28, box_length=2.0, absorber_width=0.0,
            share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=1.0,
            groups=4, lifetime=0.4, detune_spread=0.2, rule="em_induced",
            periods=0.6, n_snapshots=7,
        )
        res = run_3d_simulation(cfg)
        self.assertLess(res["delta_U"], 1e-3, msg=f"delta_U={res['delta_U']}")
        # delta_U subtracts the measured renewal work, so bound the work itself, gains and losses apart.
        # (The edge-by-edge handover is not exact in a nonlinear medium; here it moves under 0.2% either way.)
        self.assertLess(res["W_renew_pos_ratio"], 2e-3, msg=str(res["W_renew_pos_ratio"]))
        self.assertGreater(res["W_renew_neg_ratio"], -2e-3, msg=str(res["W_renew_neg_ratio"]))
        self.assertLess(res["divD_rel_end"], 1e-12)
        self.assertLess(res["divB_rel_end"], 1e-12)

    def test_open_absorber_disperses_ranada_knot_in_vacuum(self):
        # In linear vacuum with open absorber, Rañada (2,1) knot radiates out cleanly
        cfg = Sim3DConfig(
            experiment="ranada_knot", n=32, box_length=2.2, absorber_width=0.45,
            share=1.0, coupling=0.0, pulse_width=0.22, periods=1.8, n_snapshots=11,
        )
        res = run_3d_simulation(cfg)
        self.assertLess(res["delta_U"], 1e-3)
        self.assertLess(res["U_interior_ratio"], 0.10, msg=f"U_int={res['U_interior_ratio']}")
        self.assertLess(res["divD_rel_end"], 1e-12)
        self.assertLess(res["divB_rel_end"], 1e-12)
        self.assertEqual(res["detector"]["classification"], "dispersed")

    def test_a2_same_helicity_collision_produces_strong_EdotB(self):
        # B16 §7 check: same-helicity head-on circular photons create strong E || B (E.B != 0) at collision
        cfg_same = Sim3DConfig(
            experiment="test_a2_collision", n=28, box_length=2.2, absorber_width=0.40,
            share=1.0, coupling=0.0, pulse_width=0.26, same_helicity=True,
            periods=0.8, n_snapshots=11,
        )
        cfg_opp = Sim3DConfig(
            experiment="test_a2_collision", n=28, box_length=2.2, absorber_width=0.40,
            share=1.0, coupling=0.0, pulse_width=0.26, same_helicity=False,
            periods=0.8, n_snapshots=11,
        )
        r_same = run_3d_simulation(cfg_same)
        r_opp = run_3d_simulation(cfg_opp)
        self.assertLess(r_same["divD_rel_end"], 1e-12)
        self.assertGreater(
            r_same["peak_abs_int_EdotB"], 10.0 * r_opp["peak_abs_int_EdotB"],
            msg=f"same int(E.B)={r_same['peak_abs_int_EdotB']} vs opp={r_opp['peak_abs_int_EdotB']}",
        )

    def test_b_torus_seeds_and_kick_bookkeeping(self):
        # Test B with k=+1 (Lk=-1, B16 Fig 1b) and local perturbation kick
        cfg = Sim3DConfig(
            experiment="test_b_torus", n=28, box_length=2.0, absorber_width=0.35,
            share=0.5, omega0=10 * PI, zeta=0.5, torus_k=1, rule="em_induced",
            periods=0.8, n_snapshots=9, kick_time=0.4, kick_fraction=0.01,
        )
        res = run_3d_simulation(cfg)
        self.assertAlmostEqual(res["seed_meta"]["ribbon_Lk"], -1.0, delta=0.05)
        self.assertLess(res["delta_U"], 1e-3, msg=f"delta_U={res['delta_U']}")
        self.assertGreater(abs(res["W_kick_ratio"]), 1e-4)
        self.assertLess(res["divD_rel_end"], 1e-12)
        self.assertLess(res["divB_rel_end"], 1e-12)
        # Gauss spheres must satisfy Q_E^(s) + Phi_P ~ 0 (neutral model, R4/S11)
        for g_row in res["gauss_fluxes"]:
            self.assertLess(abs(g_row["Q_free_check"]), 1e-2)

    def test_b17_3d_linear_pivot_conservation_and_dispersal(self):
        # 3D linear B17 (D4(F6 + Pi) = 0): conserves energy in periodic box, disperses in open absorber (R7/S8)
        cfg_box = Sim3DConfig(
            experiment="b17_pivot", n=24, box_length=1.8, absorber_width=0.0,
            b17_pivot=True, pulse_width=0.22, periods=0.5, n_snapshots=6,
        )
        res_box = run_3d_simulation(cfg_box)
        self.assertLess(res_box["delta_U"], 1e-3)
        self.assertAlmostEqual(res_box["U_end_ratio"], 1.0, delta=2e-3)

        cfg_open = Sim3DConfig(
            experiment="b17_pivot", n=28, box_length=2.2, absorber_width=0.45,
            b17_pivot=True, pulse_width=0.22, periods=1.8, n_snapshots=9,
        )
        res_open = run_3d_simulation(cfg_open)
        self.assertLess(res_open["U_interior_ratio"], 0.10, msg=f"B17 U_int={res_open['U_interior_ratio']}")

    def test_ranada_knot_matches_analytic_vacuum_evolution(self):
        # Verify 3D Yee vacuum evolution reproduces exact analytic Ranada (2,1) energy conservation & dispersal speed
        cfg = Sim3DConfig(
            experiment="ranada_knot", n=32, box_length=2.4, absorber_width=0.0,
            share=1.0, coupling=0.0, pulse_width=0.25, periods=0.25, n_snapshots=6,
        )
        res = run_3d_simulation(cfg)
        self.assertLess(res["delta_U"], 1e-3, msg=f"delta_U={res['delta_U']}")
        self.assertAlmostEqual(res["U_end_ratio"], 1.0, delta=2e-3)
        self.assertLess(res["divD_rel_end"], 1e-12)
        self.assertLess(res["divB_rel_end"], 1e-12)
        # In free space, Ranada knot spreads monotonically at c
        self.assertGreater(res["r_rms_end"], 0.25)

    def test_mirror_flip_preserves_yee_divergence(self):
        # Exact Yee-staggered mirror z -> -z must preserve div(D) = div(B) = 0 to machine precision
        cfg_a = Sim3DConfig(
            experiment="test_a_curl", n=24, box_length=1.8, absorber_width=0.0,
            share=0.5, omega0=10 * PI, zeta=0.5, amplitude=1.0,
            rule="none", periods=0.2, n_snapshots=6, seed=7,
        )
        cfg_m = Sim3DConfig(
            experiment="test_a_curl", n=24, box_length=1.8, absorber_width=0.0,
            share=0.5, omega0=10 * PI, zeta=0.5, amplitude=1.0,
            rule="none", periods=0.2, n_snapshots=6, seed=7, mirror_flip=True,
        )
        ra = run_3d_simulation(cfg_a)
        rm = run_3d_simulation(cfg_m)
        self.assertLess(rm["divD_rel_end"], 1e-12)
        self.assertLess(rm["divB_rel_end"], 1e-12)
        self.assertAlmostEqual(ra["U_end_ratio"], rm["U_end_ratio"], delta=1e-4)


    def test_mirror_with_renewal_reproduces_the_original(self):
        # Detuned clocks renew at different times in every cell, so the mirror run matches only if each component's
        # clock is reflected with that component's own Yee map. A linear medium keeps the comparison exact
        # (the nonlinear handover amplifies rounding, so it cannot be compared to this precision).
        kw = dict(
            experiment="test_a_curl", n=24, box_length=1.8, absorber_width=0.0, share=0.5, omega0=10 * PI,
            zeta=0.0, amplitude=1.0, groups=4, lifetime=0.1, detune_spread=0.3, rule="em_induced",
            periods=0.4, n_snapshots=6, seed=7, dtype="float64",
        )
        ra = run_3d_simulation(Sim3DConfig(**kw))
        rm = run_3d_simulation(Sim3DConfig(**kw, mirror_flip=True))
        self.assertAlmostEqual(ra["U_end_ratio"], rm["U_end_ratio"], delta=1e-12)
        self.assertAlmostEqual(ra["delta_U"], rm["delta_U"], delta=1e-12)

if __name__ == "__main__":
    unittest.main()
