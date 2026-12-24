"""3D Yee-Lorentz + dipole renewal + linear B17 solver for Phase 2 (Tests A, A2, B).

Uses vectorized PyTorch CPU tensors (float64/float32) when available for fast multi-threaded 3D
stencils, with exact discrete Yee divergence preservation and collocated Yee-edge dipoles (S12).

Grid staggering on N x N x N cells spanning [-L/2, L/2]^3 (spacing h = L / N):
  Dx, Ex, p_x, v_x : x-edges (i + 1/2, j,       k      )
  Dy, Ey, p_y, v_y : y-edges (i,       j + 1/2, k      )
  Dz, Ez, p_z, v_z : z-edges (i,       j,       k + 1/2)
  Bx               : x-faces (i,       j + 1/2, k + 1/2)
  By               : y-faces (i + 1/2, j,       k + 1/2)
  Bz               : z-faces (i + 1/2, j + 1/2, k      )
  Pi (pivot)       : vertices (i,      j,       k      )

Units: lambda_0 = T_0 = eps0 = mu0 = c = 1.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
import math
import time
import numpy as np
import torch

from sim.williamson_fleming.detector import FieldSnapshot, analyse_field_history, scan_field_history
from sim.williamson_fleming.geometry import (
    build_torus_curve,
    ranada_torus_knot_field,
    ribbon_invariants,
    seed_frame_fields,
)
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.seed_gate import check_seed

PI = math.pi
TAU = 2.0 * PI


def sample_times(periods: float, every: float) -> np.ndarray:
    """0, every, 2 every, ... up to `periods`, and `periods` itself once.

    A last multiple within a twentieth of an interval of the end is replaced by the end.
    """
    times = np.arange(math.floor(periods/every+1e-9)+1)*every
    if len(times) > 1 and periods-times[-1] < .05*every:
        times[-1] = periods
        return times
    return np.append(times, periods) if periods > 0 else times


def sample_steps(periods: float, every: float, dt: float) -> np.ndarray:
    """The solver steps nearest to sample_times(), each once."""
    return np.unique(np.rint(sample_times(periods, every)/dt).astype(int))


@dataclass(frozen=True)
class Sim3DConfig:
    """Configuration for a 3D Williamson-Fleming experiment (Test A, A2, B, benchmark, or B17)."""
    experiment: str = "ranada_knot"  # ranada_knot | test_a_curl | test_a2_collision | test_b_torus | b17_pivot | supplied
    n: int = 48                      # grid cells per axis (N^3)
    box_length: float = 2.4          # domain extent L in lambda_0
    absorber_width: float = 0.45     # outer matched conductive buffer width (0 => periodic)
    absorber_sigma: float = 20.0     # peak absorber conductivity
    share: float = 1.0               # bare electric share s in (0, 1]
    omega0: float = 12.0 * PI        # dipole restoring frequency
    coupling: float = 0.1            # omega_p / omega_0 (used only when share == 1.0; 0 => vacuum)
    gamma: float = 0.0               # dipole damping
    zeta: float = 0.0                # saturable softening in [0, 1)
    Ps: float = 1.0                  # nonlinear polarisation scale
    groups: int = 4                  # staggered dipole age groups m
    lifetime: float = 0.5            # mean pair lifetime tau
    detune_spread: float = 0.20      # per-cell +/- lifetime detuning (avoids Floquet resonance, S2/S12)
    rule: str = "none"               # none | kappa | r2_conserve | em_induced
    kappa: float = 0.0               # memory fraction for rule == "kappa"
    b17_pivot: bool = False          # True => linear 2015 Williamson D4(F6 + Pi) = 0 vacuum run (S8)
    periods: float = 3.0             # simulation duration in T_0
    n_snapshots: int = 31            # saved co-moving detector snapshots
    seed: int = 42                   # RNG seed
    dtype: str = "float64"           # float64 | float32
    # Seed-specific parameters
    amplitude: float = 1.0           # field amplitude scale (sets nonlinearity relative to Ps)
    dressed_init: bool = True        # dressed slow-wave dipole start (S9)
    pulse_width: float = 0.30        # d (Test A) or packet width (Test A2 / B17)
    same_helicity: bool = True       # Test A2: handedness relative to each packet's own propagation axis
    torus_beta: float = 0.50         # Test B: b / A (R11 wide default = 0.5)
    torus_width_ratio: float = 0.80  # Test B: w / b (R11 wide default = 0.8)
    torus_k: int = 1                 # Test B: k = +1 (Lk=-1, B16 Fig 1b), 0 (Tw~-1), +2 (Tw~+1) (S1)
    torus_sigma: int = 1             # Test B: toroidal winding sign
    torus_eta: int = 1               # Test B: poloidal winding sign
    single_ring_control: bool = False # Test B negative control: 1-turn ring instead of (2,1) double loop
    kick_time: float | None = None   # Test B optional 1% local B-curl perturbation time
    kick_fraction: float = 0.01      # energy fraction for local kick
    mirror_flip: bool = False        # spatial mirror reflection symmetry control
    field_flip: bool = False         # simultaneous (D, B, p, v) -> -(D, B, p, v) sign reversal control
    packet_distance: float | None = None  # A2 centre to collision plane in lambda_0
    packet: str = "both"            # A2: both | forward | backward, for superposition controls
    packet_phase_deg: float = 0.0   # A2: carrier phase at the centre of the backward packet

    def g_coupling(self) -> float:
        if self.b17_pivot:
            return 0.0
        if self.share < 1.0:
            return self.omega0**2 * (1.0 - self.share)
        return (self.coupling * self.omega0) ** 2


def _yee_curl_E(Ex: torch.Tensor, Ey: torch.Tensor, Ez: torch.Tensor, inv_h: float):
    """Discrete Yee curl(E) on face centres (Bx, By, Bz)."""
    cx = (torch.roll(Ez, -1, dims=1) - Ez - (torch.roll(Ey, -1, dims=2) - Ey)) * inv_h
    cy = (torch.roll(Ex, -1, dims=2) - Ex - (torch.roll(Ez, -1, dims=0) - Ez)) * inv_h
    cz = (torch.roll(Ey, -1, dims=0) - Ey - (torch.roll(Ex, -1, dims=1) - Ex)) * inv_h
    return cx, cy, cz


def _yee_curl_B(Bx: torch.Tensor, By: torch.Tensor, Bz: torch.Tensor, inv_h: float):
    """Discrete Yee curl(B) on edge centres (Dx, Dy, Dz)."""
    cx = (Bz - torch.roll(Bz, 1, dims=1) - (By - torch.roll(By, 1, dims=2))) * inv_h
    cy = (Bx - torch.roll(Bx, 1, dims=2) - (Bz - torch.roll(Bz, 1, dims=0))) * inv_h
    cz = (By - torch.roll(By, 1, dims=0) - (Bx - torch.roll(Bx, 1, dims=1))) * inv_h
    return cx, cy, cz


def _yee_div_E(Ex: torch.Tensor, Ey: torch.Tensor, Ez: torch.Tensor, inv_h: float) -> torch.Tensor:
    """Discrete Yee divergence div(E) at vertices (i, j, k)."""
    return (
        (Ex - torch.roll(Ex, 1, dims=0))
        + (Ey - torch.roll(Ey, 1, dims=1))
        + (Ez - torch.roll(Ez, 1, dims=2))
    ) * inv_h


def _yee_div_B(Bx: torch.Tensor, By: torch.Tensor, Bz: torch.Tensor, inv_h: float) -> torch.Tensor:
    """Discrete Yee divergence div(B) at cell centres (i+1/2, j+1/2, k+1/2)."""
    return (
        (torch.roll(Bx, -1, dims=0) - Bx)
        + (torch.roll(By, -1, dims=1) - By)
        + (torch.roll(Bz, -1, dims=2) - Bz)
    ) * inv_h


def _yee_grad_vertex(phi: torch.Tensor, inv_h: float):
    """Discrete Yee gradient of vertex scalar phi onto edges (Dx, Dy, Dz)."""
    gx = (torch.roll(phi, -1, dims=0) - phi) * inv_h
    gy = (torch.roll(phi, -1, dims=1) - phi) * inv_h
    gz = (torch.roll(phi, -1, dims=2) - phi) * inv_h
    return gx, gy, gz


def _yee_helmholtz_project_edges(
    Fx: torch.Tensor, Fy: torch.Tensor, Fz: torch.Tensor, h: float
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, float]:
    """Exact discrete Yee divergence-free projection on edges using exact finite-difference eigenvalues.

    Satisfies _yee_div_E(Fx_p, Fy_p, Fz_p) = 0 to machine precision (~1e-15).
    Returns (Fx_p, Fy_p, Fz_p, removed_energy_fraction).
    """
    n = Fx.shape[0]
    inv_h = 1.0 / h
    divF = _yee_div_E(Fx, Fy, Fz, inv_h)
    # Discrete Laplacian eigenvalues for backward-div * forward-grad:
    # (1 - e^{-i k h})(e^{i k h} - 1) / h^2 = -(4/h^2) sin^2(k h / 2)
    freqs = torch.fft.fftfreq(n, d=h, dtype=torch.float64) * TAU
    k2_1d = (2.0 * torch.sin(0.5 * freqs * h) / h) ** 2
    lap = -(k2_1d[:, None, None] + k2_1d[None, :, None] + k2_1d[None, None, :])
    lap[0, 0, 0] = 1.0
    div_hat = torch.fft.fftn(divF.to(torch.float64))
    phi_hat = div_hat / lap
    phi_hat[0, 0, 0] = 0.0
    phi = torch.fft.ifftn(phi_hat).real.to(Fx.dtype)
    gx, gy, gz = _yee_grad_vertex(phi, inv_h)
    raw_e = float((Fx * Fx + Fy * Fy + Fz * Fz).sum())
    # Note: div(F - grad(phi)) = div(F) - lap(phi) = 0 when lap(phi) = div(F), so subtract grad(phi)
    # Check sign: _yee_div_E(_yee_grad_vertex(phi)) = ((phi_{i+1} - 2 phi_i + phi_{i-1})/h^2) = +lap(phi)!
    # Since lap_hat(phi) = div_hat(F), div(F - grad(phi)) = 0!
    Fxp = Fx - gx
    Fyp = Fy - gy
    Fzp = Fz - gz
    proj_e = float((Fxp * Fxp + Fyp * Fyp + Fzp * Fzp).sum())
    removed = max(0.0, 1.0 - proj_e / max(raw_e, 1e-30))
    return Fxp, Fyp, Fzp, removed


def _yee_helmholtz_project_faces(
    Bx: torch.Tensor, By: torch.Tensor, Bz: torch.Tensor, h: float
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, float]:
    """Exact discrete Yee divergence-free projection on faces (Bx, By, Bz)."""
    n = Bx.shape[0]
    inv_h = 1.0 / h
    divB = _yee_div_B(Bx, By, Bz, inv_h)
    freqs = torch.fft.fftfreq(n, d=h, dtype=torch.float64) * TAU
    k2_1d = (2.0 * torch.sin(0.5 * freqs * h) / h) ** 2
    lap = -(k2_1d[:, None, None] + k2_1d[None, :, None] + k2_1d[None, None, :])
    lap[0, 0, 0] = 1.0
    phi_hat = torch.fft.fftn(divB.to(torch.float64)) / lap
    phi_hat[0, 0, 0] = 0.0
    phi = torch.fft.ifftn(phi_hat).real.to(Bx.dtype)
    # Gradient from cell-centres (i+1/2, j+1/2, k+1/2) onto faces (i, j+1/2, k+1/2) is backward diff!
    gx = (phi - torch.roll(phi, 1, dims=0)) * inv_h
    gy = (phi - torch.roll(phi, 1, dims=1)) * inv_h
    gz = (phi - torch.roll(phi, 1, dims=2)) * inv_h
    raw_e = float((Bx * Bx + By * By + Bz * Bz).sum())
    Bxp = Bx - gx
    Byp = By - gy
    Bzp = Bz - gz
    proj_e = float((Bxp * Bxp + Byp * Byp + Bzp * Bzp).sum())
    removed = max(0.0, 1.0 - proj_e / max(raw_e, 1e-30))
    return Bxp, Byp, Bzp, removed


def _edges_to_centres(Fx: torch.Tensor, Fy: torch.Tensor, Fz: torch.Tensor) -> torch.Tensor:
    """Average Yee edge components onto cell centres (i+1/2, j+1/2, k+1/2), returning (N, N, N, 3)."""
    cx = 0.25 * (Fx + torch.roll(Fx, -1, dims=1) + torch.roll(Fx, -1, dims=2) + torch.roll(Fx, (-1, -1), dims=(1, 2)))
    cy = 0.25 * (Fy + torch.roll(Fy, -1, dims=0) + torch.roll(Fy, -1, dims=2) + torch.roll(Fy, (-1, -1), dims=(0, 2)))
    cz = 0.25 * (Fz + torch.roll(Fz, -1, dims=0) + torch.roll(Fz, -1, dims=1) + torch.roll(Fz, (-1, -1), dims=(0, 1)))
    return torch.stack([cx, cy, cz], dim=-1)


def _faces_to_centres(Bx: torch.Tensor, By: torch.Tensor, Bz: torch.Tensor) -> torch.Tensor:
    """Average Yee face components onto cell centres (i+1/2, j+1/2, k+1/2), returning (N, N, N, 3)."""
    cx = 0.5 * (Bx + torch.roll(Bx, -1, dims=0))
    cy = 0.5 * (By + torch.roll(By, -1, dims=1))
    cz = 0.5 * (Bz + torch.roll(Bz, -1, dims=2))
    return torch.stack([cx, cy, cz], dim=-1)


def _edge_mix_avg(ax: torch.Tensor, ay: torch.Tensor, az: torch.Tensor):
    """Symmetric self-adjoint Yee edge-to-edge 4-point sum along spatial dims (-3, -2, -1).

    Works for both (N, N, N) and batched (m, N, N, N) tensors.
    Satisfies <u, _edge_mix_avg(v)> == <_edge_mix_avg(u), v> identically!
    """
    ay_on_x = 0.25 * (ay + torch.roll(ay, -1, dims=-3) + torch.roll(ay, 1, dims=-2) + torch.roll(ay, (-1, 1), dims=(-3, -2)))
    az_on_x = 0.25 * (az + torch.roll(az, -1, dims=-3) + torch.roll(az, 1, dims=-1) + torch.roll(az, (-1, 1), dims=(-3, -1)))
    ax_on_y = 0.25 * (ax + torch.roll(ax, 1, dims=-3) + torch.roll(ax, -1, dims=-2) + torch.roll(ax, (1, -1), dims=(-3, -2)))
    az_on_y = 0.25 * (az + torch.roll(az, -1, dims=-2) + torch.roll(az, 1, dims=-1) + torch.roll(az, (-1, 1), dims=(-2, -1)))
    ax_on_z = 0.25 * (ax + torch.roll(ax, 1, dims=-3) + torch.roll(ax, -1, dims=-1) + torch.roll(ax, (1, -1), dims=(-3, -1)))
    ay_on_z = 0.25 * (ay + torch.roll(ay, 1, dims=-2) + torch.roll(ay, -1, dims=-1) + torch.roll(ay, (1, -1), dims=(-2, -1)))
    return ax + ay_on_x + az_on_x, ax_on_y + ay + az_on_y, ax_on_z + ay_on_z + az


def _edge_p2_components(px: torch.Tensor, py: torch.Tensor, pz: torch.Tensor):
    """Symmetric isotropic |p|^2 evaluated on each Yee edge (x, y, z) to keep F(|p|) isotropic (S12)."""
    return _edge_mix_avg(px * px, py * py, pz * pz)


def _potential_V_1d(y2: torch.Tensor, omega0: float, g: float, zeta: float, Ps: float) -> torch.Tensor:
    if zeta == 0.0:
        return (omega0**2 / (2.0 * g)) * y2
    ps2 = Ps * Ps
    return (omega0**2 / (2.0 * g)) * ((1.0 - zeta) * y2 + zeta * ps2 * torch.log1p(y2 / ps2))


def _softening_F_1d(y2: torch.Tensor, zeta: float, Ps: float) -> torch.Tensor:
    if zeta == 0.0:
        return torch.ones_like(y2)
    return (1.0 - zeta) + zeta / (1.0 + y2 / (Ps * Ps))


def _solve_edge_energy_root(
    E0: torch.Tensor,
    p_tpl: torch.Tensor,
    v_tpl: torch.Tensor,
    held_u: torch.Tensor,
    share: float,
    w: float,
    omega0: float,
    g: float,
    zeta: float,
    Ps: float,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Solve scalar edge energy balance u(alpha, beta) = held_u on masked 1D torch tensors.

    Exact quadratic for zeta = 0; vectorised bisection for zeta > 0 (with velocity-share trim beta
    whenever the kinetic ray minimum slightly exceeds held_u).
    """
    p2 = p_tpl * p_tpl
    v2 = v_tpl * v_tpl
    ep = E0 * p_tpl
    e02 = E0 * E0

    if zeta == 0.0:
        Ap = (w * w / (2.0 * share) + w * omega0**2 / (2.0 * g)) * p2
        Av = (w / (2.0 * g)) * v2
        B = w * ep
        C = 0.5 * share * e02 - held_u
        disc_full = B * B - 4.0 * (Ap + Av) * C
        need_trim = (disc_full < 0.0) & (Av > 1e-30) & (C > 1e-30)
        safe_C = torch.where(C > 1e-30, C, torch.ones_like(C))
        safe_Av = torch.where(Av > 1e-30, Av, torch.ones_like(Av))
        beta2 = torch.where(need_trim, torch.clamp((B * B / (4.0 * safe_C) - Ap) / safe_Av, 0.0, 1.0), torch.ones_like(C))
        A = Ap + beta2 * Av
        safe_A = torch.where(A > 1e-30, A, torch.ones_like(A))
        disc = torch.clamp(B * B - 4.0 * A * C, min=0.0)
        alpha = torch.where(A > 1e-30, (B + torch.sqrt(disc)) / (2.0 * safe_A), torch.zeros_like(A))
        return torch.clamp(alpha, min=0.0), torch.sqrt(beta2)

    # Nonlinear zeta > 0: fast safeguarded Newton-bisection solver + exact closed-form beta2 trim
    ps2 = Ps * Ps
    c_e = w * w / share
    c_v = w / g
    c_o = (w * omega0 * omega0) / g

    def min_for_beta(beta2_t: torch.Tensor, p2_t: torch.Tensor, v2_t: torch.Tensor, ep_t: torch.Tensor, E0_t: torch.Tensor, pt_t: torch.Tensor):
        Amin = 0.5 * c_e * p2_t + 0.5 * c_v * beta2_t * v2_t + 0.5 * c_o * (1.0 - zeta) * p2_t
        active = Amin > 1e-30
        safe_A = torch.where(active, Amin, torch.ones_like(Amin))
        lo_m = torch.zeros_like(E0_t)
        hi_m = torch.where(active, torch.clamp(w * ep_t / (2.0 * safe_A), min=0.0) * 1.5 + 1e-6, torch.zeros_like(E0_t))
        a = 0.5 * hi_m
        # 8 safeguarded Newton iterations for du(a) = 0
        for _ in range(8):
            y2 = a * a * p2_t
            inv_q = 1.0 / (1.0 + y2 / ps2)
            Fval = (1.0 - zeta) + zeta * inv_q
            du = -w * ep_t + a * (c_e * p2_t + c_v * beta2_t * v2_t + c_o * Fval * p2_t)
            pos = du > 0.0
            hi_m = torch.where(pos, a, hi_m)
            lo_m = torch.where(pos, lo_m, a)
            d2u = c_e * p2_t + c_v * beta2_t * v2_t + c_o * p2_t * ((1.0 - zeta) + zeta * (1.0 - y2 / ps2) * inv_q * inv_q)
            cand = a - du / torch.clamp(d2u, min=1e-30)
            in_b = (cand >= lo_m) & (cand <= hi_m)
            a = torch.where(in_b, cand, 0.5 * (lo_m + hi_m))
        a_lo = torch.where(active, a, torch.zeros_like(a))
        e_lo = E0_t - (w / share) * a_lo * pt_t
        u_lo = 0.5 * share * e_lo * e_lo + 0.5 * c_v * a_lo * a_lo * beta2_t * v2_t + w * _potential_V_1d(a_lo * a_lo * p2_t, omega0, g, zeta, Ps)
        return a_lo, u_lo

    beta2 = torch.ones_like(held_u)
    a_lo, u_lo = min_for_beta(beta2, p2, v2, ep, E0, p_tpl)
    need_trim = (u_lo > held_u) & (v2 > 1e-30)
    if bool(need_trim.any()):
        idx = need_trim
        z_b = torch.zeros_like(held_u[idx])
        a_lo0, u_lo0 = min_for_beta(z_b, p2[idx], v2[idx], ep[idx], E0[idx], p_tpl[idx])
        denom = 0.5 * c_v * a_lo0 * a_lo0 * v2[idx]
        safe_d = torch.where(denom > 1e-30, denom, torch.ones_like(denom))
        b2_exact = torch.where(
            (held_u[idx] > u_lo0) & (denom > 1e-30),
            torch.clamp((held_u[idx] - u_lo0) / safe_d, 0.0, 1.0),
            torch.zeros_like(a_lo0),
        )
        beta2[idx] = b2_exact
        a_lo[idx] = a_lo0
        u_lo[idx] = u_lo0 + b2_exact * denom

    alpha = a_lo.clone()
    solve_mask = (held_u > u_lo + 1e-14) & ((0.5 * c_e * p2 + 0.5 * c_v * beta2 * v2 + 0.5 * c_o * (1.0 - zeta) * p2) > 1e-30)
    if bool(solve_mask.any()):
        E0_s = E0[solve_mask]
        pt_s = p_tpl[solve_mask]
        p2_s = p2[solve_mask]
        v2_s = v2[solve_mask]
        ep_s = ep[solve_mask]
        b2_s = beta2[solve_mask]
        hu_s = held_u[solve_mask]
        al_s = a_lo[solve_mask]
        ul_s = u_lo[solve_mask]
        Amin_s = 0.5 * c_e * p2_s + 0.5 * c_v * b2_s * v2_s + 0.5 * c_o * (1.0 - zeta) * p2_s
        gap_s = torch.clamp(hu_s - ul_s, min=0.0)
        hi_s = al_s + torch.sqrt(gap_s / Amin_s) * 1.25 + 1e-3

        def eval_u_du(a: torch.Tensor):
            e_t = E0_s - (w / share) * a * pt_s
            y2 = a * a * p2_s
            u_v = 0.5 * share * e_t * e_t + 0.5 * c_v * a * a * b2_s * v2_s + w * _potential_V_1d(y2, omega0, g, zeta, Ps)
            Fval = (1.0 - zeta) + zeta / (1.0 + y2 / ps2)
            du_v = -w * ep_s + a * (c_e * p2_s + c_v * b2_s * v2_s + c_o * Fval * p2_s)
            return u_v, du_v

        for _ in range(6):
            u_hi, _ = eval_u_du(hi_s)
            need_w = u_hi < hu_s
            if not bool(need_w.any()):
                break
            hi_s = torch.where(need_w, al_s + 2.0 * (hi_s - al_s) + 1e-3, hi_s)

        lo_s = al_s
        a = 0.5 * (lo_s + hi_s)
        # 10 safeguarded Newton iterations on strictly increasing branch [a_lo, hi] -> machine precision!
        for _ in range(10):
            u_v, du_v = eval_u_du(a)
            diff = u_v - hu_s
            above = diff >= 0.0
            hi_s = torch.where(above, a, hi_s)
            lo_s = torch.where(above, lo_s, a)
            cand = a - diff / torch.clamp(du_v, min=1e-30)
            in_b = (cand >= lo_s) & (cand <= hi_s)
            a = torch.where(in_b, cand, 0.5 * (lo_s + hi_s))
        alpha[solve_mask] = a

    return alpha, torch.sqrt(beta2)


