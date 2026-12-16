"""Unit tests for the blind closure detector using synthetic calibration fixtures."""
import math
import unittest
import numpy as np

from sim.williamson_fleming.detector import FieldSnapshot, analyse_field_history, scan_field_history

PI = math.pi
TAU = 2.0 * PI


def _make_grid(n: int = 24, half: float = 0.6):
    g = (np.arange(n) + 0.5) / n * (2.0 * half) - half
    return g, g, g


def _synthetic_ring_history(
    mode: str,
    n: int = 24,
    n_steps: int = 33,
    drift_vel: tuple[float, float, float] = (0.0, 0.0, 0.0),
):
    """Build synthetic 3D field histories with known ground truth to calibrate the blind detector.

    Modes:
    - 'double_loop': energy circulates at 2 turns per period T=1 (omega_orb = 4*pi), signed field
      reverses at T/2 (1 circuit) and returns at T=1 (2 circuits).
    - 'one_turn_ring': energy circulates at 1 turn per period T=1, full field returns after 1 circuit.
    - 'standing_wave': signed field oscillates with period T=1 (reverses at T/2), zero net Poynting flux.
    - 'stationary': energy circulates steadily with a time-independent radial E field (no period, R4).
    - 'dark_ringing': all energy sits in dark inter-group ringing (u_dark = u_total, S = 0, R13/S10).
    """
    xs, ys, zs = _make_grid(n=n, half=0.6)
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    R0 = 0.20
    w = 0.09
    times = np.linspace(0.0, 1.5, n_steps)
    vx, vy, vz = drift_vel

    snaps = []
    for t in times:
        xc, yc, zc = vx * t, vy * t, vz * t
        xr, yr, zr = X - xc, Y - yc, Z - zc
        rho = np.hypot(xr, yr)
        safe = np.where(rho > 1e-12, rho, 1.0)
        phi = np.arctan2(yr, xr)
        rho_hat = np.stack([xr / safe, yr / safe, np.zeros_like(xr)], axis=-1)
        phi_hat = np.stack([-yr / safe, xr / safe, np.zeros_like(xr)], axis=-1)
        z_hat = np.broadcast_to(np.array([0.0, 0.0, 1.0]), rho_hat.shape).copy()

        env = np.exp(-((rho - R0) ** 2 + zr**2) / (2.0 * w * w))
        # Local energy density concentrated on the torus
        u_em = env * env

        if mode == "double_loop":
            # Circulating energy at 2 turns per period T=1 -> v_phi = 2 * (2*pi*rho) / 1 = 4*pi*rho
            # Wait: for N_phi^flux = (1/U) int (S_phi / rho) dV / (2*pi) * T = 2.0,
            # we need S_phi = 2 * (2*pi*rho) * u_em = 4*pi*rho * u_em (at R0=0.20, 4*pi*0.20 ~ 2.5, scaled).
            # In dimensionless fixture units we directly set S = (2 * TAU * rho / T) * u_em * phi_hat
            # and field phase = phi - 2*pi*t (wait: at T/2=0.5, field reverses by pi; at T=1.0 returns!).
            phase = 0.5 * phi - TAU * t  # half-integer? Use smooth single-valued polar+azimuthal wave:
            # Smooth single-valued field with T = 1: rotates its polarization vector by 2*pi*t
            E = env[..., None] * (np.cos(TAU * t) * rho_hat + np.sin(TAU * t) * z_hat)
            B = env[..., None] * (-np.sin(TAU * t) * rho_hat + np.cos(TAU * t) * z_hat)
            S = (2.0 * TAU * rho * u_em)[..., None] * phi_hat
            u_tot = u_em.copy()
            u_dark = np.zeros_like(u_em)
        elif mode == "one_turn_ring":
            E = env[..., None] * (np.cos(TAU * t) * rho_hat + np.sin(TAU * t) * z_hat)
            B = env[..., None] * (-np.sin(TAU * t) * rho_hat + np.cos(TAU * t) * z_hat)
            S = (1.0 * TAU * rho * u_em)[..., None] * phi_hat
            u_tot = u_em.copy()
            u_dark = np.zeros_like(u_em)
        elif mode == "standing_wave":
            E = (env * np.cos(TAU * t))[..., None] * rho_hat
            B = (env * np.sin(TAU * t))[..., None] * z_hat
            S = np.zeros_like(rho_hat)
            u_tot = u_em.copy()
            u_dark = np.zeros_like(u_em)
        elif mode == "stationary":
            E = env[..., None] * rho_hat
            B = env[..., None] * z_hat
            S = (2.0 * TAU * rho * u_em)[..., None] * phi_hat
            u_tot = u_em.copy()
            u_dark = np.zeros_like(u_em)
        elif mode == "dark_ringing":
            E = np.zeros_like(rho_hat)
            B = np.zeros_like(rho_hat)
            S = np.zeros_like(rho_hat)
            u_tot = u_em.copy()
            u_dark = u_em.copy()
            u_em = np.zeros_like(u_em)
        else:
            raise ValueError(mode)

        snaps.append(FieldSnapshot(t=float(t), E=E, B=B, u_em=u_em, u_total=u_tot, u_dark=u_dark, S=S))
    return snaps, (xs, ys, zs)


