"""Conservative nearest-neighbour experiments on Yee cells and edges.

C averages the four parallel edges of each component. A positive-axis link
A=Cp_i, B=Cp_j contributes c_d²/(2 g h²) times Phi to the energy density.
The force goes back to edges with C*, the transpose of the same average.

centred   |A-B|², to control for the interpolation alone
active    w(A) w(B) |A-B|²
angle     w(A) w(B) 2 (|A| |B| - A.B)

w(A) = |A|²/(1+|A|²) uses the medium's own opening scale Ps=1. Closed
ends decouple smoothly. The angle law costs nothing for aligned, unequal
openings. It favours local alignment without a preferred axis or handedness.
The native variant of the active law uses parallel edges directly and
averages the squared components for w. This retains alternating rows.
These laws model alignment phenomenologically.

The optional variance test adds lambda times the difference between the
edge and centred springs. Their difference is a nonnegative sum of local
variances, O(h²) for smooth fields. Here we subtract the centred part.
TrapSim adds the corresponding edge term, including its current.
"""
from __future__ import annotations

import torch

from sim.williamson_fleming.solver_3d import _edge_mix_avg, _edge_p2_components, _edges_to_centres

CELL_LAWS = {"centred": 1, "active": 2, "angle": 3}
NATIVE = 4


def link(a, b, law):
    """Return Phi and its two half-gradients, including changes in activation."""
    delta = a-b
    if law == "centred":
        return delta.square().sum(-1), delta, -delta

    aa, bb = a.square().sum(-1, keepdim=True), b.square().sum(-1, keepdim=True)
    ia, ib = 1/(1+aa), 1/(1+bb)
    wa, wb = aa*ia, bb*ib
    if law == "angle":
        # Rearrange w(A) / |A| as |A| / (1 + |A|²), also valid at zero.
        ab = aa.sqrt()*bb.sqrt()
        cost = 2*(ab-(a*b).sum(-1, keepdim=True)).clamp_min(0)
        da = ab*ia*a - wa*b
        db = ab*ib*b - wb*a
    elif law == "active":
        cost = delta.square().sum(-1, keepdim=True)
        da, db = wa*delta, -wb*delta
    else:
        raise ValueError(f"Unknown cell bond {law!r}")
    return ((wa*wb*cost).squeeze(-1),
            wb*(da + ia.square()*cost*a), wa*(db + ib.square()*cost*b))


def _average(x, axis, shift=-1):
    return (x + torch.roll(x, shift, axis)) * .5


def adjoint(f):
    """Map a vector of cell derivatives back to the three Yee edge arrays."""
    return [_average(_average(f[..., i], (i+1) % 3, 1), (i+2) % 3, 1) for i in range(3)]


def _work_flux(f, v, flux):
    """Account for spreading the work of a cell force over the incident edges.

    For one averaging axis M, f Mv - M(v M*f) is a backward difference
    of (f_i - f_{i+1}) v_{i+1}/4. Apply twice, averaging both possible
    orders around the face so the diagnostic respects lattice symmetry.
    """
    def difference(x, u, axis):
        return (torch.roll(x, -1, axis)-x)*torch.roll(u, -1, axis)

    for i, speed in enumerate(v):
        x = f[..., i]
        j, k = (i+1) % 3, (i+2) % 3
        for a, b in ((j, k), (k, j)):
            flux[a] += .25*(difference(x, _average(speed, b), a)
                            + _average(difference(_average(x, b, 1), speed, a), b))


def response(p, law, v=None, variance_penalty=0.):
    """Return dimensionless energy, half-gradient and optional forward flux.

    Multiply the first by c_d²/(2 g h²), the second (after the adjoint)
    by -c_d²/h² for acceleration and the last by c_d²/(2 g h).
    """
    x = _edges_to_centres(*p)
    velocity = _edges_to_centres(*v) if v is not None else None
    energy = torch.zeros_like(p[0])
    gradient = torch.zeros_like(x)
    flux = []
    for axis in range(3):
        other = torch.roll(x, -1, axis)
        cost, da, db = link(x, other, law)
        if variance_penalty:
            diff = x-other
            cost = cost - variance_penalty*diff.square().sum(-1)
            da, db = da-variance_penalty*diff, db+variance_penalty*diff
        energy += _average(cost, axis, 1)
        gradient += da + torch.roll(db, 1, axis)
        if velocity is not None:
            flux.append((da*velocity - db*torch.roll(velocity, -1, axis)).sum(-1))
    if velocity is not None:
        _work_flux(gradient, v, flux)
    return energy, gradient, flux


def mix_current(force, rate):
    """Face power from redistributing work through the softening stencil M.

    For any edge arrays f and r, C[f M r - r M f] is minus the backward
    difference of this current. Each i,j part of M factors into two one-axis
    averages, one forward and one backward.
    """
    components = []
    for i in range(3):
        j, k = (i+1) % 3, (i+2) % 3
        def term(a, b):
            on_vertices = _average(b[j], j, 1)+_average(b[k], k, 1)
            return (torch.roll(a[i], -1, i)-a[i])*torch.roll(on_vertices, -1, i)

        components.append(.25*_average(_average(term(force, rate)-term(rate, force), j), k))
    return components


def native_response(p, v=None):
    """Open-pair spring on parallel edges, with no averaging of the signed dipoles.

    M is the same self-adjoint stencil used by the onsite potential. Each
    component link costs w(M p²)_i w(M p²)_j (p_j-p_i)². Squaring before
    averaging prevents alternating edge values from looking like closed pairs.
    """
    q = _edge_p2_components(*p)
    w = [x/(1+x) for x in q]
    dw = [(1+x).reciprocal().square() for x in q]
    direct, weight_grad, local_energy = [[torch.zeros_like(x) for x in p] for _ in range(3)]
    if v is not None:
        rate = [x*y for x, y in zip(p, v)]
        mixed = _edge_mix_avg(*rate)
    flux = []
    for d in range(3):
        def ahead(x):
            return torch.roll(x, -1, d)

        def back(x):
            return torch.roll(x, 1, d)

        powers = []
        for i, x in enumerate(p):
            delta = ahead(x)-x
            pair = w[i]*ahead(w[i])
            da = dw[i]*ahead(w[i])*delta.square()
            db = w[i]*ahead(dw[i])*delta.square()
            local_energy[i] += _average(pair*delta.square(), d, 1)
            weight_grad[i] += da+back(db)
            direct[i] += back(pair*delta)-pair*delta
            if v is not None:
                powers.append(da*mixed[i]-db*ahead(mixed[i])-pair*delta*(v[i]+ahead(v[i])))
        if v is not None:
            flux.append(_edges_to_centres(*powers).sum(-1))
    if v is not None:
        flux = [j+2*m for j, m in zip(flux, mix_current(weight_grad, rate))]
    force = [a+x*b for a, x, b in zip(direct, p, _edge_mix_avg(*weight_grad))]
    return _edges_to_centres(*local_energy).sum(-1), force, flux


def bond_response(p, law, v=None, variance_penalty=0.):
    """Common interface with gradients on the native edges for both stencils."""
    if law == "native":
        return native_response(p, v)
    energy, grad, flux = response(p, law, v, variance_penalty)
    return energy, adjoint(grad), flux


def fields(p, v, law, h, c2, g, variance_penalty=0.):
    energy, _, flux = bond_response(p, law, v, variance_penalty)
    centred = torch.stack([_average(j, i, 1) for i, j in enumerate(flux)], -1)
    return (energy*(c2/(2*g*h*h))).numpy(), (centred*(c2/(2*g*h))).numpy()
