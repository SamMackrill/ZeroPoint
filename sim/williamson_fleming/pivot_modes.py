"""Which spatial scales of the dipole velocities survive in the measurement cube?

The kinetic term is quadratic even for nonlinear dipoles. Use real cosine
modes on the native Yee edges and match the exact half weights on the
vertices of the crop. No periodic seam, spatial averaging or extra solver
dependencies are needed. This is a diagnostic, never a simulation filter.
"""
from functools import lru_cache
import math

import numpy as np
import torch


# 32 intervals per T0, including the endpoints for time integration.
TIMES = np.linspace(23., 24., 33)
CUTOFF = 4.  # cycles / lambda_0
COLUMNS = ("t", "kinetic", "short", "grid_scale")


@lru_cache(maxsize=32)
def basis(n, half):
    """DCT-II on n midpoints, or DCT-I with trapezoid weights on n+1 nodes."""
    k = np.arange(n if half else n+1, dtype=float)
    q = math.sqrt(2/n)*np.cos(math.pi/n*np.outer(k, k+(.5 if half else 0.)))
    q[0] /= math.sqrt(2)
    if not half:
        q[-1] /= math.sqrt(2)
        q[:, [0, -1]] *= .5
    return torch.from_numpy(q)


@lru_cache(maxsize=16)
def masks(n, length):
    """In local x,y,z order, the first axis runs along the measured edge."""
    a, b, c = np.ogrid[:n, :n+1, :n+1]
    short = a*a+b*b+c*c >= (2*length*CUTOFF)**2
    grid_scale = 3*np.maximum(np.maximum(a, b), c) >= 2*n
    return torch.from_numpy(short), torch.from_numpy(grid_scale)


def kinetic(v, sl, h, g):
    """Return kinetic energy and its power in two overlapping spatial bands."""
    n = sl.stop-sl.start
    nodes = slice(sl.start, sl.stop+1)
    power = torch.zeros((n, n+1, n+1), dtype=torch.float64)
    for axis, component in enumerate(v):
        q = component.movedim(axis+1, 1)[:, sl, nodes, nodes].to(torch.float64)
        for i in range(3):
            # Put the axis being transformed last and retain the local order.
            q = (q.movedim(i+1, -1) @ basis(n, i == 0).T).movedim(-1, i+1)
        power += q.square().mean(0)
    power *= h**3/(2*g)
    return (float(power.sum()), *(float(power[m].sum()) for m in masks(n, n*h)))


@lru_cache(maxsize=8)
def dirichlet(n):
    """Orthonormal DST-I and inverse eigenvalues of the unit-spacing -Laplacian."""
    k = np.arange(1, n, dtype=float)
    sine = math.sqrt(2/n)*np.sin(math.pi/n*np.outer(k, k))
    a = 4*np.sin(math.pi*k/(2*n))**2
    inverse = 1/(a[:, None, None]+a[None, :, None]+a[None, None, :])
    return torch.from_numpy(sine), torch.from_numpy(inverse)


def gradient_energy(edges, sl, h, scale):
    """Energy in gradients of potentials that vanish on the crop boundary.

    G is the forward difference from interior vertices to native edges.
    Tangential boundary edges of G phi vanish. In <G phi, F> the only
    samples with nonzero coefficient thus have unit geometrical weight.
    Apply (G^T G)^-1 to G^T F in the sine basis. Powers of 1/h cancel.
    This orthogonal projection leaves a divergence-free interior residual,
    which may include boundary fields. No wraparound or crop taper is used.
    """
    sine, inverse = dirichlet(sl.stop-sl.start)
    inside = slice(sl.start+1, sl.stop)
    div = 0.
    for i, edge in enumerate(edges):
        cut = [inside]*3
        cut[i] = sl
        div = div+torch.diff(edge[(..., *cut)].to(torch.float64), dim=i-3)
    for i in range(-3, 0):
        div = (div.movedim(i, -1) @ sine).movedim(-1, i)
    power = (div.square()*inverse).sum((-3, -2, -1)).mean()
    return float(power)*scale*h**3/2


def vector_energy(components, sl, h, scale, *, faces=False):
    """Native electric or magnetic energy in the cube with exact boundary shares."""
    nodes = slice(sl.start, sl.stop+1)
    total = 0.
    for i, component in enumerate(components):
        q = component.movedim(i, 0)
        if faces:
            v = q[nodes, sl, sl].square().sum((1, 2))
            v[[0, -1]] *= .5
        else:
            v = q[sl, nodes, nodes].square().sum(0)
            v[[0, -1], :] *= .5
            v[:, [0, -1]] *= .5
        total += float(v.sum())
    return total*scale*h**3/2
