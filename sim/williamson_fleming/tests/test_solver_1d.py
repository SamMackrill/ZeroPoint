"""Unit tests for the 1D Yee-Lorentz solver, handover rules, s = 0 elliptic limit, and Floquet stability."""
import math
import unittest

from sim.williamson_fleming.solver_1d import (
    PI,
    Sim1DConfig,
    floquet_spectral_radius,
    linear_dispersion,
    run_1d_pulse,
)


class TestSolver1D(unittest.TestCase):
    def test_vacuum_pulse_speed_and_conservation(self):
        cfg = Sim1DConfig(share=1.0, omega0=4 * PI, coupling=1e-6, rule="none", polarisation="circular", periods=5.0)
        res = run_1d_pulse(cfg)
        self.assertAlmostEqual(res["U_end_ratio"], 1.0, places=4)
        self.assertAlmostEqual(res["Sx_ratio"], 1.0, places=3)
        self.assertAlmostEqual(res["chirality_ratio"], 1.0, places=3)
        self.assertAlmostEqual(res["vg_measured"], 1.0, delta=0.015)
        self.assertLess(res["delta_U"], 1e-4)

    def test_linear_dispersion_and_noether_momentum_nonlinear(self):
        # Nonlinear lossless uniform medium (s = 0.4, zeta = 0.5) must conserve U and P_can (S5)
        cfg = Sim1DConfig(share=0.4, omega0=8 * PI, zeta=0.5, Ps=1.0, rule="none", polarisation="linear", periods=4.0)
        res = run_1d_pulse(cfg)
        self.assertLess(res["delta_U"], 1e-3)
        self.assertLess(res["P_can_drift"], 2e-3)

        # Linear group speed check against analytic formula
        cfg_lin = Sim1DConfig(share=0.5, omega0=8 * PI, rule="none", polarisation="linear", periods=6.0)
        res_lin = run_1d_pulse(cfg_lin)
        self.assertAlmostEqual(res_lin["vg_measured"], res_lin["vg_analytic"], delta=0.02)

    def test_exact_s0_elliptic_limit(self):
        # Exact s = 0 (D = P) elliptic curl-curl solver (S3)
        cfg = Sim1DConfig(share=0.0, omega0=12 * PI, rule="none", polarisation="circular", periods=6.0)
        res = run_1d_pulse(cfg)
        self.assertAlmostEqual(res["U_end_ratio"], 1.0, places=3)
        self.assertAlmostEqual(res["Sx_ratio"], 1.0, delta=0.01)
        self.assertAlmostEqual(res["chirality_ratio"], 1.0, delta=0.01)
        self.assertAlmostEqual(res["vg_measured"], res["vg_analytic"], delta=0.015)
        self.assertLess(res["delta_U"], 1e-3)

    def test_em_induced_beats_r2_on_circular_pulse(self):
        # Compare regularised R2 vs pure-field em_induced on a circular pulse at s = 0.5 (S2)
        base = dict(share=0.5, omega0=12 * PI, groups=4, lifetime=0.5, polarisation="circular", periods=10.0)
        res_r2 = run_1d_pulse(Sim1DConfig(rule="r2_conserve", **base))
        res_em = run_1d_pulse(Sim1DConfig(rule="em_induced", **base))
        # Both conserve total energy tightly
        self.assertLess(res_r2["delta_U"], 1e-3)
        self.assertLess(res_em["delta_U"], 1e-3)
        # em_induced must preserve forward flux, chirality, and low dark-mode leakage dramatically better than R2!
        self.assertGreater(res_em["Sx_ratio"], 0.95, msg=f"em_induced={res_em}")
        self.assertGreater(res_em["chirality_ratio"], 0.95, msg=f"em_induced={res_em}")
        self.assertLess(res_em["u_dark_ratio"], 0.02, msg=f"em_induced={res_em}")
        self.assertTrue(res_em["gate_pass"], msg=f"em_induced failed gate: {res_em['gate_checks']}")
        # R2 loses significant flux/helicity into dark modes
        self.assertGreater(res_r2["u_dark_ratio"], res_em["u_dark_ratio"])

    def test_nonlinear_em_induced_energy_conservation(self):
        # Verify safeguarded bisection root-finder conserves energy for zeta > 0 too (S2)
        cfg = Sim1DConfig(
            share=0.5, omega0=12 * PI, zeta=0.5, Ps=1.0, groups=4, lifetime=0.5,
            rule="em_induced", polarisation="circular", periods=4.0,
        )
        res = run_1d_pulse(cfg)
        self.assertLess(res["delta_U"], 1e-3)
        self.assertLess(abs(res["W_renew_pos_ratio"] + res["W_renew_neg_ratio"]), 1e-3)
        self.assertGreater(res["Sx_ratio"], 0.90)

    def test_floquet_resonance_matches_s2(self):
        # S2: m=4, s=0.20, w0=8*pi, k=2*pi is parametrically unstable (|lambda_max| > 1.1);
        # doubling groups to m=8 moves out of the Floquet tongue (|lambda_max| < 0.95).
        rho_m4 = floquet_spectral_radius(share=0.20, omega0=8 * PI, groups=4, lifetime=0.5)
        rho_m8 = floquet_spectral_radius(share=0.20, omega0=8 * PI, groups=8, lifetime=0.5)
        self.assertGreater(rho_m4, 1.10)
        self.assertLess(rho_m8, 0.95)


if __name__ == "__main__":
    unittest.main()
