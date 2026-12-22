"""Trapped rotating light in the stop band of the lab's own dipole medium.

Between the dipole resonance w0 and W = sqrt(w0^2 + g/s) small waves cannot travel
through the medium. Softening at high amplitude opens a transparent region there. With
the pivot enabled each Cartesian component obeys s E_tt - lap E = -p_tt, so

    E = f(r) (cos wt, sin wt, 0)     p = -P(r) (cos wt, sin wt, 0)
    f'' + 2 f'/r + w^2 (s f - P) = 0     f = P (w^2 - w0^2 F(P)) / g
    B = (-f_z cos wt, -f_z sin wt, f_x cos wt + f_y sin wt) / w
    Pi = (f_y cos wt - f_x sin wt) / w

solves the full nonlinear equations. |p| is constant in time, so no harmonics arise.
The energy current E x B + Pi E = -(f f' / (w r)) (-y, x, 0) is steady and circular.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math

import numpy as np

SHARE, W0, ZETA, PS = .5, 10*math.pi, .85, 1.
G = W0**2*(1-SHARE)
EDGES = 1., math.sqrt(1+(1-SHARE)/SHARE)       # of the stop band, in units of w0
FLOOR = 1-ZETA+(1-SHARE)/SHARE                 # (w/w0)^2 above which a hot core is transparent


def stiffness(P, w, zeta=ZETA):
    """E/P for a dipole rotating against the field at angular frequency w."""
    return (w*w-W0**2*(1-zeta+zeta/(1+(P/PS)**2)))/G


def polarisation(E, w, zeta=ZETA):
    """Invert f = P stiffness(P). The left side rises monotonically above W0."""
    E = np.asarray(E, float)
    lo, hi = E/stiffness(np.inf, w, zeta), E/stiffness(0., w, zeta)
    P = hi.copy()
    for _ in range(80):
        F = P*stiffness(P, w, zeta)-E
        lo, hi = np.where(F < 0, P, lo), np.where(F < 0, hi, P)
        step = P-F/(stiffness(P, w, zeta)+2*W0**2*zeta*(P/PS)**2/(G*(1+(P/PS)**2)**2))
        P = np.where((step > lo) & (step < hi), step, .5*(lo+hi))
    return P


@dataclass(frozen=True)
class Ball:
    x: float          # (w/w0)^2
    w: float
    r: np.ndarray
    f: np.ndarray
    slope: np.ndarray  # f'/r, regular at the centre
    P: np.ndarray

    def at(self, r):
        """f, f'/r and P at arbitrary radii with the analytic tail beyond the table."""
        k = math.sqrt(-self.w**2*(SHARE-1/stiffness(0., self.w)))
        a, R = np.asarray(r, float), self.r[-1]
        far = np.maximum(a, R)
        tail = self.f[-1]*R/far*np.exp(-k*(far-R))
        f = np.where(a <= R, _hermite(a, self.r, self.f, self.slope*self.r), tail)
        slope = np.where(a <= R, np.interp(a, self.r, self.slope), -tail*(k+1/far)/far)
        return f, slope, polarisation(f, self.w)

    def integral(self, q):
        y = q*4*math.pi*self.r**2
        return float(np.sum(.5*(y[1:]+y[:-1])*np.diff(self.r)))

    def density(self):
        f, P, s = self.f, self.P, self.slope*self.r
        V = W0**2/(2*G)*((1-ZETA)*P*P+ZETA*PS**2*np.log1p((P/PS)**2))
        return SHARE*f*f/2, s*s/(2*self.w**2), self.w**2*P*P/(2*G)+V

    def summary(self):
        ue, ub, ud = self.density()
        u = ue+ub+ud
        U = self.integral(u)
        # Conserved angular momentum. Along the family dU = w dJ.
        J = self.integral(self.w*self.P**2/G+self.f*(SHARE*self.f-self.P)/self.w)
        turn = -self.f*self.slope/(self.w**2*u)
        half = np.interp(.5, np.cumsum(u*self.r**2)/np.sum(u*self.r**2), self.r)
        return dict(x=self.x, f=self.w/(2*math.pi), U=U, J=J, spin=self.w*J/U,
                    light=self.integral(ue+ub)/U, f0=self.f[0], P0=self.P[0], half=float(half),
                    turns=self.integral(u*turn)/U, peak_turns=float(turn.max()),
                    speed=float((-self.f*self.slope*self.r/(self.w*u)).max()))


