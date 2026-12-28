"""Do all things fall alike? Patches of light that hold themselves together, let go where light is slower.

fall.py dropped light that was trapped between two mirrors. Here nothing holds the light but the pairs. A patch is a few pairs that swing round in step. They swing so far that they get softer, and that keeps the swing where it is.
There are two sorts of pairs:

    alone     each pair keeps its swing to itself, and only feels the light that goes between them (the medium of trapped_light.md, with the pivot on):
              S·K ∂²a/∂t² = ∇·(∇a/K) + ∂p/∂t,    ∂/∂t[(∂p/∂t)/g] = −∂a/∂t − ∂V/∂p
    passed    each pair hands its swing on to its neighbours, at light speed. There is no other light:
              K ∂²p/∂t² = ∇·(∇p/K) − ∂V/∂p

p is how far the pairs are pulled, as a complex number: how far, and which way. The electric field is −∂a/∂t. V is what it costs to pull a pair, and grows more slowly the further it is pulled.
Light is K times slower than far away, and the pairs turn K^pace times slower. Near something heavy Fleming has light lose twice as big a share of its speed as clocks lose of their pace (The Zero-Point Universe, ch. 23). We take that further, to any K, with a pace of a half. What else changes follows from that, if a pair always has the same charge and the same quantum, its size goes by how far light gets in one of its turns, and it gets soft when it is pulled by the same share of its size:

    size ~ K^(pace−1),    pairs in a cubic λ₀ ~ 1/size³,    mass ~ quantum·pace/(light speed)² ~ K^(2−pace)

Lengths are in λ₀ and times in T₀, so that light speed far away is 1. x is how far down it is.

    python -m sim.williamson_fleming.drop       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import free_light_runs as fr, self_trap as st
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"drop.json"
SOLVER = 1
S, W0, SOFT, G = st.SHARE, st.W0, st.ZETA, st.G        # the light's own share, the pace of the pairs, how much softer they can get, and how hard light pulls on them
STRONG = dict(alone=(1.95, 1.9, 1.85), passed=(.7, .5, .3))      # (how fast a patch turns, next to a pair by itself)². The last is the strongest.


def cost(P, reach=1.):
    """V/W0², and what it would be if it only changed because pairs can go further before they get soft: −(reach/2)·dV/d(reach)/W0²"""
    m = (P/reach)**2
    return ((1-SOFT)*P*P+SOFT*reach**2*np.log1p(m))/2, -SOFT*reach**2/2*(np.log1p(m)-m/(1+m))


@lru_cache(None)
def patch(kind, turns):
    """A patch at rest, found by shooting outwards from its middle: how fast it turns, the distances, how far the pairs are pulled, and the electric field, each with its slope"""
    if kind == "alone":
        b = st.ball(turns)
        k = math.sqrt(-b.w**2*(S-1/st.stiffness(0., b.w)))
        r = np.linspace(0, b.r[-1]+12/k, 6001)
        f, slope, P = b.at(r)
        return b.w, r, P, np.gradient(P, r), f, slope*r
    w = W0*math.sqrt(turns)
    k = math.sqrt(W0**2-w*w)
    n = 6001
    r = np.linspace(0, 14/k+.3, n)
    h = r[1]

    def shoot(P, keep=False):
        bend = lambda r, P, v: -(w*w-W0**2*(1-SOFT+SOFT/(1+P*P)))*P/(1 if r else 3)-(2*v/r if r else 0)
        v, out = 0., [P]
        for a in r[:-1]:
            a1 = bend(a, P, v)
            a2 = bend(a+h/2, P+h/2*v, v+h/2*a1)
            a3 = bend(a+h/2, P+h/2*(v+h/2*a1), v+h/2*a2)
            a4 = bend(a+h, P+h*(v+h/2*a2), v+h*a3)
            P, v = P+h*(v+h/6*(a1+a2+a3)), v+h/6*(a1+2*a2+2*a3+a4)
            if keep:
                out.append(P)
            elif P < 0 or v > 0:
                return bool(P < 0)                           # too high, or too low
        return np.array(out) if keep else False
    low = math.sqrt(SOFT/(turns-1+SOFT)-1)               # where a pair by itself would turn that slowly
    high = low*1.05
    while not shoot(high):
        low, high = high, high*1.05
    for _ in range(60):
        mid = (low+high)/2
        low, high = (low, mid) if shoot(mid) else (mid, high)
    P = shoot(low, True)
    end = next(i for i in range(10, n-1) if P[i] < 1e-3*P[0] or P[i+1] > P[i])
    P[end:] = P[end]*r[end]/r[end:]*np.exp(-k*(r[end:]-r[end]))
    return w, r, P, np.gradient(P, r), 0*r, 0*r


def sums(kind, turns, pace=.5, own=False):
    """What a patch should do, from its shape at rest: its energy, how hard the slowness pulls on it (for each unit that ln K changes by in a λ₀), and how hard it is to get going (its momentum, for each unit of speed). Also its spin, and how far out half of its energy is. The spin is what stays the same because all directions of the swing are alike.
    With `own`, how far pairs go before they get soft stays the same whatever K is."""
    w, r, P, dP, f, df = patch(kind, turns)
    shell = 4*math.pi*r*r
    whole = lambda q: float(np.trapezoid(q*shell, r))
    V, soft = (q*W0**2 for q in cost(P))
    further = 0 if own else 1
    if kind == "passed":
        each = (w*w*P*P+dP*dP)/2+V
        # How L = K|∂p/∂t|²/2 − |∇p|²/2K − K^(1−2 pace) V changes with K. The pairs can go K^(1−pace) further.
        pull = whole((w*w*P*P+dP*dP)/2-(1-2*pace)*V+further*2*(1-pace)*soft)
        push, spin = whole(w*w*P*P+dP*dP/3), whole(w*P*P)
    else:
        V, soft = V/G, soft/G
        each = S*f*f/2+df*df/2/w**2+w*w*P*P/2/G+V
        pull = whole(S*f*f/2+df*df/2/w**2-(1-2*pace)*w*w*P*P/2/G+V+further*2*(2-2*pace)*soft)
        # When it moves, the light changes shape too: a1 = along(r)·x/r for each unit of speed, and the pairs lag by `lag`
        ratio = 1/st.stiffness(P, w)
        rhs = 2*w*w*ratio/G*dP-ratio*df+2*S*df-dP
        along = _solve(r, w*w*(S-ratio), rhs)
        lag = ratio*(2*w*dP/G+w*along-df/w)
        push = whole(S*df*df/w**2+dP*dP/G-2*S*along*df+along*dP-2*w*lag*dP/G+df*lag/w)/3
        spin = whole(w*P*P/G-P*f/w+S*f*f/w)
    energy = whole(each)
    inside = np.cumsum(each*shell)
    return dict(energy=energy, pull=pull/energy, push=push/energy, spin=spin, half=float(np.interp(inside[-1]/2, inside, r)), turns=w/2/math.pi, far=float(P[0]))


def _solve(r, pot, rhs):
    """y'' + 2y'/r − 2y/r² + pot·y = rhs, with y = 0 in the middle and far away"""
    n, h = len(r), r[1]
    on = np.zeros(n)
    on[1:-1] = -2/h**2-2/r[1:-1]**2+pot[1:-1]
    a, b, c, d = 1/h**2, on.tolist(), [0.]*n, [0.]*n
    want = (rhs*r).tolist()
    for i in range(1, n-1):
        m = b[i]-a*c[i-1]
        c[i], d[i] = a/m, (want[i]-a*d[i-1])/m
    y = np.zeros(n)
    for i in range(n-2, 0, -1):
        y[i] = d[i]-c[i]*y[i+1]
    return np.divide(y, r, out=np.zeros(n), where=r > 0)