def _compact_bump(r2: np.ndarray, d: float) -> np.ndarray:
    u = r2 / (d * d)
    mask = u < 1.0
    out = np.zeros_like(r2)
    out[mask] = np.exp(-1.0 / (1.0 - u[mask]))
    return out


def _gauss_sphere_fluxes(
    E_c: np.ndarray, P_c: np.ndarray, coords: tuple[np.ndarray, np.ndarray, np.ndarray],
    centre: np.ndarray, radii: list[float], share: float,
) -> list[dict[str, float]]:
    """Estimate signed surface fluxes Q_E^(s)(r) and Phi_P(r) on Fibonacci spheres (Section 7, S11)."""
    xs, ys, zs = coords
    h = float(xs[1] - xs[0])
    x0, y0, z0 = float(xs[0]), float(ys[0]), float(zs[0])
    nx, ny, nz = E_c.shape[:3]

    # 256 equal-area Fibonacci sphere directions
    ns = 256
    idx = np.arange(ns, dtype=np.float64) + 0.5
    phi = np.pi * (1.0 + math.sqrt(5.0)) * idx
    cos_t = 1.0 - 2.0 * idx / ns
    sin_t = np.sqrt(np.maximum(1.0 - cos_t * cos_t, 0.0))
    n_hat = np.stack([sin_t * np.cos(phi), sin_t * np.sin(phi), cos_t], axis=-1)  # (ns, 3)

    def sample_vec(arr: np.ndarray, pts: np.ndarray) -> np.ndarray:
        # Trilinear sample at pts (ns, 3)
        fx = (pts[:, 0] - x0) / h
        fy = (pts[:, 1] - y0) / h
        fz = (pts[:, 2] - z0) / h
        ix = np.clip(np.floor(fx).astype(int), 0, nx - 2)
        iy = np.clip(np.floor(fy).astype(int), 0, ny - 2)
        iz = np.clip(np.floor(fz).astype(int), 0, nz - 2)
        tx = np.clip(fx - ix, 0.0, 1.0)[:, None]
        ty = np.clip(fy - iy, 0.0, 1.0)[:, None]
        tz = np.clip(fz - iz, 0.0, 1.0)[:, None]
        out = np.zeros((len(pts), 3), dtype=np.float64)
        for ox in (0, 1):
            wx = (1.0 - tx) if ox == 0 else tx
            for oy in (0, 1):
                wy = (1.0 - ty) if oy == 0 else ty
                for oz in (0, 1):
                    wz = (1.0 - tz) if oz == 0 else tz
                    out += (wx * wy * wz) * arr[ix + ox, iy + oy, iz + oz]
        return out

    results = []
    half_box = 0.5 * (xs[-1] - xs[0])
    for r in radii:
        if r >= half_box * 0.92:
            continue
        pts = centre[None, :] + r * n_hat
        Es = sample_vec(E_c, pts)
        Ps = sample_vec(P_c, pts)
        area = 4.0 * PI * r * r
        Q_E = float(share * area * np.mean((Es * n_hat).sum(axis=-1)))
        Phi_P = float(area * np.mean((Ps * n_hat).sum(axis=-1)))
        results.append({"radius": round(r, 4), "Q_E_s": Q_E, "Phi_P": Phi_P, "Q_free_check": Q_E + Phi_P})
    return results


