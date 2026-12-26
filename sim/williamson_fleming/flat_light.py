"""The pairs-only model in a flat world, where nothing changes along z. The live lab runs this in the browser.

A charge is then a rod, seen end on. The pairs still point anywhere in 3D. The energy is that of torque_check.py:

    B^2/2 + G (|v|^2 + a^2 |curl v|^2)/2g + V(p),    dp/dt = v = curl B,    G = F^beta

With no change along z it splits in two. The charge's own field lies in the plane, with v = curl(B z) for one number B
at each place. The light tips the pairs along z, by u, and v there is du/dt. The two halves meet only through |p|.

    light:      s = [A^-1 + (G - a^2 div G grad)/g] du/dt        ds/dt = (G' T/g - F) u - sigma du/dt
    own field:  S = [1 - (div G grad - a^2 A G A)/g] B            dS/dt = curl_z[(G' T/g - F) p - sigma dp/dt]

with A = -div grad, T = |v|^2 + a^2 |curl v|^2 and friction sigma in a band round the edge only. Turning the world upside down flips u and leaves the rest alone, so
u is the light and nothing else is. That is what makes it easy to see here how much light a charge has kept.

    python -m sim.williamson_fleming.flat_light

works out the light that charges of many strengths can hold, for the live lab to start from, and six slow, careful runs that
flat_light.js, the quick solver in the browser, is tested against (tests/flat-light.test.ts). In two of them there are two
charges: alike and at rest, and opposite and brought together.
"""
from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path
import time

import numpy as np

from sim.williamson_fleming import full_aether as fa

W0 = fa.W0
OUT = Path(__file__).with_name("output")/"flat_light.json"
NEAR = .45      # light this close to a charge counts as with it


def growth(q):
    """(dF/dq)/F for the `share` law."""
    small = q < 1e-4
    safe = np.where(small, .5, q)
    F = fa.stiffness(safe, "share")
    return np.where(small, 1/3+q*(2/5-1/9), (1/(1-safe)-F)/(2*safe*F))


def own_field(r, width=.12, align=.9):
    """How far a charge lines up the pairs at a distance r from its middle. `align` is the most, 1.585 widths out."""
    top = 1.5852010652
    return align*(1-np.exp(-r*r/(2*width**2)))/np.maximum(r, 1e-12)*width*top/(1-math.exp(-top*top/2))


@lru_cache(None)
def held(align=.9, m=1, width=.12, a=.06, beta=1., span=2.4, points=600):
    """(turns per T0, half radius, r, u with unit peak) for the fastest light round a charge, going round m times a turn."""
    h = span/points
    r = (np.arange(points)+.5)*h
    F = fa.stiffness(own_field(r, width, align)**2, "share")
    G = F**beta
    edge = np.arange(points+1)*h
    G2 = np.interp(edge, r, G)
    # Everything is in terms of f = u sqrt(r), so that sums over r are plain sums.
    D = np.zeros((points+1, points))
    for i in range(1, points+1):
        D[i, i-1] -= math.sqrt(edge[i]/r[i-1])/h
        if i < points:
            D[i, i] += math.sqrt(edge[i]/r[i])/h
    A = D.T@D+np.diag(m*m/r**2)
    M = W0**2*np.linalg.inv(A)+np.diag(G)+a*a*(D.T@(G2[:, None]*D)+np.diag(G*m*m/r**2))
    L = np.linalg.cholesky((M+M.T)/2)
    K = np.linalg.solve(L, np.linalg.solve(L, np.diag(F)).T)
    x, V = np.linalg.eigh((K+K.T)/2)
    f = np.linalg.solve(L.T, V[:, -1])
    c, u = np.cumsum(f*f), f/np.sqrt(r)
    return W0/math.tau*math.sqrt(x[-1]), float(np.interp(.5, c/c[-1], r)), r, u/u[abs(u).argmax()]


