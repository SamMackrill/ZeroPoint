"""Record light held round a central charge in full 3D, with no pivot."""
from __future__ import annotations

from dataclasses import dataclass
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import ring_trap as rt, self_trap as st
from sim.williamson_fleming.solver_3d import _yee_curl_E, _yee_helmholtz_project_edges
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim

# wave: size of the trapped wave. onward: the part still travelling the way it was launched.
SHELL_COLUMNS = ("t", "energy", "wave", "onward", "misfit")


@dataclass(frozen=True)
class ShellRun:
    charge: float = .3       # radius at which the settled pairs open to Ps
    l: int = 1
    m: int = 1
    amplitude: float = .1    # peak p of the light, in Ps
    n: int = 80
    length: float = 2.
    periods: float = 40.
    every: float = 1.
    noise: float = 0.        # random dipole push, share of the light's peak p
    seed: int = 1
    share: float = st.SHARE
    zeta: float = st.ZETA
    bare: bool = False       # launch the same light with the charge taken away
    shift: float = 1.        # launch frequency relative to the mode
    coupling: float = 0.     # same-sense neighbour spring, wave speed in c
    width: float = .09       # smearing of the charge


def cases():
    for n in (60, 80, 120):
        yield f"hold/{n}", ShellRun(n=n, periods=100.)
    yield "hold/bare", ShellRun(periods=100., bare=True)
    yield "hold/linear", ShellRun(periods=100., zeta=0.)
    yield "hold/plain", ShellRun(periods=100., m=0)
    yield "hold/two", ShellRun(periods=100., l=2, m=2)
    yield "hold/twofine", ShellRun(n=120, periods=100., l=2, m=2)
    yield "hold/small", ShellRun(periods=100., charge=.2)
    yield "hold/share0.2", ShellRun(periods=100., charge=.5, share=.2, n=96, length=2.4)
    for a in (.2, .3, .5, .7, 1.):
        yield f"loud/{a}", ShellRun(periods=100., amplitude=a)
    for a in (.3, .5):
        yield f"loud/{a}fine", ShellRun(periods=100., amplitude=a, n=112)
    for c in (.01, .03, .1):
        yield f"torque/{c}", ShellRun(periods=40., coupling=c)
        yield f"torque/{c}fine", ShellRun(periods=40., coupling=c, n=112)
    yield "strong/0.1", ShellRun(periods=100., amplitude=.5, coupling=.1)
    yield "strong/0.3", ShellRun(periods=100., amplitude=.5, coupling=.3)
    yield "strong/0.3fine", ShellRun(periods=100., amplitude=.5, coupling=.3, n=112)
    yield "push/none", ShellRun(periods=400., every=4.)
    yield "push/quiet", ShellRun(periods=400., every=4., noise=.3, amplitude=.05)
    yield "push/80", ShellRun(periods=400., every=4., noise=.3)
    yield "push/112", ShellRun(periods=400., every=4., noise=.3, n=112)
    yield "push/seed2", ShellRun(periods=400., every=4., noise=.3, seed=2)


def simulate_shell(run: ShellRun):
    start = time.perf_counter()
    mode = rt.shell(run.charge, run.l, 0, run.share, width=run.width)
    if mode is None:
        raise ValueError("This charge holds no such light")
    w = mode.w*run.shift
    sim = TrapSim(TrapConfig(seed="vortex0", amplitude=0., share=run.share, f0=st.W0/math.tau, zeta=run.zeta, n=run.n,
                             box=run.length, absorber=.3, charge=0. if run.bare else run.charge,
                             coupling=run.coupling, charge_width=run.width,
                             relax=6., dtype="float64"))
    h, xv, xc = sim.h, sim.xv, sim.xc
    X = rt.tangential(run.l, run.m)
    def sample(which, profile):
        out = []
        for i, pts in enumerate(((xc, xv, xv), (xv, xc, xv), (xv, xv, xc))):
            q = np.meshgrid(*pts, indexing="ij")
            r = np.sqrt(sum(a*a for a in q))
            out.append(torch.from_numpy(which(X(*q)[i])*np.interp(r, mode.r, profile, right=0.)))
        return out
    # p follows cos(w t) Re + sin(w t) Im. Rescale so that p, not E, has the given peak.
    top = (mode.f*mode.chi).max()
    scale = run.amplitude/top
    P = [[-scale*a for a in sample(part, mode.f*mode.chi)] for part in (np.real, np.imag)]
    E = [[scale*a for a in sample(part, mode.f)] for part in (np.real, np.imag)]
    # The light carries no charge of its own, so remove the grid's small divergence from D.
    D = [list(_yee_helmholtz_project_edges(*[run.share*e+p for e, p in zip(E[k], P[k])], h)[:3]) for k in (0, 1)]
    # E(t) = E0 cos wt + E1 sin wt, so B(0) = curl E1/w.
    B = [b/w for b in _yee_curl_E(*E[1], 1/h)]
    p, v = P[0], [w*a for a in P[1]]
    if run.noise:
        rng = np.random.default_rng(run.seed)
        K, phase = rng.normal(size=(12, 3))*12, rng.uniform(0, math.tau, (12, 3))
        k = run.noise*run.amplitude/math.sqrt(6)
        for i, pts in enumerate(((xc, xv, xv), (xv, xc, xv), (xv, xv, xc))):
            q = np.meshgrid(*pts, indexing="ij")
            env = np.exp(-sum(a*a for a in q)/(2*.2**2))
            push = sum(np.cos(a[0]*q[0]+a[1]*q[1]+a[2]*q[2]+b[i]) for a, b in zip(K, phase))
            v[i] = v[i]+torch.from_numpy(k*w*env*push)
    base_p = sim.p_eq or [torch.zeros_like(a) for a in p]
    base_D = sim.D_eq or [torch.zeros_like(a) for a in p]
    sim.D = [a+b for a, b in zip(base_D, D[0])]
    sim.p = [a+b for a, b in zip(base_p, p)]
    sim.v, sim.B = v, B
    norm = [sum(float((a*a).sum()) for a in q) for q in P]
    steps = np.rint(np.arange(round(run.periods/run.every)+1)*run.every/sim.dt).astype(int)
    rows, done = [], 0
    for step in steps:
        sim.advance(int(step-done))
        done = step
        u = sim.energy()
        off = [a-b for a, b in zip(sim.p, base_p)]
        c = [sum(float((a*b).sum()) for a, b in zip(off, q))/k if k > 0 else 0. for q, k in zip(P, norm)]
        # The velocity gives each pattern's other quadrature.
        d = [sum(float((a*b).sum()) for a, b in zip(sim.v, q))/(k*w) if k > 0 else 0. for q, k in zip(P, norm)]
        both = 2 if norm[1] > 0 else 1
        wave = math.sqrt((c[0]**2+c[1]**2+d[0]**2+d[1]**2)/both)
        onward = math.hypot(c[0]+d[1], c[1]-d[0])/both
        rest = sum(float(((a-c[0]*x-c[1]*y)**2).sum()) for a, x, y in zip(off, *P))
        rows.append([sim.t, u, wave, onward, math.sqrt(rest/max(norm))])
    out = dict(config=run.__dict__, mode=mode.summary(), dt=sim.dt, seconds=time.perf_counter()-start,
               rows=np.round(rows, 9).tolist())
    return out
