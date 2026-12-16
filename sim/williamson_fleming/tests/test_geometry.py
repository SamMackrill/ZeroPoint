"""Unit tests for toroidal reference geometry, (Lk, Tw, Wr), and Rañada knotted null fields."""
import math
import unittest
import numpy as np

from sim.williamson_fleming.geometry import (
    PI,
    bishop_frame,
    build_torus_curve,
    ranada_torus_knot_field,
    ribbon_invariants,
    seed_frame_fields,
    torus_length_integral,
)


class TestTorusGeometry(unittest.TestCase):
    def test_beta_zero_limit(self):
        # As beta -> 0, I(beta) -> 4*pi and major radius A -> lambda / (4*pi)
        I0 = torus_length_integral(0.0)
        self.assertAlmostEqual(I0, 4.0 * PI, places=10)
        c = build_torus_curve(beta=1e-4, wavelength=2.5, n=600)
        self.assertAlmostEqual(c.major_radius, 2.5 / (4.0 * PI), places=6)

    def test_uniform_arclength_sampling(self):
        c = build_torus_curve(beta=0.34, wavelength=1.0, n=800, uniform_arclength=True)
        seg = np.linalg.norm(np.roll(c.X, -1, axis=0) - c.X, axis=1)
        # Constant segment length to high precision
        self.assertLess(seg.std() / seg.mean(), 1e-4)
        self.assertAlmostEqual(float(seg.sum()), 1.0, places=4)

    def test_calugareanu_invariants_and_reversals(self):
        c = build_torus_curve(beta=0.34, wavelength=1.0, sigma=1, eta=1, n=1000)
        expected_lk = {1: -1, 0: -2, 2: 0, -1: -3}
        for k, lk_target in expected_lk.items():
            E, B = seed_frame_fields(c, k=k)
            inv = ribbon_invariants(c, E)
            self.assertEqual(int(inv["Lk_int"]), lk_target, msg=f"k={k}: {inv}")
            self.assertAlmostEqual(inv["Lk"], inv["Tw"] + inv["Wr"], places=10)
            # Check orthogonality E . t = 0, B . t = 0, E . B = 0, E x B = t
            self.assertLess(float(np.max(np.abs((E * c.tangent).sum(1)))), 1e-12)
            self.assertLess(float(np.max(np.abs((E * B).sum(1)))), 1e-12)
            S = np.cross(E, B)
            self.assertLess(float(np.max(np.linalg.norm(S - c.tangent, axis=1))), 1e-12)

        # k = +1 matches B16 Fig. 1b: radial E and vertical B
        E1, _ = seed_frame_fields(c, k=1)
        inv1 = ribbon_invariants(c, E1)
        self.assertGreater(inv1["mean_E_radial"], 0.95)
        self.assertLess(inv1["mean_Bz"], -0.95)

        # Reversing sigma reverses writhe and linking number of surface normal
        c_rev = build_torus_curve(beta=0.34, wavelength=1.0, sigma=-1, eta=1, n=1000)
        inv_pos = ribbon_invariants(c, c.normal)
        inv_neg = ribbon_invariants(c_rev, c_rev.normal)
        self.assertAlmostEqual(inv_pos["Wr"], -inv_neg["Wr"], places=2)
        self.assertEqual(int(inv_pos["Lk_int"]), -int(inv_neg["Lk_int"]))

    def test_bishop_frame_holonomy_matches_twist(self):
        c = build_torus_curve(beta=0.34, n=1000)
        e1, e2, seam = bishop_frame(c)
        # Seam angle (mod 1) should match -Tw(normal) mod 1
        inv = ribbon_invariants(c, c.normal)
        diff = (seam + inv["Tw"]) % 1.0
        diff = min(diff, 1.0 - diff)
        self.assertLess(diff, 5e-3)

    def test_ranada_knot_satisfies_maxwell_and_null_conditions(self):
        # Verify analytically via high-order central finite differences at an off-axis point
        h = 1e-5
        x0, y0, z0, t0 = 0.37, -0.21, 0.44, 0.19
        E0, B0 = ranada_torus_knot_field(x0, y0, z0, t0, p=2, q=1, scale=0.8)

        # Null field properties: E . B = 0 and |E| = |B|
        self.assertAlmostEqual(float(np.dot(E0, B0)), 0.0, places=12)
        self.assertAlmostEqual(float(np.linalg.norm(E0)), float(np.linalg.norm(B0)), places=12)

        def fd_deriv(axis, dt=0.0):
            dx = h if axis == 0 else 0.0
            dy = h if axis == 1 else 0.0
            dz = h if axis == 2 else 0.0
            Ep, Bp = ranada_torus_knot_field(x0 + dx, y0 + dy, z0 + dz, t0 + dt, p=2, q=1, scale=0.8)
            Em, Bm = ranada_torus_knot_field(x0 - dx, y0 - dy, z0 - dz, t0 - dt, p=2, q=1, scale=0.8)
            step = dt if dt > 0 else h
            return (Ep - Em) / (2 * step), (Bp - Bm) / (2 * step)

        dE_dx, dB_dx = fd_deriv(0)
        dE_dy, dB_dy = fd_deriv(1)
        dE_dz, dB_dz = fd_deriv(2)
        dE_dt, dB_dt = fd_deriv(-1, dt=h)

        div_E = dE_dx[0] + dE_dy[1] + dE_dz[2]
        div_B = dB_dx[0] + dB_dy[1] + dB_dz[2]
        curl_E = np.array([dE_dy[2] - dE_dz[1], dE_dz[0] - dE_dx[2], dE_dx[1] - dE_dy[0]])
        curl_B = np.array([dB_dy[2] - dB_dz[1], dB_dz[0] - dB_dx[2], dB_dx[1] - dB_dy[0]])

        norm = float(np.linalg.norm(dE_dt))
        self.assertLess(abs(div_E) / norm, 1e-8)
        self.assertLess(abs(div_B) / norm, 1e-8)
        # Check Maxwell curl equations: d_t E = curl B, d_t B = -curl E
        err_faraday = float(np.linalg.norm(dB_dt + curl_E)) / norm
        err_ampere = float(np.linalg.norm(dE_dt - curl_B)) / norm
        self.assertLess(err_faraday, 1e-7, msg=f"Faraday residual {err_faraday}")
        self.assertLess(err_ampere, 1e-7, msg=f"Ampere residual {err_ampere}")


class TestGeometryValidation(unittest.TestCase):
    def test_rejects_bad_wavelength(self):
        for lam in (0.0, -1.0, float("inf"), float("nan")):
            with self.assertRaises(ValueError):
                build_torus_curve(beta=0.34, wavelength=lam, n=64)

    def test_unresolved_ribbon_is_rejected(self):
        # The turns are closer than the segments, so the ribbon offset cannot be chosen safely.
        c = build_torus_curve(beta=0.005, n=400)
        e, _ = seed_frame_fields(c, k=1)
        with self.assertRaises(ValueError):
            ribbon_invariants(c, e)

if __name__ == "__main__":
    unittest.main()
