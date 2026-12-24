"""Light that traps itself where the pairs carry the whole field: no charge, no pivot, no softening.

Strong light lines pairs up towards their limit and stiffens them, so its frequency rises above the
ceiling for small waves (see full_aether.py). It then cannot spread as small waves.

Search: write p = Re(P exp(-i w t)) and keep the first harmonic. States are the stationary points of the
cycle-averaged alignment energy V at fixed action N = <P, M/C P>. V is convex, so the update
P <- curl M^-1 curl dV/dP, rescaled to N, can only raise V. It uses the solver's own grid operators.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.ring_trap import tangential
from sim.williamson_fleming.solver_3d import _edge_p2_components, _yee_curl_B, _yee_curl_E

PHASES = 8


def seed(sim, l=1, m=1, size=.15):
    """A divergence-free starting shape with spin m about z."""
    X, out = tangential(l, m), []
    for i, pts in enumerate(sim.edges()):
        x = np.meshgrid(*pts, indexing="ij")
        r = np.sqrt(sum(c*c for c in x))+1e-9
        out.append(torch.from_numpy(X(*x)[i]*(r/size)**l*np.exp(-(r/size)**2/2)))
    return out


def curls(sim, G):
    """curl M^-1 curl G for a complex G."""
    parts = []
    for part in (lambda x: x.real, lambda x: x.imag):
        c = _yee_curl_E(*(part(x).contiguous() for x in G), 1/sim.h)
        parts.append(_yee_curl_B(*sim._inverse(list(c), sim.M), 1/sim.h))
    return [torch.complex(a, b) for a, b in zip(*parts)]


def force(sim, P):
    """First harmonic of F(|p|) p over a cycle, the cycle-averaged V and the largest |p|."""
    G, V, top = [torch.zeros_like(x) for x in P], 0., 0.
    for j in range(PHASES):
        z = complex(math.cos(math.tau*j/PHASES), -math.sin(math.tau*j/PHASES))
        p = [(x*z).real.contiguous() for x in P]
        q = _edge_p2_components(*p)
        top = max(top, max(float(x.max()) for x in q))
        if top >= 1:
            raise FloatingPointError("full alignment")
        for g, f in zip(G, sim.restoring(p)):
            g += f*z.conjugate()*2/PHASES
        V += sum(float(fa.potential(x, sim.run.law).sum()) for x in q)/3/PHASES*sim.h**3
    return G, V, math.sqrt(top)


def norm(P):
    return math.sqrt(sum(float((x.abs()**2).sum()) for x in P))


def find(sim, P, peak, iterations=4000, tolerance=1e-6, hold=150, stretch=1.9, log=None):
    """Climb at fixed peak |P| for `hold` rounds to choose a size, then at the action that leaves.

    The resting state can be a saddle of V, which the climb approaches and then slides off. So keep the
    state with the smallest residual and stop once the residual has doubled from there.

    Returns the state and rows of (round, V, frequency, residual, largest |p|)."""
    history, kept, back, best = [], None, None, (math.inf, None, 0)
    for i in range(iterations):
        if i < hold:
            biggest = max(float(x.abs().max()) for x in P)
            P = [x*peak/biggest for x in P]
        else:
            if kept is None:
                kept = action(sim, P)
            P = [x*math.sqrt(kept/action(sim, P)) for x in P]
        try:
            G, V, top = force(sim, P)
        except FloatingPointError:
            if back is None or stretch < .05:
                raise
            stretch /= 2
            P = [x+stretch*(y-x) for x, y in zip(*back)]
            continue
        Q = curls(sim, G)       # (w/w0)^2 P at a stationary point
        x = norm(Q)/norm(P)
        Q = [q/x for q in Q]
        residual = norm([q-p for q, p in zip(Q, P)])/norm(P)
        history.append((i, V, fa.W0/math.tau*math.sqrt(x), residual, top))
        if log and i % log == 0:
            print(*history[-1], flush=True)
        if i > hold and residual < best[0]:
            best = residual, P, len(history)
        if residual < tolerance and i > hold or i > hold+200 and residual > 2*best[0]:
            break
        back = P, Q
        P = [p+stretch*(q-p) for p, q in zip(P, Q)]
    return best[1], history[:best[2]]


def action(sim, P):
    """<P, M/C P>, summed over cells."""
    total, k2 = 0., sim.k2.clone()
    k2[0, 0, 0] = 1
    for part in (lambda x: x.real, lambda x: x.imag):
        p = [part(x).contiguous() for x in P]
        c = sim._inverse(p, k2/sim.M)
        total += sum(float((a*b).sum()) for a, b in zip(p, c))
    return total*sim.h**3


def launch(sim, P, w):
    """Set the solver to the found state at t = 0."""
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    sim.p = [x.real.contiguous().clone() for x in P]
    v = [w*x.imag.contiguous() for x in P]
    sim.B = list(sim._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))


def describe(sim, P):
    """Energy, half-energy radius (of |P|^2) and spin about z over energy/frequency."""
    r2 = [sum(c*c for c in np.meshgrid(*p, indexing="ij")) for p in sim.edges()]
    d = [x.abs().numpy()**2 for x in P]
    r, d = np.sqrt(np.concatenate([x.ravel() for x in r2])), np.concatenate([x.ravel() for x in d])
    order = np.argsort(r)
    c = np.cumsum(d[order])
    return float(r[order][np.searchsorted(c, c[-1]/2)]), float(d[r > sim.run.length/2-.35].sum()/d.sum())
