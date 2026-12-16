"""Unit tests for the 2D cylindrical (r, z) Yee-Lorentz solver and linear B17 comparison."""
import math
import unittest

from sim.williamson_fleming.solver_2d_cyl import PI, Sim2DCylConfig, run_2d_cylindrical


class TestSolver2DCyl(unittest.TestCase):
    def test_lossless_cavity_conservation_and_div_free_across_m(self):
        # Closed PEC cavity (absorber_width=0) must conserve energy and preserve div D = 0 for m = 0, 1, 2
        for m in (0, 1, 2):
            cfg = Sim2DCylConfig(
                m=m, share=1.0, coupling=0.0, r_max=1.5, z_half=1.5, nr=36, nz=72,
                absorber_width=0.0, periods=1.5, seed_type="torus_ring",
            )
            res = run_2d_cylindrical(cfg)
            self.assertAlmostEqual(res["U_end_ratio"], 1.0, delta=0.02, msg=f"m={m}: {res}")
            self.assertLess(res["divD_rel_end"], 1e-10, msg=f"m={m} divD={res['divD_rel_end']}")

    def test_open_absorber_disperses_linear_torus_with_low_reflection(self):
        # In linear vacuum with matched absorber, an initially localised torus ring radiates away (R6, R15)
        cfg = Sim2DCylConfig(
            m=1, share=1.0, coupling=0.0, r_max=2.2, z_half=2.2, nr=52, nz=104,
            absorber_width=0.6, absorber_sigma=20.0, periods=3.0, seed_type="torus_ring",
            seed_radius=0.35, seed_width=0.20,
        )
        res = run_2d_cylindrical(cfg)
        self.assertLess(res["U_interior_ratio"], 0.05, msg=f"Expected dispersal, got {res['U_interior_ratio']}")
        self.assertLess(res["divD_rel_end"], 1e-10)

    def test_dipole_medium_s_lt_1_conserves_energy_in_cavity(self):
        cfg = Sim2DCylConfig(
            m=1, share=0.5, omega0=12 * PI, r_max=1.5, z_half=1.5, nr=30, nz=60,
            absorber_width=0.0, periods=0.8, seed_type="torus_ring",
        )
        res = run_2d_cylindrical(cfg)
        self.assertAlmostEqual(res["U_end_ratio"], 1.0, delta=0.03, msg=str(res))

    def test_b17_decoupling_and_seeded_pivot_dispersal(self):
        # S8 check 1: divergence-free seed in linear B17 leaves Pi identically 0!
        cfg_divfree = Sim2DCylConfig(
            m=1, b17_pivot=True, r_max=1.5, z_half=1.5, nr=32, nz=64,
            absorber_width=0.0, periods=1.0, seed_type="torus_ring",
        )
        res_df = run_2d_cylindrical(cfg_divfree)
        self.assertLess(res_df["U_pi_end_ratio"], 1e-20, msg=f"Linear B17 should leave Pi=0 for div-free seed: {res_df}")

        # S8 check 2: seeded scalar pivot pulse in lossless cavity conserves U_EM + U_Pi and transfers energy to longitudinal E
        cfg_pi_cav = Sim2DCylConfig(
            m=0, b17_pivot=True, r_max=1.5, z_half=1.5, nr=36, nz=72,
            absorber_width=0.0, periods=1.2, seed_type="b17_pivot_pulse", seed_width=0.22,
        )
        res_cav = run_2d_cylindrical(cfg_pi_cav)
        self.assertAlmostEqual(res_cav["U_end_ratio"], 1.0, delta=0.02, msg=str(res_cav))
        # Energy oscillates between Pi and longitudinal E_parallel (so U_pi_end < U_pi_0)
        self.assertLess(res_cav["U_pi_end_ratio"], 0.90)

        # S8 check 3: seeded scalar pivot pulse in open absorber disperses at speed c (R7)
        cfg_pi_open = Sim2DCylConfig(
            m=0, b17_pivot=True, r_max=2.0, z_half=2.0, nr=48, nz=96,
            absorber_width=0.6, absorber_sigma=20.0, periods=3.0, seed_type="b17_pivot_pulse", seed_width=0.22,
        )
        res_open = run_2d_cylindrical(cfg_pi_open)
        self.assertLess(res_open["U_interior_ratio"], 0.05, msg=str(res_open))


class TestSolver2DValidation(unittest.TestCase):
    def test_pivot_seed_needs_the_pivot(self):
        with self.assertRaises(ValueError):
            run_2d_cylindrical(Sim2DCylConfig(m=0, seed_type="b17_pivot_pulse", b17_pivot=False, nr=12, nz=24, periods=0.05))

    def test_interior_energy_includes_dipoles(self):
        # With no absorber every cell is interior, so the interior and total ratios must agree.
        cfg = Sim2DCylConfig(m=1, share=0.5, omega0=12 * PI, r_max=1.5, z_half=1.5, nr=24, nz=48,
                             absorber_width=0.0, periods=0.3, seed_type="torus_ring")
        res = run_2d_cylindrical(cfg)
        self.assertAlmostEqual(res["U_interior_ratio"], res["U_end_ratio"], places=10)

if __name__ == "__main__":
    unittest.main()