class Patch:
    """A patch in space. It looks the same on either side of two planes through its middle, so we only work out a quarter. We go by leapfrog, which keeps the energy but for a small ripple."""
    def __init__(self, kind, turns, pace=.5, own=False, slope=0., h=.025, box=(2.4, .65), at=.7, step=.35, slow=None, round_=False):
        self.kind, self.pace, self.own, self.h, self.slow, self.slope = kind, pace, own, h, slow, slope
        self.round = round_                                  # then what goes out at one end comes in at the other
        n = round(box[0]/h), round(box[1]/h), round(box[1]/h)
        self.x, side = (np.arange(n[0])+.5)*h-at, (np.arange(n[1])+.5)*h
        self.dt, self.time, self.boxed = step*h, 0., box[0]
        w, r, P, _, f, _ = patch(kind, turns)
        X, Y, Z = np.meshgrid(self.x, side, side, indexing="ij")
        far = np.sqrt(X*X+Y*Y+Z*Z)
        self.set()
        p = np.interp(far, r, P, right=0.)
        if kind == "alone":
            f = np.interp(far, r, f, right=0.)
            self.p, self.a = -p+0j, 1j*f/w
            self.e = -self.light*f+0j                        # what goes with a: S·K·∂a/∂t
            self.q = -1j*w*p/self.g+self.a                   # what goes with p: (∂p/∂t)/g + a
        else:
            self.p, self.q = p+0j, self.K*1j*w*p
        self.begin = self.see()

    def set(self):
        """How slow light and pairs are, everywhere"""
        K = np.exp(2*self.slope*self.x) if self.slow is None else np.full(len(self.x), self.slow(self.time))
        self.K = K = K[:, None, None]
        self.between = np.sqrt(K[1:]*K[:-1])
        pace, own = self.pace, self.own
        if self.kind == "alone":
            self.light, self.g = S*K, G*K**(1-2*pace)
            self.stiff, self.reach = W0**2*K**(-2*pace)/self.g, 1. if own else K**(2-2*pace)
        else:
            self.stiff, self.reach = W0**2*K**(1-2*pace), 1. if own else K**(1-pace)

    def bend(self, a):
        """∇·(∇a/K)"""
        out = np.zeros_like(a)
        d = (a[1:]-a[:-1])/self.between
        out[:-1] += d
        out[1:] -= d
        if self.round:
            d = (a[0]-a[-1])/self.K[0]
            out[-1] += d
            out[0] -= d
        for i in (1, 2):
            d = np.diff(a, axis=i)/self.K
            out[(slice(None),)*i+(slice(None, -1),)] += d
            out[(slice(None),)*i+(slice(1, None),)] -= d
        return out/self.h**2

    def back(self):
        """∂V/∂p"""
        return self.stiff*(1-SOFT+SOFT/(1+(self.p.real**2+self.p.imag**2)/self.reach**2))*self.p

    def advance(self, steps=1):
        d = self.dt
        for _ in range(steps):
            if self.slow:
                self.time += d/2
                self.set()
                self.time -= d/2
            if self.kind == "alone":
                self.q -= d/2*self.back()
                self.e += d/2*self.bend(self.a)
                self.a += d/2*self.e/self.light
                v = d*self.g*(self.q-self.a)
                self.p += v
                self.e += v
                self.a += d/2*self.e/self.light
                self.q -= d/2*self.back()
                self.e += d/2*self.bend(self.a)
            else:
                self.q += d/2*(self.bend(self.p)-self.back())
                self.p += d*self.q/self.K
                self.q += d/2*(self.bend(self.p)-self.back())
            self.time += d

    def push(self, much, at):
        """Push it along, by `much` for each unit of its spin. All the pairs that swing turn a little, those further along more. That is what a steady push on its spin does. `at` is where its middle is."""
        x = (self.x-at+self.boxed/2) % self.boxed-self.boxed/2
        turn = np.exp(-1j*much*x)[:, None, None]
        self.p, self.q = self.p*turn, self.q*turn
        if self.kind == "alone":
            self.a, self.e = self.a*turn, self.e*turn

    def soak(self, time, at):
        """Soak up what is more than .6 λ₀ from its middle for this long, as if there were no end to space"""
        x, side = (self.x-at+self.boxed/2) % self.boxed-self.boxed/2, (np.arange(self.p.shape[1])+.5)*self.h
        out = np.sqrt(x[:, None, None]**2+side[None, :, None]**2+side[None, None, :]**2)
        keep = np.exp(-8*time*np.clip((out-.6)/.4, 0, 1)**2)
        self.p, self.q = self.p*keep, self.q*keep
        if self.kind == "alone":
            self.a, self.e = self.a*keep, self.e*keep

    def energy(self):
        size = lambda a: a.real**2+a.imag**2
        K, a = self.K, self.a if self.kind == "alone" else self.p
        V = self.stiff*cost(np.abs(self.p), self.reach)[0]
        all_ = V+(self.g*size(self.q-self.a)/2+size(self.e)/2/self.light if self.kind == "alone" else size(self.q)/2/K)
        bent = sum(float((size(np.diff(a, axis=i))/(self.between if i == 0 else K)).sum()) for i in range(3))
        if self.round:
            bent += float((size(a[0]-a[-1])/K[0]).sum())
        return 4*self.h**3*(float(all_.sum())+bent/2/self.h**2)

    def see(self):
        """Where its middle is, how long and how wide it is (root mean square, by how far the pairs are pulled, squared), and which way its middle points"""
        much = self.p.real**2+self.p.imag**2
        line = much.sum((1, 2))
        x = self.x
        if self.round:                                       # count from the middle, both ways
            turn = 2*math.pi/self.boxed
            mid = float(np.angle((line*np.exp(1j*turn*x)).sum()))/turn
            x = (x-mid+self.boxed/2) % self.boxed-self.boxed/2
        else:
            mid = 0.
        c = float((line*x).sum()/line.sum())
        side = (np.arange(much.shape[1])+.5)*self.h
        i = np.abs(x-c) < .1
        return dict(at=mid+c, long=math.sqrt(float((line*(x-c)**2).sum()/line.sum())), wide=math.sqrt(float((much.sum((0, 2))*side**2).sum()/line.sum())), angle=float(np.angle((self.p[i]*np.abs(self.p[i])).sum())))


