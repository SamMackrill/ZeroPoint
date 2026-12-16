"""Seed validity for Test B (Phase 2b, step 1).

`loop_limit` answers a question that the Phase 2 seeds raised: how fast can light circulate at all?
For divergence-free fields E and B, the energy-weighted rate of circulation is

    N = integral(S_phi / (2 pi rho)) / U ,   S = E x B ,   U = integral(E^2 + B^2) / 2 ,

in turns per T0 when c = 1. N is bilinear in E and B, so its maximum over every field with no
wavelength shorter than lambda0 is the largest singular value of  Pi (a x .) Pi , where
a = phi_hat / (2 pi rho) and Pi projects onto divergence-free fields with |k| <= 1 / lambda0.
Power iteration from one random start estimates it. That is a numerical estimate on a periodic grid,
not a certified bound: it can fall short of the true maximum. Both sides scale with 1 / wavelength,
so the same estimate applies in turns per own period for any shortest wavelength, and for any
uniform, non-dispersive index.

It says nothing about a wave held by a structure: fields inside a guide or cavity can vary faster
than the free wavelength. `trapped_states.py` covers those by direct simulation.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming.detector import FieldSnapshot

TAU = 2.0 * math.pi
TARGET_TURNS = 2.0
MIN_CELLS_PER_TUBE = 6.0


def loop_limit(box: float = 6.0, n: int = 48, iterations: int = 150, seed: int = 0) -> dict[str, float]:
    """Estimate the most turns per period for light with no wavelength shorter than lambda0.

    Power iteration for the largest singular value of the band-limited circulation operator on a periodic
    box. It converges from below, so the result is a numerical estimate of the maximum, not a certified
    bound. `n` must be even, so that no cell centre lies on the axis.
    """
    if n % 2:
        raise ValueError("loop_limit needs an even n: an odd grid puts a cell centre on the axis")
    h = box / n
    x = (torch.arange(n, dtype=torch.float64) + 0.5) * h - 0.5 * box
    X, Y, Z = torch.meshgrid(x, x, x, indexing="ij")
    rho2 = X * X + Y * Y
    a = torch.stack([-Y / rho2, X / rho2, torch.zeros_like(X)]) / TAU
    f = torch.fft.fftfreq(n, h, dtype=torch.float64)
    K = torch.stack(torch.meshgrid(f, f, f, indexing="ij"))
    k2 = (K**2).sum(0)
    band = k2 <= 1.0 + 1e-9
    safe = torch.where(k2 > 0, k2, torch.ones_like(k2))

    def project(F: torch.Tensor) -> torch.Tensor:
        G = torch.fft.fftn(F, dim=(1, 2, 3)) * band
        G = G - K * ((K * G).sum(0) / safe)
        return torch.fft.ifftn(G, dim=(1, 2, 3)).real

    gen = torch.Generator().manual_seed(seed)
    B = project(torch.randn(3, n, n, n, dtype=torch.float64, generator=gen) * torch.exp(-0.5 * (rho2 + Z * Z)))
    B = B / B.norm()
    sigma = previous = 0.0
    for _ in range(iterations):
        E = project(torch.linalg.cross(B, a, dim=0))
        E = E / E.norm()
        B = project(torch.linalg.cross(a, E, dim=0))
        sigma = float(B.norm())
        B = B / sigma
        if abs(sigma - previous) < 1e-9:
            break
        previous = sigma
    return {"turns_per_period_estimate": sigma, "box": box, "n": n, "cycles_per_lambda0_estimate": TARGET_TURNS / sigma}


def turns_per_period(snap: FieldSnapshot, coords: tuple[np.ndarray, np.ndarray, np.ndarray], radius: float = 0.25) -> float:
    """Energy-weighted turns per T0 about z, inside `radius`, at one instant."""
    xs, ys, zs = coords
    h = float(xs[1] - xs[0])
    X, Y, Z = np.meshgrid(xs, ys, zs, indexing="ij")
    rho = np.maximum(np.hypot(X, Y), 0.5 * h)
    core = X * X + Y * Y + Z * Z < radius * radius
    s_phi = (-Y * snap.S[..., 0] + X * snap.S[..., 1]) / rho
    return float((s_phi / rho)[core].sum() / TAU / max(snap.u_total[core].sum(), 1e-30))


def check_seed(snap: FieldSnapshot, coords, w_tube: float) -> dict[str, object]:
    """The plan's own entry conditions for a supplied loop: right winding, and a resolved tube."""
    h = float(coords[0][1] - coords[0][0])
    turns = turns_per_period(snap, coords)
    cells = w_tube / h
    return {
        "release_turns_per_T0": round(turns, 3),
        "cells_per_tube_width": round(cells, 2),
        "winding_ok": bool(abs(abs(turns) - TARGET_TURNS) <= 0.1),
        "resolved": bool(cells >= MIN_CELLS_PER_TUBE),
        "valid_double_loop": bool(abs(abs(turns) - TARGET_TURNS) <= 0.1 and cells >= MIN_CELLS_PER_TUBE),
    }