def _cylindrical_m_spectrum(
    E_c: np.ndarray, coords: tuple[np.ndarray, np.ndarray, np.ndarray], centre: np.ndarray,
    max_m: int = 3,
) -> dict[str, float]:
    """Compute fractional electric-field energy in cylindrical modes m = -max_m .. +max_m (R5, S11).

    Uses cylindrical components (E_rho, E_phi, E_z) so m is the exact total J_z = L_z + S_z eigenvalue.
    """
    xs, ys, zs = coords
    X, Y, Z = np.meshgrid(xs - centre[0], ys - centre[1], zs - centre[2], indexing="ij")
    rho = np.hypot(X, Y)
    safe = np.where(rho > 1e-12, rho, 1.0)
    cphi, sphi = X / safe, Y / safe
    # Cylindrical vector components
    E_rho = E_c[..., 0] * cphi + E_c[..., 1] * sphi
    E_phi = -E_c[..., 0] * sphi + E_c[..., 1] * cphi
    E_z = E_c[..., 2]
    phi = np.arctan2(Y, X)

    # Bin in (rho, z) rings and project onto exp(-i m phi)
    h = float(xs[1] - xs[0])
    n_rho = max(8, int(round(0.45 * (xs[-1] - xs[0]) / h)))
    rho_idx = np.clip(np.floor(rho / h).astype(int), 0, n_rho - 1)
    # Sum over phi inside each (rho_bin, z_idx) ring
    tot = float((E_rho**2 + E_phi**2 + E_z**2).sum()) + 1e-30
    weights = {}
    # Evaluate on a clean angular-binned grid in (rho_bin, z_idx) via vectorized bincount
    nz = len(zs)
    n_phi = 32
    phi_idx = np.floor(((phi + PI) / TAU) * n_phi).astype(int) % n_phi
    flat_ring = (rho_idx * nz + np.arange(nz)[None, None, :]) * n_phi + phi_idx
    n_bins = n_rho * nz * n_phi
    counts = np.bincount(flat_ring.ravel(), minlength=n_bins).reshape(n_rho, nz, n_phi)
    safe_cnt = np.where(counts > 0, counts, 1)
    Er_b = np.bincount(flat_ring.ravel(), weights=E_rho.ravel(), minlength=n_bins).reshape(n_rho, nz, n_phi) / safe_cnt
    Ep_b = np.bincount(flat_ring.ravel(), weights=E_phi.ravel(), minlength=n_bins).reshape(n_rho, nz, n_phi) / safe_cnt
    Ez_b = np.bincount(flat_ring.ravel(), weights=E_z.ravel(), minlength=n_bins).reshape(n_rho, nz, n_phi) / safe_cnt
    # Weight each ring by radial count
    ring_w = counts.mean(axis=-1)
    fft_r = np.fft.fft(Er_b, axis=-1) / n_phi
    fft_p = np.fft.fft(Ep_b, axis=-1) / n_phi
    fft_z = np.fft.fft(Ez_b, axis=-1) / n_phi
    power_m = ((np.abs(fft_r) ** 2 + np.abs(fft_p) ** 2 + np.abs(fft_z) ** 2) * ring_w[..., None]).sum(axis=(0, 1))
    norm_p = float(power_m.sum()) + 1e-30
    for m_val in range(-max_m, max_m + 1):
        idx_m = m_val % n_phi
        weights[f"m={m_val:+d}"] = round(float(power_m[idx_m] / norm_p), 4)
    return weights


@dataclass(frozen=True)
class YeeSample:
    """Borrowed, simultaneous Yee fields. Copy any arrays retained past the callback."""
    E: tuple[torch.Tensor, ...]
    B: tuple[torch.Tensor, ...]
    p: tuple[torch.Tensor, ...]
    v: tuple[torch.Tensor, ...]
    Pi: torch.Tensor | None = None  # vertex scalar, distinct from dipole polarisation p