def stone(slope, time):
    """How far a stone falls from rest: L = −√(1 − K²v²)/√K, with K = e^(2·slope·x). While it is slow, half the slope times the time squared."""
    x = v = 0.
    n = 2000
    h = time/n
    pull = lambda x: (lambda K: slope*(3/K**3-2/K**2))(math.exp(2*slope*x))
    for _ in range(n):
        v += h/2*pull(x)
        x += h*v
        v += h/2*pull(x)
    return x


# --- What we ask ------------------------------------------------------------------------------------
def fall(kind, turns, pace=.5, own=False, slope=.005, h=.025, time=14, step=.35, box=(2.4, .65)):
    """Let go of a patch. For each T₀: the time, how far it fell and how far a stone falls. Then how far next to a stone, for the whole fall. And how much of its energy it lost or gained by our steps."""
    q = Patch(kind, turns, pace, own, slope, h, box, step=step)
    start, rows = q.energy(), []
    for n in range(1, time+1):
        q.advance(round(n/q.dt)-round(q.time/q.dt))
        rows.append([q.time, q.see()["at"]-q.begin["at"], stone(slope, q.time)])
    a = np.array(rows)
    return dict(rows=rows, ratio=float((a[:, 1]*a[:, 2]).sum()/(a[:, 2]**2).sum()), drift=q.energy()/start-1)


