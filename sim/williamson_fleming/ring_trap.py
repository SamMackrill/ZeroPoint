"""Exact ring-shaped trapped light, and light trapped round a central charge.

Free ring (needs the pivot). Give the turning field of self_trap.py `m` extra turns round the axis:

    E = f(rho, z) (cos a, sin a, 0)     p = -P (cos a, sin a, 0)     a = w t + m phi
    f_rr + f_r/rho + f_zz - m^2 f/rho^2 + w^2 (s f - P) = 0

|p| is constant at every point, so this solves the full nonlinear equations. Each unit of action
N = J_round carries one unit of field spin and -m units of orbital turning, so J = (1 - m) N.

Round a charge (no pivot). A fixed central charge opens the pairs radially by p0(r) and softens
them. Small light with E along the shells, E = f(r) X_lm, feels the stiffness F(p0) and keeps
div E = 0, so it creates no charge and needs no pivot:

    f'' + 2 f'/r - l(l+1) f/r^2 + w^2 [s - g/(w^2 - w0^2 F(p0))] f = 0
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

import numpy as np

from sim.williamson_fleming import self_trap as st


@dataclass(frozen=True)
class Ring:
    x: float
    m: int
    w: float
    h: float
    f: np.ndarray      # [rho, z >= 0], cell centred in both directions
    P: np.ndarray
    residual: float

    @property
    def axes(self):
        return tuple((np.arange(n)+.5)*self.h for n in self.f.shape)

    def slopes(self):
        """f_rho and f_z, using f(-rho) = (-1)^m f(rho) and evenness in z."""
        a = np.pad(self.f, ((2, 2), (2, 2)))
        a[1], a[0] = (-1)**self.m*a[2], (-1)**self.m*a[3]
        a[:, 1], a[:, 0] = a[:, 2], a[:, 3]
        d = lambda q: (q[:-4]-8*q[1:-3]+8*q[3:-1]-q[4:])/(12*self.h)
        return d(a[:, 2:-2]), d(a.T[:, 2:-2]).T

    def integral(self, q):
        return float((q*self.axes[0][:, None]).sum()*4*math.pi*self.h**2)

    def summary(self):
        f, P, w = self.f, self.P, self.w
        fr, fz = self.slopes()
        rho = self.axes[0][:, None]
        V = st.W0**2/(2*st.G)*((1-st.ZETA)*P*P+st.ZETA*st.PS**2*np.log1p((P/st.PS)**2))
        grad = fr**2+fz**2+(self.m*f/rho)**2
        u = st.SHARE*f*f/2+grad/(2*w*w)+w*w*P*P/(2*st.G)+V   # up to a divergence
        U, N = self.integral(u), self.integral(w*P*P/st.G+f*(st.SHARE*f-P)/w)
        i, k = np.unravel_index(f.argmax(), f.shape)
        return dict(x=self.x, m=self.m, f=w/math.tau, U=U, N=N, action=w*N/U, f0=float(f.max()),
                    P0=float(P.max()), radius=float(self.axes[0][i]), residual=self.residual)


def _solve_blocks(diag, up, down, rhs):
    """Block tridiagonal solve along rho. Blocks are dense in z."""
    n = len(rhs)
    C, d = [None]*n, [None]*n
    for i in range(n):
        A, b = diag[i].copy(), rhs[i].copy()
        if i:
            A -= down[i]*C[i-1]
            b -= down[i]*d[i-1]
        inv = np.linalg.inv(A)
        C[i], d[i] = inv*up[i], inv@b
    y = np.empty_like(rhs)
    y[-1] = d[-1]
    for i in range(n-2, -1, -1):
        y[i] = d[i]-C[i]@y[i+1]
    return y


@lru_cache(None)
def ring(x: float, m: int = 1, h: float = .005, size=(.75, .5)) -> Ring:
    w = st.W0*math.sqrt(x)
    nr, nz = (round(a/h) for a in size)
    rho, z = (np.arange(nr)+.5)*h, (np.arange(nz)+.5)*h
    up, down = (1+h/(2*rho))/h**2, (1-h/(2*rho))/h**2
    zz = (np.diag(np.full(nz, -2.))+np.diag(np.ones(nz-1), 1)+np.diag(np.ones(nz-1), -1))
    zz[0, 0] = -1
    zz /= h*h
    core = -2/h**2-m*m/rho**2
    core[0] += (-1)**m*down[0]   # rho = -h/2 maps to phi + pi
    def lap(f):
        out = core[:, None]*f+f@zz
        out[:-1] += up[:-1, None]*f[1:]
        out[1:] += down[1:, None]*f[:-1]
        return out
    def solve(c, rhs):
        eye = np.arange(nz)
        blocks = []
        for i in range(nr):
            A = zz.copy()
            A[eye, eye] += core[i]+c[i]
            blocks.append(A)
        return _solve_blocks(blocks, up, down, rhs)
    lam, Q = np.linalg.eigh(zz)
    def constant(rhs):
        """Solve with the far-field coefficient: diagonal in z, tridiagonal in rho."""
        b, a = rhs@Q, core[:, None]+far+lam
        C = np.zeros_like(b)
        for i in range(nr):
            pivot = a[i]-(down[i]*C[i-1] if i else 0)
            C[i] = up[i]/pivot
            b[i] = (b[i]-(down[i]*b[i-1] if i else 0))/pivot
        for i in range(nr-2, -1, -1):
            b[i] -= C[i]*b[i+1]
        return b@Q.T
    # Renormalised fixed point on the nonlinear part, which avoids the zero solution. Then Newton.
    far = w*w*(st.SHARE-1/st.stiffness(0., w))
    R, Z = np.meshgrid(rho, z, indexing="ij")
    f = (R/.15)**m*np.exp(-(R*R/(2*(.15/math.sqrt(m))**2)+Z*Z/(2*.08**2)))*st.ball(x).f[0]
    weight = R
    for _ in range(60):
        N = w*w*(st.SHARE*f-st.polarisation(f, w))-far*f
        g = constant(-N)
        a = (weight*f*(-(lap(f)+far*f))).sum()/(weight*f*N).sum()
        new = a**1.5*g
        change = abs(new-f).max()/abs(new).max()
        f = np.maximum(new, 0)
        if change < 1e-3:
            break
    for _ in range(30):
        P = st.polarisation(abs(f), w)*np.sign(f)
        slope = 1/(st.stiffness(P, w)+2*st.W0**2*st.ZETA*P**2/(st.G*(1+P**2)**2))
        res = lap(f)+w*w*(st.SHARE*f-P)
        step = solve(w*w*(st.SHARE-slope), -res)
        f = f+step
        if abs(step).max() < 1e-10*abs(f).max():
            break
    P = st.polarisation(abs(f), w)*np.sign(f)
    residual = float(abs(lap(f)+w*w*(st.SHARE*f-P)).max()/(w*w*abs(f).max()))
    if residual > 1e-8 or f.max() < .01 or f.min() < -1e-6*f.max():
        raise ValueError(f"No ring found at x = {x}, m = {m}: residual {residual:.1e}, range {f.min():.2g} to {f.max():.2g}")
    return Ring(x, m, w, h, f, P, residual)


def _table(r: Ring):
    """Cubic-interpolating sampler for f, f_rho and f_z on arbitrary points."""
    fr, fz = r.slopes()
    sign = (-1)**r.m
    def pad(q, rho_sign, z_sign):
        a = np.pad(q, ((2, 3), (2, 3)))
        a[1], a[0] = rho_sign*a[2], rho_sign*a[3]
        a[:, 1], a[:, 0] = z_sign*a[:, 2], z_sign*a[:, 3]
        return a
    grids = pad(r.f, sign, 1), pad(fr, -sign, 1), pad(fz, sign, -1)
    def cubic(t):
        return (-t*(t-1)*(t-2)/6, (t+1)*(t-1)*(t-2)/2, -(t+1)*t*(t-2)/2, (t+1)*t*(t-1)/6)
    def at(rho, z):
        a, b = rho/r.h-.5+2, abs(z)/r.h-.5+2
        i, k = np.floor(a).astype(int), np.floor(b).astype(int)
        inside = (i < grids[0].shape[0]-2) & (k < grids[0].shape[1]-2)
        i, k = np.where(inside, i, 1), np.where(inside, k, 1)
        A, B = cubic(a-i), cubic(b-k)
        out = [sum(A[p]*B[q]*g[i+p-1, k+q-1] for p in range(4) for q in range(4))*inside for g in grids]
        out[2] = out[2]*np.where(z < 0, -1, 1)
        return out
    return at


def launch(r: Ring, *, handed=1, phase=0.):
    """Yee samples. handed=-1 reverses the extra turns, m -> -m, with the same f."""
    m, sample = handed*r.m, _table(r)
    def at(X, Y, Z):
        rho = np.maximum(np.hypot(X, Y), 1e-9)
        phi = np.arctan2(Y, X)
        f, fr, fz = sample(rho, Z)
        return f, (fr+m*f/rho)/r.w, fz/r.w, phi, m*phi+phase
    def state(edges, faces, vertices):
        def D(*q):
            f, *_, a = at(*q)
            d = st.SHARE*f-st.polarisation(abs(f), r.w)*np.sign(f)
            return d*np.cos(a), d*np.sin(a), 0*f
        def B(*q):
            _, K, fz, phi, a = at(*q)
            return -fz*np.cos(a), -fz*np.sin(a), K*np.cos(a-phi)
        def p(*q):
            f, *_, a = at(*q)
            P = st.polarisation(abs(f), r.w)*np.sign(f)
            return -P*np.cos(a), -P*np.sin(a), 0*f
        def v(*q):
            px, py, z = p(*q)
            return -r.w*py, r.w*px, z
        def Pi(*q):
            _, K, _, phi, a = at(*q)
            return K*np.sin(phi-a)
        return dict(D=edges(D), B=faces(B), p=edges(p), v=edges(v), Pi=vertices(Pi))
    return state


# --- Light round a central charge, without the pivot -------------------------------------------

def enclosed(r, width):
    """Share of a Gaussian charge inside r."""
    a = np.maximum(np.asarray(r, float), 1e-9)/(math.sqrt(2)*width)
    erf = np.vectorize(math.erf)(a)
    return erf-2/math.sqrt(math.pi)*a*np.exp(-a*a)


def charge_for(radius, width=.09, share=st.SHARE, zeta=st.ZETA):
    """Charge whose settled pairs open to Ps at `radius` (the convention of trapped_states.py)."""
    return 4*math.pi*radius**2*(1+share*(1-.5*zeta)/(1-share))/float(enclosed(radius, width))


def settled(D, share=st.SHARE, zeta=st.ZETA):
    """Radial opening p0 of the pairs for a static displacement D."""
    lo, hi = np.zeros_like(D), np.array(D, float)
    for _ in range(70):
        y = .5*(lo+hi)
        over = (1-share)*(D-y)/share < (1-zeta+zeta/(1+y*y))*y
        lo, hi = np.where(over, lo, y), np.where(over, y, hi)
    return y


@dataclass(frozen=True)
class Shell:
    x: float
    l: int
    w: float
    share: float
    r: np.ndarray
    f: np.ndarray      # field along the shells, unit peak
    p0: np.ndarray
    chi: np.ndarray    # -p/E of the light

    def summary(self):
        weight = self.r**2*self.f**2
        half = np.interp(.5, np.cumsum(weight)/weight.sum(), self.r)
        return dict(x=self.x, l=self.l, f=self.w/math.tau, half=float(half), peak=float(self.r[self.f.argmax()]),
                    open0=float(self.p0.max()))


@lru_cache(None)
def shell(radius: float = .3, l: int = 1, order: int = 0, share: float = st.SHARE, zeta: float = st.ZETA,
          width: float = .09, reach: float = 1.5, points: int = 3000, charge: float | None = None) -> Shell | None:
    """Mode `order` of E = f(r) X_lm round a charge, or None when nothing is bound."""
    r = (np.arange(points)+.5)*reach/points
    h = reach/points
    Q = charge_for(radius, width, share, zeta) if charge is None else charge
    p0 = settled(Q*enclosed(r, width)/(4*math.pi*r*r), share, zeta)
    F, g = 1-zeta+zeta/(1+p0*p0), st.W0**2*(1-share)
    def diagonal(x):
        w2 = x*st.W0**2
        return 2-h*h*(w2*(share-g/(w2-st.W0**2*F))-l*(l+1)/r**2)
    def below(x):
        """Sturm count of modes below x, for u = r f with u = 0 at both ends."""
        n, t = 0, math.inf
        for a in diagonal(x):
            t = a-1/t
            n += t < 0
        return n
    lo, hi = 1+1e-6, 1/share-1e-7
    if below(hi) <= order:
        return None
    for _ in range(44):
        mid = .5*(lo+hi)
        lo, hi = (lo, mid) if below(mid) > order else (mid, hi)
    a = diagonal(hi)
    # Join the outward and inward recurrences where the inward one starts to grow.
    out, back = np.zeros(points), np.zeros(points)
    out[0], back[-1] = 1e-200, 1e-200
    out[1] = a[0]*out[0]
    for i in range(1, points-1):
        out[i+1] = a[i]*out[i]-out[i-1]
        if abs(out[i+1]) > 1e200:
            out *= 1e-200
    back[-2] = a[-1]*back[-1]
    for i in range(points-2, 0, -1):
        back[i-1] = a[i]*back[i]-back[i+1]
        if abs(back[i-1]) > 1e200:
            back *= 1e-200
    oscillates = np.flatnonzero(a < 2)
    j = oscillates[-1] if len(oscillates) else points//4
    while abs(out[j]) < .1*abs(out[:j+1]).max():
        j -= 1
    u = np.r_[out[:j]/out[j], back[j:]/back[j]]
    f = u/r
    f /= f[abs(f).argmax()]
    w = st.W0*math.sqrt(hi)
    return Shell(hi, l, w, share, r, f, p0, g/(w*w-st.W0**2*F))


def smallest_charges(shares=(.5, .3, .2, .1, .05, .02), width=.03):
    """Least charge that holds one l = 1 mode for each bare share, and how far out it opens pairs to Ps."""
    out = []
    for s in shares:
        lo, hi = 0., 40.
        for _ in range(16):
            mid = .5*(lo+hi)
            found = shell(0., 1, 0, s, width=width, reach=6., points=6000, charge=mid)
            lo, hi = (lo, mid) if found else (mid, hi)
        a = shell(0., 1, 0, s, width=width, reach=6., points=6000, charge=hi)
        out.append(dict(share=s, charge=hi, radius=float(a.r[a.p0 >= 1].max(initial=0.)), band_top=5/math.sqrt(s)))
    return out


def tangential(l, m):
    """X_lm = r x grad(Y_lm) for m = l and m = 0, as real and imaginary parts with unit peak."""
    if m == l:      # Y = (x + i y)^l
        def grad(X, Y, Z):
            q = l*(X+1j*Y)**(l-1)
            return q, 1j*q, 0*q
    elif m == 0 and l == 1:
        def grad(X, Y, Z):
            return 0j*X, 0j*X, 1+0j*X
    else:
        raise ValueError("Only m = l, or the plain ring l = 1, m = 0")
    def at(X, Y, Z):
        r = np.maximum(np.sqrt(X*X+Y*Y+Z*Z), 1e-9)
        x, y, z = X/r, Y/r, Z/r
        a, b, c = grad(x, y, z)
        k = 1/l
        return k*(y*c-z*b), k*(z*a-x*c), k*(x*b-y*a)
    return at


def circulation(a: Shell, m: int, n=96):
    """Energy-weighted turning rate of E x B round the axis, over the wave rate, and peak speed.

    Time averages of the linear mode, with the light's own quadratic energy.
    """
    R = min(1., 2.6*a.summary()["half"])
    c = (np.arange(n)+.5)*2*R/n-R
    d = 2*R/n
    X, Y, Z = np.meshgrid(c, c, c, indexing="ij")
    r = np.sqrt(X*X+Y*Y+Z*Z)
    E = np.array(tangential(a.l, m)(X, Y, Z))*np.interp(r, a.r, a.f)
    g = [np.gradient(q, d) for q in E]
    # E ~ exp(-i w t) for a pattern that turns with positive m.
    B = np.array([g[2][1]-g[1][2], g[0][2]-g[2][0], g[1][0]-g[0][1]])/(1j*a.w)
    S = .5*np.real(np.cross(E, B.conj(), axis=0))
    G = st.W0**2*(1-a.share)
    F = np.interp(r, a.r, 1-st.ZETA+st.ZETA/(1+a.p0**2))
    chi, e2 = np.interp(r, a.r, a.chi), (abs(E)**2).sum(0)
    u = .25*(e2*(a.share+chi**2*(a.w**2+st.W0**2*F)/G)+(abs(B)**2).sum(0))
    action = .5*e2*(a.share-chi+a.w**2*chi**2/G)     # times w. Its integral must equal that of u.
    rho2 = X*X+Y*Y
    turn = (X*S[1]-Y*S[0])
    return dict(balance=float(action.sum()/u.sum()), turns=float((turn/rho2).sum()/u.sum()/a.w),
                speed=float((np.sqrt((S**2).sum(0))/u)[u > .02*u.max()].max()))