def limit(align=.9, m=1, a=.06, shortest=60.):
    """The speed at which some wave in open space can first keep step with the light and carry it off."""
    k = np.linspace(.01, shortest, 60001)
    return float(((math.tau*held(align, m)[0]-W0*k/np.sqrt(W0**2+k*k+(a*k*k)**2))/k).min())


class Flat:
    """The flat world on an n x n periodic grid, with derivatives taken in Fourier space. A band round the edge soaks up
    what reaches it. Holds p in the plane, u, and the momenta S and s."""

    def __init__(self, n=64, length=3., beta=1., a=.06, edge=.45, damp=20.):
        self.n, self.length, self.h, self.beta, self.a, self.g = n, length, length/n, beta, a, W0**2
        k = math.tau*np.fft.fftfreq(n, self.h)
        k[n//2] = 0                     # a first derivative has no such wave
        self.kx, self.ky = 1j*k[:, None], 1j*k[None, :]
        k = math.tau*np.fft.fftfreq(n, self.h)
        self.k2 = k[:, None]**2+k[None, :]**2
        self.up = np.where(self.k2 > 0, self.k2, 1)
        x = (np.arange(n)-n//2)*self.h
        self.x, self.y = x[:, None]+0*x[None, :], 0*x[:, None]+x[None, :]
        away = np.minimum(length/2-abs(x), edge)
        ramp = np.where(away < edge, damp*(1+2*a*W0)/self.g*(1-away/edge)**2, 0)     # waves at the ceiling fade at the rate `damp`
        self.sigma = np.maximum(ramp[:, None], ramp[None, :])
        self.p, self.u = np.zeros((2, n, n)), np.zeros((n, n))
        self.S, self.s = np.zeros((n, n)), np.zeros((n, n))
        self.B, self.v = np.zeros((n, n)), np.zeros((n, n))

    def d(self, X, k):
        return np.fft.ifft2(np.fft.fft2(X)*k).real

    def charge(self, x, y, align=.9, width=.12):
        """The density of a charge at (x, y) that lines pairs up by `align` at most, less its average."""
        d = lambda a: (a+self.length/2) % self.length-self.length/2
        r2 = d(self.x-x)**2+d(self.y-y)**2
        top = 1.5852010652
        rho = align*width*top/(1-math.exp(-top*top/2))*np.exp(-r2/(2*width**2))/width**2
        return rho-rho.mean()

    def settled(self, rho):
        """The field with this charge that swirls nowhere. For one round charge it is at rest."""
        f = np.fft.fft2(rho)/self.up
        return np.array([np.fft.ifft2(-f*self.kx).real, np.fft.ifft2(-f*self.ky).real])

    def stiff(self, p, u):
        q = (p**2).sum(0)+u*u
        if not q.max() < 1:
            raise FloatingPointError("Some pairs were pushed past full alignment")
        F = fa.stiffness(q, "share")
        return q, F, F**self.beta

    def light_momentum(self, v, G):
        f = np.fft.fft2(v)
        inner = sum(self.d(G*np.fft.ifft2(f*k).real, k) for k in (self.kx, self.ky))
        return np.fft.ifft2(np.where(self.k2 > 0, f/self.up, 0)).real+(G*v-self.a**2*inner)/self.g

    def own_momentum(self, B, G):
        f = np.fft.fft2(B)
        inner = sum(self.d(G*np.fft.ifft2(f*k).real, k) for k in (self.kx, self.ky))
        return B-(inner+self.a**2*self.d(G*np.fft.ifft2(-self.k2*f).real, -self.k2)*-1)/self.g

    def solve(self, what, target, start, symbol, G, tolerance, zero):
        """Conjugate gradients, with what the answer would be for the average G as a first guess at each correction."""
        def near(r):
            f = np.fft.fft2(r)/symbol
            if zero:
                f[0, 0] = 0
            return np.fft.ifft2(f).real
        x = start
        r = target-what(x, G)
        if zero:
            r = r-r.mean()
        z = near(r)
        d, rz, first = z, (r*z).sum(), (target*near(target)).sum()
        for self.rounds in range(200):
            if rz <= tolerance**2*first:
                break
            w = what(d, G)
            step = rz/(d*w).sum()
            x, r = x+step*d, r-step*w
            if zero:
                r = r-r.mean()
            z = near(r)
            new = (r*z).sum()
            d, rz = z+new/rz*d, new
        return x

    def speeds(self, p, u, S, s, tolerance=1e-9):
        q, F, G = self.stiff(p, u)
        mid = float(G.min()+G.max())/2
        slopes = -(self.kx**2+self.ky**2).real
        self.v = self.solve(self.light_momentum, s, self.v, 1/self.up+mid*(1+self.a**2*slopes)/self.g, G, tolerance, True)
        self.B = self.solve(self.own_momentum, S, self.B, 1+mid*(slopes+self.a**2*self.k2**2)/self.g, G, tolerance, False)
        return q, F, G, self.v, self.B

    def turning(self, v, B):
        """|v|^2 + a^2 |curl v|^2 for the light and for the charge's own field."""
        f, b = np.fft.fft2(v), np.fft.fft2(B)
        grad = lambda f: sum(np.fft.ifft2(f*k).real**2 for k in (self.kx, self.ky))
        return v*v+self.a**2*grad(f), grad(b)+self.a**2*np.fft.ifft2(self.k2*b).real**2

    def rates(self, p, u, S, s):
        q, F, G, v, B = self.speeds(p, u, S, s)
        f = self.beta*G*growth(q)*sum(self.turning(v, B))/self.g-F
        moved = np.array([self.d(B, self.ky), -self.d(B, self.kx)])
        x, y = f*p-self.sigma*moved
        return moved, v, self.d(y, self.kx)-self.d(x, self.ky), f*u-self.sigma*v

    def advance(self, dt):
        """One Runge-Kutta step."""
        y = self.p, self.u, self.S, self.s
        add = lambda k, h: tuple(a+h*b for a, b in zip(y, k))
        k1 = self.rates(*y)
        k2 = self.rates(*add(k1, dt/2))
        k3 = self.rates(*add(k2, dt/2))
        k4 = self.rates(*add(k3, dt))
        self.p, self.u, self.S, self.s = (a+dt/6*(b+2*c+2*d+e) for a, b, c, d, e in zip(y, k1, k2, k3, k4))

    def hand_on(self, x, dx, align=.9):
        """The charge at (x, 0) goes dx further on, through a line of pairs along the step. The even charge that fills
        the box goes with it, or a field would build up right across the box."""
        self.p[0] -= self.charge(x+dx/2, 0, align)*dx

    def energy(self):
        """(light, own field) at each place. The light has what would be missing if u and its speed were taken away."""
        q, F, G, v, B = self.speeds(self.p, self.u, self.S, self.s)
        T, own = self.turning(v, B)
        f = np.fft.fft2(v)/self.up
        f[0, 0] = 0
        flux = sum(np.fft.ifft2(f*k).real**2 for k in (self.kx, self.ky))
        V = fa.potential(q, "share")
        still = fa.potential((self.p**2).sum(0), "share")
        return flux/2+G*T/(2*self.g)+V-still, B*B/2+G*own/(2*self.g)+still

    def shine(self, x, y, amplitude=.02, align=.9, m=1, width=.12, phase=0.):
        """Add the light that a charge at (x, y) can hold, turning about it."""
        f, _, r, shape = held(align, m, width, self.a, self.beta)
        d = lambda a: (a+self.length/2) % self.length-self.length/2
        X, Y = d(self.x-x), d(self.y-y)
        R, turn = np.hypot(X, Y), m*np.arctan2(Y, X)+phase
        size = amplitude*np.interp(R, np.concatenate([[0], r]), np.concatenate([[0 if m else shape[0]], shape]))
        w = math.tau*f
        u, v = size*np.cos(turn), size*w*np.sin(turn)      # cos(m angle - w t)
        self.u = self.u+u-u.mean()
        G = self.stiff(self.p, self.u)[2]
        self.v = self.v+v-v.mean()
        self.s = self.light_momentum(self.v, G)
        return f


# (strength of the light, crests, share of light speed, alignment by the charge)
CHECKS = {"rest": (.02, 1, 0., .9), "strong": (.2, 1, 0., .9), "slow": (.02, 1, .02, .9), "two": (.02, 2, .06, .95)}

PAIRS = {"alike": dict(gap=.6, align=.6, other=.6), "meet": dict(gap=1.2, align=.6, other=-.6, speed=.05, periods=30., every=1.)}


def careful(size, m, speed, align, periods=10., n=64, length=4., step=.02):
    """Rows of [t, light near the charge, all the light, energy of the charge's own field]."""
    world, x = Flat(n, length), 0.
    world.p = world.settled(world.charge(0, 0, align))
    world.shine(0, 0, size, align, m)
    rows = []
    for i in range(round(periods/step)+1):
        if i % round(1/step) == 0:
            light, own = world.energy()
            near = np.hypot(world.x-x, world.y) < NEAR
            rows.append([i*step]+[float(e.sum())*world.h**2 for e in (light*near, light, own)])
        world.advance(step)
        if speed:
            world.hand_on(x, speed*step, align)
            x += speed*step
    return rows


def together(gap, align, other, speed=0., periods=60., every=2., n=64, length=4., step=.02):
    """Two charges `gap` apart, with light round the first. Rows of [t, gap, light nearer the first, light nearer the second,
    all the light, light within NEAR of either]. With a speed they come together, and where they meet they cancel."""
    world, x = Flat(n, length), [-gap/2, gap/2]
    world.p = world.settled(world.charge(x[0], 0, align)+world.charge(x[1], 0, other))
    world.shine(x[0], 0, .02, align)
    rows = []
    for i in range(round(periods/step)+1):
        if i % round(every/step) == 0:
            light = world.energy()[0]*world.h**2
            far = [np.hypot(world.x-a, world.y) for a in x]
            near = np.minimum(*far)
            rows.append([i*step, x[1]-x[0]]+[float(light[k].sum()) for k in ((near < .9) & (far[0] <= far[1]), (near < .9) & (far[0] > far[1]), near < 9, near < NEAR)])
        world.advance(step)
        go = min(speed*step, (x[1]-x[0])/2)
        if go > 0:
            for k, (way, q) in enumerate(((1, align), (-1, other))):
                world.hand_on(x[k], way*go, q)
                x[k] += way*go
    return rows


def main():
    apart = .01
    r = apart*np.arange(166)
    lights = []
    for align in (.5, .6, .7, .8, .85, .9, .95):
        for m in (0, 1, 2):
            f, half, at, u = held(align, m)
            u = np.interp(r, np.concatenate([[0], at]), np.concatenate([[0 if m else u[0]], u]))
            lights.append(dict(align=align, m=m, f=round(f, 5), half=round(half, 4), limit=round(limit(align, m), 5), u=[round(float(x), 4) for x in u]))
    checks = {}
    for name, (size, m, speed, align) in CHECKS.items():
        start = time.time()
        checks[name] = dict(size=size, m=m, speed=speed, align=align, rows=careful(size, m, speed, align))
        print(name, [round(q, 5) for q in checks[name]["rows"][-1]], f"{time.time()-start:.0f} s", flush=True)
    pairs = {}
    for name, c in PAIRS.items():
        start = time.time()
        pairs[name] = dict(c, rows=[[float(f"{v:.6g}") for v in q] for q in together(**c)])
        print(name, pairs[name]["rows"][-1], f"{time.time()-start:.0f} s", flush=True)
    OUT.write_text(json.dumps(dict(apart=apart, ceiling=round(fa.band_top(.06), 5), lights=lights, checks=checks, pairs=pairs), separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