def turning(q, over):
    """How fast its middle turns, in radians for each T₀, over this time"""
    every = 4
    last, all_, t = q.see()["angle"], 0., q.time
    for _ in range(round(over/q.dt/every)):
        q.advance(every)
        new = q.see()["angle"]
        all_ += (new-last+math.pi) % (2*math.pi)-math.pi
        last = new
    return all_/(q.time-t)


def lower(kind, turns, pace, own=False, deep=2., time=60, h=.02):
    """Lower a patch slowly to where light is `deep` times slower. It isn't let go. For each stop on the way: K, and how long and wide it is and how fast it turns, next to before."""
    rise = lambda t: 1+(deep-1)*(lambda s: s*s*(3-2*s))(min(1., max(0., (t-3)/time)))
    q = Patch(kind, turns, pace, own, h=h, box=(1.3, .65), at=.65, slow=rise)
    rows = []
    for n in range(8):
        q.advance(max(0, round((n*(time/6)+(3 if n else 0)-1)/q.dt)-round(q.time/q.dt)))
        K, sizes = [], []
        turn = 0.
        for _ in range(20):                                  # it breathes a little, so take the average over 2 T₀
            turn += turning(q, .1)/20
            see = q.see()
            sizes.append((see["long"]*see["wide"]**2)**(1/3))
            K.append(rise(q.time))
        rows.append([float(np.mean(K)), float(np.mean(sizes)), turn])
    return [[K, a/rows[0][1], b/rows[0][2]] for K, a, b in rows]