def _hermite(a, x, y, dy):
    i = np.clip(np.searchsorted(x, a)-1, 0, len(x)-2)
    h = x[i+1]-x[i]
    t = np.clip((a-x[i])/h, 0, 1)
    return ((1+2*t)*(1-t)**2*y[i]+t*(1-t)**2*h*dy[i]+t*t*(3-2*t)*y[i+1]+t*t*(t-1)*h*dy[i+1])


@lru_cache(None)
def ball(x: float, h=1e-3, reach=2.) -> Ball:
    """Bisect on the central field for the nodeless solution that decays outside."""
    if not FLOOR < x < EDGES[1]**2:
        raise ValueError("A trapped ball needs a frequency inside the transparent part of the stop band")
    w = W0*math.sqrt(x)
    table = np.linspace(0, 90, 90001)
    source = -w*w*(SHARE*table-polarisation(table, w))
    def bend(E):
        q = abs(E)*1000
        i = min(int(q), 89999)
        return (source[i]+(q-i)*(source[i+1]-source[i]))*(1 if E >= 0 else -1)
    def shoot(E0):
        c = bend(E0)
        r, E, V = h, E0+c*h*h/6, c*h/3
        out = [(0., E0, c/3), (r, E, V/r)]
        while r < reach:
            a1, b1 = V, bend(E)-2*V/r
            a2, b2 = V+h/2*b1, bend(E+h/2*a1)-2*(V+h/2*b1)/(r+h/2)
            a3, b3 = V+h/2*b2, bend(E+h/2*a2)-2*(V+h/2*b2)/(r+h/2)
            a4, b4 = V+h*b3, bend(E+h*a3)-2*(V+h*b3)/(r+h)
            E += h/6*(a1+2*a2+2*a3+a4)
            V += h/6*(b1+2*b2+2*b3+b4)
            r += h
            if E <= 0:
                return True, out
            if V >= 0:
                return False, out
            out.append((r, E, V/r))
        return False, out
    lo = hi = None
    for E0 in np.geomspace(.05, 80, 90):
        if shoot(E0)[0]:
            hi = E0
            break
        lo = E0
    if hi is None or lo is None:
        raise ValueError("No trapped ball found")
    for _ in range(52):
        mid = .5*(lo+hi)
        lo, hi = (lo, mid) if shoot(mid)[0] else (mid, hi)
    r, f, slope = np.array(shoot(lo)[1]).T
    keep = f > 3e-6*f[0]   # bisection roundoff grows in the far tail
    keep &= np.cumsum(~keep) == 0
    # Stop where the two sides of the bisection still agree.
    other = np.array(shoot(hi)[1])[:, 1]
    m = min(len(other), len(f))
    good = np.zeros(len(f), bool)
    good[:m] = abs(other[:m]-f[:m]) < 1e-3*f[:m]
    keep &= np.cumsum(~good) == 0
    r, f, slope = r[keep], f[keep], slope[keep]
    return Ball(x, w, r, f, slope, polarisation(f, w))


def launch(b: Ball, *, offset=(0., 0., 0.), sense=1, phase=0., scale=1., pivot=True):
    """Yee samples of one ball. `sense` reverses the rotation, `scale` multiplies all fields."""
    c, s = math.cos(phase), sense*math.sin(phase)
    def at(X, Y, Z):
        X, Y, Z = X-offset[0], Y-offset[1], Z-offset[2]
        f, slope, P = b.at(np.sqrt(X*X+Y*Y+Z*Z))
        return X*slope, Y*slope, Z*slope, scale*f, scale*P
    k = scale*sense/b.w
    def state(edges, faces, vertices):
        def D(X, Y, Z):
            *_, f, P = at(X, Y, Z)
            d = SHARE*f-P
            return d*c, d*s, 0*f
        def B(X, Y, Z):
            fx, fy, fz, *_ = at(X, Y, Z)
            return -k*fz*c, -k*fz*s, k*(fx*c+fy*s)
        def p(X, Y, Z):
            P = at(X, Y, Z)[4]
            return -P*c, -P*s, 0*P
        def v(X, Y, Z):
            P = at(X, Y, Z)[4]*b.w*sense
            return P*s, -P*c, 0*P
        def Pi(X, Y, Z):
            fx, fy, *_ = at(X, Y, Z)
            return k*(fy*c-fx*s)
        return dict(D=edges(D), B=faces(B), p=edges(p), v=edges(v), Pi=vertices(Pi))
    return state
