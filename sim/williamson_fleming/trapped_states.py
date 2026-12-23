"""Search for self-trapped rotating states, and phase-locked pair renewal (Phase 2b, steps 2 and 3).

Medium (one dipole per Yee edge), in units lambda0 = T0 = c = eps0 = mu0 = 1:

    dB/dt = -curl E      dD/dt = curl B      D = s E + p
    dp/dt = v            dv/dt = g E - w0^2 F(|p|) p      g = w0^2 (1 - s)
    F(y) = 1 - zeta + zeta / (1 + y^2 / Ps^2)     zeta > 0 softens, zeta < 0 stiffens

Phase 2 painted a loop of light and watched it. Here the energy starts in the dipoles, which is
where a trapped state keeps it. Each seed rotates, or oscillates, at a chosen frequency with a
definite azimuthal number m. The search holds the core energy fixed while radiation strips the rest
away, then releases the hold and measures what remains.

Renewal events happen per dipole component as its separation passes through zero. That is the one
moment when the old pair holds no charge separation: its energy is all kinetic, so a successor can
take over with the energy exactly unchanged. `direction` says which way the successor opens and
`timing_error` delays the attempt by a random part of a half-cycle. A pair that vanishes while open
leaves its field behind, which can cost more energy than the pair has. The old pair then stays until
an energy-conserving handover is possible; `renewal_refused` is the share of late attempts that must wait.

Phase 2c adds two options.

`charge` places a fixed, smeared charge at the centre (Fleming's bare polariser). The medium first
settles around it, with friction on the dipoles; the run then follows the departure from that settled
state. Energies and fluxes are those of the departure: u - u_eq - E_eq . (D - D_eq), which sums to the
conserved energy less a constant. `charge` is given as the radius at which the settled pairs open to Ps
when there is no coupling. In a linear medium the charge cannot change the waves at all.

`coupling` gives each pair an energy (c_d^2 / 2g) |grad p|^2 that rises when it points differently
from its neighbours, so dv/dt gains c_d^2 lap p. This is conservative, as the second review (S4)
asked: neighbours prefer the same sense, with no drag. c_d is the speed, in units of c, at which a
turn spreads from pair to pair when the dipoles have no stiffness of their own.

Phase 2f compares this spring with the conservative cell interactions in
neighbour_bonds.py. For nonlinear bonds the same coefficient sets the strength.
Actual wave speeds also depend on the state of the dipoles.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from collections.abc import Callable
import math
import time

import numpy as np
import torch

from sim.williamson_fleming.detector import FieldSnapshot, scan_field_history
from sim.williamson_fleming.geometry import build_torus_curve, seed_frame_fields
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming import neighbour_bonds
from sim.williamson_fleming.solver_3d import (
    _edge_mix_avg, _edge_p2_components, _edges_to_centres, _faces_to_centres, _potential_V_1d,
    _softening_F_1d, _yee_curl_B, _yee_curl_E, _yee_helmholtz_project_edges,
)

TAU = 2.0 * math.pi
DIRECTIONS = ("none", "carry", "induced", "random", "counter")


def _edges_to_centres_np(fx: np.ndarray, fy: np.ndarray, fz: np.ndarray, sl: slice | None = None) -> np.ndarray:
    """Fast periodic 4-point edge-to-centre average in numpy (no full-array roll copies)."""
    n = fx.shape[0]
    if sl is not None and not (sl.start == 0 and sl.stop == n):
        s0, s1 = sl.start, sl.stop
        # Periodic next indices along each axis
        idx = np.arange(s0, s1)
        idx1 = (idx + 1) % n
        # Slice each axis cleanly
        fx_00 = fx[idx][:, idx][:, :, idx]
        fx_10 = fx[idx][:, idx1][:, :, idx]
        fx_01 = fx[idx][:, idx][:, :, idx1]
        fx_11 = fx[idx][:, idx1][:, :, idx1]
        cx = 0.25 * (fx_00.astype(np.float64) + fx_10 + fx_01 + fx_11)

        fy_00 = fy[idx][:, idx][:, :, idx]
        fy_10 = fy[idx1][:, idx][:, :, idx]
        fy_01 = fy[idx][:, idx][:, :, idx1]
        fy_11 = fy[idx1][:, idx][:, :, idx1]
        cy = 0.25 * (fy_00.astype(np.float64) + fy_10 + fy_01 + fy_11)

        fz_00 = fz[idx][:, idx][:, :, idx]
        fz_10 = fz[idx1][:, idx][:, :, idx]
        fz_01 = fz[idx][:, idx1][:, :, idx]
        fz_11 = fz[idx1][:, idx1][:, :, idx]
        cz = 0.25 * (fz_00.astype(np.float64) + fz_10 + fz_01 + fz_11)
        return np.stack([cx, cy, cz], axis=-1)

    def avg2(a: np.ndarray, ax1: int, ax2: int) -> np.ndarray:
        t = np.empty_like(a, dtype=np.float64)
        if ax1 == 0:
            t[:-1] = a[:-1] + a[1:]
            t[-1] = a[-1] + a[0]
        elif ax1 == 1:
            t[:, :-1] = a[:, :-1] + a[:, 1:]
            t[:, -1] = a[:, -1] + a[:, 0]
        else:
            t[:, :, :-1] = a[:, :, :-1] + a[:, :, 1:]
            t[:, :, -1] = a[:, :, -1] + a[:, :, 0]
        out = np.empty_like(t)
        if ax2 == 1:
            out[:, :-1] = 0.25 * (t[:, :-1] + t[:, 1:])
            out[:, -1] = 0.25 * (t[:, -1] + t[:, 0])
        else:
            out[:, :, :-1] = 0.25 * (t[:, :, :-1] + t[:, :, 1:])
            out[:, :, -1] = 0.25 * (t[:, :, -1] + t[:, :, 0])
        return out

    return np.stack([avg2(fx, 1, 2), avg2(fy, 0, 2), avg2(fz, 0, 1)], axis=-1)


def _faces_to_centres_np(bx: np.ndarray, by: np.ndarray, bz: np.ndarray, sl: slice | None = None) -> np.ndarray:
    """Fast periodic 2-point face-to-centre average in numpy."""
    n = bx.shape[0]
    if sl is not None and not (sl.start == 0 and sl.stop == n):
        idx = np.arange(sl.start, sl.stop)
        idx1 = (idx + 1) % n
        cx = 0.5 * (bx[idx][:, idx][:, :, idx].astype(np.float64) + bx[idx1][:, idx][:, :, idx])
        cy = 0.5 * (by[idx][:, idx][:, :, idx].astype(np.float64) + by[idx][:, idx1][:, :, idx])
        cz = 0.5 * (bz[idx][:, idx][:, :, idx].astype(np.float64) + bz[idx][:, idx][:, :, idx1])
        return np.stack([cx, cy, cz], axis=-1)
    cx = np.empty(bx.shape, dtype=np.float64)
    cx[:-1] = 0.5 * (bx[:-1] + bx[1:])
    cx[-1] = 0.5 * (bx[-1] + bx[0])
    cy = np.empty(by.shape, dtype=np.float64)
    cy[:, :-1] = 0.5 * (by[:, :-1] + by[:, 1:])
    cy[:, -1] = 0.5 * (by[:, -1] + by[:, 0])
    cz = np.empty(bz.shape, dtype=np.float64)
    cz[:, :, :-1] = 0.5 * (bz[:, :, :-1] + bz[:, :, 1:])
    cz[:, :, -1] = 0.5 * (bz[:, :, -1] + bz[:, :, 0])
    return np.stack([cx, cy, cz], axis=-1)


@dataclass(frozen=True)
class TrapConfig:
    seed: str = "vortex1"        # vortex0 | vortex1 | vortex2 | dipole0 | dipole1 | vortex_mix | dipole_mix | double_loop
    size: float = 0.16           # seed envelope radius (or overall scale of the double loop)
    f_seed: float = 0.7          # seed frequency in cycles per T0
    share: float = 0.2           # bare share s
    f0: float = 0.7              # dipole frequency in cycles per T0
    zeta: float = 0.0
    amplitude: float = 8.0       # peak |p| in units of Ps
    n: int = 40
    box: float = 2.4
    absorber: float = 0.45
    core: float = 0.45           # measuring sphere
    dressed: bool = False        # start with the E and B that drive p steadily at f_seed
    hold: float = 0.0            # time for which the total energy is held fixed
    periods: float = 12.0        # free running time after the hold
    samples_per_T0: float = 4.0  # diagnostics
    snapshots_per_T0: float = 0.0  # full fields for the detector (0 = none)
    direction: str = "none"      # renewal direction rule
    timing_error: float = 0.0    # event delay, as a fraction of a half-cycle (uniform 0..timing_error)
    half_cycle: float = 1.0      # half-cycle used to scale timing_error
    rng: int = 7
    dtype: str = "float32"
    charge: float = 0.0          # radius (lambda0) at which the settled pairs open to Ps; 0 = no charge
    charge_width: float = 0.09   # Gaussian smearing of the charge
    relax: float = 6.0           # settling time around the charge, in T0
    coupling: float = 0.0        # same-sense neighbour coupling, as a pair-to-pair speed in units of c
    pairs: int = 1               # pairs per cell (Phase 2d, see pair_ensemble.py)
    lifetime: float = 0.0        # fixed life of each pair in T0; 0 = pairs never end
    death: str = "gate"          # how a pair whose time is up ends: gate | closure | vanish
    death_window: float = 0.0    # gate only: also require |sin(phase)| <= this, i.e. ends nearly met (0 = no limit)
    continuum_peak: bool = False  # vortex1: normalize by the analytic curl peak on every mesh
    match_maxwell: bool = False  # initialize E and B for a rotating transverse polarization
    absorber_padding: float = 0.0  # extra layer beyond the cubic ramp, at its maximum loss rate
    bond: str = "edge"            # edge spring or a cell-centred law in neighbour_bonds
    step_fraction: float = 1.0    # reduce the stable step for time-refinement checks
    variance_penalty: float = 0.0  # cell laws only, test for unresolved edge differences


def probe_stride(h: float) -> int:
    """Keep the same stride when box arithmetic puts 1.5 cells a few ulps below the tie."""
    return max(1, round(round(0.09 / h, 12)))


def _maxwell_start(p, v, h: float, s: float, omega: float):
    """Periodic particular solution for p cos(omega t) + v sin(omega t)/omega.

    On transverse edges, curl curl has the Yee Laplacian symbol. Faraday
    and Ampere then give (k² - s omega²) E = omega² p and curl B = dD/dt.
    The dipoles evolve freely after initialization.
    """
    n = p[0].shape[0]
    k2 = (2 * torch.sin(math.pi * torch.fft.fftfreq(n, dtype=torch.float64)) / h).square()
    if not 0 < s * omega**2 < float(k2[1]):
        raise ValueError("match_maxwell requires a positive frequency below the first box resonance")
    denom = k2[:, None, None] + k2[None, :, None] + k2[None, None, :n // 2 + 1] - s * omega**2

    def solve(x):
        return torch.fft.irfftn(torch.fft.rfftn(x.double()) / denom, s=x.shape).to(x.dtype)

    D = [x + s * omega**2 * solve(x) for x in p]
    B = list(_yee_curl_E(*[solve(x) for x in v], 1 / h))
    return D, B


def _seed_fields(cfg: TrapConfig, xv: np.ndarray, xc: np.ndarray, h: float, dtype) -> tuple[list, list]:
    """Divergence-free p and v (unit peak) for each seed. v is a quarter-cycle ahead of p."""
    ih = 1.0 / h
    edges = ((xc, xv, xv), (xv, xc, xv), (xv, xv, xc))
    faces = ((xv, xc, xc), (xc, xv, xc), (xc, xc, xv))

    def on(points, fn):
        return [torch.from_numpy(fn(*np.meshgrid(*pts, indexing="ij"))[i]).to(dtype) for i, pts in enumerate(points)]

    def b(X, Y, Z):
        return np.exp(-(X * X + Y * Y + Z * Z) / (2.0 * cfg.size**2))

    z0 = np.zeros_like
    fns = {  # (in phase, quadrature) vector potentials
        "0": (lambda X, Y, Z: (z0(X), z0(X), b(X, Y, Z)), None),
        "1": (lambda X, Y, Z: (b(X, Y, Z), z0(X), z0(X)), lambda X, Y, Z: (z0(X), b(X, Y, Z), z0(X))),
        "2": (lambda X, Y, Z: (X * b(X, Y, Z), -Y * b(X, Y, Z), z0(X)), lambda X, Y, Z: (Y * b(X, Y, Z), X * b(X, Y, Z), z0(X))),
    }

    def vortex(fn):
        return _yee_curl_B(*on(faces, fn), ih)

    def dipole(fn):
        return _yee_curl_B(*_yee_curl_E(*on(edges, fn), ih), ih)

    def build(kind, m):
        make = vortex if kind == "vortex" else dipole
        a, q = fns[m]
        p = [x.clone() for x in make(a)]
        v = [x.clone() for x in make(q)] if q is not None else [torch.zeros_like(x) for x in p]
        return p, v

    def norm2(p, v):
        return float(sum((x * x).sum() for x in p) + sum((x * x).sum() for x in v))

    if cfg.seed == "double_loop":
        # The plan's (2,1) curve with one wavelength along it, carried by dipoles, travelling forwards.
        curve = build_torus_curve(beta=0.5, wavelength=cfg.size, n=600, uniform_arclength=True)
        out = []
        for chi0 in (0.0, -0.5 * math.pi):
            vec, _ = seed_frame_fields(curve, k=1, chi0=chi0)
            comps = []
            for i, pts in enumerate(edges):
                P = np.stack(np.meshgrid(*pts, indexing="ij"), axis=-1).reshape(-1, 3)
                near, d2 = np.empty(len(P), int), np.empty(len(P))
                for a0 in range(0, len(P), 32768):
                    Q = P[a0:a0 + 32768]
                    dist = (Q**2).sum(1)[:, None] + (curve.X**2).sum(1)[None] - 2.0 * Q @ curve.X.T
                    near[a0:a0 + 32768] = dist.argmin(1)
                    d2[a0:a0 + 32768] = dist.min(1)
                w = 0.8 * curve.tube_radius
                comps.append(torch.from_numpy((vec[near, i] * np.exp(-np.maximum(d2, 0) / (2 * w * w))).reshape((len(xv),) * 3)).to(dtype))
            out.append(list(_yee_helmholtz_project_edges(*comps, h)[:3]))
        p, v = out[0], out[1]  # d/dt of cos(chi - W t) at t = 0 is W cos(chi - pi/2)
    elif cfg.seed.endswith("_mix"):
        # Equal parts m = 0 and m = 1 at one frequency: the only single-valued route to J = U / (2 Omega).
        kind = cfg.seed[:-4]
        p0, v0 = build(kind, "0")
        p1, v1 = build(kind, "1")
        r = math.sqrt(norm2(p1, v1) / norm2(p0, v0))
        p, v = [a + r * c for a, c in zip(p1, p0)], list(v1)
    else:
        p, v = build(cfg.seed[:-1], cfg.seed[-1])
    if cfg.continuum_peak:
        if cfg.seed != "vortex1":
            raise ValueError("continuum peak is defined only for vortex1")
        # |curl(b e_x)| = hypot(y,z) b / size² peaks at x=0, hypot(y,z)=size.
        # A pointwise sum of staggered components mixes different locations.
        peak = math.exp(-0.5) / cfg.size
    else:
        peak = max(float(torch.sqrt(sum(x * x for x in p)).max()), 1e-30)
    return [x / peak for x in p], [x / peak for x in v]


class TrapSim:
    """Velocity-Verlet Yee-dipole solver with one dipole per edge and an open, absorbing boundary."""

    _use_trap_gpu: bool = True

    @staticmethod
    def _base_energy_fn():
        return TrapSim.energy

    def __init__(self, cfg: TrapConfig):
        if cfg.direction not in DIRECTIONS:
            raise ValueError(cfg.direction)
        if cfg.bond != "edge":
            if cfg.bond != "native" and cfg.bond not in neighbour_bonds.CELL_LAWS:
                raise ValueError(f"Unknown bond {cfg.bond!r}")
            if cfg.charge or cfg.pairs != 1 or cfg.lifetime or cfg.direction != "none" or cfg.dressed:
                raise ValueError("Alternative bonds require uncharged, undressed single dipoles without renewal")
        if not math.isfinite(cfg.coupling) or cfg.coupling < 0.0 or not 0 < cfg.step_fraction <= 1:
            raise ValueError("Require nonnegative finite coupling and 0 < step_fraction <= 1")
        if not 0 <= cfg.variance_penalty <= 1 or (cfg.variance_penalty and cfg.bond not in neighbour_bonds.CELL_LAWS):
            raise ValueError("variance_penalty must lie in [0, 1] and requires a cell law")
        if cfg.match_maxwell and (cfg.dressed or cfg.charge or cfg.seed != "vortex1" or cfg.f_seed <= 0):
            raise ValueError("match_maxwell requires an uncharged, undressed vortex1 with positive f_seed")
        self.cfg = cfg
        self.dt_type = torch.float64 if cfg.dtype == "float64" else torch.float32
        self.h = h = cfg.box / cfg.n
        self.ih = 1.0 / h
        self.s = cfg.share
        self.w0 = TAU * cfg.f0
        self.g = self.w0**2 * (1.0 - cfg.share)
        if cfg.charge > 0.0 and (cfg.dressed or cfg.direction != "none"):
            raise ValueError("a central charge is not combined with dressed starts or renewal")
        stiffest = max(1.0, 1.0 - cfg.zeta)
        self.c2 = cfg.coupling**2
        self.edge_c2 = self.c2 if cfg.bond == "edge" else self.c2*cfg.variance_penalty
        self.dt = min(0.3 * h * math.sqrt(self.s) / math.sqrt(3.0), 0.09 / math.sqrt(self.w0**2 * stiffest + self.g / self.s))
        if cfg.coupling > 0.0:
            self.dt = min(self.dt, 0.3 * h / (math.sqrt(3.0) * cfg.coupling))
        self.dt *= cfg.step_fraction
        xv = -0.5 * cfg.box + np.arange(cfg.n) * h
        self.xv = xv
        self.xc = xc = xv + 0.5 * h
        self.friction = 0.0
        self.t = 0.0
        self.D_eq = self.p_eq = None
        self._gpu = None
        self._gpu_valid = False
        self._host_valid = True
        self._make_absorber(xv, xc)
        self.U_eq, self.E_eq = 0.0, None
        self._D = self._B = self._p = self._v = self._due = None
        if cfg.charge > 0.0:
            self._settle_charge()
        p, v = _seed_fields(cfg, xv, xc, h, self.dt_type)
        self._p = [cfg.amplitude * x for x in p]
        self._v = [cfg.amplitude * TAU * cfg.f_seed * x for x in v]
        self._D = [x.clone() for x in self._p]  # so that E = 0 at release
        self._B = [torch.zeros_like(x) for x in self._p]
        if cfg.match_maxwell:
            self._D, self._B = _maxwell_start(self._p, self._v, h, self.s, TAU * cfg.f_seed)
        if self.p_eq is not None:
            self._p = [a + b for a, b in zip(self.p_eq, self._p)]
            self._D = [a + b for a, b in zip(self.D_eq, self._D)]
        if cfg.dressed:
            # Steady drive at W: g E = (w0^2 F - W^2) p in each quadrature, then B = curl(E_quad) / W.
            W = TAU * cfg.f_seed
            quad = [x / W for x in self._v]
            mean2 = [0.5 * (a * a + b * b) for a, b in zip(self._p, quad)]
            F = [_softening_F_1d(q, cfg.zeta, 1.0) for q in _edge_mix_avg(*mean2)]
            E_in = [(self.w0**2 * f - W**2) / self.g * x for f, x in zip(F, self._p)]
            E_quad = [(self.w0**2 * f - W**2) / self.g * x for f, x in zip(F, quad)]
            self._D = list(_yee_helmholtz_project_edges(*[self.s * e + x for e, x in zip(E_in, self._p)], h)[:3])
            self._B = [c / W for c in _yee_curl_E(*E_quad, self.ih)]
        X, Y, Z = np.meshgrid(xc, xc, xc, indexing="ij")
        self.R = np.stack([X, Y, Z], axis=-1)
        self.rho = np.hypot(X, Y)
        self.core = X * X + Y * Y + Z * Z < cfg.core**2
        stride = probe_stride(h)
        probe = np.zeros_like(self.core)
        probe[::stride, ::stride, ::stride] = True
        self.probe = torch.from_numpy(probe & (X * X + Y * Y + Z * Z < 0.3**2))
        self.t = 0.0
        self.gen = torch.Generator().manual_seed(cfg.rng)
        self._due = [torch.full_like(x, math.inf) for x in self._p]
        self.events = self.attempts = self.refused = 0
        self.renewal_work = 0.0
        self.correction = 0.0   # summed size of the exact-energy settlement at handovers
        self.rolled_back = 0    # steps whose handovers were undone because the successors could not pay
        self.renewed_energy = self.kept_direction = 0.0
        self._host_valid = True
        self._gpu_valid = False
        if self._use_trap_gpu and gpu_available(cfg.dtype):
            if self._gpu is None:
                from sim.williamson_fleming.gpu_trap import TrapGPU
                self._gpu = TrapGPU(self)
                self._gpu_valid = True
            else:
                self._gpu.upload_eq(self)
                self._gpu.upload_state(self)
                self._gpu_valid = True

    def _ensure_gpu(self) -> None:
        if self._gpu is not None and not self._gpu_valid:
            self._gpu.upload_state(self)
            self._gpu_valid = True

    def _ensure_host(self) -> None:
        if self._gpu is not None and not self._host_valid:
            self._gpu.download_state(self)
            self._host_valid = True

    @property
    def D(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._D

    @D.setter
    def D(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._D = val
        self._host_valid = True
        self._gpu_valid = False

    @property
    def B(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._B

    @B.setter
    def B(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._B = val
        self._host_valid = True
        self._gpu_valid = False

    @property
    def p(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._p

    @p.setter
    def p(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._p = val
        self._host_valid = True
        self._gpu_valid = False

    @property
    def v(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._v

    @v.setter
    def v(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._v = val
        self._host_valid = True
        self._gpu_valid = False

    @property
    def due(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._due

    @due.setter
    def due(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._due = val
        self._host_valid = True
        self._gpu_valid = False

    def _make_absorber(self, xv: np.ndarray, xc: np.ndarray) -> None:
        cfg = self.cfg
        if cfg.absorber_padding < 0 or (cfg.absorber_padding and
                (cfg.absorber <= 0 or cfg.absorber + cfg.absorber_padding >= cfg.box / 2)):
            raise ValueError("absorber padding requires a positive ramp and an undamped interior")
        onset = 0.5 * cfg.box - cfg.absorber - cfg.absorber_padding

        def damp(a, b, c):
            if cfg.absorber <= 0.0:  # closed, periodic box
                return torch.ones((cfg.n,) * 3, dtype=self.dt_type)
            q = [np.clip((np.abs(x) - onset) / cfg.absorber, 0.0, 1.0) for x in (a, b, c)]
            sig = 20.0 * (q[0][:, None, None] ** 3 + q[1][None, :, None] ** 3 + q[2][None, None, :] ** 3)
            return torch.from_numpy(np.exp(-self.dt * sig)).to(self.dt_type)

        self.damp_e = [damp(xc, xv, xv), damp(xv, xc, xv), damp(xv, xv, xc)]
        self.damp_b = [damp(xv, xc, xc), damp(xc, xv, xc), damp(xc, xc, xv)]
        self.inside = [d == 1.0 for d in self.damp_e]

    def charge_Q(self) -> float:
        """Charge whose settled pairs open to Ps at radius cfg.charge, with no coupling.

        The source is a Gaussian of width charge_width, so only part of it lies inside that radius.
        """
        d1 = 1.0 + self.s * self.w0**2 * (1.0 - 0.5 * self.cfg.zeta) / self.g
        r, w = self.cfg.charge, self.cfg.charge_width
        enclosed = math.erf(r / (math.sqrt(2.0) * w)) - math.sqrt(2.0 / math.pi) * r / w * math.exp(-r * r / (2.0 * w * w))
        return 4.0 * math.pi * r * r * d1 / enclosed

    def _settle_charge(self) -> None:
        """Static polarisation round a fixed smeared charge: a pointwise guess, then relaxation with friction."""
        cfg, xv, xc = self.cfg, self.xv, self.xc
        Q, w = self.charge_Q(), cfg.charge_width
        D, p = [], []
        for i, pts in enumerate(((xc, xv, xv), (xv, xc, xv), (xv, xv, xc))):
            P = np.meshgrid(*pts, indexing="ij")
            r = np.sqrt(P[0] ** 2 + P[1] ** 2 + P[2] ** 2)
            rs = np.maximum(r, 1e-12)
            enclosed = torch.erf(torch.from_numpy(rs / (math.sqrt(2.0) * w))).numpy() - math.sqrt(2.0 / math.pi) * rs / w * np.exp(-rs * rs / (2 * w * w))
            mag = Q * enclosed / (4.0 * math.pi * rs * rs)
            # |p| solves g (|D| - |p|) / s = w0^2 F(|p|) |p|, by bisection.
            lo, hi = np.zeros_like(mag), mag.copy()
            for _ in range(60):
                y = 0.5 * (lo + hi)
                F = 1.0 - cfg.zeta + cfg.zeta / (1.0 + y * y)
                over = self.g * (mag - y) / self.s < self.w0**2 * F * y
                hi, lo = np.where(over, y, hi), np.where(over, lo, y)
            unit = P[i] / rs
            D.append(torch.from_numpy(mag * unit).to(self.dt_type))
            p.append(torch.from_numpy(0.5 * (lo + hi) * unit).to(self.dt_type))
        self._D, self._p = D, p
        self._v = [torch.zeros_like(x) for x in p]
        self._B = [torch.zeros_like(x) for x in p]
        self._due = [torch.full_like(x, math.inf) for x in p]
        self.D_eq, self.p_eq = [x.clone() for x in D], [x.clone() for x in p]
        if self._use_trap_gpu and gpu_available(cfg.dtype):
            from sim.williamson_fleming.gpu_trap import TrapGPU
            self._gpu = TrapGPU(self)
            self._gpu_valid = True
        self.friction = self.w0
        for _ in range(int(round(cfg.relax / self.dt))):
            self.step()
        self.friction = 0.0
        self._ensure_host()
        self.residual = (self.energy(raw=True), sum(float((x * x).sum()) for x in self._B) * 0.5 * self.h**3)
        self.D_eq, self.p_eq = [x.clone() for x in self._D], [x.clone() for x in self._p]
        self.E_eq = [(a - b) / self.s for a, b in zip(self._D, self._p)]
        self._v = [torch.zeros_like(x) for x in self._p]
        self._B = [torch.zeros_like(x) for x in self._p]
        self._gpu_valid = False
        self.U_eq = self.energy(raw=True)
        self.t = 0.0

    def scale(self, r: float) -> None:
        """Scale the departure from the settled state."""
        if self._gpu is not None:
            self._ensure_gpu()
            self._gpu.scale(r)
            self._host_valid = False
            return
        for name, eq in (("_D", self.D_eq), ("_p", self.p_eq), ("_v", None), ("_B", None)):
            cur = getattr(self, name)
            setattr(self, name, [x * r if e is None else e + r * (x - e) for x, e in zip(cur, eq or [None] * 3)])

    def E(self) -> list[torch.Tensor]:
        self._ensure_host()
        return [(a - b) / self.s for a, b in zip(self._D, self._p)]

    def _accelerate(self, dt: float) -> None:
        E = self.E()
        if self.cfg.zeta == 0.0:
            F = [1.0, 1.0, 1.0]
        else:
            F = [x / 3.0 for x in _edge_mix_avg(*[_softening_F_1d(q, self.cfg.zeta, 1.0) for q in _edge_p2_components(*self._p)])]
        self._v = [v + dt * (self.g * e - self.w0**2 * f * p) for v, e, f, p in zip(self._v, E, F, self._p)]
        if self.c2 and self.cfg.bond != "edge":
            _, gradient, _ = self._bond_response()
            k = dt*self.c2*self.ih**2
            self._v = [v-k*f for v, f in zip(self._v, gradient)]
        if self.edge_c2:
            self._v = [v + dt * self.edge_c2 * _laplacian(p, self.h) for v, p in zip(self._v, self._p)]
        if self.friction > 0.0:
            k = math.exp(-self.friction * dt)
            self._v = [v * k for v in self._v]

    def _curl_b_step(self, dt: float) -> None:
        self._B = [b - dt * c for b, c in zip(self._B, _yee_curl_E(*self.E(), self.ih))]

    def advance(self, steps: int) -> None:
        """Bound the OpenCL queue while skipping to a late observation window."""
        if steps < 0:
            raise ValueError("Cannot advance a negative number of steps")
        # A single 560 T0 gap can enqueue over a million kernels. Synchronise
        # between blocks without copying state off the device.
        block = 2048
        while steps > 0:
            count = min(steps, block)
            for _ in range(count):
                self.step()
            steps -= count
            if steps and self._gpu is not None:
                self._gpu.ctx.finish(self._gpu.q)

    def step(self) -> None:
        if self._gpu is not None:
            self._ensure_gpu()
            self._gpu.step_physics(self)
            self._host_valid = False
            self.t += self.dt
            if self.cfg.direction != "none":
                self._gpu.renew(self)
            return
        dt = self.dt
        self._curl_b_step(0.5 * dt)
        self._accelerate(0.5 * dt)
        before = self._p
        self._D = [d + dt * c for d, c in zip(self._D, _yee_curl_B(*self._B, self.ih))]
        self._p = [p + dt * v for p, v in zip(self._p, self._v)]
        self._curl_b_step(0.5 * dt)
        self._accelerate(0.5 * dt)
        if self.D_eq is None:
            self._D = [a * k for a, k in zip(self._D, self.damp_e)]
            self._p = [a * k for a, k in zip(self._p, self.damp_e)]
        else:
            self._D = [e + (a - e) * k for a, e, k in zip(self._D, self.D_eq, self.damp_e)]
            self._p = [e + (a - e) * k for a, e, k in zip(self._p, self.p_eq, self.damp_e)]
        self._v = [a * k for a, k in zip(self._v, self.damp_e)]
        self._B = [a * k for a, k in zip(self._B, self.damp_b)]
        self.t += dt
        if self.cfg.direction != "none":
            self._renew(before)

    def _renew(self, before: list[torch.Tensor]) -> None:
        if self._gpu is not None:
            self._ensure_gpu()
            self._gpu.renew(self, before_tensors=before)
            self._host_valid = False
            return
        cfg = self.cfg
        fire = []
        for i in range(3):
            crossed = self.inside[i] & (before[i] * self.p[i] < 0.0)
            if cfg.timing_error > 0.0:
                free = crossed & torch.isinf(self.due[i])
                wait = torch.rand(self.p[i].shape, generator=self.gen, dtype=self.dt_type) * cfg.timing_error * cfg.half_cycle
                self.due[i] = torch.where(free, self.t + wait, self.due[i])
                fire.append(self.due[i] <= self.t)
            else:
                fire.append(crossed)
        if not any(bool(f.any()) for f in fire):
            return
        # Taken after new crossings are booked, so undoing this step's handovers keeps those appointments.
        saved = ([x.clone() for x in self.due], self.events, self.attempts, self.refused, self.renewed_energy, self.kept_direction)
        u_before = self.energy()
        curl = _yee_curl_B(*self.B, self.ih)
        E = self.E()
        p2 = _edge_p2_components(*self.p)
        new_p, new_v = [], []
        for i in range(3):
            p, v = self.p[i], self.v[i]
            if cfg.direction == "carry":
                way = torch.sign(v)
            elif cfg.direction == "counter":
                way = -torch.sign(v)
            elif cfg.direction == "induced":
                way = torch.sign(curl[i])  # the surrounding field's own displacement current
            else:
                way = torch.sign(torch.rand(p.shape, generator=self.gen, dtype=self.dt_type) - 0.5)
            # Where the chosen guide is exactly zero (no curl, or an old pair at rest), open the successor in
            # the + direction rather than leaving it without the energy it was given.
            way = torch.where(way == 0.0, torch.ones_like(way), way)
            # The successor is born at zero separation and takes the old pair's whole energy:
            # its potential energy, plus the change in field energy when p is removed with D fixed.
            freed = _potential_V_1d(p2[i], self.w0, self.g, cfg.zeta, 1.0) - _potential_V_1d(
                torch.clamp(p2[i] - p * p, min=0.0), self.w0, self.g, cfg.zeta, 1.0)
            e_new = E[i] + p / self.s
            v2 = v * v + 2.0 * self.g * (freed + 0.5 * self.s * (E[i] ** 2 - e_new**2))
            if cfg.timing_error > 0.0:
                first_try = fire[i] & (self.due[i] > self.t - self.dt)
                self.attempts += int(first_try.sum())
                self.refused += int((first_try & (v2 < 0.0)).sum())
                fire[i] = fire[i] & (v2 >= 0.0)
                self.due[i] = torch.where(fire[i], torch.full_like(self.due[i], math.inf), self.due[i])
            speed = torch.sqrt(torch.clamp(v2, min=0.0))
            new_p.append(torch.where(fire[i], torch.zeros_like(p), p))
            new_v.append(torch.where(fire[i], way * speed, v))
            self.events += int(fire[i].sum())
            handed = torch.where(fire[i], speed * speed, torch.zeros_like(p))
            self.renewed_energy += float(handed.sum())
            self.kept_direction += float(handed[way == torch.sign(v)].sum())
        if cfg.direction == "carry" and cfg.timing_error == 0.0:
            return  # same place, same speed, same direction: the successor is indistinguishable
        old_p, old_v = self.p, self.v
        self.p, self.v = new_p, new_v
        # The price above uses each edge's own potential. Removing one component also changes the |p|^2 that
        # neighbouring edges see, so settle the exact difference from the successors' kinetic energy.
        excess = self.energy() - u_before
        kinetic = sum(float((v[f] ** 2).sum()) for v, f in zip(new_v, fire)) / (2.0 * self.g) * self.h**3
        tol = 1e-12 * abs(u_before)  # (a rounding-level mismatch is not worth undoing)
        if excess > kinetic + tol or (kinetic <= 0.0 and excess < -tol):
            # The successors can't pay, or hold no motion to absorb the difference: undo every handover of
            # this step, and let them try again.
            self.p, self.v = old_p, old_v
            self.due, self.events, self.attempts, self.refused, self.renewed_energy, self.kept_direction = saved
            self.rolled_back += 1
            return
        if kinetic > 0.0:
            r = math.sqrt(max(0.0, 1.0 - excess / kinetic))
            self.v = [torch.where(f, r * v, v) for v, f in zip(self.v, fire)]
            self.correction += abs(excess)
        self.renewal_work += self.energy() - u_before

    def _bond_response(self):
        return neighbour_bonds.bond_response(self._p, self.cfg.bond, variance_penalty=self.cfg.variance_penalty)

    def energy(self, raw: bool = False) -> float:
        """Conserved energy. Round a charge, the settled state's energy is removed (see the module notes)."""
        if self._gpu is not None:
            self._ensure_gpu()
            return self._gpu.energy(self, raw=raw)
        E = self.E()
        u = 0.5 * self.s * sum(float((x * x).sum()) for x in E) + 0.5 * sum(float((x * x).sum()) for x in self._B)
        u += sum(float((x * x).sum()) for x in self._v) / (2.0 * self.g)
        u += sum(float(_potential_V_1d(q, self.w0, self.g, self.cfg.zeta, 1.0).sum()) for q in _edge_p2_components(*self._p)) / 3.0
        if self.c2 and self.cfg.bond != "edge":
            cost, _, _ = self._bond_response()
            u += self.c2 / (2*self.g*self.h**2) * float(cost.sum())
        if self.edge_c2:
            u += self.edge_c2 / (2.0 * self.g) * sum(_grad2(x, self.h) for x in self._p)
        if not raw and self.E_eq is not None:
            u -= self.U_eq / self.h**3 + sum(float((e * (d - d0)).sum()) for e, d, d0 in zip(self.E_eq, self._D, self.D_eq))
        return u * self.h**3

    def _mechanical_edges(self) -> list[torch.Tensor]:
        return self._oscillator_energy(self._p, self._v)

    def _oscillator_energy(self, p, v) -> list[torch.Tensor]:
        return [
            speed.square() / (2 * self.g) + _potential_V_1d(p2, self.w0, self.g, self.cfg.zeta, 1.0) / 3
            for speed, p2 in zip(v, _edge_p2_components(*p))
        ]

    def yee_energy_parts(self) -> tuple[np.ndarray, np.ndarray]:
        """Electromagnetic and mechanical energies, shared over adjacent cells."""
        if self.E_eq is not None:
            raise ValueError("Yee energy map requires an uncharged medium")
        edges = [(0.5 * self.s * e.square()).numpy() for e in self.E()]
        faces = [(0.5 * b.square()).numpy() for b in self._B]
        em = _edges_to_centres_np(*edges).sum(-1) + _faces_to_centres_np(*faces).sum(-1)
        mech = _edges_to_centres_np(*(m.numpy() for m in self._mechanical_edges())).sum(-1)
        if self.c2 and self.cfg.bond != "edge":
            cost, _, _ = self._bond_response()
            mech += cost.numpy() * (self.c2 / (2*self.g*self.h**2))
        if self.edge_c2:
            mech += bond_fields(self._p, self._v, self.h, self.edge_c2, self.g)[0]
        return em, mech

    def transport_fields(self, region: slice | None = None) -> dict[str, np.ndarray]:
        """Native energy and centred flux on an interior cube for the one-pair solver.

        The extra halo includes the entire bond stencil and staggered work
        redistribution. With no region the full arrays are periodic.
        """
        if self.E_eq is not None or self.cfg.pairs != 1 or self.cfg.lifetime:
            raise ValueError("transport_fields requires uncharged single dipoles")
        self._ensure_host()
        sl = slice(None)
        keep = (sl,)*3
        if region is not None:
            halo = 2 if self.c2 and self.cfg.bond != "edge" else 1
            if region.start < halo or region.stop+halo+1 > self.cfg.n or region.step not in (None, 1):
                raise ValueError("transport region lacks space for the stencil halo")
            sl = slice(region.start-halo, region.stop+halo+1)
            keep = (slice(halo, -halo-1),)*3

        def crop(fields):
            return [a[sl, sl, sl] for a in fields]

        p, v, D, B = map(crop, (self._p, self._v, self._D, self._B))
        E = [(d-x)/self.s for d, x in zip(D, p)]
        em = (0.5*self.s * _edges_to_centres(*(e.square() for e in E)).sum(-1)
              + 0.5 * _faces_to_centres(*(b.square() for b in B)).sum(-1))[keep].numpy()
        osc = _edges_to_centres(*self._oscillator_energy(p, v)).sum(-1)[keep].numpy()
        flux = np.cross(_edges_to_centres(*E)[keep].numpy(), _faces_to_centres(*B)[keep].numpy())
        if self.c2:
            if self.cfg.bond == "edge":
                spring, current = bond_fields(p, v, self.h, self.c2, self.g)
            else:
                spring, current = neighbour_bonds.fields(
                    p, v, self.cfg.bond, self.h, self.c2, self.g, self.cfg.variance_penalty)
                if self.edge_c2:
                    eu, ej = bond_fields(p, v, self.h, self.edge_c2, self.g)
                    spring += eu
                    current += ej
            spring, current = spring[keep], current[keep]
        else:
            spring, current = np.zeros_like(osc), np.zeros_like(flux)
        return {"em": em, "osc": osc, "spring": spring, "S_em": flux, "S_pair": current,
                "p": _edges_to_centres(*p)[keep].numpy(), "v": _edges_to_centres(*v)[keep].numpy()}

    def yee_energy_density(self) -> np.ndarray:
        """Share each edge's energy between four cells and each face's between two.

        Integrates to energy() even for unresolved oscillations. Averaging the
        fields first, as for the coherent flux diagnostic, loses their variance.
        """
        em, mech = self.yee_energy_parts()
        return em + mech

    def centred(self, region: slice | None = None) -> dict[str, np.ndarray]:
        """Cell-centred departure from the settled state (the whole state when there is no charge)."""
        self._ensure_host()
        Dn = [x.numpy() for x in self._D]
        pn = [x.numpy() for x in self._p]
        vn = [x.numpy() for x in self._v]
        Bn = [x.numpy() for x in self._B]
        E = (_edges_to_centres_np(*Dn, sl=region) - _edges_to_centres_np(*pn, sl=region)) / self.s
        B = _faces_to_centres_np(*Bn, sl=region)
        p = _edges_to_centres_np(*pn, sl=region)
        v = _edges_to_centres_np(*vn, sl=region)

        def V(x):
            y2 = (x * x).sum(-1)
            if self.cfg.zeta == 0.0:
                return (self.w0**2 / (2.0 * self.g)) * y2
            return (self.w0**2 / (2.0 * self.g)) * ((1.0 - self.cfg.zeta) * y2 + self.cfg.zeta * np.log1p(y2))

        if self.E_eq is None:
            pot = V(p)
        else:
            if not hasattr(self, "_eq_c"):
                self._eq_c = (
                    _edges_to_centres_np(*[x.numpy() for x in self.E_eq]),
                    _edges_to_centres_np(*[x.numpy() for x in self.p_eq]),
                )
            E0, p0 = self._eq_c
            if region is not None:
                E0 = E0[region, region, region]
                p0 = p0[region, region, region]
            p0_2 = (p0 * p0).sum(-1)
            F0 = 1.0 if self.cfg.zeta == 0.0 else ((1.0 - self.cfg.zeta) + self.cfg.zeta / (1.0 + p0_2))
            E, p = E - E0, p - p0
            # V(p) - V(p0) - V'(p0) . dp, which is not negative while V stays convex.
            pot = V(p0 + p) - V(p0) - (self.w0**2 / self.g) * F0 * (p0 * p).sum(-1)
        u_em = 0.5 * (self.s * (E * E).sum(-1) + (B * B).sum(-1))
        S = np.cross(E, B)
        u = u_em + (v * v).sum(-1) / (2.0 * self.g) + pot
        if self.c2 and self.E_eq is None:
            # Snapshots can extend to the periodic boundary. Use the complete
            # stencil there and crop its output, never wrap inside a crop.
            if region is not None and (region.start < 2 or region.stop+3 > self.cfg.n):
                native = self.transport_fields()
                take = (region,)*3
            else:
                native = self.transport_fields(region)
                take = (...,)
            u = u + native["spring"][take]
            S = S + native["S_pair"][take]
        elif self.c2 > 0.0:
            grads = [np.gradient(p[..., i], self.h) for i in range(3)]  # grads[i][j] = d p_i / d x_j
            u = u + self.c2 / (2.0 * self.g) * sum((g_ij * g_ij) for g in grads for g_ij in g)
            # Energy carried pair to pair: -(c_d^2 / g) (d_j p_i) v_i.
            S = S - self.c2 / self.g * np.stack([sum(grads[i][j] * v[..., i] for i in range(3)) for j in range(3)], axis=-1)
        return {"E": E, "B": B, "p": p, "v": v, "u_em": u_em, "u": u, "S": S}

    def measure(self, f: dict[str, np.ndarray], region: slice | None = None) -> dict[str, float]:
        dV = self.h**3
        if region is None:
            R, rho_raw, core = self.R, self.rho, self.core
        else:
            R = self.R[region, region, region]
            rho_raw = self.rho[region, region, region]
            core = self.core[region, region, region]
        rho = np.maximum(rho_raw, 0.5 * self.h)  # an odd grid puts cell centres on the axis
        s_phi = (-R[..., 1] * f["S"][..., 0] + R[..., 0] * f["S"][..., 1]) / rho
        # Conserved (Noether) angular momentum about z: field, dipole spin, and the orbital part carried
        # by the pattern of p. For a clean linear mode exp(i(m phi - Omega t)), Omega J / U = m.
        d_phi_p = -R[..., 1, None] * np.gradient(f["p"], self.h, axis=0) + R[..., 0, None] * np.gradient(f["p"], self.h, axis=1)
        j_z = (
            np.cross(R, np.cross(self.s * f["E"] + f["p"], f["B"]))[..., 2]
            + (np.cross(f["p"], f["v"])[..., 2] - (f["v"] * d_phi_p).sum(-1)) / self.g
        )
        U = float(f["u"][core].sum() * dV)
        return {
            "t": self.t, "U_core": U, "em_share": float(f["u_em"][core].sum() * dV) / max(U, 1e-30),
            "turns_per_T0": float((s_phi / rho)[core].sum() * dV) / TAU / max(U, 1e-30),
            "Jz_over_U": float(j_z[core].sum() * dV) / max(U, 1e-30),
            "mean_rho": float((rho_raw * f["u"])[core].sum() * dV) / max(U, 1e-30),
        }


