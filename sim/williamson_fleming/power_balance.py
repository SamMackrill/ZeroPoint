"""Independent, locally conservative power audit for the 3D single-pair model.

The lab normally interpolates E and B before crossing them. At short
wavelengths that can lose correlations. Here each face carries the products
obtained by differentiating the native energy map. The discrete divergence
closes cell by cell before time discretization and absorption. The circulation
of a local current is not unique, so use this as a sensitivity check.
"""
import math

import numpy as np
import torch

from sim.williamson_fleming.neighbour_bonds import bond_response, mix_current
from sim.williamson_fleming.solver_3d import _edge_p2_components, _softening_F_1d
from sim.williamson_fleming.trapped_states import bond_fields


def _next(x, i):
    return torch.roll(x, -1, i)


def _mean(x, i):
    return .5*(x+_next(x, i))


def _yee_faces(E, B, p, v, h, w0, g, zeta):
    """Power across the upper x,y,z faces per unit area, excluding neighbour bonds.

    Tangential E lies on each face's bounding edges. Average B to those
    edges, multiply there, then average products. The softened potential is
    shared between *different* edge components. Its work redistribution
    follows from f M u - M(u M* f), with M a forward two-point average.
    For an i,j pair, the edge-mixing stencil factors as M_i M_j*.
    """
    force = [_softening_F_1d(q, zeta, 1.) for q in _edge_p2_components(*p)]
    rate = [a*b for a, b in zip(p, v)]
    current = mix_current(force, rate)
    result = []
    for i in range(3):
        j, k = (i+1) % 3, (i+2) % 3
        em = (_mean(_next(E[j], i)*_mean(B[k], i), k)
              - _mean(_next(E[k], i)*_mean(B[j], i), j))
        result.append(em + (h*w0*w0/(3*g))*current[i])
    return torch.stack(result, -1).numpy()


def face_flux(sim, region=None):
    """Return the upper-face currents, plus a one-cell lower halo for a crop."""
    if sim.E_eq is not None or sim.cfg.pairs != 1 or sim.cfg.lifetime:
        raise ValueError("Power audit requires uncharged single dipoles")
    sim._ensure_host()
    sl = slice(None)
    keep = (sl,)*3
    if region is not None:
        if region.start < 3 or region.stop+3 > sim.cfg.n:
            raise ValueError("Power audit needs a three-cell halo")
        sl = slice(region.start-3, region.stop+3)
        keep = (slice(2, -3),)*3

    def crop(x):
        return [a[sl, sl, sl] for a in x]

    D, B, p, v = map(crop, (sim._D, sim._B, sim._p, sim._v))
    E = [(d-x)/sim.s for d, x in zip(D, p)]
    J = _yee_faces(E, B, p, v, sim.h, sim.w0, sim.g, sim.cfg.zeta)
    if sim.edge_c2:
        J += bond_fields(p, v, sim.h, sim.edge_c2, sim.g, faces=True)[1]
    if sim.c2 and sim.cfg.bond != "edge":
        _, _, current = bond_response(p, sim.cfg.bond, v, sim.cfg.variance_penalty)
        J += (sim.c2/(2*sim.g*sim.h))*torch.stack(current, -1).numpy()
    return J[keep]


def adjacent_faces(faces):
    """Upper and lower currents for each cell, excluding the lower halo."""
    upper = faces[1:, 1:, 1:]
    lower = np.stack((faces[:-1, 1:, 1:, 0], faces[1:, :-1, 1:, 1], faces[1:, 1:, :-1, 2]), -1)
    return upper, lower


class PowerAudit:
    """Integrate flux on the stair-stepped core and compare two circulation estimates."""
    def __init__(self):
        self.samples = []

    def __call__(self, sim, release, region, row):
        faces = face_flux(sim, region)
        mask = sim.core[region, region, region]
        x, y, _ = sim.R[region, region, region][mask].T
        upper, lower = adjacent_faces(faces)
        plus, minus = upper[mask], lower[mask]
        if not self.samples:
            # Only count exposed faces. Interior neighbour exchanges must
            # cancel before splitting inward and outward directions.
            self.high = np.column_stack([~np.roll(mask, -1, i)[mask] for i in range(3)])
            self.low = np.column_stack([~np.roll(mask, 1, i)[mask] for i in range(3)])
        through = np.concatenate([plus[self.high], -minus[self.low]])
        outward = through.clip(min=0).sum(dtype=np.float64)*sim.h**2/release
        inward = (-through).clip(min=0).sum(dtype=np.float64)*sim.h**2/release
        sx, sy, _ = (.5*(plus+minus)).T
        omega = (x*sy-y*sx)/np.maximum(x*x+y*y, (sim.h/2)**2)
        q = omega.sum()*sim.h**3/(math.tau*release)
        self.samples.append((row[0], row[1], outward, inward, q, row[1]*(row[7]-row[8])))

    def result(self, display_times):
        t, core, outward, inward, face, standard = np.array(self.samples).T
        display = np.asarray(display_times)
        edges = np.r_[t[0], (display[1:]+display[:-1])*.5, t[-1]]

        def bin_means(values):
            # Integrate linearly between solver snapshots. End bins have
            # half width, so a trapezoidal sum on the replay clock closes.
            knots = np.unique(np.r_[edges, t])
            v = np.interp(knots, t, values)
            cumulative = np.r_[0, np.cumsum((v[1:]+v[:-1])*.5*np.diff(knots))]
            return np.diff(cumulative[np.searchsorted(knots, edges)])/np.diff(edges)

        rates = np.column_stack([bin_means(outward), bin_means(inward)])
        flux = (rates[:, 0]-rates[:, 1]) @ np.diff(edges)
        stride = round(.5 / np.diff(t).mean())
        return dict(loss=float(core[0]-core[-1]), outward=float(flux),
                    residual=float(core[0]-core[-1]-flux), face_transport=float(face.mean()),
                    transport=float(standard.mean()), half_T0_transport=float(standard[::stride].mean()),
                    face_rates=rates.round(10).tolist())