def _echo_history():
    """E turns between two patterns; frame 5 returns exactly, but its refined lag sits 0.45 of a frame towards
    frame 6, where a strong B makes the state differ. Frame 11 is a clean return."""
    g = (np.arange(20) + 0.5) / 20 - 0.5
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    env = np.exp(-(X**2 + Y**2 + Z**2) / (2 * 0.12**2))
    zero = np.zeros(env.shape + (3,))
    half = math.sqrt(0.75)
    frames = [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (-1, 0, 0), (-1, 0, 0), (1, 0, 0), (0.9, math.sqrt(0.19), 3.0),
              (0, 1, 0), (-1, 0, 0), (-1, 0, 0), (0.5, half, 0), (1, 0, 0), (0.5, half, 0), (0, 1, 0), (-1, 0, 0)]
    snaps = []
    for k, (c, s, b) in enumerate(frames):  # E = env (c z + s x), B = b env y
        E = zero.copy()
        E[..., 2], E[..., 0] = c * env, s * env
        B = zero.copy()
        B[..., 1] = b * env
        u = 0.5 * ((E**2).sum(-1) + (B**2).sum(-1))
        snaps.append(FieldSnapshot(t=0.1 * k, E=E, B=B, u_em=u, u_total=u, u_dark=0 * u, S=zero.copy()))
    return snaps, (g, g, g)


def _translating_pair(speed: float = 0.5, n_frames: int = 21, dt: float = 0.05):
    """Two unequal packets carried along x with flux S = u v: pure translation, no circulation."""
    xs = (np.arange(64) + 0.5) * 0.03 - 0.96
    yz = (np.arange(32) + 0.5) * 0.03 - 0.48
    X, Y, Z = np.meshgrid(xs, yz, yz, indexing="ij")
    snaps = []
    for k in range(n_frames):
        xc = -0.3 + speed * dt * k
        u = (np.exp(-((X - xc) ** 2 + (Y - 0.08) ** 2 + Z**2) / (2 * 0.05**2))
             + 0.4 * np.exp(-((X - xc) ** 2 + (Y + 0.08) ** 2 + Z**2) / (2 * 0.05**2)))
        E = np.zeros(u.shape + (3,))
        E[..., 2] = np.sqrt(u)
        S = np.zeros_like(E)
        S[..., 0] = speed * u
        snaps.append(FieldSnapshot(t=dt * k, E=E, B=np.zeros_like(E), u_em=u, u_total=u, u_dark=0 * u, S=S))
    return snaps, (xs, yz, yz)