def bond_fields(p, v, h: float, c2: float, g: float, *, faces=False):
    """Half a bond's energy at each end. J_ab = -c² (v_a+v_b)(p_b-p_a)/(2gh).

    At each edge the spring's work plus the time derivative of its half-bonds
    equals minus the discrete divergence of J. Average the two adjacent currents
    along each axis, then share each edge between its four incident cells.
    """
    energy = torch.zeros_like(p[0])
    flux = []
    for axis in range(3):
        bonds, currents = [], []
        for x, speed in zip(p, v):
            dp = (torch.roll(x, -1, axis) - x) / h
            bonds.append(dp.square())
            currents.append(dp * (speed + torch.roll(speed, -1, axis)))
        u = _edges_to_centres(*bonds).sum(-1)
        j = _edges_to_centres(*currents).sum(-1)
        energy += u + torch.roll(u, 1, axis)
        flux.append(2*j if faces else j + torch.roll(j, 1, axis))
    return (energy * (c2/(4*g))).numpy(), (torch.stack(flux, -1) * (-c2/(4*g))).numpy()


def _laplacian(x: torch.Tensor, h: float) -> torch.Tensor:
    return sum(torch.roll(x, 1, d) + torch.roll(x, -1, d) - 2.0 * x for d in range(3)) / (h * h)


