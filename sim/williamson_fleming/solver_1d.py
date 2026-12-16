"""1D transverse Yee-Lorentz solver (linear & circular polarisation) for Phase 1 calibration.

Supports:
- Plan medium (s = 1.0, arbitrary omega_p / omega_0)
- Dipole-dominated medium (0 < s < 1, (omega_p / omega_0)^2 = 1 - s)
- Exact s = 0 (D = P) elliptic curl-curl limit (S3)
- Linear (zeta = 0) and saturable-softening nonlinear (0 < zeta < 1) dipole response
- Handover rules: none, kappa (0, 0.5, 1), r2_conserve (regularised at E0 = 0),
  em_induced (pure-field spin- and dark-mode-aware), neighbour_induced
- Exact energy balance delta_U, dark-mode energy u_dark, forward flux S_x,
  optical chirality (helicity) retention, Noether canonical momentum P_can,
  measured group velocity v_g / c, and exact Floquet stability checks.

Units: wavelength lambda_0 = T_0 = eps0 = mu0 = c = 1.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import numpy as np

PI = math.pi
TAU = 2.0 * PI


@dataclass(frozen=True)
class Sim1DConfig:
    """Configuration for a 1D straight-pulse run."""
    share: float = 1.0            # s in [0, 1]; s = 0 invokes the exact elliptic curl-curl limit
    omega0: float = 4.0 * PI      # dipole restoring frequency (rad / T_0)
    coupling: float = 0.5         # omega_p / omega_0 (used only when share == 1.0)
    gamma: float = 0.0            # dipole damping rate
    zeta: float = 0.0             # nonlinear softening in [0, 1)
    Ps: float = 1.0               # nonlinear polarisation scale
    groups: int = 4               # number of staggered dipole age groups m
    lifetime: float = 0.5         # mean pair lifetime tau (Fleming: T_0 / 2 = 0.5)
    detune_spread: float = 0.0    # optional +/- fractional per-cell lifetime spread
    seed: int = 1                 # RNG seed for per-cell detuning
    rule: str = "none"            # none | kappa | r2_conserve | em_induced | neighbour_induced
    kappa: float = 0.0            # memory fraction when rule == "kappa"
    polarisation: str = "linear"  # linear | circular
    dressed_init: bool = True     # True = slow-wave eigenmode start (S9); False = bare p=v=0
    periods: float = 10.0         # total integration time in T_0
    domain_length: float = 16.0   # periodic domain length L in lambda_0
    cells_per_lambda: int = 48    # spatial resolution N = 1 / dx
    pulse_width: float = 2.0      # Gaussian envelope half-width in lambda_0
    amplitude: float = 1.0        # peak field amplitude E_0

    def g_coupling(self) -> float:
        if self.share < 1.0:
            return self.omega0**2 * (1.0 - self.share)
        return (self.coupling * self.omega0) ** 2


def linear_dispersion(share: float, omega0: float, g: float, omega: float = TAU) -> dict[str, float]:
    """Analytic lossless linear susceptibility, index, phase speed and group speed at frequency omega."""
    chi = g / (omega0**2 - omega**2)
    eps_eff = share + chi
    if eps_eff <= 0.0:
        return {"chi": chi, "n": float("nan"), "v_ph": float("nan"), "v_g": float("nan")}
    n_idx = math.sqrt(eps_eff)
    # k(w) = w * sqrt(s + g/(w0^2 - w^2))
    # dk/dw = n + w * (1/(2n)) * (2 w g / (w0^2 - w^2)^2) = n + (w^2 / n) * g / (w0^2 - w^2)^2
    dk_dw = n_idx + (omega**2 / n_idx) * g / ((omega0**2 - omega**2) ** 2)
    return {"chi": chi, "n": n_idx, "v_ph": 1.0 / n_idx, "v_g": 1.0 / dk_dw}


def _potential_V(y2: np.ndarray, omega0: float, g: float, zeta: float, Ps: float) -> np.ndarray:
    """Dipole potential energy density V(|p|) for y2 = |p|^2."""
    if zeta == 0.0:
        return (omega0**2 / (2.0 * g)) * y2
    ps2 = Ps * Ps
    return (omega0**2 / (2.0 * g)) * ((1.0 - zeta) * y2 + zeta * ps2 * np.log1p(y2 / ps2))


def _softening_F(y2: np.ndarray, zeta: float, Ps: float) -> np.ndarray:
    if zeta == 0.0:
        return np.ones_like(y2)
    ps2 = Ps * Ps
    return (1.0 - zeta) + zeta / (1.0 + y2 / ps2)


def _solve_scalar_energy_root(
    E0y: np.ndarray,
    E0z: np.ndarray,
    py_tpl: np.ndarray,
    pz_tpl: np.ndarray,
    vy_tpl: np.ndarray,
    vz_tpl: np.ndarray,
    held_u: np.ndarray,
    share: float,
    w: float,
    omega0: float,
    g: float,
    zeta: float,
    Ps: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Solve u_local(alpha, beta) = held_u along template (alpha*p_tpl, alpha*beta*v_tpl).

    Returns (alpha, beta) with alpha >= 0 and beta in [0, 1].
    Normally beta = 1 (preserving the full (p_tpl, v_tpl) phase ratio). At rare cells where
    the kinetic energy of v_tpl lifts the ray minimum u_lo(beta=1) slightly above held_u,
    beta is reduced smoothly towards 0 so u_local(alpha, beta) = held_u is satisfied to
    machine precision everywhere.
    """
    p_tpl2 = py_tpl * py_tpl + pz_tpl * pz_tpl
    v_tpl2 = vy_tpl * vy_tpl + vz_tpl * vz_tpl
    E0_dot_p = E0y * py_tpl + E0z * pz_tpl
    E02 = E0y * E0y + E0z * E0z

    if zeta == 0.0 and share > 0.0:
        A_p = (w * w / (2.0 * share)) * p_tpl2 + (w * omega0**2 / (2.0 * g)) * p_tpl2
        A_v = (w / (2.0 * g)) * v_tpl2
        B = w * E0_dot_p
        C = 0.5 * share * E02 - held_u
        A_full = A_p + A_v
        disc_full = B * B - 4.0 * A_full * C

        # Where disc_full < 0, reduce velocity scale beta^2 so disc = B^2 - 4*(A_p + beta^2*A_v)*C = 0.
        need_trim = (disc_full < 0.0) & (A_v > 1e-30) & (C > 1e-30)
        beta2 = np.where(need_trim, np.clip((B * B / (4.0 * np.where(C > 1e-30, C, 1.0)) - A_p) / np.where(A_v > 1e-30, A_v, 1.0), 0.0, 1.0), 1.0)
        beta = np.sqrt(beta2)
        A = A_p + beta2 * A_v
        safe_A = np.where(A > 1e-30, A, 1.0)
        disc = np.maximum(B * B - 4.0 * A * C, 0.0)
        alpha = np.where(A > 1e-30, (B + np.sqrt(disc)) / (2.0 * safe_A), 0.0)
        return np.maximum(alpha, 0.0), beta

    # General nonlinear zeta > 0: first check minimum u_lo at beta = 1, trim beta if needed, then bisect alpha.
    def min_energy_for_beta(beta2_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        A_min = (w * w / (2.0 * share)) * p_tpl2 + (w / (2.0 * g)) * (beta2_arr * v_tpl2 + (1.0 - zeta) * (omega0**2) * p_tpl2)
        safe_A = np.where(A_min > 1e-30, A_min, 1.0)
        active = A_min > 1e-30

        def eval_du(a: np.ndarray) -> np.ndarray:
            F_val = _softening_F(a * a * p_tpl2, zeta, Ps)
            return -w * E0_dot_p + a * ((w * w / share) * p_tpl2 + (w / g) * (beta2_arr * v_tpl2 + (omega0**2) * F_val * p_tpl2))

        lo_m = np.zeros_like(held_u)
        hi_m = np.where(active, np.maximum(w * E0_dot_p / (2.0 * safe_A), 0.0) * 1.5 + 1e-6, 0.0)
        for _ in range(22):
            mid = 0.5 * (lo_m + hi_m)
            pos = eval_du(mid) > 0.0
            hi_m = np.where(pos, mid, hi_m)
            lo_m = np.where(pos, lo_m, mid)
        a_lo = hi_m
        ey = E0y - (w / share) * a_lo * py_tpl
        ez = E0z - (w / share) * a_lo * pz_tpl
        u_lo = (
            0.5 * share * (ey * ey + ez * ez)
            + (w / (2.0 * g)) * (a_lo * a_lo * beta2_arr * v_tpl2)
            + w * _potential_V(a_lo * a_lo * p_tpl2, omega0, g, zeta, Ps)
        )
        return a_lo, u_lo

    beta2 = np.ones_like(held_u)
    a_lo, u_lo = min_energy_for_beta(beta2)
    need_trim = (u_lo > held_u) & (v_tpl2 > 1e-30)
    if np.any(need_trim):
        # Bisect beta2 in [0, 1] on the subset of cells where u_lo(1) > held_u
        b_lo = np.zeros_like(held_u)
        b_hi = np.ones_like(held_u)
        for _ in range(24):
            b_mid = 0.5 * (b_lo + b_hi)
            _, u_mid = min_energy_for_beta(b_mid)
            ok = u_mid <= held_u
            b_lo = np.where(need_trim & ok, b_mid, b_lo)
            b_hi = np.where(need_trim & (~ok), b_mid, b_hi)
        beta2 = np.where(need_trim, b_lo, 1.0)
        a_lo, u_lo = min_energy_for_beta(beta2)

    beta = np.sqrt(beta2)
    A_min = (w * w / (2.0 * share)) * p_tpl2 + (w / (2.0 * g)) * (beta2 * v_tpl2 + (1.0 - zeta) * (omega0**2) * p_tpl2)
    safe_A = np.where(A_min > 1e-30, A_min, 1.0)
    active = A_min > 1e-30

    def eval_u(a: np.ndarray) -> np.ndarray:
        ey = E0y - (w / share) * a * py_tpl
        ez = E0z - (w / share) * a * pz_tpl
        return (
            0.5 * share * (ey * ey + ez * ez)
            + (w / (2.0 * g)) * (a * a * beta2 * v_tpl2)
            + w * _potential_V(a * a * p_tpl2, omega0, g, zeta, Ps)
        )

    gap = np.maximum(held_u - u_lo, 0.0)
    a_hi = a_lo + np.where(active, np.sqrt(gap / safe_A) * 1.25 + 1e-3, 0.0)
    for _ in range(12):
        need = active & (eval_u(a_hi) < held_u)
        if not np.any(need):
            break
        a_hi = np.where(need, a_lo + 2.0 * (a_hi - a_lo) + 1e-3, a_hi)

    lo, hi = a_lo, a_hi
    for _ in range(38):
        mid = 0.5 * (lo + hi)
        above = eval_u(mid) >= held_u
        hi = np.where(above, mid, hi)
        lo = np.where(above, lo, mid)
    alpha = np.where(active & (held_u > u_lo), 0.5 * (lo + hi), a_lo)
    return alpha, beta


def floquet_spectral_radius(
    share: float,
    omega0: float,
    groups: int,
    lifetime: float,
    k: float = TAU,
    kappa: float = 0.0,
    coupling: float = 0.5,
) -> float:
    """Exact Floquet multiplier |lambda_max| over one full reset cycle tau at wavenumber k (S2)."""
    if share <= 0.0:
        raise ValueError("Floquet matrix requires explicit share > 0")
    g = omega0**2 * (1.0 - share) if share < 1.0 else (coupling * omega0) ** 2
    w = 1.0 / groups
    nsys = 2 + 2 * groups
    A = np.zeros((nsys, nsys), dtype=np.complex128)
    A[0, 1] = -1j * k
    A[1, 0] = -1j * k / share
    A[1, 2 : 2 + groups] = 1j * k * w / share
    A[2 : 2 + groups, 2 + groups :] = np.eye(groups)
    A[2 + groups :, 0] = g / share
    A[2 + groups :, 2 : 2 + groups] = -(omega0**2) * np.eye(groups) - (g * w / share) * np.ones((groups, groups))

    evals, evecs = np.linalg.eig(A)
    E_step = (evecs * np.exp(evals * (lifetime / groups))) @ np.linalg.inv(evecs)
    M = np.eye(nsys, dtype=np.complex128)
    for j in range(groups):
        R = np.eye(nsys, dtype=np.complex128)
        R[2 + j, 2 + j] = kappa
        R[2 + groups + j, 2 + groups + j] = kappa
        M = R @ E_step @ M
    return float(np.max(np.abs(np.linalg.eigvals(M))))


def run_1d_pulse(cfg: Sim1DConfig) -> dict[str, object]:
    """Run a 1D straight-pulse calibration and return full diagnostics and gate checks."""
    L = cfg.domain_length
    dx = 1.0 / cfg.cells_per_lambda
    nx = int(round(L * cfg.cells_per_lambda))
    x = np.arange(nx, dtype=np.float64) * dx
    x0 = 0.25 * L
    g = cfg.g_coupling()
    m = cfg.groups
    w = 1.0 / m

    # Time step obeying S12 (including 1/sqrt(s) plasma frequency when s > 0, or bounded by w0 when s == 0)
    if cfg.share > 0.0:
        v_max = 1.0 / math.sqrt(cfg.share)
        omega_L = math.sqrt(cfg.omega0**2 + g / cfg.share)
        dt = min(0.4 * dx / v_max, 0.08 / omega_L, cfg.lifetime / 40.0)
    else:
        dt = min(0.4 * dx, 0.05 / cfg.omega0, cfg.lifetime / 40.0)

    # Precompute discrete curl-curl inverse operator for exact s = 0 elliptic mode (S3)
    if cfg.share == 0.0:
        k_fft = np.fft.rfftfreq(nx, dx) * TAU
        k_disc2 = (2.0 * np.sin(0.5 * k_fft * dx) / dx) ** 2
        s0_op_inv = 1.0 / (1.0 + k_disc2 / (cfg.omega0**2))

    # Linear dispersion at omega = 2*pi for dressed initialisation
    disp = linear_dispersion(cfg.share, cfg.omega0, g, omega=TAU)
    chi_w = disp["chi"]
    n_idx = disp["n"] if math.isfinite(disp["n"]) else 1.0
    k_wave = TAU * n_idx if cfg.dressed_init else TAU

    def env(pos: np.ndarray) -> np.ndarray:
        # Periodic shortest distance to x0
        d = ((pos - x0 + 0.5 * L) % L) - 0.5 * L
        return np.exp(-((d / cfg.pulse_width) ** 2))

    # Build initial fields on Yee grid: D, P, V at x_i; B at x_{i+1/2}
    E_y0 = cfg.amplitude * np.cos(k_wave * (x - x0)) * env(x)
    E_z0 = (cfg.amplitude * np.sin(k_wave * (x - x0)) * env(x)) if cfg.polarisation == "circular" else np.zeros(nx)

    x_b = x + 0.5 * dx
    B_z_scale = n_idx if cfg.dressed_init else 1.0
    Bz = B_z_scale * cfg.amplitude * np.cos(k_wave * (x_b - x0)) * env(x_b)
    By = (
        (-B_z_scale * cfg.amplitude * np.sin(k_wave * (x_b - x0)) * env(x_b))
        if cfg.polarisation == "circular"
        else np.zeros(nx)
    )

    if cfg.dressed_init:
        Dy = (cfg.share + chi_w) * E_y0
        Dz = (cfg.share + chi_w) * E_z0
        py = np.broadcast_to(chi_w * E_y0, (m, nx)).copy()
        pz = np.broadcast_to(chi_w * E_z0, (m, nx)).copy()
        if cfg.share == 0.0:
            # At s = 0, exact D = P requires V_bar = d_t P = d_t D = curl_h(B) identically!
            vy0 = -(Bz - np.roll(Bz, 1)) / dx
            vz0 = (By - np.roll(By, 1)) / dx
        else:
            # d_t cos(kx - wt) = +w sin(kx - wt); d_t sin(kx - wt) = -w cos(kx - wt)
            vy0 = TAU * chi_w * cfg.amplitude * np.sin(k_wave * (x - x0)) * env(x)
            vz0 = (
                (-TAU * chi_w * cfg.amplitude * np.cos(k_wave * (x - x0)) * env(x))
                if cfg.polarisation == "circular"
                else np.zeros(nx)
            )
        vy = np.broadcast_to(vy0, (m, nx)).copy()
        vz = np.broadcast_to(vz0, (m, nx)).copy()
    else:
        Dy = E_y0.copy()
        Dz = E_z0.copy()
        py = np.zeros((m, nx))
        pz = np.zeros((m, nx))
        vy = np.zeros((m, nx))
        vz = np.zeros((m, nx))
        if cfg.share == 0.0:
            py[:] = Dy
            pz[:] = Dz
            vy[:] = -(Bz - np.roll(Bz, 1)) / dx
            vz[:] = (By - np.roll(By, 1)) / dx

    # Group clocks: either uniform staggered ages or per-cell detuned lifetimes (S12)
    rng = np.random.default_rng(cfg.seed)
    if cfg.detune_spread > 0.0:
        lifetimes = cfg.lifetime * (1.0 + rng.uniform(-cfg.detune_spread, cfg.detune_spread, size=(m, nx)))
        ages = rng.uniform(0.0, lifetimes)
    else:
        lifetimes = np.full((m, nx), cfg.lifetime)
        ages = (np.arange(m)[:, None] / m) * lifetimes

    def solve_E_s0(py_arr: np.ndarray, pz_arr: np.ndarray, vy_arr: np.ndarray, vz_arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        p2 = py_arr * py_arr + pz_arr * pz_arr
        F_val = _softening_F(p2, cfg.zeta, cfg.Ps)
        rhs_y = w * (F_val * py_arr).sum(axis=0) + (cfg.gamma / g) * w * vy_arr.sum(axis=0)
        rhs_z = w * (F_val * pz_arr).sum(axis=0) + (cfg.gamma / g) * w * vz_arr.sum(axis=0)
        Ey_out = np.fft.irfft(np.fft.rfft(rhs_y) * s0_op_inv, n=nx)
        Ez_out = np.fft.irfft(np.fft.rfft(rhs_z) * s0_op_inv, n=nx)
        return Ey_out, Ez_out

    def get_E() -> tuple[np.ndarray, np.ndarray]:
        if cfg.share > 0.0:
            return (Dy - w * py.sum(axis=0)) / cfg.share, (Dz - w * pz.sum(axis=0)) / cfg.share
        return solve_E_s0(py, pz, vy, vz)

    def local_energy_parts() -> tuple[float, float, float, float, np.ndarray]:
        Ey, Ez = get_E()
        u_em_grid = 0.5 * (cfg.share * (Ey * Ey + Ez * Ez) + By * By + Bz * Bz)
        p2 = py * py + pz * pz
        v2 = vy * vy + vz * vz
        u_dip_grid = w * (v2 / (2.0 * g) + _potential_V(p2, cfg.omega0, g, cfg.zeta, cfg.Ps)).sum(axis=0)
        # Dark inter-group modes: p_j - P_bar, v_j - V_bar (orthogonal to P, invisible to E, D, B, S)
        Pbar_y, Pbar_z = w * py.sum(axis=0), w * pz.sum(axis=0)
        Vbar_y, Vbar_z = w * vy.sum(axis=0), w * vz.sum(axis=0)
        dp2 = (py - Pbar_y) ** 2 + (pz - Pbar_z) ** 2
        dv2 = (vy - Vbar_y) ** 2 + (vz - Vbar_z) ** 2
        u_dark_grid = w * (dv2 / (2.0 * g) + (cfg.omega0**2 / (2.0 * g)) * dp2).sum(axis=0)
        u_tot_grid = u_em_grid + u_dip_grid
        return (
            float(u_tot_grid.sum() * dx),
            float(u_em_grid.sum() * dx),
            float(u_dip_grid.sum() * dx),
            float(u_dark_grid.sum() * dx),
            u_tot_grid,
        )

    def measure_flux_and_chirality() -> tuple[float, float, float, float]:
        Ey, Ez = get_E()
        By_c = 0.5 * (By + np.roll(By, 1))
        Bz_c = 0.5 * (Bz + np.roll(Bz, 1))
        Sx = float((Ey * Bz_c - Ez * By_c).sum() * dx)
        # Optical chirality C = 0.5 * int [E . (curl E) + B . (curl B)] dx
        # In 1D: curl E = (0, -d_x Ez, d_x Ey) => E . curl E = Ez d_x Ey - Ey d_x Ez
        dEy = (np.roll(Ey, -1) - np.roll(Ey, 1)) / (2.0 * dx)
        dEz = (np.roll(Ez, -1) - np.roll(Ez, 1)) / (2.0 * dx)
        dBy = (np.roll(By_c, -1) - np.roll(By_c, 1)) / (2.0 * dx)
        dBz = (np.roll(Bz_c, -1) - np.roll(Bz_c, 1)) / (2.0 * dx)
        # Weight E-chirality by effective permittivity (share + chi_w) and B-chirality by 1 so both
        # match in the s -> 0 limit as well as s = 1.
        eps_chir = cfg.share + chi_w if math.isfinite(chi_w) else 1.0
        chirality = float(0.5 * (eps_chir * (Ez * dEy - Ey * dEz) + (Bz_c * dBy - By_c * dBz)).sum() * dx)
        # Exact Noether canonical momentum P_can = int [D x B - sum (w/g) (v . d_x p)] dx
        P_mink = float((Dy * Bz_c - Dz * By_c).sum() * dx)
        dpy = (np.roll(py, -1, axis=1) - np.roll(py, 1, axis=1)) / (2.0 * dx)
        dpz = (np.roll(pz, -1, axis=1) - np.roll(pz, 1, axis=1)) / (2.0 * dx)
        P_can = P_mink - float((w / g) * (vy * dpy + vz * dpz).sum() * dx)
        # Local oscillator rotational angular momentum J_rot
        J_rot = float((w / g) * (py * vz - pz * vy).sum() * dx)
        return Sx, chirality, P_can, J_rot

    def circular_centroid(weights: np.ndarray) -> float:
        """Periodic circular mean position in [0, L) from energy weights."""
        ang = TAU * x / L
        c_sum = float((weights * np.cos(ang)).sum())
        s_sum = float((weights * np.sin(ang)).sum())
        return (math.atan2(s_sum, c_sum) % TAU) * (L / TAU)

    U0, U_em0, U_dip0, U_dark0, u_grid0 = local_energy_parts()
    Sx0, chir0, P_can0, J_rot0 = measure_flux_and_chirality()
    x_c0 = circular_centroid(u_grid0)

    W_renew_pos = 0.0
    W_renew_neg = 0.0
    Q_loss = 0.0
    n_steps = int(round(cfg.periods / dt))
    t = 0.0
    # Track unwrapped centroid travel to measure group velocity accurately
    x_prev = x_c0
    x_unwrapped = x_c0
    sample_stride = max(1, n_steps // 200)
    history = []

    for step in range(1, n_steps + 1):
        # Strang / Leapfrog symmetric update
        if cfg.share > 0.0:
            # Half-step B and v
            Ey, Ez = get_E()
            Bz -= 0.5 * dt * (np.roll(Ey, -1) - Ey) / dx
            By += 0.5 * dt * (np.roll(Ez, -1) - Ez) / dx
            p2 = py * py + pz * pz
            F_val = _softening_F(p2, cfg.zeta, cfg.Ps)
            if cfg.gamma > 0.0:
                Q_loss += float(0.5 * dt * (w * cfg.gamma / g) * (vy * vy + vz * vz).sum() * dx)
            vy += 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2) * F_val * py)
            vz += 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2) * F_val * pz)

            # Full-step D and p
            Dy -= dt * (Bz - np.roll(Bz, 1)) / dx
            Dz += dt * (By - np.roll(By, 1)) / dx
            py += dt * vy
            pz += dt * vz

            # Second half-step B and v
            Ey, Ez = get_E()
            Bz -= 0.5 * dt * (np.roll(Ey, -1) - Ey) / dx
            By += 0.5 * dt * (np.roll(Ez, -1) - Ez) / dx
            p2 = py * py + pz * pz
            F_val = _softening_F(p2, cfg.zeta, cfg.Ps)
            if cfg.gamma > 0.0:
                Q_loss += float(0.5 * dt * (w * cfg.gamma / g) * (vy * vy + vz * vz).sum() * dx)
            vy += 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2) * F_val * py)
            vz += 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2) * F_val * pz)
        else:
            # Exact s = 0 elliptic curl-curl leapfrog step (S3)
            Ey, Ez = solve_E_s0(py, pz, vy, vz)
            Bz -= 0.5 * dt * (np.roll(Ey, -1) - Ey) / dx
            By += 0.5 * dt * (np.roll(Ez, -1) - Ez) / dx
            p2 = py * py + pz * pz
            F_val = _softening_F(p2, cfg.zeta, cfg.Ps)
            if cfg.gamma > 0.0:
                Q_loss += float(0.5 * dt * (w * cfg.gamma / g) * (vy * vy + vz * vz).sum() * dx)
            vy += 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2) * F_val * py)
            vz += 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2) * F_val * pz)

            Dy -= dt * (Bz - np.roll(Bz, 1)) / dx
            Dz += dt * (By - np.roll(By, 1)) / dx
            py += dt * vy
            pz += dt * vz

            Ey, Ez = solve_E_s0(py, pz, vy, vz)
            Bz -= 0.5 * dt * (np.roll(Ey, -1) - Ey) / dx
            By += 0.5 * dt * (np.roll(Ez, -1) - Ez) / dx
            p2 = py * py + pz * pz
            F_val = _softening_F(p2, cfg.zeta, cfg.Ps)
            if cfg.gamma > 0.0:
                Q_loss += float(0.5 * dt * (w * cfg.gamma / g) * (vy * vy + vz * vz).sum() * dx)
            vy += 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2) * F_val * py)
            vz += 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2) * F_val * pz)

        t += dt

        # Process renewal events
        if cfg.rule != "none":
            ages += dt
            expired = ages >= lifetimes
            if np.any(expired):
                U_before = local_energy_parts()[0]
                for j in range(m):
                    mask = expired[j]
                    if not np.any(mask):
                        continue
                    ages[j, mask] -= lifetimes[j, mask]

                    if cfg.rule == "kappa":
                        py[j, mask] *= cfg.kappa
                        pz[j, mask] *= cfg.kappa
                        vy[j, mask] *= cfg.kappa
                        vz[j, mask] *= cfg.kappa
                    elif cfg.rule == "r2_conserve" and cfg.share > 0.0:
                        # Regularised R2 (S2): direction from E0, fallback to surviving-group P_other
                        P_sum_y = w * py.sum(axis=0)
                        P_sum_z = w * pz.sum(axis=0)
                        E0y = (Dy[mask] - (P_sum_y[mask] - w * py[j, mask])) / cfg.share
                        E0z = (Dz[mask] - (P_sum_z[mask] - w * pz[j, mask])) / cfg.share
                        E0n = np.hypot(E0y, E0z)

                        # Surviving neighbours' mean polarisation as node fallback (no copying of j)
                        if m > 1:
                            Poy = (P_sum_y[mask] - w * py[j, mask]) / (1.0 - w)
                            Poz = (P_sum_z[mask] - w * pz[j, mask]) / (1.0 - w)
                        else:
                            Poy = np.zeros_like(E0y)
                            Poz = np.zeros_like(E0z)
                        Pon = np.hypot(Poy, Poz)
                        floor = 1e-8 * cfg.amplitude
                        use_E0 = E0n > floor
                        use_Po = (~use_E0) & (Pon > floor)
                        dy_hat = np.where(use_E0, E0y / np.where(use_E0, E0n, 1.0),
                                          np.where(use_Po, Poy / np.where(use_Po, Pon, 1.0), 1.0))
                        dz_hat = np.where(use_E0, E0z / np.where(use_E0, E0n, 1.0),
                                          np.where(use_Po, Poz / np.where(use_Po, Pon, 1.0), 0.0))

                        Ey_old = E0y - (w / cfg.share) * py[j, mask]
                        Ez_old = E0z - (w / cfg.share) * pz[j, mask]
                        p_old2 = py[j, mask] ** 2 + pz[j, mask] ** 2
                        v_old2 = vy[j, mask] ** 2 + vz[j, mask] ** 2
                        held = (
                            0.5 * cfg.share * (Ey_old**2 + Ez_old**2)
                            + (w / (2.0 * g)) * v_old2
                            + w * _potential_V(p_old2, cfg.omega0, g, cfg.zeta, cfg.Ps)
                        )
                        y_new, _ = _solve_scalar_energy_root(
                            E0y, E0z, dy_hat, dz_hat, np.zeros_like(dy_hat), np.zeros_like(dz_hat),
                            held, cfg.share, w, cfg.omega0, g, cfg.zeta, cfg.Ps,
                        )
                        py[j, mask] = y_new * dy_hat
                        pz[j, mask] = y_new * dz_hat
                        vy[j, mask] = 0.0
                        vz[j, mask] = 0.0
                    elif cfg.rule == "em_induced" and cfg.share > 0.0:
                        # Pure-field spin- and dark-mode-aware induction (S2):
                        # Template uses ONLY local Maxwell fields E0 and J_disp = curl(B) = d_t D!
                        # Zero dipole-state copying, no node singularity (where E0=0, J_disp peaks!),
                        # preserves circular spin p_tpl x v_tpl ~ E0 x J_disp.
                        P_sum_y = w * py.sum(axis=0)
                        P_sum_z = w * pz.sum(axis=0)
                        E0y = (Dy[mask] - (P_sum_y[mask] - w * py[j, mask])) / cfg.share
                        E0z = (Dz[mask] - (P_sum_z[mask] - w * pz[j, mask])) / cfg.share
                        # Local displacement current J_disp = curl(B) = (-d_x Bz, +d_x By)
                        Jdy = -(Bz - np.roll(Bz, 1)) / dx
                        Jdz = (By - np.roll(By, 1)) / dx
                        # Slow-wave constitutive ratio: p_eq = chi_0 * E_local, where
                        # E_local = E0 / (1 + w * chi_0 / share) and v_eq = (chi_0 / (share + chi_0)) * J_disp
                        chi0 = g / (cfg.omega0**2)
                        p_scale = chi0 / (1.0 + w * chi0 / cfg.share)
                        v_scale = chi0 / (cfg.share + chi0)
                        py_tpl = p_scale * E0y
                        pz_tpl = p_scale * E0z
                        vy_tpl = v_scale * Jdy[mask]
                        vz_tpl = v_scale * Jdz[mask]

                        Ey_old = E0y - (w / cfg.share) * py[j, mask]
                        Ez_old = E0z - (w / cfg.share) * pz[j, mask]
                        p_old2 = py[j, mask] ** 2 + pz[j, mask] ** 2
                        v_old2 = vy[j, mask] ** 2 + vz[j, mask] ** 2
                        held = (
                            0.5 * cfg.share * (Ey_old**2 + Ez_old**2)
                            + (w / (2.0 * g)) * v_old2
                            + w * _potential_V(p_old2, cfg.omega0, g, cfg.zeta, cfg.Ps)
                        )
                        alpha, beta_v = _solve_scalar_energy_root(
                            E0y, E0z, py_tpl, pz_tpl, vy_tpl, vz_tpl,
                            held, cfg.share, w, cfg.omega0, g, cfg.zeta, cfg.Ps,
                        )
                        py[j, mask] = alpha * py_tpl
                        pz[j, mask] = alpha * pz_tpl
                        vy[j, mask] = (alpha * beta_v) * vy_tpl
                        vz[j, mask] = (alpha * beta_v) * vz_tpl
                    elif cfg.rule == "em_induced" and cfg.share == 0.0:
                        # Exact s = 0 pure-field induction: D = P is held fixed via collective match
                        # Set newly born group velocity from J_disp = curl(B) and polarisation from D
                        # while conserving kinetic + potential energy across the cell's renewing group.
                        Jdy = -(Bz - np.roll(Bz, 1)) / dx
                        Jdz = (By - np.roll(By, 1)) / dx
                        # At s = 0, D = P = sum w_i p_i so equilibrium p_tpl = D and v_tpl = J_disp
                        py_tpl = Dy[mask]
                        pz_tpl = Dz[mask]
                        vy_tpl = Jdy[mask]
                        vz_tpl = Jdz[mask]
                        p_old2 = py[j, mask] ** 2 + pz[j, mask] ** 2
                        v_old2 = vy[j, mask] ** 2 + vz[j, mask] ** 2
                        held_dip = v_old2 / (2.0 * g) + _potential_V(p_old2, cfg.omega0, g, cfg.zeta, cfg.Ps)
                        tpl_e = (vy_tpl**2 + vz_tpl**2) / (2.0 * g) + _potential_V(
                            py_tpl**2 + pz_tpl**2, cfg.omega0, g, cfg.zeta, cfg.Ps
                        )
                        alpha = np.where(tpl_e > 1e-30, np.sqrt(np.maximum(held_dip, 0.0) / np.where(tpl_e > 1e-30, tpl_e, 1.0)), 0.0)
                        py[j, mask] = alpha * py_tpl
                        pz[j, mask] = alpha * pz_tpl
                        vy[j, mask] = alpha * vy_tpl
                        vz[j, mask] = alpha * vz_tpl
                        # Keep D = P consistent at s = 0
                        Dy = w * py.sum(axis=0)
                        Dz = w * pz.sum(axis=0)
                    elif cfg.rule == "neighbour_induced" and cfg.share > 0.0 and m > 1:
                        P_sum_y = w * py.sum(axis=0)
                        P_sum_z = w * pz.sum(axis=0)
                        V_sum_y = w * vy.sum(axis=0)
                        V_sum_z = w * vz.sum(axis=0)
                        E0y = (Dy[mask] - (P_sum_y[mask] - w * py[j, mask])) / cfg.share
                        E0z = (Dz[mask] - (P_sum_z[mask] - w * pz[j, mask])) / cfg.share
                        py_tpl = (P_sum_y[mask] - w * py[j, mask]) / (1.0 - w)
                        pz_tpl = (P_sum_z[mask] - w * pz[j, mask]) / (1.0 - w)
                        vy_tpl = (V_sum_y[mask] - w * vy[j, mask]) / (1.0 - w)
                        vz_tpl = (V_sum_z[mask] - w * vz[j, mask]) / (1.0 - w)
                        Ey_old = E0y - (w / cfg.share) * py[j, mask]
                        Ez_old = E0z - (w / cfg.share) * pz[j, mask]
                        p_old2 = py[j, mask] ** 2 + pz[j, mask] ** 2
                        v_old2 = vy[j, mask] ** 2 + vz[j, mask] ** 2
                        held = (
                            0.5 * cfg.share * (Ey_old**2 + Ez_old**2)
                            + (w / (2.0 * g)) * v_old2
                            + w * _potential_V(p_old2, cfg.omega0, g, cfg.zeta, cfg.Ps)
                        )
                        alpha, beta_v = _solve_scalar_energy_root(
                            E0y, E0z, py_tpl, pz_tpl, vy_tpl, vz_tpl,
                            held, cfg.share, w, cfg.omega0, g, cfg.zeta, cfg.Ps,
                        )
                        py[j, mask] = alpha * py_tpl
                        pz[j, mask] = alpha * pz_tpl
                        vy[j, mask] = (alpha * beta_v) * vy_tpl
                        vz[j, mask] = (alpha * beta_v) * vz_tpl

                U_after = local_energy_parts()[0]
                dU = U_after - U_before
                if dU >= 0.0:
                    W_renew_pos += dU
                else:
                    W_renew_neg += dU

        if step % sample_stride == 0 or step == n_steps:
            Ut, Uem, Udip, Udark, u_grid = local_energy_parts()
            xc_now = circular_centroid(u_grid)
            dx_step = ((xc_now - x_prev + 0.5 * L) % L) - 0.5 * L
            x_unwrapped += dx_step
            x_prev = xc_now
            Sx_now, chir_now, P_can_now, _ = measure_flux_and_chirality()
            history.append({
                "t": round(t, 4),
                "U_ratio": Ut / U0,
                "Sx_ratio": Sx_now / Sx0 if abs(Sx0) > 1e-30 else 0.0,
                "u_dark_ratio": Udark / U0,
                "chirality_ratio": (chir_now / chir0) if abs(chir0) > 1e-30 else None,
            })

    U_end, U_em_end, U_dip_end, U_dark_end, _ = local_energy_parts()
    Sx_end, chir_end, P_can_end, J_rot_end = measure_flux_and_chirality()
    W_renew = W_renew_pos + W_renew_neg
    delta_U = abs(U_end - U0 + Q_loss - W_renew) / U0
    vg_measured = (x_unwrapped - x_c0) / t if t > 0 else 0.0
    Sx_ratio = Sx_end / Sx0 if abs(Sx0) > 1e-30 else 0.0
    chir_ratio = (chir_end / chir0) if abs(chir0) > 1e-30 else None
    u_dark_ratio = U_dark_end / U0
    P_can_drift = abs(P_can_end - P_can0) / max(abs(P_can0), 1e-30)

    # Evaluate locked Phase 1 stop-condition gate
    gate_checks = {
        "Sx_ge_90pct": Sx_ratio >= 0.90,
        "helicity_ge_90pct": True if chir_ratio is None else (chir_ratio >= 0.90),
        "u_dark_le_5pct": u_dark_ratio <= 0.05,
        "vg_within_5pct_c": abs(vg_measured - 1.0) <= 0.05,
        "delta_U_lt_1e3": delta_U < 1e-3,
    }
    gate_pass = all(gate_checks.values())

    return {
        "config": cfg.__dict__,
        "dt": dt,
        "n_steps": n_steps,
        "U_end_ratio": U_end / U0,
        "U_em_ratio": U_em_end / U0,
        "U_dip_ratio": U_dip_end / U0,
        "u_dark_ratio": u_dark_ratio,
        "Sx_ratio": Sx_ratio,
        "chirality_ratio": chir_ratio,
        "vg_measured": vg_measured,
        "vg_analytic": disp["v_g"],
        "W_renew_pos_ratio": W_renew_pos / U0,
        "W_renew_neg_ratio": W_renew_neg / U0,
        "delta_U": delta_U,
        "P_can_drift": P_can_drift,
        "J_rot_0": J_rot0,
        "J_rot_end": J_rot_end,
        "gate_checks": gate_checks,
        "gate_pass": gate_pass,
        "history": history,
    }