class TestBlindDetector(unittest.TestCase):
    def test_accepts_synthetic_double_loop(self):
        snaps, coords = _synthetic_ring_history("double_loop")
        res = analyse_field_history(snaps, coords)
        self.assertEqual(res["classification"], "double_loop", msg=str(res))
        self.assertAlmostEqual(res["T_hat"], 1.0, places=2)
        self.assertAlmostEqual(res["N_phi_flux"], 2.0, delta=0.05)
        self.assertGreater(res["D_half"], 0.25)
        self.assertLess(res["D_full"], 0.05)
        self.assertGreater(res["CE_full"], 0.99)

    def test_accepts_drifting_double_loop(self):
        # Sub-cell co-moving shift must preserve classification on a translating core (S10)
        snaps, coords = _synthetic_ring_history("double_loop", drift_vel=(0.06, -0.04, 0.03))
        res = analyse_field_history(snaps, coords)
        self.assertEqual(res["classification"], "double_loop", msg=str(res))
        self.assertAlmostEqual(res["N_phi_flux"], 2.0, delta=0.08)

    def test_rejects_one_turn_ring(self):
        snaps, coords = _synthetic_ring_history("one_turn_ring")
        res = analyse_field_history(snaps, coords)
        self.assertEqual(res["classification"], "one_turn_ring", msg=str(res))
        self.assertAlmostEqual(res["N_phi_flux"], 1.0, delta=0.05)

    def test_rejects_standing_wave(self):
        snaps, coords = _synthetic_ring_history("standing_wave")
        res = analyse_field_history(snaps, coords)
        self.assertEqual(res["classification"], "standing_wave", msg=str(res))
        self.assertLess(res["travelling_ratio"], 0.01)

    def test_classifies_stationary_pattern(self):
        snaps, coords = _synthetic_ring_history("stationary")
        res = analyse_field_history(snaps, coords)
        self.assertEqual(res["classification"], "stationary", msg=str(res))
        self.assertFalse(res["decorrelated"])

    def test_rejects_dark_intergroup_ringing(self):
        snaps, coords = _synthetic_ring_history("dark_ringing")
        res = analyse_field_history(snaps, coords)
        self.assertEqual(res["classification"], "dark_ringing", msg=str(res))
        self.assertGreater(res["dark_frac_max"], 0.9)
        self.assertLess(res["f_keep_min"], 0.01)

    def test_peak_is_judged_at_its_refined_lag(self):
        # The echo at frame 5 passes on its own sample but not at the lag the period would use; the
        # detector must move on to the clean return at frame 11.
        res = analyse_field_history(*_echo_history())
        self.assertAlmostEqual(res["T_hat"], 1.1, places=9)
        self.assertLess(res["D_full"], 1e-9)

    def test_carrying_a_core_along_is_not_circulation(self):
        # The flux is measured relative to the moving core (S10); before, this lopsided pair showed -0.25 turns.
        res = analyse_field_history(*_translating_pair())
        self.assertLess(abs(res["N_phi_flux"]), 1e-3)


def _late_loop_history(t_form: float, t_end: float, shed: float, turns: float = 2.0, n: int = 36, steps: int = 61):
    """A diffuse pulse becomes a loop of known winding at `t_form`, radiating `shed` of its energy."""
    g = (np.arange(n) + 0.5) / n * 2.0 - 1.0
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    rho = np.hypot(X, Y)
    safe = np.where(rho > 1e-12, rho, 1.0)
    zero = np.zeros_like(X)
    rho_hat = np.stack([X / safe, Y / safe, zero], axis=-1)
    phi_hat = np.stack([-Y / safe, X / safe, zero], axis=-1)
    z_hat = np.stack([zero, zero, zero + 1.0], axis=-1)
    r = np.sqrt(X * X + Y * Y + Z * Z)
    ring = np.exp(-((rho - 0.2) ** 2 + Z**2) / (2 * 0.07**2))
    ring /= math.sqrt((ring**2).sum())
    blob = np.exp(-(r**2) / (2 * 0.2**2))
    blob /= math.sqrt((blob**2).sum())
    snaps = []
    for t in np.linspace(0.0, t_end, steps):
        a2 = min(1.0, t / t_form)  # share of the energy that has joined the loop
        c, s = math.cos(TAU * t), math.sin(TAU * t)
        shell = np.exp(-((r - 0.2 - t) ** 2) / (2 * 0.12**2))  # shed energy leaving at c
        shell /= math.sqrt((shell**2).sum()) + 1e-30
        out = math.sqrt(shed * a2) * shell * (0.2 + t < 1.6)
        E = math.sqrt(a2 * (1 - shed)) * ring[..., None] * (c * rho_hat + s * z_hat)
        B = math.sqrt(a2 * (1 - shed)) * ring[..., None] * (-s * rho_hat + c * z_hat)
        E = E + (math.sqrt(1 - a2) * blob + out)[..., None] * np.array([1.0, 0.0, 0.0])
        B = B + (math.sqrt(1 - a2) * blob + out)[..., None] * np.array([0.0, 1.0, 0.0])
        u = 0.5 * ((E**2).sum(-1) + (B**2).sum(-1))
        S = (turns * TAU * rho * a2 * (1 - shed) * ring**2)[..., None] * phi_hat
        snaps.append(FieldSnapshot(t=float(t), E=E, B=B, u_em=u, u_total=u, u_dark=0 * u, S=S))
    return snaps, (g, g, g)