def _grad2(x: torch.Tensor, h: float) -> float:
    """Sum of squared forward differences, the energy whose force is the Laplacian above."""
    return sum(float(((torch.roll(x, -1, d) - x) ** 2).sum()) for d in range(3)) / (h * h)


def _own_frequency(t: np.ndarray, probes: np.ndarray) -> tuple[float, float]:
    """Dominant |frequency| of the core dipoles, and the share of power within 20% of it."""
    dt = float(t[1] - t[0])
    x = (probes - probes.mean(0)) * np.hanning(len(t))[:, None]
    pad = 8 * len(t)
    power = (np.abs(np.fft.rfft(x, pad, axis=0)) ** 2).sum(1)
    f = np.fft.rfftfreq(pad, dt)
    peak = float(f[int(power.argmax())])
    near = np.abs(f - peak) < max(0.2 * peak, 1.5 / (t[-1] - t[0]))
    return peak, float(power[near].sum() / max(power.sum(), 1e-30))


def fmt(x: float | None, spec: str) -> str:
    """Format a ratio that run_trap leaves as None when the core energy is not positive."""
    return "n/a" if x is None else format(x, spec)


def match_initial_energy(sim: TrapSim, initial_energy: float | None) -> float:
    """Scale all launch fields together, allowing for the nonlinear potential."""
    U_start = sim.energy()
    if initial_energy is not None:
        if not math.isfinite(initial_energy) or initial_energy <= 0 or not math.isfinite(U_start) or U_start <= 0:
            raise ValueError("energy matching requires positive finite energies")
        for _ in range(24):
            if abs(U_start / initial_energy - 1) < 1e-6:
                break
            sim.scale(math.sqrt(initial_energy / U_start))
            U_start = sim.energy()
        else:
            raise RuntimeError("seed energy matching failed")
    return U_start