def spin(q, near=.4, at=None):
    """How much spin there is within this distance of its middle. When pairs keep their swing to themselves, some of it is in the light."""
    if at is None:
        at = q.see()["at"]
    x, side = (q.x-at+q.boxed/2) % q.boxed-q.boxed/2, (np.arange(q.p.shape[1])+.5)*q.h
    inside = x[:, None, None]**2+side[None, :, None]**2+side[None, None, :]**2 < near**2
    all_ = (q.p.conj()*q.q).imag+((q.a.conj()*q.e).imag if q.kind == "alone" else 0)
    return 4*q.h**3*float(all_[inside].sum())


def rush(kind, turns, speeds, h, force=.1, coast=4, box=(2., .65), watch=False):
    """Push a patch along, from rest. The push is steady, and as strong as what would give a stone as heavy as the patch a speed of `force` in one T₀. Each time it should have got to one of these speeds, let it coast for a while.
    For each stop: the speed it should have, then how fast it goes, how long, how wide and how fast turning it is next to when it was at rest, and how much energy there is next to then. With `watch`, what gets away from it is soaked up more than .6 λ₀ from its middle, as if there were no end to space, and we also say how much of its spin is still within .4 λ₀ and how far the pairs in the middle are pulled, next to then."""
    q, see = Patch(kind, turns, h=h, box=box, at=box[0]/2, round_=True), sums(kind, turns)
    start, each, every = q.energy(), see["energy"]*see["push"]/see["spin"], 4
    at, angle, had = 0., q.begin["angle"], 0.

    def go(steps, much=0.):
        nonlocal at, angle
        gone, turned, long, wide = 0., 0., [], []
        for _ in range(steps):
            q.advance(every)
            if much:
                q.push(much, at)
            if watch:
                q.soak(every*q.dt, at)
            s = q.see()
            gone += (s["at"]-at+box[0]/2) % box[0]-box[0]/2
            turned += (s["angle"]-angle+math.pi) % (2*math.pi)-math.pi
            at, angle = s["at"], s["angle"]
            long.append(s["long"])
            wide.append(s["wide"])
        t = steps*every*q.dt
        return gone/t, float(np.mean(long)), float(np.mean(wide)), turned/t
    n = round(coast/q.dt/every)
    _, a, b, c = go(n)
    top = lambda: float(np.abs(q.p[np.abs((q.x-at+box[0]/2) % box[0]-box[0]/2) < .1]).max())
    whole, high = spin(q), top()
    rows = []
    for v in speeds:
        want = v/math.sqrt(1-v*v)
        steps = round((want-had)/force/q.dt/every)
        if steps:
            go(steps, (want-had)*each/steps)
        had = want
        went, long, wide, turn = go(n)
        rows.append([v, went, long/a, wide/b, turn/c, q.energy()/start]+([spin(q)/whole, top()/high] if watch else []))
    return rows