def _moving_core(n_frames: int = 73, step: float = 0.05, size: float = 0.12, jump_at: int | None = None):
    """A compact blob of energy (zero beyond `size`) moving along x, on a long thin grid."""
    xs = (np.arange(96) + 0.5) * 0.05 - 2.4
    yz = (np.arange(16) + 0.5) * 0.05 - 0.4
    X, Y, Z = np.meshgrid(xs, yz, yz, indexing="ij")
    snaps = []
    for k in range(n_frames):
        xc = -1.8 + step * k + (1.0 if jump_at is not None and k >= jump_at else 0.0)
        u = np.clip(1.0 - ((X - xc) ** 2 + Y**2 + Z**2) / size**2, 0.0, None) ** 2
        E = np.zeros(u.shape + (3,))
        E[..., 2] = np.sqrt(u)
        snaps.append(FieldSnapshot(t=0.05 * k, E=E, B=np.zeros_like(E), u_em=u, u_total=u, u_dark=0 * u, S=np.zeros_like(E)))
    return snaps, (xs, yz, yz)


class TestWindowedScan(unittest.TestCase):
    def test_finds_loop_that_forms_after_release(self):
        for shed in (0.0, 0.3, 0.6):
            snaps, coords = _late_loop_history(t_form=1.0, t_end=5.0, shed=shed)
            whole = analyse_field_history(snaps, coords)
            self.assertNotEqual(whole["classification"], "double_loop", msg="the single-window score cannot see it")
            res = scan_field_history(snaps, coords)
            self.assertEqual(res["classification"], "double_loop", msg=f"shed={shed}: {res}")
            self.assertGreaterEqual(res["t_start"], 0.9)
            self.assertAlmostEqual(res["N_phi_flux"], 2.0, delta=0.1)

    def test_late_one_turn_ring_is_not_a_double_loop(self):
        snaps, coords = _late_loop_history(t_form=1.0, t_end=5.0, shed=0.3, turns=1.0)
        res = scan_field_history(snaps, coords)
        self.assertEqual(res["classification"], "one_turn_ring", msg=str(res))
        self.assertNotIn("double_loop", res["window_counts"])

    def test_never_invents_a_loop(self):
        for mode in ("standing_wave", "stationary", "dark_ringing", "one_turn_ring"):
            snaps, coords = _synthetic_ring_history(mode)
            res = scan_field_history(snaps, coords)
            self.assertNotIn("double_loop", res["window_counts"], msg=mode)

    def test_crop_follows_a_translating_core(self):
        # A compact core moving 0.05 per frame, a quarter of the scoring radius: tracking every snapshot keeps
        # it inside the crop, so the whole history is one window that keeps its energy.
        snaps, coords = _moving_core()
        res = scan_field_history(snaps, coords, core_radii=(0.2,))
        self.assertNotIn("dispersed", res["window_counts"], msg=str(res["window_counts"]))
        self.assertAlmostEqual(res["t_end"] - res["t_start"], snaps[-1].t, places=9)
        self.assertGreater(res["f_keep_min"], 0.99)

    def test_core_that_jumps_away_is_scored_on_the_whole_grid(self):
        snaps, coords = _moving_core(jump_at=40)
        res = scan_field_history(snaps, coords, core_radii=(0.2,))
        self.assertIn("classification", res)  # the lost track falls back to the uncropped grid without failing

    def test_faint_remnant_is_ignored(self):
        snaps, coords = _late_loop_history(t_form=1.0, t_end=5.0, shed=0.97)
        res = scan_field_history(snaps, coords)
        self.assertNotEqual(res["classification"], "double_loop", msg=str(res))


if __name__ == "__main__":
    unittest.main()