def run_trap(cfg: TrapConfig, *, audit_energy: bool = False, initial_energy: float | None = None,
             track_energy: bool = False,
             on_sample: Callable[[TrapSim, float], None] | None = None) -> dict[str, object]:
    """Hold (optional), release, and measure one seed.

    initial_energy scales all initial fields together before any hold. track_energy
    records the Yee core energy and its rms radius about the fixed origin at each sample.
    on_sample receives the live simulation (read only) and release energy at each sample.
    """
    if cfg.periods < 0.5:
        raise ValueError("run at least half a period, so that the late window can give a frequency")
    wall = time.perf_counter()
    if cfg.pairs > 1 or cfg.lifetime > 0.0:
        from sim.williamson_fleming.pair_ensemble import EnsembleSim  # it builds on TrapSim

        sim = EnsembleSim(cfg)
    else:
        sim = TrapSim(cfg)
    U_start = match_initial_energy(sim, initial_energy)
    held = 0.0
    n_hold = int(round(cfg.hold / sim.dt))
    every_hold = max(1, int(round(0.25 / sim.dt)))
    for k in range(n_hold):
        sim.step()
        if (k + 1) % every_hold == 0:
            # Uniform scaling changes a saturable potential non-quadratically, so iterate to the target.
            u0 = sim.energy()
            for _ in range(3):
                sim.scale(math.sqrt(U_start / sim.energy()))
            held += U_start - u0
    U0 = sim.energy()
    n_steps = int(round(cfg.periods / sim.dt))
    every = max(1, int(round(1.0 / cfg.samples_per_T0 / sim.dt)))
    every_snap = max(1, int(round(1.0 / cfg.snapshots_per_T0 / sim.dt))) if cfg.snapshots_per_T0 > 0 else 0
    every_probe = max(1, int(round(0.02 / sim.dt)))
    series, probes, probe_t, snaps = [], [], [], []
    if track_energy:
        core_r2 = (sim.R[sim.core] ** 2).sum(-1)
    near = slice(*np.searchsorted(sim.xc, (-1.5 * cfg.core, 1.5 * cfg.core)))  # all the detector needs
    # 1-cell halo around `near` so np.gradient at every core cell matches the full-grid gradient identically.
    pad_lo = max(0, near.start - 1)
    pad_hi = min(cfg.n, near.stop + 1)
    region = slice(pad_lo, pad_hi)
    inner = slice(near.start - pad_lo, near.stop - pad_lo)

    def cut(x):
        return x[inner, inner, inner].astype(np.float32)

    use_gpu_probes = getattr(sim, "_gpu", None) is not None and hasattr(sim._gpu, "init_probes")
    max_probes = n_steps // every_probe + 2
    if use_gpu_probes:
        sim._gpu.init_probes(sim.probe, max_probes)
        probe_row = 0

    t0 = sim.t
    for k in range(n_steps + 1):
        snap_now = every_snap and k % every_snap == 0
        sample = k % every == 0 or k == n_steps  # always measure the final state
        if sample or snap_now:
            f = sim.centred(region=region)
            if sample:
                series.append(sim.measure(f, region=region))
                if on_sample is not None:
                    on_sample(sim, U0)
                if track_energy:
                    core_u = sim.yee_energy_density()[sim.core]
                    mass = float(core_u.sum())
                    series[-1]["yee_core"] = mass * sim.h**3 / U0
                    series[-1]["yee_rms"] = math.sqrt(float((core_r2 * core_u).sum()) / max(mass, 1e-30))
            if snap_now:
                u = cut(f["u"])
                snaps.append(FieldSnapshot(
                    t=sim.t - t0, E=cut(f["E"]), B=cut(f["B"]), u_em=cut(f["u_em"]), u_total=u, u_dark=np.zeros_like(u), S=cut(f["S"])))
        if k % every_probe == 0:
            if use_gpu_probes:
                sim._ensure_gpu()
                sim._gpu.gather_probe(probe_row)
                probe_row += 1
            else:
                probes.append(torch.cat([x[sim.probe] for x in sim.p]).double().numpy())
            probe_t.append(sim.t)
        if k < n_steps:
            sim.step()
    late = [row for row in series if row["t"] - t0 >= 0.5 * cfg.periods]
    half = len(probe_t) // 2
    if use_gpu_probes:
        probes_arr = sim._gpu.read_probes(probe_row)
        f_own, purity = _own_frequency(np.array(probe_t[half:]), probes_arr[half:])
    else:
        f_own, purity = _own_frequency(np.array(probe_t[half:]), np.array(probes[half:]))

    def mean(key):
        return float(np.mean([row[key] for row in late]))

    turns = mean("turns_per_T0") / max(f_own, 1e-9)
    # Round a charge in a non-convex medium the local energy of the departure can be negative; ratios
    # to it then mean nothing, so report them as undefined.
    defined = all(row["U_core"] > 0.0 for row in late)
    out: dict[str, object] = {
        "config": asdict(cfg), "elapsed_s": round(time.perf_counter() - wall, 1), "dt": sim.dt, "h": sim.h,
        "core_energy_start": series[0]["U_core"] / U0, "core_energy_end": series[-1]["U_core"] / U0,
        "f_own": f_own, "purity": purity, "core_energy_defined": defined,
        "turns_per_own_period": turns if defined else None, "em_share": mean("em_share") if defined else None,
        "Omega_Jz_over_U": TAU * f_own * mean("Jz_over_U") if defined else None,
        "mean_rho": mean("mean_rho") if defined else None, "energy_added_while_held": held / U_start,
        "renewal_events": sim.events, "renewal_work": sim.renewal_work / U0,
        "handover_correction": sim.correction / U0, "handovers_undone": sim.rolled_back,
        "renewal_refused": sim.refused / sim.attempts if sim.attempts else None,
        # Energy-weighted share of successors that opened the same way as the pair they replaced.
        "renewal_same_direction": sim.kept_direction / sim.renewed_energy if sim.renewed_energy > 0.0 else None,
        "charge_Q": sim.charge_Q() if cfg.charge > 0.0 else 0.0,
        # Energy still moving when the settling stopped, and the departure's starting energy, relative to the seed.
        "settle_residual": (sim.residual[0] - sim.U_eq) / U_start if cfg.charge > 0.0 else 0.0,
        "series": [{"t": row["t"] - t0, "core": row["U_core"] / U0, "em_share": row["em_share"], "turns_per_T0": row["turns_per_T0"]} for row in series],
    }
    if track_energy:
        out["yee_series"] = [
            {"t": row["t"] - t0, "core": row["yee_core"], "rms": row["yee_rms"],
             "turns_per_T0": row["turns_per_T0"] * row["U_core"] / max(row["yee_core"] * U0, 1e-30)}
            for row in series
        ]
    if audit_energy:
        density = sim.yee_energy_density()
        out["release_energy"] = U0
        out["yee_core_end"] = float(density[sim.core].sum() * sim.h**3 / U0)
        out["yee_total_end"] = float(density.sum() * sim.h**3 / U0)
        out["solver_total_end"] = sim.energy() / U0
    if hasattr(sim, "stats"):
        out.update(sim.stats())
        out["energy_vanished"] /= U0
    if snaps:
        out["detector_scan"] = scan_field_history(snaps, (sim.xc[near],) * 3, U0=U0)
    return out
