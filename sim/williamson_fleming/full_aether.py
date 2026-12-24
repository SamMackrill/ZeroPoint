"""Light in an aether where the pairs carry the whole field (bare share s = 0).

With D = p there is no separate field of empty space, no pivot and no softening. Two ideas
come from Fleming, and their mathematical forms are this lab's:

  * Alignment is bounded. A charge turns a percentage of the pairs, so |p| < 1 (all aligned).
    The restoring field is F(|p|) p with F >= 1 growing as p nears 1.
  * Pairs resist turning, and neighbours turning in opposite directions cost more energy.
    The rotation energy is |v|^2/2g + a^2 |curl v|^2/2g, where a is the reach of the torque.

    dp/dt = v = curl B        g E = w0^2 F p + (1 + a^2 curl curl) dv/dt        dB/dt = -curl E
    so (g + C + a^2 C^2) dB/dt = -w0^2 curl(F p) - g sigma B,    C = curl curl,  g = w0^2

div p is fixed by the charge for all time, so charge cannot pile up in ripples. Slow waves travel
at c. All small waves in open space lie below w0/sqrt(1 + 2 a w0). A charge aligns the pairs near
it, which raises F there, so light can live near the charge above the highest outside frequency.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import time

import numpy as np
import torch

from sim.williamson_fleming.ring_trap import enclosed, tangential
from sim.williamson_fleming.solver_3d import (_edge_mix_avg, _edge_p2_components, _yee_curl_B, _yee_curl_E,
                                              _yee_div_E, _yee_grad_vertex, sample_times)

W0 = 10*math.pi
LAWS = ("share", "rotor", "barrier", "plain", "soft")
BOUNDED = LAWS[:3]


def stiffness(q, law):
    """F as a function of q = |p|^2, for numpy arrays or torch tensors."""
    m = torch if isinstance(q, torch.Tensor) else np
    if law == "plain":
        return m.ones_like(q)
    if law == "soft":
        return .15+.85/(1+9*q)
    if law == "rotor":
        return (1-q)**-.5
    if law == "barrier":
        return 1/(1-q)
    if law == "share":      # p = tanh(field): each pair points one way or the other
        p = m.sqrt(q)
        small = q < 1e-8
        safe = m.where(small, m.ones_like(q)*.5, p)
        return m.where(small, 1+q/3, m.arctanh(safe)/safe)
    raise ValueError(law)


def potential(q, law):
    """Energy density of alignment, with dV/dp = F p (w0^2/g = 1)."""
    m = torch if isinstance(q, torch.Tensor) else np
    if law == "plain":
        return q/2
    if law == "soft":
        return .075*q+.85/18*m.log1p(9*q)
    if law == "rotor":
        return 1-m.sqrt(1-q)
    if law == "barrier":
        return -.5*m.log1p(-q)
    p = m.sqrt(q)
    return p*m.arctanh(p)+.5*m.log1p(-q)


def band_top(a):
    """Highest frequency, in turns per T0, of any small wave far from a charge."""
    return W0/math.tau/math.sqrt(1+2*a*W0)


@dataclass(frozen=True)
class Mode:
    f: float
    l: int
    r: np.ndarray
    p: np.ndarray       # along the shells, unit peak
    p0: np.ndarray
    half: float
    peak: float
    magnetic: float     # share of the wave energy in B
    count: int          # trapped modes with this l


@lru_cache(None)
def mode(law="share", align=.9, width=.12, a=.06, l=1, order=0, span=1.6, points=640, margin=.001) -> Mode | None:
    """Trapped light p = f(r) X_lm round a charge smeared over `width` that aligns pairs up to `align`.

    It counts as trapped if its frequency squared is more than `margin` above that of any wave in open space.
    """
    h = span/points
    r = (np.arange(points)+1)*h
    p0 = enclosed(r, width)/r**2
    p0 *= align/p0.max()
    F = stiffness(p0**2, law)
    A = (np.diag(2/h**2+l*(l+1)/r**2)-np.diag(np.ones(points-1), 1)/h**2-np.diag(np.ones(points-1), -1)/h**2)
    e, Q = np.linalg.eigh(A)
    m = 1+W0**2/e+a*a*e
    T = (Q/np.sqrt(m))@Q.T
    x, V = np.linalg.eigh(T@(F[:, None]*T))
    trapped = np.flatnonzero(x > (1+margin)/(1+2*a*W0))[::-1]
    if len(trapped) <= order:
        return None
    u = T@V[:, trapped[order]]
    c = Q.T@u
    density = np.cumsum(u*u)/(u*u).sum()
    f = u/r
    f /= f[abs(f).argmax()]
    return Mode(W0/math.tau*math.sqrt(x[trapped[order]]), l, r, f, p0, float(np.interp(.5, density, r)),
                float(r[f.argmax()]), float((W0**2/e*c*c).sum()/(m*c*c).sum()/2), len(trapped))


@dataclass(frozen=True)
class Run:
    law: str = "share"
    align: float = .9        # largest share of pairs aligned by the charge
    width: float = .12
    reach: float = .06       # a
    l: int = 1
    m: int = 1
    amplitude: float = .02   # peak p of the light; 1 is full alignment
    n: int = 64
    length: float = 2.
    periods: float = 100.
    every: float = 1.
    noise: float = 0.
    seed: int = 1
    bare: bool = False       # same light, charge removed
    step: float = 1.
    torque: bool = True      # False launches the same light with the neighbour term switched off


COLUMNS = ("t", "energy", "core", "wave", "onward", "peak")


class Aether:
    """Kick-drift-kick on the Yee grid. The constant-coefficient inverse is one FFT per component."""

    def __init__(self, run: Run):
        self.run, n = run, run.n
        self.h = h = run.length/n
        self.xv = -run.length/2+np.arange(n)*h
        self.xc = self.xv+h/2
        k = (2*torch.sin(math.pi*torch.fft.fftfreq(n, dtype=torch.float64))/h)**2
        self.k2 = k[:, None, None]+k[None, :, None]+k[None, None, :n//2+1]
        self.reach = run.reach if run.torque else 0.
        self.M = W0**2+self.k2+(self.reach*self.k2)**2
        self.dt = .006*run.step
        ramp = np.clip((abs(self.xc)-(run.length/2-.35))/.35, 0, 1)**3
        edge = np.clip((abs(self.xv)-(run.length/2-.35))/.35, 0, 1)**3
        loss = lambda x, y, z: torch.from_numpy(W0**2*30*(x[:, None, None]+y[None, :, None]+z[None, None, :]))
        self.loss = [loss(edge, ramp, ramp), loss(ramp, edge, ramp), loss(ramp, ramp, edge)]
        self.p0 = self._settle()
        self.p = [x.clone() for x in self.p0]
        self.B = [torch.zeros_like(x) for x in self.p]
        self.V0 = [potential(q, run.law) for q in _edge_p2_components(*self.p0)]
        self.force0 = self.restoring(self.p0)
        self.t = 0.

    def edges(self):
        return (self.xc, self.xv, self.xv), (self.xv, self.xc, self.xv), (self.xv, self.xv, self.xc)

    def restoring(self, p):
        F = _edge_mix_avg(*(stiffness(q, self.run.law) for q in _edge_p2_components(*p)))
        return [f/3*x for f, x in zip(F, p)]

    def _inverse(self, fields, symbol):
        return torch.fft.irfftn(torch.fft.rfftn(torch.stack(fields), dim=(1, 2, 3))/symbol, s=(self.run.n,)*3, dim=(1, 2, 3))

    def _settle(self):
        """Static alignment: div p = charge on the grid, then relax curl(F p) to zero at fixed charge."""
        run, n = self.run, self.run.n
        if run.bare:
            return [torch.zeros((n,)*3, dtype=torch.float64) for _ in range(3)]
        r = np.linspace(1e-3, 1, 4000)
        scale = run.align/(enclosed(r, run.width)/r**2).max()
        X, Y, Z = np.meshgrid(self.xv, self.xv, self.xv, indexing="ij")
        # p = scale enclosed/r^2, so the charge density is scale 4 pi times a unit Gaussian.
        rho = torch.from_numpy(scale*4*math.pi*np.exp(-(X*X+Y*Y+Z*Z)/(2*run.width**2))/(2*math.pi*run.width**2)**1.5)
        rho -= rho.mean()       # the box carries the opposite charge spread thinly
        k2 = self.k2.clone()
        k2[0, 0, 0] = 1
        phi = torch.fft.irfftn(-torch.fft.rfftn(rho)/k2, s=(n,)*3)
        p = list(_yee_grad_vertex(phi, 1/self.h))
        # Radial stiffness d(F p)/dp sets the largest stable relaxation step.
        a = np.linspace(0, run.align, 2001)
        stiff = float(np.gradient(stiffness(a*a, run.law)*a, a).max())
        for _ in range(4000):
            c = _yee_curl_E(*self.restoring(p), 1/self.h)
            step = _yee_curl_B(*self._inverse(list(c), k2), 1/self.h)
            p = [x-1.2/stiff*y for x, y in zip(p, step)]
            if max(float(y.abs().max()) for y in step) < 1e-13:
                break
        self.residual = max(float(y.abs().max()) for y in step)
        self.charge_error = float((_yee_div_E(*p, 1/self.h)-rho).abs().max()/rho.abs().max())
        return p

    def kick(self, dt):
        # Subtract the static force. It is curl-free up to the relaxation residual.
        c = _yee_curl_E(*(x-y for x, y in zip(self.restoring(self.p), self.force0)), 1/self.h)
        rate = self._inverse([-W0**2*x-s*b for x, s, b in zip(c, self.loss, self.B)], self.M)
        self.B = [b+dt*x for b, x in zip(self.B, rate)]

    def advance(self, steps):
        if steps == 0:
            return
        self.kick(self.dt/2)
        for i in range(steps):
            self.p = [x+self.dt*v for x, v in zip(self.p, _yee_curl_B(*self.B, 1/self.h))]
            # Stop before the bounded laws are used past their limit, where they have no meaning.
            if self.run.law in BOUNDED and not max(float(q.max()) for q in _edge_p2_components(*self.p)) < 1:
                raise FloatingPointError("The pairs passed full alignment")
            self.kick(self.dt if i < steps-1 else self.dt/2)
        self.t += steps*self.dt
        if not all(torch.isfinite(x).all() for x in self.p+self.B):
            raise FloatingPointError("The fields are no longer finite")

    def velocity(self):
        return _yee_curl_B(*self.B, 1/self.h)

    def energy(self):
        """Energy of the departure from the settled state, and the native edge density of its pair part."""
        v = self.velocity()
        w = _yee_curl_E(*v, 1/self.h)
        q = _edge_p2_components(*self.p)
        pair = [x*x/(2*W0**2)+(potential(a, self.run.law)-V)/3-f*(y-y0)
                for x, a, V, f, y, y0 in zip(v, q, self.V0, self.force0, self.p, self.p0)]
        face = [b*b/2+(self.reach*c)**2/(2*W0**2) for b, c in zip(self.B, w)]
        return pair, face


def simulate(run: Run, engine=None):
    start = time.perf_counter()
    trapped = mode("share" if run.law in ("plain", "soft") else run.law, run.align, run.width, run.reach, run.l)
    if trapped is None:
        raise ValueError("This charge holds no such light")
    sim = (engine or Aether)(run)
    w, X = math.tau*trapped.f, tangential(run.l, run.m)
    P = []
    for part in (np.real, np.imag):
        q = []
        for i, pts in enumerate(sim.edges()):
            x = np.meshgrid(*pts, indexing="ij")
            r = np.sqrt(sum(c*c for c in x))
            q.append(torch.from_numpy(run.amplitude*part(X(*x)[i])*np.interp(r, trapped.r, trapped.p, left=0, right=0)))
        P.append(q)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    def potential_of(v):    # B with curl B = v, dropping any part of v that has divergence
        return list(sim._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))
    P = [list(_yee_curl_B(*potential_of(q), 1/sim.h)) for q in P]
    norm = [sum(float((a*a).sum()) for a in q) for q in P]
    sim.p = [a+b for a, b in zip(sim.p0, P[0])]
    v = [w*a for a in P[1]]
    if run.noise:
        rng = np.random.default_rng(run.seed)
        K, phase = rng.normal(size=(12, 3))*12, rng.uniform(0, math.tau, (12, 3))
        for i, pts in enumerate(sim.edges()):
            x = np.meshgrid(*pts, indexing="ij")
            push = np.exp(-sum(c*c for c in x)/(2*.2**2))*sum(np.cos(a[0]*x[0]+a[1]*x[1]+a[2]*x[2]+b[i])
                                                              for a, b in zip(K, phase))
            v[i] = v[i]+torch.from_numpy(run.noise*run.amplitude*w/math.sqrt(6)*push)
    sim.B = potential_of(v)
    edge_in = [torch.from_numpy(np.sum(np.array(np.meshgrid(*p, indexing="ij"))**2, 0) < .45**2) for p in sim.edges()]
    faces = (sim.xv, sim.xc, sim.xc), (sim.xc, sim.xv, sim.xc), (sim.xc, sim.xc, sim.xv)
    face_in = [torch.from_numpy(np.sum(np.array(np.meshgrid(*p, indexing="ij"))**2, 0) < .45**2) for p in faces]
    rows, done, failed = [], 0, None
    for target in np.rint(sample_times(run.periods, run.every)/sim.dt).astype(int):
        try:
            sim.advance(int(target-done))
        except FloatingPointError:
            failed = round(int(target)*sim.dt, 3)    # some pairs passed full alignment since the last sample
            break
        done = target
        pair, face = sim.energy()
        total = sum(float(x.sum()) for x in pair+face)*sim.h**3
        core = sum(float(x[k].sum()) for x, k in zip(pair+face, edge_in+face_in))*sim.h**3
        off, vel = [a-b for a, b in zip(sim.p, sim.p0)], sim.velocity()
        dot = lambda a, q, k: sum(float((x*y).sum()) for x, y in zip(a, q))/k if k > 0 else 0.
        c = [dot(off, q, k) for q, k in zip(P, norm)]
        d = [dot(vel, q, k*w) for q, k in zip(P, norm)]
        both = 2 if norm[1] > 0 else 1
        rows.append([sim.t, total, core, math.sqrt((c[0]**2+c[1]**2+d[0]**2+d[1]**2)/both),
                     math.hypot(c[0]+d[1], c[1]-d[0])/both, float(torch.sqrt(sum(x*x for x in off)).max())])
    return dict(config=run.__dict__, f=trapped.f, dt=sim.dt, seconds=time.perf_counter()-start, failed=failed,
                settle=getattr(sim, "residual", 0.), rows=np.round(rows, 10).tolist())


ALPHA = 1/137.035999


def electron_test(a, width, law="share", align=.9, points=640, span=None, margin=.001):
    """Hold the trap up against Fleming's electron, in units where nothing depends on absolute size.

    He puts the rotation at c/(2 pi R) with R half a Compton wavelength, so the pattern moves at c at R.
    Given a unit charge Q, hbar = Q^2/(4 pi alpha) in these units (eps0 = c = 1).
    """
    k = math.sqrt(W0/a)
    m = mode(law, align, width, a, 1, 0, span or max(1.6, 8*width, 25/k), points, margin)
    if m is None:
        return None
    r, h, w = m.r, m.r[1]-m.r[0], math.tau*m.f
    F, shell = stiffness(m.p0**2, law), 4*math.pi*r*r*h
    scale = align/(enclosed(r, width)/r**2).max()
    hbar = (4*math.pi*scale)**2/(4*math.pi*ALPHA)
    static = float((potential(m.p0**2, law)*shell).sum())
    # Kinetic and stored energy are equal on average. <|X_11|^2> over the sphere and a turn is 2/3.
    unit = float((F*m.p**2*shell).sum())*2/3
    mass = math.pi*hbar/m.peak      # m c^2 of a particle whose half Compton wavelength is the peak radius
    return dict(a=a, width=width, f=m.f, half=m.half, radius=m.peak, crest=w*m.peak, static=static/mass,
                quantum=hbar*w/mass, needed=math.sqrt(hbar*w/unit), light=unit/static)


def heavier_mode(*args, **kwargs):
    """(f, half radius, trapped?) of heavier_shape()."""
    return heavier_shape(*args, **kwargs)[:3]


def heavier_shape(beta, law="share", align=.9, width=.12, a=.06, l=1, span=1.6, points=640, neighbours=True):
    """Highest frequency of light round a charge if turned pairs also resist turning more, and its half radius.

    The resistance to turning is multiplied by F^beta, where F is the growth of the resistance to further
    alignment. beta = 0 is the model above. With `neighbours` the torque between neighbours grows too.
    Returns (f, half radius, trapped?, r, p along the shells with unit peak).
    """
    h = span/points
    r = (np.arange(points)+1)*h
    p0 = enclosed(r, width)/r**2
    p0 *= align/p0.max()
    F = stiffness(p0**2, law)
    G = F**beta
    A = (np.diag(2/h**2+l*(l+1)/r**2)-np.diag(np.ones(points-1), 1)/h**2-np.diag(np.ones(points-1), -1)/h**2)
    # Energy of |curl v|^2 weighted by G, with (u')^2 on the half points.
    g = np.interp((np.arange(points+1)+.5)*h, r, G) if neighbours else np.ones(points+1)
    D = (np.eye(points+1, points)-np.eye(points+1, points, -1))/h
    N = D.T@(g[:, None]*D)+np.diag((G if neighbours else np.ones(points))*l*(l+1)/r**2)
    M = W0**2*np.linalg.inv(A)+np.diag(G)+a*a*N
    L = np.linalg.cholesky((M+M.T)/2)
    K = np.linalg.solve(L, np.linalg.solve(L, np.diag(F)).T)
    x, V = np.linalg.eigh((K+K.T)/2)
    u = np.linalg.solve(L.T, V[:, -1])
    c, p = np.cumsum(u*u), u/r
    p = p/p[abs(p).argmax()]
    return W0/math.tau*math.sqrt(x[-1]), float(np.interp(.5, c/c[-1], r)), bool(x[-1] > 1.001/(1+2*a*W0)), r, p