def jolt(kind, turns, time=100, much=.1, seed=1, h=.025, open_=False):
    """Does it last? Shake the patch, by as much as a tenth of how far its middle swings. For each 10 T₀: how much of its spin is within .4 λ₀ of its middle, next to the start. With `open_`, what gets away is soaked up."""
    q = Patch(kind, turns, h=h, box=(2., .8) if open_ else (1.6, .65), at=1. if open_ else .8, round_=True)
    rng = np.random.default_rng(seed)

    def noise():
        a = rng.normal(size=q.p.shape+(2,)) @ [1, 1j]
        for i in range(3):
            n = a.shape[i]
            k = np.exp(-(np.arange(n)*math.pi/n/h*.05)**2/2)
            basis = np.cos(math.pi*(np.arange(n)[:, None]+.5)*np.arange(n)/n)*np.where(np.arange(n), math.sqrt(2/n), math.sqrt(1/n))
            a = np.moveaxis(np.tensordot(basis*k@basis.T, a, (1, i)), 0, i)
        return a/np.abs(a).max()
    size = np.abs(q.p)
    q.p, q.q = q.p+much*size*noise(), q.q+much*np.abs(q.q)*noise()
    first, rows = spin(q), [[0., 1.]]                    # a shake gives it a push as well, so spin() follows it
    for n in range(1, 11):
        while q.time < n*time/10-1e-9:
            q.advance(4 if open_ else round(n*time/10/q.dt)-round(q.time/q.dt))
            if open_:
                q.soak(4*q.dt, q.see()["at"])
        rows.append([q.time, spin(q)/first])
    return rows


# --- The runs ----------------------------------------------------------------------------------------
PACES, DEEP, MID = (0., .25, .5, .75, 1.), 2., dict(alone=1.9, passed=.5)
SPEEDS = dict(alone=(.1, .15, .2, .25, .3), passed=(.3, .6, .8))
TOO_FAST = (.35,)*5                                         # push one of the "alone" ones to this speed, and leave it to itself


def cases():
    out = {}
    for kind, all_ in STRONG.items():
        mid = MID[kind]
        out |= {f"fall/{kind}/{x}": (fall, dict(kind=kind, turns=x)) for x in all_}
        out |= {f"pace/{kind}/{p}": (fall, dict(kind=kind, turns=mid, pace=p, time=11)) for p in PACES if p != .5}
        out |= {f"own/{kind}": (fall, dict(kind=kind, turns=mid, own=True))}
        out |= {f"lower/{kind}/{p}": (lower, dict(kind=kind, turns=mid, pace=p, deep=DEEP)) for p in (0., .5, 1.)}
        out |= {f"check/{kind}/fine": (fall, dict(kind=kind, turns=mid, h=1/60)), f"check/{kind}/steps": (fall, dict(kind=kind, turns=mid, step=.175)), f"check/{kind}/box": (fall, dict(kind=kind, turns=mid, box=(2.8, .9))),
                f"check/{kind}/gentle": (fall, dict(kind=kind, turns=mid, slope=.0025, time=20)), f"check/{kind}/steep": (fall, dict(kind=kind, turns=mid, slope=.02, time=8))}
        out |= {f"jolt/{kind}/{x}": (jolt, dict(kind=kind, turns=x, much=.1, open_=True)) for x in all_}
        gently = dict(force=.025, coast=2, box=(2.4, .8), watch=True) if kind == "alone" else {}
        out |= {f"rush/{kind}{name}": (rush, dict(kind=kind, turns=mid, speeds=SPEEDS[kind], h=1/dict(alone=70, passed=120)[kind]*more, **gently)) for name, more in (("", 1), ("/coarse", 1.5))}
    return out | {"rush/alone/on": (rush, dict(kind="alone", turns=MID["alone"], speeds=TOO_FAST, h=1/50, force=.025, coast=5, box=(2.4, .8), watch=True))}


def cached(name):
    f, how = cases()[name]
    return fr.CACHE/f"drop_{hashlib.sha1(json.dumps([SOLVER, f.__name__, how], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(name)
    if not path.exists():
        f, how = cases()[name]
        fr.save(path, f(**how))
    return name, json.loads(path.read_text(encoding="utf-8"))