def run_3d_simulation(cfg: Sim3DConfig, record_midplane: bool = False, *,
                      on_sample: Callable[[FieldSnapshot, YeeSample], None] | None = None,
                      on_yee: Callable[[float, YeeSample], None] | None = None,
                      sample_times: Sequence[float] | None = None,
                      history_stride: int = 1, material_pivot: bool = False,
                      initial_pivot: np.ndarray | None = None, step_scale: float = 1.,
                      initial_state: Callable[[Callable, Callable, Callable], dict] | None = None,
                      native_only: bool = False) -> dict[str, object]:
    """Run the 3D experiment. Only the detector history is thinned, never on_sample.

    By default callbacks receive every regular snapshot. Optional sample_times
    select the nearest solver steps for the callbacks only, leaving the time series,
    whole-box detector cadence and equations of motion unchanged. For frequent
    measurements confined to a subvolume, on_yee skips building extra whole-box
    snapshots. As with on_sample, its tensors are borrowed, read-only views.
    With native_only=True, take only those samples and return the energy audit
    and run metadata. No volume history, closure detector or midplanes are built.

    b17_pivot on the config selects Williamson's vacuum equations. The separate
    material_pivot experiment keeps the dipoles and adds the adjoint -grad Pi
    and -div E terms to D_t and Pi_t. This is a proposed extension of the lab.
    initial_pivot supplies explicit vertex data. step_scale refines the clock.
    experiment="supplied" launches initial_state(edges, faces, vertices). Each
    argument samples a function of (X, Y, Z) on its own Yee points. Return D and B
    triples, with optional p and v triples and a vertex scalar Pi.
    """
    if native_only and (on_yee is None or sample_times is None or on_sample is not None or record_midplane):
        raise ValueError("native_only requires on_yee and sample_times without snapshot outputs")
    if not isinstance(history_stride, int) or history_stride < 1:
        raise ValueError("history_stride must be a positive integer")
    t_wall0 = time.perf_counter()
    tdtype = torch.float64 if cfg.dtype == "float64" else torch.float32
    n = cfg.n
    L = cfg.box_length
    h = L / n
    inv_h = 1.0 / h
    dV = h**3

    s = 1.0 if cfg.b17_pivot else cfg.share
    g = cfg.g_coupling()
    has_dipoles = (g > 0.0) and (not cfg.b17_pivot)
    if material_pivot and not has_dipoles:
        raise ValueError("The material pivot experiment needs active dipoles")
    has_pivot = cfg.b17_pivot or material_pivot
    if initial_pivot is not None and not has_pivot:
        raise ValueError("Initial pivot data needs a pivot equation")
    if not 0 < step_scale <= 1:
        raise ValueError("step_scale must be in (0, 1]")
    m = cfg.groups
    w = 1.0 / m

    # Stability time step respecting 3D Yee CFL (0.30 for <1e-3 Verlet energy osc), omega_L, and tau/40 (S12)
    v_max = 1.0 / math.sqrt(s)
    dt_cfl = 0.30 * h / (v_max * math.sqrt(3.0))
    if has_dipoles:
        omega_L = math.sqrt(cfg.omega0**2 + g / s)
        dt = min(dt_cfl, 0.09 / omega_L, cfg.lifetime / 40.0)
    else:
        dt = dt_cfl
    dt *= step_scale

    requested = set()
    if sample_times is not None:
        if (on_sample is None and on_yee is None) or not len(sample_times):
            raise ValueError("sample_times needs a callback and at least one time")
        if any(not 0 <= t <= cfg.periods for t in sample_times):
            raise ValueError("Callback times must be inside the simulation")
        requested = {round(t/dt) for t in sample_times}
        if len(requested) != len(sample_times):
            raise ValueError("Callback times need distinct solver steps")

    # Coordinate arrays: vertices at x_v[i] = -L/2 + i*h, centres at x_c[i] = -L/2 + (i + 0.5)*h
    xv = -0.5 * L + np.arange(n, dtype=np.float64) * h
    xc = xv + 0.5 * h

    # Matched outer conductive absorber (linear, non-renewing outer buffer, S12)
    def build_sigma_3d(ax, ay, az) -> torch.Tensor:
        if cfg.absorber_width <= 0.0:
            return torch.zeros((n, n, n), dtype=tdtype)
        wa = cfg.absorber_width
        lim = 0.5 * L - wa
        dx_a = np.maximum(np.abs(ax) - lim, 0.0) / wa
        dy_a = np.maximum(np.abs(ay) - lim, 0.0) / wa
        dz_a = np.maximum(np.abs(az) - lim, 0.0) / wa
        sig = cfg.absorber_sigma * (dx_a[:, None, None] ** 3 + dy_a[None, :, None] ** 3 + dz_a[None, None, :] ** 3)
        return torch.from_numpy(sig).to(tdtype)

    sig_ex = build_sigma_3d(xc, xv, xv)
    sig_ey = build_sigma_3d(xv, xc, xv)
    sig_ez = build_sigma_3d(xv, xv, xc)
    sig_bx = build_sigma_3d(xv, xc, xc)
    sig_by = build_sigma_3d(xc, xv, xc)
    sig_bz = build_sigma_3d(xc, xc, xv)
    sig_v = build_sigma_3d(xv, xv, xv)

    damp_ex = torch.exp(-sig_ex * dt)
    damp_ey = torch.exp(-sig_ey * dt)
    damp_ez = torch.exp(-sig_ez * dt)
    damp_bx = torch.exp(-sig_bx * dt)
    damp_by = torch.exp(-sig_by * dt)
    damp_bz = torch.exp(-sig_bz * dt)
    damp_v = torch.exp(-sig_v * dt)

    # Interior mask (where absorber conductivity == 0) — renewal & nonlinearity restricted to interior (S12)
    in_ex = sig_ex == 0.0
    in_ey = sig_ey == 0.0
    in_ez = sig_ez == 0.0
    in_bx = sig_bx == 0.0
    in_by = sig_by == 0.0
    in_bz = sig_bz == 0.0
    in_v = sig_v == 0.0
    # Strict interior mask 1 cell inside absorber for divergence check
    in_div = in_v.clone()
    if cfg.absorber_width > 0.0:
        in_div &= in_ex & torch.roll(in_ex, 1, dims=0) & in_ey & torch.roll(in_ey, 1, dims=1) & in_ez & torch.roll(in_ez, 1, dims=2)

    # div B sits at cell centres and reads six faces (the backward and forward face on each axis);
    # all six must be undamped, which the vertex mask above does not guarantee.
    in_divb = (
        in_bx & torch.roll(in_bx, -1, dims=0) & in_by & torch.roll(in_by, -1, dims=1) & in_bz & torch.roll(in_bz, -1, dims=2)
    )

    # Allocate state tensors
    Dx = torch.zeros((n, n, n), dtype=tdtype)
    Dy = torch.zeros((n, n, n), dtype=tdtype)
    Dz = torch.zeros((n, n, n), dtype=tdtype)
    Bx = torch.zeros((n, n, n), dtype=tdtype)
    By = torch.zeros((n, n, n), dtype=tdtype)
    Bz = torch.zeros((n, n, n), dtype=tdtype)
    Pi = torch.zeros((n, n, n), dtype=tdtype)

    px = torch.zeros((m, n, n, n), dtype=tdtype)
    py = torch.zeros((m, n, n, n), dtype=tdtype)
    pz = torch.zeros((m, n, n, n), dtype=tdtype)
    vx = torch.zeros((m, n, n, n), dtype=tdtype)
    vy = torch.zeros((m, n, n, n), dtype=tdtype)
    vz = torch.zeros((m, n, n, n), dtype=tdtype)

    rng = np.random.default_rng(cfg.seed)
    chi0 = (g / (cfg.omega0**2)) if has_dipoles else 0.0
    eps_slow = s + chi0  # = 1.0 in dipole medium s < 1, = 1 + cpl^2 in plan s = 1
    seed_meta: dict[str, object] = {}

    # --- Build initial condition on Yee grid ---
    def _init_edges_from_func(fn):
        # fn(X, Y, Z) -> (Fx, Fy, Fz)
        X, Y, Z = np.meshgrid(xc, xv, xv, indexing="ij")
        fx = fn(X, Y, Z)[0]
        X, Y, Z = np.meshgrid(xv, xc, xv, indexing="ij")
        fy = fn(X, Y, Z)[1]
        X, Y, Z = np.meshgrid(xv, xv, xc, indexing="ij")
        fz = fn(X, Y, Z)[2]
        return torch.from_numpy(fx).to(tdtype), torch.from_numpy(fy).to(tdtype), torch.from_numpy(fz).to(tdtype)

    def _init_faces_from_func(fn):
        X, Y, Z = np.meshgrid(xv, xc, xc, indexing="ij")
        bx = fn(X, Y, Z)[0]
        X, Y, Z = np.meshgrid(xc, xv, xc, indexing="ij")
        by = fn(X, Y, Z)[1]
        X, Y, Z = np.meshgrid(xc, xc, xv, indexing="ij")
        bz = fn(X, Y, Z)[2]
        return torch.from_numpy(bx).to(tdtype), torch.from_numpy(by).to(tdtype), torch.from_numpy(bz).to(tdtype)

    if cfg.experiment == "ranada_knot":
        scale = cfg.pulse_width
        def _e_fn(X, Y, Z):
            E, _ = ranada_torus_knot_field(X, Y, Z, t=0.0, p=2, q=1, scale=scale)
            return E[..., 0], E[..., 1], E[..., 2]
        def _b_fn(X, Y, Z):
            _, B = ranada_torus_knot_field(X, Y, Z, t=0.0, p=2, q=1, scale=scale)
            return B[..., 0], B[..., 1], B[..., 2]
        Ex0, Ey0, Ez0 = _init_edges_from_func(_e_fn)
        Bx0, By0, Bz0 = _init_faces_from_func(_b_fn)
        # Normalise peak |E| to cfg.amplitude
        peak = float(torch.sqrt(Ex0**2 + Ey0**2 + Ez0**2).max()) + 1e-30
        sc = cfg.amplitude / peak
        Ex0, Ey0, Ez0 = Ex0 * sc, Ey0 * sc, Ez0 * sc
        Bx0, By0, Bz0 = Bx0 * sc, By0 * sc, Bz0 * sc
        # Exact Yee discrete projection cleans O(h^2) grid staggering divergence to 1e-15
        Ex0, Ey0, Ez0, rem_e = _yee_helmholtz_project_edges(Ex0, Ey0, Ez0, h)
        Bx, By, Bz, rem_b = _yee_helmholtz_project_faces(Bx0, By0, Bz0, h)
        seed_meta = {"proj_removed_E": round(rem_e, 5), "proj_removed_B": round(rem_b, 5)}
        if cfg.dressed_init and has_dipoles:
            Dx, Dy, Dz = eps_slow * Ex0, eps_slow * Ey0, eps_slow * Ez0
            px[:], py[:], pz[:] = chi0 * Ex0, chi0 * Ey0, chi0 * Ez0
            jdx, jdy, jdz = _yee_curl_B(Bx, By, Bz, inv_h)
            v_sc = chi0 / eps_slow
            vx[:], vy[:], vz[:] = v_sc * jdx, v_sc * jdy, v_sc * jdz
        else:
            Dx, Dy, Dz = s * Ex0, s * Ey0, s * Ez0

    elif cfg.experiment == "test_a_curl":
        # Compact smooth neutral disturbance via discrete Yee curls (Section 5, Test A)
        a_vec = rng.normal(size=3)
        a_vec /= np.linalg.norm(a_vec)
        b_vec = rng.normal(size=3)
        b_vec /= np.linalg.norm(b_vec)
        offset = rng.uniform(-0.12 * L, 0.12 * L, size=3) if cfg.absorber_width > 0 else np.zeros(3)
        d_rad = cfg.pulse_width

        # Vector potential for D on faces -> discrete curl_B lands on edges (EXACT div_E(D) = 0!)
        def _ad_fn(X, Y, Z):
            r2 = (X - offset[0]) ** 2 + (Y - offset[1]) ** 2 + (Z - offset[2]) ** 2
            F = _compact_bump(r2, d_rad)
            return F * a_vec[0], F * a_vec[1], F * a_vec[2]

        # Vector potential for B on edges -> discrete curl_E lands on faces (EXACT div_B(B) = 0!)
        def _ab_fn(X, Y, Z):
            r2 = (X - offset[0]) ** 2 + (Y - offset[1]) ** 2 + (Z - offset[2]) ** 2
            F = _compact_bump(r2, d_rad)
            return F * b_vec[0], F * b_vec[1], F * b_vec[2]

        Adx, Ady, Adz = _init_faces_from_func(_ad_fn)
        Dx0, Dy0, Dz0 = _yee_curl_B(Adx, Ady, Adz, inv_h)
        Abx, Aby, Abz = _init_edges_from_func(_ab_fn)
        Bx0, By0, Bz0 = _yee_curl_E(Abx, Aby, Abz, inv_h)

        # Normalise electric and magnetic energies to equal shares at scale cfg.amplitude
        peak_d = float(torch.sqrt(Dx0**2 + Dy0**2 + Dz0**2).max()) + 1e-30
        Ex0, Ey0, Ez0 = (cfg.amplitude / peak_d) * Dx0, (cfg.amplitude / peak_d) * Dy0, (cfg.amplitude / peak_d) * Dz0
        u_e_raw = float((eps_slow * (Ex0**2 + Ey0**2 + Ez0**2)).sum())
        u_b_raw = float((Bx0**2 + By0**2 + Bz0**2).sum()) + 1e-30
        b_sc = math.sqrt(u_e_raw / u_b_raw)
        Bx, By, Bz = Bx0 * b_sc, By0 * b_sc, Bz0 * b_sc
        if cfg.dressed_init and has_dipoles:
            Dx, Dy, Dz = eps_slow * Ex0, eps_slow * Ey0, eps_slow * Ez0
            px[:], py[:], pz[:] = chi0 * Ex0, chi0 * Ey0, chi0 * Ez0
        else:
            Dx, Dy, Dz = s * Ex0, s * Ey0, s * Ez0
        seed_meta = {"a_hat": a_vec.tolist(), "b_hat": b_vec.tolist(), "offset": offset.tolist()}

    elif cfg.experiment == "test_a2_collision":
        # B16 §7 & B17 Fig. 2: two head-on colliding circularly polarised photon packets along +/- z!
        # Packet 1 at z = -z_sep moving +z; Packet 2 at z = +z_sep moving -z.
        # Ideal equal plane waves give a twisted standing wave. Finite projected packets
        # can still carry local energy flux through the overlap.
        w_perp = cfg.pulse_width
        w_z = 0.55 * cfg.pulse_width
        interior = 0.5 * L - cfg.absorber_width
        z_sep = 0.35 * interior if cfg.packet_distance is None else cfg.packet_distance
        if not 0 < z_sep < interior or cfg.packet not in ("both", "forward", "backward"):
            raise ValueError("A2 needs a valid packet selection and centres inside the absorber onset")
        if not math.isfinite(cfg.packet_phase_deg):
            raise ValueError("The carrier phase needs to be finite")
        k0 = TAU * math.sqrt(eps_slow)
        h2 = +1.0 if cfg.same_helicity else -1.0  # helicity sign of packet 2

        def _packet_fields(X, Y, Z):
            # Packet 1 (+z, right-circular): Ex = cos(k(z+z_sep)), Ey = sin(k(z+z_sep)); Bx = -n Ey, By = +n Ex
            n_idx = math.sqrt(eps_slow)
            r2 = X * X + Y * Y
            e1 = np.exp(-r2 / (2.0 * w_perp * w_perp) - (Z + z_sep) ** 2 / (2.0 * w_z * w_z))
            if cfg.packet == "backward":
                e1.fill(0)
            ph1 = k0 * (Z + z_sep)
            Ex1, Ey1 = e1 * np.cos(ph1), e1 * np.sin(ph1)
            Bx1, By1 = -n_idx * Ey1, n_idx * Ex1

            # Packet 2 (-z): for same helicity (+1), B = (-z_hat) x E * n => Bx = +n Ey, By = -n Ex,
            # and circular rotation about -z_hat means Ey2 = -h2 * sin(k(-z + z_sep))!
            e2 = np.exp(-r2 / (2.0 * w_perp * w_perp) - (Z - z_sep) ** 2 / (2.0 * w_z * w_z))
            if cfg.packet == "forward":
                e2.fill(0)
            ph2 = k0 * (-Z + z_sep) + math.radians(cfg.packet_phase_deg)
            Ex2, Ey2 = e2 * np.cos(ph2), -h2 * e2 * np.sin(ph2)
            Bx2, By2 = n_idx * Ey2, -n_idx * Ex2

            zero = np.zeros_like(X)
            return (
                cfg.amplitude * (Ex1 + Ex2), cfg.amplitude * (Ey1 + Ey2), zero,
                cfg.amplitude * (Bx1 + Bx2), cfg.amplitude * (By1 + By2), zero,
            )

        Ex0, Ey0, Ez0 = _init_edges_from_func(lambda X, Y, Z: _packet_fields(X, Y, Z)[:3])
        Bx0, By0, Bz0 = _init_faces_from_func(lambda X, Y, Z: _packet_fields(X, Y, Z)[3:])
        # Exact discrete Helmholtz projection to enforce div D = div B = 0
        Ex0, Ey0, Ez0, rem_e = _yee_helmholtz_project_edges(Ex0, Ey0, Ez0, h)
        Bx, By, Bz, rem_b = _yee_helmholtz_project_faces(Bx0, By0, Bz0, h)
        seed_meta = {
            "same_helicity": cfg.same_helicity,
            "z_sep": round(z_sep, 4),
            "proj_removed_E": round(rem_e, 4),
            "proj_removed_B": round(rem_b, 4),
        }
        if cfg.dressed_init and has_dipoles:
            Dx, Dy, Dz = eps_slow * Ex0, eps_slow * Ey0, eps_slow * Ez0
            px[:], py[:], pz[:] = chi0 * Ex0, chi0 * Ey0, chi0 * Ez0
            jdx, jdy, jdz = _yee_curl_B(Bx, By, Bz, inv_h)
            v_sc = chi0 / eps_slow
            vx[:], vy[:], vz[:] = v_sc * jdx, v_sc * jdy, v_sc * jdz
        else:
            Dx, Dy, Dz = s * Ex0, s * Ey0, s * Ez0

    elif cfg.experiment == "test_b_torus":
        # Supplied double loop (Section 3, 5, R11, S1, S9) or 1-turn ring negative control
        curve = build_torus_curve(
            beta=cfg.torus_beta, wavelength=1.0, sigma=cfg.torus_sigma, eta=cfg.torus_eta,
            n=600, uniform_arclength=True,
        )
        E_crv, B_crv = seed_frame_fields(curve, k=cfg.torus_k, E0=cfg.amplitude)
        inv = ribbon_invariants(curve, E_crv / cfg.amplitude)
        w_tube = cfg.torus_width_ratio * curve.tube_radius

        if cfg.single_ring_control:
            # 1-turn ring negative control: major circle of radius A = 1/(2*pi) with 1 cycle around phi
            n_c = 400
            ang = np.linspace(0.0, TAU, n_c, endpoint=False)
            A_ring = 1.0 / TAU
            C_pts = np.stack([A_ring * np.cos(ang), A_ring * np.sin(ang), np.zeros(n_c)], axis=1)
            t_c = np.stack([-np.sin(ang), np.cos(ang), np.zeros(n_c)], axis=1)
            r_c = np.stack([np.cos(ang), np.sin(ang), np.zeros(n_c)], axis=1)
            z_c = np.broadcast_to(np.array([0.0, 0.0, 1.0]), r_c.shape)
            E_c_pts = cfg.amplitude * (r_c * np.cos(ang)[:, None] + z_c * np.sin(ang)[:, None])
            B_c_pts = np.cross(t_c, E_c_pts)
        else:
            C_pts = curve.X
            E_c_pts = E_crv
            B_c_pts = B_crv

        # Vectorised nearest-point projection from cell centres to curve points
        Xg, Yg, Zg = np.meshgrid(xc, xc, xc, indexing="ij")
        pts = np.stack([Xg, Yg, Zg], axis=-1).reshape(-1, 3)
        C_sub = C_pts[::2]
        E_sub = E_c_pts[::2]
        B_sub = B_c_pts[::2]
        near = np.empty(len(pts), dtype=np.int32)
        dist2 = np.empty(len(pts), dtype=np.float64)
        c_norm2 = (C_sub**2).sum(axis=1)[None, :]
        chunk = 32768
        for a0 in range(0, len(pts), chunk):
            Q = pts[a0 : a0 + chunk]
            d2 = (Q**2).sum(axis=1)[:, None] + c_norm2 - 2.0 * (Q @ C_sub.T)
            j_min = np.argmin(d2, axis=1)
            near[a0 : a0 + chunk] = j_min
            dist2[a0 : a0 + chunk] = np.maximum(d2[np.arange(len(Q)), j_min], 0.0)
        env = np.exp(-dist2 / (2.0 * w_tube * w_tube)).reshape(n, n, n, 1)
        E_raw = E_sub[near].reshape(n, n, n, 3) * env
        B_raw = B_sub[near].reshape(n, n, n, 3) * env * math.sqrt(eps_slow)

        Ex0 = torch.from_numpy(E_raw[..., 0]).to(tdtype)
        Ey0 = torch.from_numpy(E_raw[..., 1]).to(tdtype)
        Ez0 = torch.from_numpy(E_raw[..., 2]).to(tdtype)
        Bx0 = torch.from_numpy(B_raw[..., 0]).to(tdtype)
        By0 = torch.from_numpy(B_raw[..., 1]).to(tdtype)
        Bz0 = torch.from_numpy(B_raw[..., 2]).to(tdtype)

        Ex0, Ey0, Ez0, rem_e = _yee_helmholtz_project_edges(Ex0, Ey0, Ez0, h)
        Bx, By, Bz, rem_b = _yee_helmholtz_project_faces(Bx0, By0, Bz0, h)
        # Re-scale peak |E| back to cfg.amplitude after projection so nonlinearity scale Ps is consistent
        peak_e = float(torch.sqrt(Ex0**2 + Ey0**2 + Ez0**2).max()) + 1e-30
        sc_p = cfg.amplitude / peak_e
        Ex0, Ey0, Ez0 = Ex0 * sc_p, Ey0 * sc_p, Ez0 * sc_p
        Bx, By, Bz = Bx * sc_p, By * sc_p, Bz * sc_p

        if cfg.dressed_init and has_dipoles:
            Dx, Dy, Dz = eps_slow * Ex0, eps_slow * Ey0, eps_slow * Ez0
            px[:], py[:], pz[:] = chi0 * Ex0, chi0 * Ey0, chi0 * Ez0
            jdx, jdy, jdz = _yee_curl_B(Bx, By, Bz, inv_h)
            v_sc = chi0 / eps_slow
            vx[:], vy[:], vz[:] = v_sc * jdx, v_sc * jdy, v_sc * jdz
        else:
            Dx, Dy, Dz = s * Ex0, s * Ey0, s * Ez0

        seed_meta = {
            "torus_k": cfg.torus_k,
            "single_ring": cfg.single_ring_control,
            # The one-turn control seeds a planar ring, not the torus curve, so the torus invariants don't apply.
            "ribbon_Lk": None if cfg.single_ring_control else round(inv["Lk"], 3),
            "ribbon_Tw": None if cfg.single_ring_control else round(inv["Tw"], 3),
            "ribbon_Wr": None if cfg.single_ring_control else round(inv["Wr"], 3),
            "w_tube": round(w_tube, 4),
            "proj_removed_E": round(rem_e, 4),
            "proj_removed_B": round(rem_b, 4),
        }
        seed_tube_width = w_tube

    elif cfg.experiment == "b17_pivot":
        # Linear 2015 Williamson B17 vacuum comparison: seeded scalar Pi + transverse ring (S8)
        Xv, Yv, Zv = np.meshgrid(xv, xv, xv, indexing="ij")
        r2 = Xv**2 + Yv**2 + Zv**2
        Pi = torch.from_numpy(cfg.amplitude * np.exp(-r2 / (2.0 * cfg.pulse_width**2))).to(tdtype)
        # Also add a mild Rañada transverse field so both sectors are present and verifiable
        scale = cfg.pulse_width * 1.2
        Ex0, Ey0, Ez0 = _init_edges_from_func(lambda X, Y, Z: tuple(ranada_torus_knot_field(X, Y, Z, 0.0, 2, 1, scale)[0][..., c] for c in range(3)))
        Bx0, By0, Bz0 = _init_faces_from_func(lambda X, Y, Z: tuple(ranada_torus_knot_field(X, Y, Z, 0.0, 2, 1, scale)[1][..., c] for c in range(3)))
        # Project the sampled transverse fields onto the discretely divergence-free subspace, as the Rañada
        # benchmark does. Pi's longitudinal field is generated later by the pivot, so it is not removed here.
        Ex0, Ey0, Ez0, rem_e = _yee_helmholtz_project_edges(Ex0, Ey0, Ez0, h)
        Bx0, By0, Bz0, rem_b = _yee_helmholtz_project_faces(Bx0, By0, Bz0, h)
        peak = float(torch.sqrt(Ex0**2 + Ey0**2 + Ez0**2).max()) + 1e-30
        sc = 0.5 * cfg.amplitude / peak
        Dx, Dy, Dz = Ex0 * sc, Ey0 * sc, Ez0 * sc
        Bx, By, Bz = Bx0 * sc, By0 * sc, Bz0 * sc
        seed_meta = {"b17_seeded_Pi": True, "proj_removed_E": round(rem_e, 4), "proj_removed_B": round(rem_b, 4)}
    elif cfg.experiment == "supplied":
        if initial_state is None:
            raise ValueError("The supplied experiment needs an initial_state")
        def _vertices(fn):
            return torch.from_numpy(np.array(fn(*np.meshgrid(xv, xv, xv, indexing="ij")), dtype=np.float64)).to(tdtype)
        state = initial_state(_init_edges_from_func, _init_faces_from_func, _vertices)
        Dx, Dy, Dz = state["D"]
        Bx, By, Bz = state["B"]
        if has_dipoles and "p" in state:
            for target, value in zip((px, py, pz, vx, vy, vz), (*state["p"], *state["v"])):
                target[:] = value
        if "Pi" in state and has_pivot:
            Pi = state["Pi"]
        seed_meta = {"supplied_state": True}
    else:
        raise ValueError(f"Unknown experiment: {cfg.experiment}")
    if initial_state is not None and cfg.experiment != "supplied":
        raise ValueError("initial_state needs experiment='supplied'")

    if initial_pivot is not None:
        if initial_pivot.shape != (n, n, n) or not np.isfinite(initial_pivot).all():
            raise ValueError("Expected a finite 3D scalar on the vertex grid")
        Pi = torch.tensor(initial_pivot, dtype=tdtype)
        seed_meta["supplied_pivot"] = True

    # Optional symmetry controls (Section 5: field reversal and mirror image)
    if cfg.field_flip:
        Dx, Dy, Dz = -Dx, -Dy, -Dz
        Bx, By, Bz = -Bx, -By, -Bz
        px, py, pz = -px, -py, -pz
        vx, vy, vz = -vx, -vy, -vz
        Pi = -Pi
    if cfg.mirror_flip:
        # Exact Yee-staggered mirror across z = 0 preserving div(D) = div(B) = 0 to machine precision:
        # z-vertex quantities (Dx, Dy, px, py, vx, vy, Bz) map k' -> (N - k') % N = roll(flip(z), 1, z);
        # z-half-cell quantities (Dz, pz, vz, Bx, By) map k' -> N - 1 - k' = flip(z).
        Dx = torch.roll(torch.flip(Dx, dims=(2,)), 1, dims=2)
        Dy = torch.roll(torch.flip(Dy, dims=(2,)), 1, dims=2)
        Dz = -torch.flip(Dz, dims=(2,))
        Bx = -torch.flip(Bx, dims=(2,))
        By = -torch.flip(By, dims=(2,))
        Bz = torch.roll(torch.flip(Bz, dims=(2,)), 1, dims=2)
        Pi = torch.roll(torch.flip(Pi, dims=(2,)), 1, dims=2)
        px = torch.roll(torch.flip(px, dims=(3,)), 1, dims=3)
        py = torch.roll(torch.flip(py, dims=(3,)), 1, dims=3)
        pz = -torch.flip(pz, dims=(3,))
        vx = torch.roll(torch.flip(vx, dims=(3,)), 1, dims=3)
        vy = torch.roll(torch.flip(vy, dims=(3,)), 1, dims=3)
        vz = -torch.flip(vz, dims=(3,))

    # Per-cell staggered dipole clocks (S12: avoids global step-splitting & Floquet resonance)
    if cfg.detune_spread > 0.0:
        lt_np = cfg.lifetime * (1.0 + rng.uniform(-cfg.detune_spread, cfg.detune_spread, size=(m, n, n, n)))
        age_np = rng.uniform(0.0, lt_np)
    else:
        lt_np = np.full((m, n, n, n), cfg.lifetime)
        age_np = (np.arange(m)[:, None, None, None] / m) * lt_np
    # The x and y components share one clock per cell and z has its own copy, so that a mirror run can reflect
    # each with its own Yee map and renew exactly where the reflected original would.
    lt_z_np, age_z_np = lt_np.copy(), age_np.copy()
    if cfg.mirror_flip:
        lt_np = np.roll(np.flip(lt_np, axis=3), 1, axis=3).copy()     # z-vertex map of x and y components
        age_np = np.roll(np.flip(age_np, axis=3), 1, axis=3).copy()
        lt_z_np = np.flip(lt_z_np, axis=3).copy()                     # z-half-cell map of z components
        age_z_np = np.flip(age_z_np, axis=3).copy()
    lifetimes = torch.from_numpy(lt_np).to(tdtype)
    ages = torch.from_numpy(age_np).to(tdtype)
    lifetimes_z = torch.from_numpy(lt_z_np).to(tdtype)
    ages_z = torch.from_numpy(age_z_np).to(tdtype)

    def get_E():
        if has_dipoles:
            return (Dx - w * px.sum(dim=0)) / s, (Dy - w * py.sum(dim=0)) / s, (Dz - w * pz.sum(dim=0)) / s
        return Dx / s, Dy / s, Dz / s

    def energy_breakdown() -> dict[str, float]:
        Ex, Ey, Ez = get_E()
        u_e_all = 0.5 * s * float((Ex * Ex + Ey * Ey + Ez * Ez).sum()) * dV
        u_b_all = 0.5 * float((Bx * Bx + By * By + Bz * Bz).sum()) * dV
        u_pi_all = 0.5 * float((Pi * Pi).sum()) * dV if has_pivot else 0.0
        u_e_in = 0.5 * s * float(((Ex * Ex)[in_ex].sum() + (Ey * Ey)[in_ey].sum() + (Ez * Ez)[in_ez].sum())) * dV
        u_b_in = 0.5 * float(((Bx * Bx)[in_bx].sum() + (By * By)[in_by].sum() + (Bz * Bz)[in_bz].sum())) * dV
        u_pi_in = 0.5 * float((Pi * Pi)[in_v].sum()) * dV if has_pivot else 0.0

        u_dip = 0.0
        u_dark = 0.0
        u_dip_in = 0.0
        u_dark_in = 0.0
        if has_dipoles:
            v2_sum = float((vx * vx + vy * vy + vz * vz).sum())
            if cfg.zeta == 0.0:
                p2_sum = float((px * px + py * py + pz * pz).sum())
                u_dip = (w / (2.0 * g)) * (v2_sum + cfg.omega0**2 * p2_sum) * dV
            else:
                # Batched isotropic |p_j|^2 inside interior, quadratic in linear absorber (exact match to variational EOM!)
                p2x, p2y, p2z = _edge_p2_components(px, py, pz)
                vx_pot = torch.where(in_ex, _potential_V_1d(p2x, cfg.omega0, g, cfg.zeta, cfg.Ps), (cfg.omega0**2 / (2.0 * g)) * p2x)
                vy_pot = torch.where(in_ey, _potential_V_1d(p2y, cfg.omega0, g, cfg.zeta, cfg.Ps), (cfg.omega0**2 / (2.0 * g)) * p2y)
                vz_pot = torch.where(in_ez, _potential_V_1d(p2z, cfg.omega0, g, cfg.zeta, cfg.Ps), (cfg.omega0**2 / (2.0 * g)) * p2z)
                V_acc = float((vx_pot + vy_pot + vz_pot).sum()) / 3.0
                u_dip = (w * v2_sum / (2.0 * g) + w * V_acc) * dV

            # Dark inter-group modes (p_j - P_bar, v_j - V_bar)
            Pbx, Pby, Pbz = w * px.sum(dim=0), w * py.sum(dim=0), w * pz.sum(dim=0)
            Vbx, Vby, Vbz = w * vx.sum(dim=0), w * vy.sum(dim=0), w * vz.sum(dim=0)
            dp2 = float(((px - Pbx) ** 2 + (py - Pby) ** 2 + (pz - Pbz) ** 2).sum())
            dv2 = float(((vx - Vbx) ** 2 + (vy - Vby) ** 2 + (vz - Vbz) ** 2).sum())
            u_dark = (w / (2.0 * g)) * (dv2 + cfg.omega0**2 * dp2) * dV

            # The same, outside the absorber only: each component on its own edge, kinetic plus potential.
            ins = (in_ex, in_ey, in_ez)
            if cfg.zeta == 0.0:
                pots = [(cfg.omega0**2 / (2.0 * g)) * q * q for q in (px, py, pz)]
            else:
                pots = [vx_pot, vy_pot, vz_pot]
            kin = [(1.0 / (2.0 * g)) * u * u for u in (vx, vy, vz)]
            u_dip_in = w * dV * sum(float(k[:, m_].sum()) for k, m_ in zip(kin, ins))
            if cfg.zeta == 0.0:
                u_dip_in += w * dV * sum(float(p_[:, m_].sum()) for p_, m_ in zip(pots, ins))
            else:  # the isotropic potential is already summed over groups per edge
                u_dip_in += w * dV * sum(float(p_[:, m_].sum()) for p_, m_ in zip(pots, ins)) / 3.0
            dark_parts = [
                (q - qb) ** 2 * cfg.omega0**2 + (u - ub) ** 2
                for q, qb, u, ub in ((px, Pbx, vx, Vbx), (py, Pby, vy, Vby), (pz, Pbz, vz, Vbz))
            ]
            u_dark_in = (w / (2.0 * g)) * dV * sum(float(d[:, m_].sum()) for d, m_ in zip(dark_parts, ins))

        return {
            "U_total": u_e_all + u_b_all + u_pi_all + u_dip,
            "U_em": u_e_all + u_b_all,
            "U_pi": u_pi_all,
            "U_dip": u_dip,
            "U_dark": u_dark,
            "U_interior": u_e_in + u_b_in + u_pi_in + u_dip_in,
            # Propagating interior energy: interior total less the interior dark modes, both over the same region.
            "U_prop": u_e_in + u_b_in + u_pi_in + u_dip_in - u_dark_in,
        }

    if not native_only:
        in_c = _edges_to_centres(in_ex.to(tdtype), in_ey.to(tdtype), in_ez.to(tdtype)).cpu().numpy().mean(axis=-1) > 0.99
        _Rvec_c = np.stack(np.meshgrid(xc, xc, xc, indexing="ij"), axis=-1)

    def observe(t_now, E, snap=None):
        native = YeeSample(E, (Bx, By, Bz), (px, py, pz), (vx, vy, vz), Pi if has_pivot else None)
        if on_yee is not None:
            on_yee(t_now, native)
        if on_sample is not None:
            on_sample(snap, native)

    def capture_requested(t_now, step):
        if on_sample is None:
            observe(t_now, get_E())
        else:
            capture_snapshot(t_now, step)

    def capture_snapshot(t_now: float, step: int) -> tuple[FieldSnapshot, np.ndarray, dict[str, float]]:
        Ex, Ey, Ez = get_E()
        Ec = _edges_to_centres(Ex, Ey, Ez).cpu().numpy()
        Bc = _faces_to_centres(Bx, By, Bz).cpu().numpy()
        Dc = _edges_to_centres(Dx, Dy, Dz).cpu().numpy()
        if has_dipoles:
            Pbx, Pby, Pbz = w * px.sum(dim=0), w * py.sum(dim=0), w * pz.sum(dim=0)
            Pc = _edges_to_centres(Pbx, Pby, Pbz).cpu().numpy()
            Vbx, Vby, Vbz = w * vx.sum(dim=0), w * vy.sum(dim=0), w * vz.sum(dim=0)
            vc_bar = _edges_to_centres(Vbx, Vby, Vbz).cpu().numpy()
            # Local per-cell dipole and dark energy density on cell centres
            u_dip_c = np.zeros((n, n, n), dtype=np.float64)
            u_dark_c = np.zeros((n, n, n), dtype=np.float64)
            for j in range(m):
                pjc = _edges_to_centres(px[j], py[j], pz[j]).cpu().numpy()
                vjc = _edges_to_centres(vx[j], vy[j], vz[j]).cpu().numpy()
                p2 = (pjc**2).sum(axis=-1)
                v2 = (vjc**2).sum(axis=-1)
                if cfg.zeta == 0.0:
                    Vj = (cfg.omega0**2 / (2.0 * g)) * p2
                else:
                    ps2 = cfg.Ps * cfg.Ps
                    Vj = (cfg.omega0**2 / (2.0 * g)) * ((1.0 - cfg.zeta) * p2 + cfg.zeta * ps2 * np.log1p(p2 / ps2))
                u_dip_c += w * (v2 / (2.0 * g) + Vj)
                dp2 = ((pjc - Pc) ** 2).sum(axis=-1)
                dv2 = ((vjc - vc_bar) ** 2).sum(axis=-1)
                u_dark_c += w * (dv2 / (2.0 * g) + (cfg.omega0**2 / (2.0 * g)) * dp2)
        else:
            Pc = np.zeros_like(Ec)
            u_dip_c = np.zeros((n, n, n), dtype=np.float64)
            u_dark_c = np.zeros((n, n, n), dtype=np.float64)

        u_em_c = 0.5 * (s * (Ec**2).sum(axis=-1) + (Bc**2).sum(axis=-1))
        if has_pivot:
            Pic = 0.125 * (
                Pi + torch.roll(Pi, -1, dims=0) + torch.roll(Pi, -1, dims=1) + torch.roll(Pi, -1, dims=2)
                + torch.roll(Pi, (-1, -1), dims=(0, 1)) + torch.roll(Pi, (-1, -1), dims=(0, 2))
                + torch.roll(Pi, (-1, -1), dims=(1, 2)) + torch.roll(Pi, (-1, -1, -1), dims=(0, 1, 2))
            ).cpu().numpy()
            u_em_c = u_em_c + 0.5 * Pic * Pic
            S_c = np.cross(Ec, Bc) + Pic[..., None] * Ec
        else:
            S_c = np.cross(Ec, Bc)

        u_tot_c = u_em_c + u_dip_c
        # Mask absorber region out of detector scoring
        u_tot_in = u_tot_c * in_c
        u_em_in = u_em_c * in_c
        u_dark_in = u_dark_c * in_c
        S_in = S_c * in_c[..., None]

        # Exact interior divergence residuals & Lorentz-invariant E . B max (for Test A2!)
        divD = _yee_div_E(Dx, Dy, Dz, inv_h)
        divB = _yee_div_B(Bx, By, Bz, inv_h)
        d_norm = math.sqrt(float((Dx * Dx + Dy * Dy + Dz * Dz).sum())) + 1e-30
        b_norm = math.sqrt(float((Bx * Bx + By * By + Bz * Bz).sum())) + 1e-30
        divD_rel = math.sqrt(float((divD[in_div] ** 2).sum())) / d_norm
        divB_rel = math.sqrt(float((divB[in_divb] ** 2).sum())) / b_norm

        # Angular momentum: bare J_EM^(s), Minkowski J_Mink, and J_rot
        Jz_bare = float(np.cross(_Rvec_c, s * np.cross(Ec, Bc))[..., 2][in_c].sum() * dV)
        Jz_mink = float(np.cross(_Rvec_c, np.cross(Dc, Bc))[..., 2][in_c].sum() * dV)
        # Peak |E . B| and volume-integrated Lorentz pseudoscalar int(E . B) dV (for Test A2!)
        eb_field = (Ec * Bc).sum(axis=-1)
        eb_dot = float(np.abs(eb_field)[in_c].max())
        int_eb = float(eb_field[in_c].sum() * dV)

        snap = FieldSnapshot(
            t=t_now, E=Ec * in_c[..., None], B=Bc * in_c[..., None],
            u_em=u_em_in, u_total=u_tot_in, u_dark=u_dark_in, S=S_in, P=Pc * in_c[..., None],
        )
        if (on_sample is not None or on_yee is not None) and (sample_times is None or step in requested):
            observe(t_now, (Ex, Ey, Ez), snap)
        mid_xy = u_tot_in[:, :, n // 2].astype(np.float32)
        mid_xz = u_tot_in[:, n // 2, :].astype(np.float32)
        extra = {
            "divD_rel": divD_rel,
            "divB_rel": divB_rel,
            "Jz_bare": Jz_bare,
            "Jz_mink": Jz_mink,
            "max_abs_EdotB": eb_dot,
            "int_EdotB": int_eb,
        }
        return snap, (mid_xy, mid_xz), extra

    eb0 = energy_breakdown()
    U0 = eb0["U_total"]
    n_steps = max(1, int(round(cfg.periods / dt)))
    snap_interval = max(1, n_steps // max(1, cfg.n_snapshots - 1))
    # Even short recordings need five samples for the whole-box detector.
    history_stride = min(history_stride, max(1, n_steps // (4*snap_interval)))
    # Renewal timing stride respecting S12's tau/40 resolution while avoiding redundant per-step scans
    renew_stride = max(1, int(math.floor((cfg.lifetime / 40.0) / dt))) if (has_dipoles and cfg.rule != "none") else 1

    snapshots: list[FieldSnapshot] = []
    midplanes_xy: list[list[list[float]]] = []
    midplanes_xz: list[list[list[float]]] = []
    time_series: list[dict[str, float]] = []

    if not native_only:
        snap0, (mid_xy0, mid_xz0), ex0 = capture_snapshot(0.0, 0)
        snapshots.append(snap0)
        if record_midplane:
            midplanes_xy.append(np.round(mid_xy0, 4).tolist())
            midplanes_xz.append(np.round(mid_xz0, 4).tolist())
        time_series.append({"t": 0.0, **{k: v / max(U0, 1e-30) for k, v in eb0.items()}, **ex0})
    elif 0 in requested:
        capture_requested(0., 0)

    W_renew_pos = 0.0
    W_renew_neg = 0.0
    W_kick = 0.0
    Q_loss = 0.0
    U_absorbed = 0.0
    kick_done = False
    t = 0.0

    use_gpu = gpu_available(cfg.dtype)
    if use_gpu:
        from sim.williamson_fleming.gpu_solver3d import Solver3DGPU
        gpu = Solver3DGPU(
            cfg, dt, h, s, g, has_dipoles, has_pivot,
            Dx, Dy, Dz, Bx, By, Bz, Pi, px, py, pz, vx, vy, vz,
            damp_ex, damp_ey, damp_ez, damp_bx, damp_by, damp_bz, damp_v,
            in_ex, in_ey, in_ez, ages, lifetimes, ages_z, lifetimes_z,
        )

        def _sync_from_gpu():
            nonlocal Dx, Dy, Dz, Bx, By, Bz, Pi, px, py, pz, vx, vy, vz
            st = gpu.download_state()
            Dx, Dy, Dz = st["Dx"], st["Dy"], st["Dz"]
            Bx, By, Bz = st["Bx"], st["By"], st["Bz"]
            if has_pivot:
                Pi = st["Pi"]
            if has_dipoles:
                px, py, pz = st["px"], st["py"], st["pz"]
                vx, vy, vz = st["vx"], st["vy"], st["vz"]

        for step in range(1, n_steps + 1):
            gpu.step_physics()
            t += dt

            if (not kick_done) and (cfg.kick_time is not None) and (t >= cfg.kick_time):
                kick_done = True
                _sync_from_gpu()
                eb_pre = energy_breakdown()
                k_pos = np.array([0.16, 0.0, 0.0])
                k_rad = 0.14
                Akx, Aky, Akz = _init_edges_from_func(
                    lambda X, Y, Z: (
                        np.zeros_like(X),
                        np.zeros_like(X),
                        _compact_bump((X - k_pos[0]) ** 2 + (Y - k_pos[1]) ** 2 + (Z - k_pos[2]) ** 2, k_rad),
                    )
                )
                dBx, dBy, dBz = _yee_curl_E(Akx, Aky, Akz, inv_h)
                e_kick_raw = 0.5 * float((dBx**2 + dBy**2 + dBz**2).sum()) * dV + 1e-30
                sc_k = math.sqrt(cfg.kick_fraction * eb_pre["U_total"] / e_kick_raw)
                Bx = Bx + sc_k * dBx
                By = By + sc_k * dBy
                Bz = Bz + sc_k * dBz
                W_kick += energy_breakdown()["U_total"] - eb_pre["U_total"]
                gpu.upload_B(Bx, By, Bz)

            check_renew = (step % renew_stride == 0) or (step == n_steps)
            dU = gpu.step_renew(check_renew=check_renew)
            if dU != 0.0:
                if dU >= 0.0:
                    W_renew_pos += dU
                else:
                    W_renew_neg += dU

            if not native_only and (step % snap_interval == 0 or step == n_steps):
                _sync_from_gpu()
                eb_now = energy_breakdown()
                snap_now, (mid_xy_now, mid_xz_now), ex_now = capture_snapshot(t, step)
                if step == n_steps or (step // snap_interval) % history_stride == 0:
                    snapshots.append(snap_now)
                if record_midplane:
                    midplanes_xy.append(np.round(mid_xy_now, 4).tolist())
                    midplanes_xz.append(np.round(mid_xz_now, 4).tolist())
                time_series.append({"t": round(t, 4), **{k: v / max(U0, 1e-30) for k, v in eb_now.items()}, **ex_now})
            elif step in requested:
                _sync_from_gpu()
                capture_requested(t, step)
            elif native_only and step == n_steps:
                _sync_from_gpu()  # The audit still needs the final state.

        U_absorbed, Q_loss = gpu.read_totals()
    else:
        om_ex = 1.0 - damp_ex * damp_ex
        om_ey = 1.0 - damp_ey * damp_ey
        om_ez = 1.0 - damp_ez * damp_ez
        om_bx = 1.0 - damp_bx * damp_bx
        om_by = 1.0 - damp_by * damp_by
        om_bz = 1.0 - damp_bz * damp_bz
        om_v = 1.0 - damp_v * damp_v
        for step in range(1, n_steps + 1):
            # 1. Half-step B (and Pi if B17)
            Ex, Ey, Ez = get_E()
            cEx, cEy, cEz = _yee_curl_E(Ex, Ey, Ez, inv_h)
            Bx = Bx - 0.5 * dt * cEx
            By = By - 0.5 * dt * cEy
            Bz = Bz - 0.5 * dt * cEz
            if has_pivot:
                Pi = Pi - 0.5 * dt * _yee_div_E(Ex, Ey, Ez, inv_h)

            # Half-step v (in interior)
            if has_dipoles:
                if cfg.gamma > 0.0:
                    Q_loss += float(0.5 * dt * (w * cfg.gamma / g) * (vx * vx + vy * vy + vz * vz).sum() * dV)
                if cfg.zeta == 0.0:
                    vx = vx + 0.5 * dt * (g * Ex - cfg.gamma * vx - (cfg.omega0**2) * px)
                    vy = vy + 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2) * py)
                    vz = vz + 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2) * pz)
                else:
                    # Batched exact variational gradient of V_tot = (1/3) sum [V(p2x)+V(p2y)+V(p2z)] across all m groups
                    p2x, p2y, p2z = _edge_p2_components(px, py, pz)
                    Fx = torch.where(in_ex, _softening_F_1d(p2x, cfg.zeta, cfg.Ps), torch.ones_like(p2x))
                    Fy = torch.where(in_ey, _softening_F_1d(p2y, cfg.zeta, cfg.Ps), torch.ones_like(p2y))
                    Fz = torch.where(in_ez, _softening_F_1d(p2z, cfg.zeta, cfg.Ps), torch.ones_like(p2z))
                    Fvx, Fvy, Fvz = _edge_mix_avg(Fx, Fy, Fz)
                    vx = vx + 0.5 * dt * (g * Ex - cfg.gamma * vx - (cfg.omega0**2 / 3.0) * Fvx * px)
                    vy = vy + 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2 / 3.0) * Fvy * py)
                    vz = vz + 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2 / 3.0) * Fvz * pz)

            # 2. Full-step D and p
            cBx, cBy, cBz = _yee_curl_B(Bx, By, Bz, inv_h)
            if has_pivot:
                gPx, gPy, gPz = _yee_grad_vertex(Pi, inv_h)
                Dx = Dx + dt * (cBx - gPx)
                Dy = Dy + dt * (cBy - gPy)
                Dz = Dz + dt * (cBz - gPz)
            else:
                Dx = Dx + dt * cBx
                Dy = Dy + dt * cBy
                Dz = Dz + dt * cBz

            if has_dipoles:
                px = px + dt * vx
                py = py + dt * vy
                pz = pz + dt * vz

            # 3. Second half-step B, Pi, v
            Ex, Ey, Ez = get_E()
            cEx, cEy, cEz = _yee_curl_E(Ex, Ey, Ez, inv_h)
            Bx = Bx - 0.5 * dt * cEx
            By = By - 0.5 * dt * cEy
            Bz = Bz - 0.5 * dt * cEz
            if has_pivot:
                Pi = Pi - 0.5 * dt * _yee_div_E(Ex, Ey, Ez, inv_h)

            if has_dipoles:
                if cfg.gamma > 0.0:
                    Q_loss += float(0.5 * dt * (w * cfg.gamma / g) * (vx * vx + vy * vy + vz * vz).sum() * dV)
                if cfg.zeta == 0.0:
                    vx = vx + 0.5 * dt * (g * Ex - cfg.gamma * vx - (cfg.omega0**2) * px)
                    vy = vy + 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2) * py)
                    vz = vz + 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2) * pz)
                else:
                    # Batched exact variational gradient of V_tot = (1/3) sum [V(p2x)+V(p2y)+V(p2z)] across all m groups
                    p2x, p2y, p2z = _edge_p2_components(px, py, pz)
                    Fx = torch.where(in_ex, _softening_F_1d(p2x, cfg.zeta, cfg.Ps), torch.ones_like(p2x))
                    Fy = torch.where(in_ey, _softening_F_1d(p2y, cfg.zeta, cfg.Ps), torch.ones_like(p2y))
                    Fz = torch.where(in_ez, _softening_F_1d(p2z, cfg.zeta, cfg.Ps), torch.ones_like(p2z))
                    Fvx, Fvy, Fvz = _edge_mix_avg(Fx, Fy, Fz)
                    vx = vx + 0.5 * dt * (g * Ex - cfg.gamma * vx - (cfg.omega0**2 / 3.0) * Fvx * px)
                    vy = vy + 0.5 * dt * (g * Ey - cfg.gamma * vy - (cfg.omega0**2 / 3.0) * Fvy * py)
                    vz = vz + 0.5 * dt * (g * Ez - cfg.gamma * vz - (cfg.omega0**2 / 3.0) * Fvz * pz)

            # 4. Apply matched absorber in outer buffer (fast exact absorbed energy tracking!)
            if cfg.absorber_width > 0.0:
                # Compute energy absorbed directly from (1 - damp^2) without recomputing interior nonlinear V
                Ex, Ey, Ez = get_E()
                d_abs = (
                    0.5 * s * float((om_ex * Ex * Ex + om_ey * Ey * Ey + om_ez * Ez * Ez).sum())
                    + 0.5 * float((om_bx * Bx * Bx + om_by * By * By + om_bz * Bz * Bz).sum())
                )
                if has_pivot:
                    d_abs += 0.5 * float((om_v * Pi * Pi).sum())
                if has_dipoles:
                    d_abs += (w / (2.0 * g)) * float(
                        (om_ex * (vx * vx + cfg.omega0**2 * px * px)).sum()
                        + (om_ey * (vy * vy + cfg.omega0**2 * py * py)).sum()
                        + (om_ez * (vz * vz + cfg.omega0**2 * pz * pz)).sum()
                    )
                U_absorbed += d_abs * dV
                Dx = Dx * damp_ex
                Dy = Dy * damp_ey
                Dz = Dz * damp_ez
                Bx = Bx * damp_bx
                By = By * damp_by
                Bz = Bz * damp_bz
                if has_pivot:
                    Pi = Pi * damp_v
                if has_dipoles:
                    px = px * damp_ex
                    py = py * damp_ey
                    pz = pz * damp_ez
                    vx = vx * damp_ex
                    vy = vy * damp_ey
                    vz = vz * damp_ez

            t += dt

            # 5. Optional Test B local perturbation kick (Section 5: compact curl added to B)
            if (not kick_done) and (cfg.kick_time is not None) and (t >= cfg.kick_time):
                kick_done = True
                eb_pre = energy_breakdown()
                # Compact smooth bump off-centre on the torus
                k_pos = np.array([0.16, 0.0, 0.0])
                k_rad = 0.14
                Akx, Aky, Akz = _init_edges_from_func(
                    lambda X, Y, Z: (
                        np.zeros_like(X),
                        np.zeros_like(X),
                        _compact_bump((X - k_pos[0]) ** 2 + (Y - k_pos[1]) ** 2 + (Z - k_pos[2]) ** 2, k_rad),
                    )
                )
                dBx, dBy, dBz = _yee_curl_E(Akx, Aky, Akz, inv_h)
                e_kick_raw = 0.5 * float((dBx**2 + dBy**2 + dBz**2).sum()) * dV + 1e-30
                sc_k = math.sqrt(cfg.kick_fraction * eb_pre["U_total"] / e_kick_raw)
                Bx = Bx + sc_k * dBx
                By = By + sc_k * dBy
                Bz = Bz + sc_k * dBz
                W_kick += energy_breakdown()["U_total"] - eb_pre["U_total"]

            # 6. Process per-cell dipole renewal events in interior (batched across groups & axes, S2, S12)
            if has_dipoles and cfg.rule != "none":
                ages = ages + dt
                ages_z = ages_z + dt
                if (step % renew_stride == 0) or (step == n_steps):
                    expired, expired_z = ages >= lifetimes, ages_z >= lifetimes_z
                else:
                    expired = expired_z = None
                if (expired is not None) and (bool(expired.any()) or bool(expired_z.any())):
                    # Fast total electric + dipole energy before renewal (B and Pi unchanged by renewal!)
                    def _ed_energy() -> float:
                        Ex_, Ey_, Ez_ = get_E()
                        ue = 0.5 * s * float((Ex_ * Ex_ + Ey_ * Ey_ + Ez_ * Ez_).sum())
                        v2s = float((vx * vx + vy * vy + vz * vz).sum())
                        if cfg.zeta == 0.0:
                            p2s = float((px * px + py * py + pz * pz).sum())
                            ud = (w / (2.0 * g)) * (v2s + cfg.omega0**2 * p2s)
                        else:
                            p2x_, p2y_, p2z_ = _edge_p2_components(px, py, pz)
                            vxp = torch.where(in_ex, _potential_V_1d(p2x_, cfg.omega0, g, cfg.zeta, cfg.Ps), (cfg.omega0**2 / (2.0 * g)) * p2x_)
                            vyp = torch.where(in_ey, _potential_V_1d(p2y_, cfg.omega0, g, cfg.zeta, cfg.Ps), (cfg.omega0**2 / (2.0 * g)) * p2y_)
                            vzp = torch.where(in_ez, _potential_V_1d(p2z_, cfg.omega0, g, cfg.zeta, cfg.Ps), (cfg.omega0**2 / (2.0 * g)) * p2z_)
                            ud = w * v2s / (2.0 * g) + (w / 3.0) * float((vxp + vyp + vzp).sum())
                        return (ue + ud) * dV

                    U_before = _ed_energy()
                    ages = torch.where(expired, ages - lifetimes, ages)
                    ages_z = torch.where(expired_z, ages_z - lifetimes_z, ages_z)
                    if cfg.rule == "kappa":
                        mx = expired & in_ex
                        my = expired & in_ey
                        mz = expired_z & in_ez
                        px[mx] *= cfg.kappa
                        vx[mx] *= cfg.kappa
                        py[my] *= cfg.kappa
                        vy[my] *= cfg.kappa
                        pz[mz] *= cfg.kappa
                        vz[mz] *= cfg.kappa
                    else:
                        if cfg.rule == "em_induced":
                            Jdx, Jdy, Jdz = _yee_curl_B(Bx, By, Bz, inv_h)
                            p_sc = chi0 / (1.0 + w * chi0 / s)
                            v_sc = chi0 / (s + chi0)
                        else:
                            Jdx = Jdy = Jdz = None
                            p_sc = v_sc = 0.0

                        # Process each group j (since multiple groups at the same cell share D_c), batching x,y,z together!
                        for j in range(m):
                            m_j = expired[j]
                            mx = m_j & in_ex
                            my = m_j & in_ey
                            mz = expired_z[j] & in_ez
                            nx_m = int(mx.sum())
                            ny_m = int(my.sum())
                            nz_m = int(mz.sum())
                            if nx_m + ny_m + nz_m == 0:
                                continue
                            E0_parts, pt_parts, vt_parts, hu_parts = [], [], [], []
                            slices = []
                            for D_c, p_c, v_c, msk, J_c, cnt in (
                                (Dx, px, vx, mx, Jdx, nx_m),
                                (Dy, py, vy, my, Jdy, ny_m),
                                (Dz, pz, vz, mz, Jdz, nz_m),
                            ):
                                if cnt == 0:
                                    slices.append(None)
                                    continue
                                P_sum = w * p_c.sum(dim=0)
                                p_old = p_c[j][msk]
                                v_old = v_c[j][msk]
                                E0_c = (D_c[msk] - (P_sum[msk] - w * p_old)) / s
                                E_old = E0_c - (w / s) * p_old
                                held_c = 0.5 * s * E_old * E_old + (w / (2.0 * g)) * v_old * v_old + w * _potential_V_1d(p_old * p_old, cfg.omega0, g, cfg.zeta, cfg.Ps)
                                if cfg.rule == "r2_conserve":
                                    pt_c = torch.where(E0_c >= 0.0, torch.ones_like(E0_c), -torch.ones_like(E0_c))
                                    vt_c = torch.zeros_like(pt_c)
                                else:
                                    pt_c = p_sc * E0_c
                                    vt_c = v_sc * J_c[msk]
                                E0_parts.append(E0_c)
                                pt_parts.append(pt_c)
                                vt_parts.append(vt_c)
                                hu_parts.append(held_c)
                                slices.append((p_c, v_c, msk, pt_c, vt_c, cnt))

                            E0_cat = torch.cat(E0_parts)
                            pt_cat = torch.cat(pt_parts)
                            vt_cat = torch.cat(vt_parts)
                            hu_cat = torch.cat(hu_parts)
                            al_cat, bv_cat = _solve_edge_energy_root(
                                E0_cat, pt_cat, vt_cat, hu_cat, s, w, cfg.omega0, g, cfg.zeta, cfg.Ps
                            )
                            off = 0
                            for item in slices:
                                if item is None:
                                    continue
                                p_c, v_c, msk, pt_c, vt_c, cnt = item
                                al_s = al_cat[off : off + cnt]
                                bv_s = bv_cat[off : off + cnt]
                                p_c[j][msk] = al_s * pt_c
                                v_c[j][msk] = (al_s * bv_s) * vt_c if cfg.rule == "em_induced" else 0.0
                                off += cnt

                    dU = _ed_energy() - U_before
                    if dU >= 0.0:
                        W_renew_pos += dU
                    else:
                        W_renew_neg += dU

            if not native_only and (step % snap_interval == 0 or step == n_steps):
                eb_now = energy_breakdown()
                snap_now, (mid_xy_now, mid_xz_now), ex_now = capture_snapshot(t, step)
                if step == n_steps or (step // snap_interval) % history_stride == 0:
                    snapshots.append(snap_now)
                if record_midplane:
                    midplanes_xy.append(np.round(mid_xy_now, 4).tolist())
                    midplanes_xz.append(np.round(mid_xz_now, 4).tolist())
                time_series.append({"t": round(t, 4), **{k: v / max(U0, 1e-30) for k, v in eb_now.items()}, **ex_now})
            elif step in requested:
                capture_requested(t, step)

    # Final diagnostics & blind closure detector (Section 6, S10)
    eb_end = energy_breakdown()
    W_renew = W_renew_pos + W_renew_neg
    delta_U = abs(eb_end["U_total"] - U0 + U_absorbed + Q_loss - W_renew - W_kick) / max(U0, 1e-30)

    out = {
        "config": cfg.__dict__,
        "material_pivot": material_pivot,
        "step_scale": step_scale,
        "seed_meta": seed_meta,
        "dt": dt,
        "h": h,
        "n_steps": n_steps,
        "U0": U0,
        "U_end_ratio": eb_end["U_total"] / max(U0, 1e-30),
        "U_interior_ratio": eb_end["U_interior"] / max(U0, 1e-30),
        "U_dark_ratio": eb_end["U_dark"] / max(U0, 1e-30),
        "U_prop_ratio": max(eb_end["U_prop"], 0.0) / max(U0, 1e-30),
        "U_pi_end_ratio": eb_end["U_pi"] / max(U0, 1e-30),
        "U_absorbed_ratio": U_absorbed / max(U0, 1e-30),
        "W_renew_pos_ratio": W_renew_pos / max(U0, 1e-30),
        "W_renew_neg_ratio": W_renew_neg / max(U0, 1e-30),
        "W_kick_ratio": W_kick / max(U0, 1e-30),
        "delta_U": delta_U,
    }
    if native_only:
        return {**out, "elapsed_s": round(time.perf_counter() - t_wall0, 2)}

    det = analyse_field_history(snapshots, (xc, xc, xc), U0=U0)
    # The score above compares everything with the instant of release, so it can only recognise a
    # loop that is already there. The scan repeats it over sliding windows (Phase 2b, step 1).
    det_scan = scan_field_history(snapshots, (xc, xc, xc), U0=U0)
    if cfg.experiment == "test_b_torus" and not cfg.single_ring_control:
        seed_meta["seed_gate"] = check_seed(snapshots[0], (xc, xc, xc), seed_tube_width)

    # Final-frame Gauss spheres and cylindrical m-mode spectrum (Section 7, R4, R5, S11)
    last_snap = snapshots[-1]
    u_last_prop = np.maximum(last_snap.u_total - last_snap.u_dark, 0.0)
    U_lp = float(u_last_prop.sum() * dV)
    if U_lp > 1e-30:
        Xg, Yg, Zg = np.meshgrid(xc, xc, xc, indexing="ij")
        Rvec = np.stack([Xg, Yg, Zg], axis=-1)
        xc_end = (Rvec * u_last_prop[..., None]).sum(axis=(0, 1, 2)) * dV / U_lp
        r_rms_end = math.sqrt(float((((Rvec - xc_end) ** 2).sum(-1) * u_last_prop).sum() * dV / U_lp))
    else:
        xc_end = np.zeros(3)
        r_rms_end = 0.2

    gauss_fluxes = _gauss_sphere_fluxes(
        last_snap.E, last_snap.P if last_snap.P is not None else np.zeros_like(last_snap.E),
        (xc, xc, xc), xc_end, [0.25, 0.45, 0.65], share=s,
    )
    m_spectrum = _cylindrical_m_spectrum(last_snap.E, (xc, xc, xc), xc_end, max_m=3)

    # Peak pointwise |E.B| and volume-integrated |int E.B dV| across run (important for Test A2!)
    peak_eb_dot = max(row["max_abs_EdotB"] for row in time_series)
    peak_int_eb = max(abs(row["int_EdotB"]) for row in time_series)

    out.update({
        "elapsed_s": round(time.perf_counter() - t_wall0, 2),
        "divD_rel_end": time_series[-1]["divD_rel"],
        "divB_rel_end": time_series[-1]["divB_rel"],
        "r_rms_end": r_rms_end,
        "peak_abs_EdotB": peak_eb_dot,
        "peak_abs_int_EdotB": peak_int_eb,
        "detector": det,
        "detector_scan": det_scan,
        "gauss_fluxes": gauss_fluxes,
        "m_spectrum": m_spectrum,
        "time_series": time_series,
    })
    if record_midplane:
        out["midplane_xy"] = midplanes_xy
        out["midplane_xz"] = midplanes_xz
    return out