def shape(kind, turns, step=.005, out=.75):
    """What the browser needs to start from a patch: how fast it turns, how hard it is to get going for each unit of its spin, and how far the pairs are pulled at each step out from its middle"""
    w, r, P, *_ = patch(kind, turns)
    q = sums(kind, turns)
    return dict(turn=float(f"{w:.8g}"), heavy=float(f"{q['energy']*q['push']/q['spin']:.6g}"), step=step, far=[float(f"{v:.5g}") for v in np.interp(np.arange(0, out, step), r, P)])


def pack(runs):
    all_ = {(k, x): sums(k, x) for k, s in STRONG.items() for x in s}
    own = {k: sums(k, x, own=True) for k, x in MID.items()}
    says = lambda q: 2*q["pull"]/q["push"]
    return dict(tidy(dict(paces=PACES, deep=DEEP, runs=runs, sums={f"{k}/{x}": [q["energy"], q["push"], q["half"], q["turns"], says(q)] for (k, x), q in all_.items()}, own={k: says(q) for k, q in own.items()})),
                shapes={f"{k}/{x}": shape(k, x) for k, x in all_})


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for falling patches are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    table = lambda q, wide: isinstance(q, list) and len(q) > 1 and all(isinstance(r, list) and len(r) == wide and all(map(number, r)) for r in q)
    on_time = lambda times, want: len(times) == len(want) and all(abs(a-b) < .05 for a, b in zip(times, want))
    need(isinstance(data, dict) and set(data) == {"paces", "deep", "runs", "sums", "own", "shapes"} and all(isinstance(data[k], dict) for k in ("runs", "sums", "own", "shapes")), "a part is missing")
    need((data["paces"], data["deep"]) == (list(PACES), DEEP), "they were made with other settings")
    runs, names = data["runs"], [f"{k}/{x}" for k, s in STRONG.items() for x in s]
    need(set(runs) == set(cases()), "a run is missing")
    need(set(data["sums"]) == set(data["shapes"]) == set(names) and set(data["own"]) == set(STRONG), "a patch is missing")
    need(all(isinstance(q, list) and len(q) == 5 and all(map(number, q)) for q in data["sums"].values()) and all(map(number, data["own"].values())), "a sum is missing")
    for n, q in data["shapes"].items():
        need(isinstance(q, dict) and set(q) == {"turn", "heavy", "step", "far"} and all(number(q[k]) and q[k] > 0 for k in ("turn", "heavy", "step")) and len(q["far"]) == 150 and all(map(number, q["far"])) and q["far"][0] > .1 and all(a >= b >= 0 for a, b in zip(q["far"], q["far"][1:])), f"the shape of {n}")
    for name, q in runs.items():
        kind = name.split("/")[0]
        if kind in ("fall", "pace", "own", "check"):
            need(isinstance(q, dict) and set(q) == {"rows", "ratio", "drift"} and table(q["rows"], 3) and number(q["ratio"]) and number(q["drift"]) and abs(q["drift"]) < .002, name)
            how = cases()[name][1]
            need(on_time([r[0] for r in q["rows"]], range(1, how.get("time", 14)+1)), f"{name} should be looked at after each T₀, to the end")
            need(all(abs(r[2]/stone(how.get("slope", .005), r[0])-1) < 2e-3 for r in q["rows"]), f"the stone next to {name} should fall as a stone does")
            need(abs(sum(r[1]*r[2] for r in q["rows"])/sum(r[2]**2 for r in q["rows"])-q["ratio"]) < 1e-3, f"how fast {name} fell should be that of its rows")
        else:
            need(table(q, dict(lower=3, jolt=2, rush=8 if "alone" in name else 6)[kind]), name)
            need(kind != "jolt" or on_time([r[0] for r in q], range(0, 101, 10)), f"{name} should go on for 100 T₀")
            need(kind != "lower" or len(q) == 8 and q[0][0] == 1 and all(a[0] <= b[0] for a, b in zip(q, q[1:])), f"{name} should have all its stops on the way down")
    for n in names:
        need(abs(runs[f"fall/{n}"]["ratio"]/data["sums"][n][4]-1) < .025, "patches should fall as the sums say")
        need(abs(data["sums"][n][1]-1) < .001 or n.startswith("alone"), "a patch that is handed on should be as hard to get going as its energy says")
    fell = {k: [runs[f"fall/{k}/{x}"]["ratio"] for x in s] for k, s in STRONG.items()}
    need(all(abs(v-1) < .01 for v in fell["passed"]), "patches that are handed on should fall as a stone does")
    need(fell["alone"][0] > 1.1 and fell["alone"][1] > fell["alone"][0]+.05 and fell["alone"][2] > fell["alone"][1]+.05, "among pairs that keep their swing, a strong patch should fall faster than a weak one")
    for k, x in MID.items():
        usual = runs[f"fall/{k}/{x}"]["ratio"]
        need(all(abs(runs[f"pace/{k}/{p}"]["ratio"]-2*p*data["sums"][f"{k}/{x}"][4]) < .04 for p in PACES if p != .5), "how fast they fall should go by how much pairs slow")
        need(abs(runs[f"own/{k}"]["ratio"]/data["own"][k]-1) < .03, "the other rule should do as its sum says")
        need(all(abs(q["ratio"]/usual-1) < .015 for n, q in runs.items() if n.startswith(f"check/{k}/")), "it shouldn't depend on our steps")
        for p in (0., .5, 1.):
            K, size, turn = runs[f"lower/{k}/{p}"][-1]
            need(abs(K-DEEP) < 1e-6 and abs(size/K**(p-1)-1) < .03 and abs(turn*K**p-1) < .01, "a patch that is lowered should shrink by the rule")
    for x in STRONG["passed"]:
        need(runs[f"jolt/passed/{x}"][-1][1] > .99, "patches that are handed on should last")
    kept = [runs[f"jolt/alone/{x}"][-1][1] for x in STRONG["alone"]]
    need(min(kept) > .97, "patches among pairs that keep their swing should last too")
    for k, speeds in SPEEDS.items():
        a, b = runs[f"rush/{k}"], runs[f"rush/{k}/coarse"]
        need([r[0] for r in a] == [r[0] for r in b] == list(speeds), "they were pushed to other speeds")
        need(all(abs(p[2]/q[2]-1) < .05 for p, q in zip(a, b) if p[2] < 1.5), "how long they get shouldn't depend on our cells")
    short = lambda r: abs(r[2]/math.sqrt(1-r[1]**2)-1)
    need(all(short(a) < short(b)+.002 for a, b in zip(runs["rush/passed"], runs["rush/passed/coarse"])), "with smaller cells, its length should come nearer to what relativity says")
    for v, went, long, wide, turn, energy in runs["rush/passed"]:
        less = math.sqrt(1-went*went)                        # go by the speed that it really had
        need(abs(went/v-1) < .025 and abs(long/less-1) < (.03 if v < .7 else .05) and abs(wide-1) < .03 and abs(turn/less-1) < .03 and abs(energy*less-1) < .025, "a patch that is handed on should get shorter and turn more slowly as it is pushed along")
    for name in ("rush/alone", "rush/alone/coarse"):
        long = [r[2] for r in runs[name]]
        need(all(b > a for a, b in zip(long, long[1:])) and 1.05 < long[2] < 1.2 and long[-1] > 1.25 and runs[name][-1][6] > .85, "among pairs that keep their swing, a patch that is pushed along should get longer")
    gone = [r[6] for r in runs["rush/alone/on"]]
    need([r[0] for r in runs["rush/alone/on"]] == list(TOO_FAST) and all(b < a for a, b in zip(gone, gone[1:])) and gone[-1] < .3, "a patch that is pushed too fast for its pairs should lose its light")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(name, json.dumps(tidy(q))[-420:], flush=True)
    if not a.only:
        data = json.loads(json.dumps(pack(runs)))
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
