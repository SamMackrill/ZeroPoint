"""Why is every charge the same? An aether that is full takes and gives charge only by the whole one.

Ray Fleming says that particles always have the same unit of charge, or a whole number of them, and that the reason must lie in the aether. As a way forward he points to Paul Dirac's sea: all places with an energy below zero are taken already, in empty space too. "Bubbles fill holes and the particles annihilate, but bubbles are also repelled by other bubbles."
In polarise.py we left the sea out, and put one wave in by hand. Here it is in.

There is one thing more. In polarise.py the pairs turned right-handed waves into left-handed ones, and could only do that fully, in part or the other way round. Here each pair can also do it early or late. So it has a dial: `sig` says how far it is in step with the rest, and `pi` how far it is early. Where the dials of the pairs go right round once on the way from one end to the other, the sea gathers exactly one charge. (Jeffrey Goldstone and Frank Wilczek, Physical Review Letters 47, 986, 1981.)

`Row` is a row of places, followed in time with every wave in its sea.
`Ball` is full space: pairs that turn over from the middle outwards, once, in every direction. There it takes waves of two kinds.
Everything is in units in which hbar, the speed of light and the weight of a wave where all pairs are in step are 1.

    python -m sim.williamson_fleming.whole        all of it (some minutes), then packed for the lab
"""
from __future__ import annotations

import functools
import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"whole.json"
PM, KEV = .386159, 510.999                                     # hbar/mc of an electron in pm, and what it weighs
N, DX = 320, .25                                               # the row: how many places, and how far apart
RULES = dict(pull=3., firm=2., lean=.6)                        # how strongly waves and pairs act on each other, how firmly pairs hold their swing, and how much they'd rather be in step with all others
HOLE = dict(pull=.7, firm=.5, lean=0., taken=False, dial=False)       # a wave in a hole, as in polarise.py, but in a row: no sea, and no pair can be early or late
ROOM = 16.                                                     # we count the charge up to this far on both sides
soft = lambda f: .25*np.roll(f, 1)+.5*f+.25*np.roll(f, -1)
ahead = lambda f: np.roll(f, -1, 0)


class Row:
    """A row of places that closes on itself. Waves hop from place to place. Pairs in step make every other hop easier, pairs that are early make every other place cheaper.
    `taken` says whether all places below zero are taken. If not, there is one wave only. `dial` says whether pairs can be early or late."""
    def __init__(self, n=N, dx=DX, pull=3., firm=2., lean=.6, taken=True, dial=True):
        if n % 4:
            raise ValueError("The number of places has to be a multiple of four")
        self.n, self.dx, self.pull, self.firm, self.lean, self.taken, self.dial, self.dt = n, dx, pull, firm, lean, taken, dial, .2*dx
        self.x, self.odd = (np.arange(n)-(n-1)/2)*dx, (-1.)**np.arange(n)
        self.c = self.k = 0.
        if taken:                                               # What the sea does to pairs that are all alike is taken off, so that those stay as they are, wherever their dials point
            self.point(0*self.x)
            self.fill()
            c = self.drag()[0].mean()
            self.point(0*self.x+.25)
            self.fill()
            self.c, self.k = c, self.drag()[1].mean()
        self.point(0*self.x)

    def point(self, turns):
        """Set every dial, in turns"""
        self.sig, self.pi = np.cos(2*math.pi*turns), np.sin(2*math.pi*turns)
        self.vs, self.vp, self.time = 0*self.x, 0*self.x, 0.
        return self

    def twist(self, turns=1., wide=2., at=0.):
        """`turns` turns in all, spread over about `wide` to both sides of `at`"""
        return self.point(turns*(1+np.tanh((self.x-at)/wide))/2)

    def rules(self, push=0.):
        g = soft(self.sig)
        return push-self.odd*soft(self.pi), .5/self.dx+.25*self.odd*(g+np.roll(g, -1))

    def fill(self, many=None):
        """Work out the energies of all places and take those below zero, or just `many` from the bottom. Without a sea, take the first one above zero."""
        d, hop = self.rules()
        H, i = np.diag(d), np.arange(self.n)
        j = (i+1) % self.n
        H[i, j] += hop
        H[j, i] += hop
        self.levels, waves = np.linalg.eigh(H)
        to = int((self.levels < 0).sum()) if many is None else many
        self.f = waves[:, :to].astype(complex) if self.taken else waves[:, to:to+1].astype(complex)
        return self

    def much(self):
        return (self.f.real**2+self.f.imag**2).sum(1)

    def drag(self):
        """What the waves do to the pairs, for each length of row"""
        w = (self.f.real*ahead(self.f.real)+self.f.imag*ahead(self.f.imag)).sum(1)*self.odd
        return soft(.5*(w+np.roll(w, 1)))/self.dx, soft(-self.odd*self.much())/self.dx

    def force(self):
        S, P = self.drag()
        bend = lambda f: (np.roll(f, -1)-2*f+np.roll(f, 1))/self.dx**2
        k, y2 = .5*self.firm**2*(self.sig**2+self.pi**2-1), self.pull**2
        return bend(self.sig)-y2*(S-self.c*self.sig)-k*self.sig+self.lean**2*(1-self.sig), (bend(self.pi)-y2*(P-self.k*self.pi)-k*self.pi-self.lean**2*self.pi if self.dial else 0*self.pi)

    def settle(self, many=None, tol=1e-5, most=3000):
        """Let the pairs slide to where they like it best: first straight downhill, so that they can't overshoot, and then with a run-up that stops whenever they go uphill. A turn that gets too sharp slips through between two places, and then `gone` is true."""
        vs, vp, s, turns, self.gone = 0*self.x, 0*self.x, .25*self.dx, round(self.turns()), False
        for k in range(most):
            F = self.fill(many).force()
            worst = max(abs(F[0]).max(), abs(F[1]).max())
            if worst < tol:
                break
            if k < 150:
                step = min(.4*self.dx**2, .05/worst)
                self.sig, self.pi = self.sig+step*F[0], self.pi+step*F[1]
            else:
                if (F[0]*vs).sum()+(F[1]*vp).sum() < 0:
                    vs, vp = 0*vs, 0*vp
                vs, vp = .995*vs+s*F[0], .995*vp+s*F[1]
                self.sig, self.pi = self.sig+s*vs, self.pi+s*vp
            if round(self.turns()) != turns:
                self.gone = True
                break
        else:
            raise ArithmeticError("it doesn't settle")
        self.vs, self.vp, self.time = 0*self.x, 0*self.x, 0.
        return self.fill(None if self.gone else many)

    def waves(self, push, t):
        """A phase at each place, and hops across every other gap, then across the rest. That loses none of any wave."""
        d, hop = self.rules(push)
        turn, f = np.exp(-.5j*t*d)[:, None], self.f

        def across(first, t):
            a, b = f[first::2], f[(first+1) % 2::2]
            if first:
                b = np.roll(b, -1, 0)
            c, s = np.cos(t*hop[first::2])[:, None], -1j*np.sin(t*hop[first::2])[:, None]
            a, b = c*a+s*b, c*b+s*a
            f[first::2], f[(first+1) % 2::2] = a, np.roll(b, 1, 0) if first else b
        f *= turn
        across(0, .5*t)
        across(1, t)
        across(0, .5*t)
        f *= turn

    def run(self, steps=1, push=0., rub=0., soak=None):
        """Some steps in time. `push` says what each place costs a charge. With `rub` the swinging of the pairs dies down. `soak` swallows waves, as walls that don't throw them back."""
        dt = self.dt
        F = self.force()
        for _ in range(steps):
            self.vs, self.vp = self.vs+.5*dt*F[0], self.vp+.5*dt*F[1]
            self.sig, self.pi = self.sig+.5*dt*self.vs, self.pi+.5*dt*self.vp
            self.waves(push, dt)
            if soak is not None:
                self.f *= soak[:, None]
            self.sig, self.pi = self.sig+.5*dt*self.vs, self.pi+.5*dt*self.vp
            F = self.force()
            fade = 1-rub*dt
            self.vs, self.vp = fade*(self.vs+.5*dt*F[0]), fade*(self.vp+.5*dt*F[1])
            self.time += dt
        return self

    def charge(self):
        """How many waves there are at each place beyond what the sea has where all pairs are alike. One more is an electron, and one too few a positron. Neighbours are averaged, since waves here sit on every other place."""
        return soft(self.much())-(.5 if self.taken else 0.)

    def middle(self):
        """Where most of the charge is, on a row that closes on itself"""
        q, a = self.charge()**2, 2*math.pi*self.x/(self.n*self.dx)
        return math.atan2((q*np.sin(a)).sum(), (q*np.cos(a)).sum())*self.n*self.dx/2/math.pi

    def away(self, at):
        """How far each place is from `at`, the short way round"""
        long = self.n*self.dx
        return (self.x-at+long/2) % long-long/2

    def near(self, at=0., room=ROOM):
        return float(self.charge()[abs(self.away(at)) <= room].sum())

    def turns(self):
        """How often the dials go round on the way round"""
        a = np.arctan2(self.pi, self.sig)
        return float(((np.roll(a, -1)-a+math.pi) % (2*math.pi)-math.pi).sum()/(2*math.pi))

    def parts(self, push=0.):
        """What it weighs: the waves, how the pairs differ from their neighbours and how they move, and what it costs them to be out of step"""
        d, hop = self.rules(push)
        w = (self.f.real*ahead(self.f.real)+self.f.imag*ahead(self.f.imag)).sum(1)
        q = self.sig**2+self.pi**2
        waves = (d*self.much()+2*hop*w).sum()-.5*(self.c*self.sig**2+self.k*self.pi**2).sum()*self.dx
        differ = .5*((ahead(self.sig)-self.sig)**2+(ahead(self.pi)-self.pi)**2).sum()/self.dx+.5*(self.vs**2+self.vp**2).sum()*self.dx
        out = (self.firm**2/8*(q-1)**2+self.lean**2*(.5*q-self.sig+.5)).sum()*self.dx
        return np.array([waves, differ/self.pull**2, out/self.pull**2])

    def energy(self, push=0.):
        return float(self.parts(push).sum())


@functools.lru_cache(None)
def empty(n=N, dx=DX, **rules):
    """What a row weighs in which all pairs are in step"""
    r = Row(n, dx, **{**RULES, **rules}).fill()
    return r.parts()


def one(kind="turn", n=N, dx=DX, **rules):
    """One at rest: a whole turn of the pairs, or a wave in a hole"""
    if kind == "hole":
        r = Row(n, dx, **HOLE)
        r.sig = 1-.4*np.exp(-r.x**2/4)
        return r.settle()
    return Row(n, dx, **{**RULES, **rules}).twist().settle(n//2+1)


def copy(r):
    out = object.__new__(Row)
    out.__dict__.update({k: v.copy() if isinstance(v, np.ndarray) else v for k, v in r.__dict__.items()})
    return out


def two(r, gap, alike=True):
    """Two of them, `gap` apart: their dials add up"""
    k, out = round(gap/2/r.dx), copy(r)
    z = r.sig+1j*r.pi
    w = np.roll(z, -k)*(np.roll(z, k) if alike else np.roll(z, k).conj())
    out.sig, out.pi = w.real, w.imag
    return out.fill()


def shared(w, zero):
    """What two turns would weigh if the waves that belong to them could both take the lower of their two places. Then we would know what it does that each place holds one wave."""
    low, high = w.levels[w.levels < 0][-2:]
    return w.energy()-float(zero)-float(high-low)


PUSHED = 12.                                                   # how long a push lasts


def shape(x, way):
    """How a push acts along the row: on all of it, on its right half only, or on each half away from the other"""
    fade = np.exp(-(x/12)**8)
    return fade*x*{"even": 1, "half": (1+np.tanh(x))/2, "apart": np.tanh(x)}[way]


def pushed(r, way, push, after=240.):
    """Push one that is at rest, let its waves die down, and see how much of its charge is still together. The push swells and fades."""
    rest, r = r.near(), copy(r)
    start = r.energy()
    many = round(PUSHED/r.dt)
    for k in range(many):
        r.run(1, push*math.sin(math.pi*(k+.5)/many)**2*shape(r.x, way))
    brings = r.energy()-start
    if r.taken:
        r.run(round(after/r.dt), rub=.1)
        left = 0.
        for _ in range(20):                                     # some waves still slosh to and fro, so take the mean
            left += r.run(20, rub=.1).near(r.middle())/20
    else:                                                       # one wave: whatever runs off is swallowed on the far side
        for _ in range(round(after)):
            far = abs(r.away(r.middle()))
            r.run(round(1/r.dt), rub=.1, soak=1-r.dt*.5*np.clip((far-22)/18, 0, 1)**2)
        left = r.near(r.middle())
    return dict(way=way, push=push, brings=brings, rest=rest, left=left, turns=r.turns())


def meet(r, gap, alike, long=160.):
    """Two at rest, let go: where they are and how much charge there is on each side as time goes by. For a turn and a turn back, the waves of the pairs die down far away."""
    w, rows = two(r, gap, alike), []
    rub = 0. if alike else .4*np.clip((abs(w.x)-22)/14, 0, 1)**2
    for k in range(int(long/2)+1):
        q = w.charge()
        right = (w.x > 0) & (w.x < w.n*w.dx/2-1)
        s = float(q[right].sum())
        rows.append([w.time, s, float((q*w.x)[right].sum()/s) if abs(s) > .5 else 0., w.energy()])
        w.run(round(2/w.dt), rub=rub)
    return rows


# --- Full space ------------------------------------------------------------------------------------------
def bessel(top, x):
    """j_0 to j_top at all of `x`, from the top downwards"""
    x, many = np.maximum(np.asarray(x, float), 1e-8), max(top, 1)            # it takes j_0 and j_1 to get the size right
    up, now, out = np.zeros_like(x), np.full_like(x, 1e-250), np.zeros((many+1,)+x.shape)
    for l in range(int(max(many, x.max(initial=0)))+40, -1, -1):
        if l <= many:
            out[l] = now
        up, now = now, (2*l+1)/x*now-up
        big = abs(now) > 1e200
        if big.any():
            up[big] *= 1e-200
            now[big] *= 1e-200
            out[:, big] *= 1e-200
    j0, j1 = np.sin(x)/x, np.sin(x)/x**2-np.cos(x)/x
    use = abs(j0) > abs(j1)
    return (out*np.where(use, j0/np.where(use, out[0], 1), j1/np.where(use, 1, out[1])))[:top+1]


def erfc(x):
    return np.vectorize(math.erfc, otypes=[float])(x)


def last(x):
    """The exponential integral E1"""
    t = np.linspace(0, 1, 200001)[1:]
    return float(np.trapezoid(np.exp(-x/t)/t, t))


class Ball:
    """Standing waves in a big ball with a wall at `wide`, after S. Kahana and G. Ripka, Nuclear Physics A 429, 462 (1984). `top` is the most that waves go round, `fast` their highest momentum.
    The pairs turn over: right in the middle their dials are half a turn on, and far away they are in step. How early a pair is has three parts here, one for each direction, and they point away from the middle. That needs waves of two kinds, which such pairs turn into each other."""
    def __init__(self, wide=16., fast=9., top=30, n=400):
        self.wide, self.top = wide, top
        g, w = np.polynomial.legendre.leggauss(n)
        self.r = (g+1)*wide/2
        self.w = w*wide/2*self.r**2
        self.k, self.J = [], []
        x = np.linspace(1e-3, fast*wide, int(fast*wide*12))
        all_ = bessel(top+1, x)
        for K in range(top+1):
            i = np.nonzero(all_[K][:-1]*all_[K][1:] < 0)[0]
            a, b = x[i], x[i+1]
            for _ in range(50 if len(i) else 0):
                m = (a+b)/2
                same = bessel(K, a)[K]*bessel(K, m)[K] > 0
                a, b = np.where(same, m, a), np.where(same, b, m)
            k = (a+b)/2/wide
            self.k.append(k)
            B = bessel(K+1, np.outer(k, self.r)) if len(k) else None
            norm = 1/np.sqrt(wide**3/2*bessel(K+1, k*wide)[K+1]**2) if len(k) else None
            self.J.append({l: B[l]*norm[:, None] for l in (K-1, K, K+1) if l >= 0} if len(k) else {})
        self.free = self.waves(np.ones(n), np.zeros(n))

    def matrix(self, K, parity, sig, pi):
        k, J = self.k[K], self.J[K]
        N, c = len(k), -1/(2*K+1)
        s = math.sqrt(1-c*c)
        parts = [(K, K+1, 1), (K, K-1, -1)] if parity == 0 else [(K+1, K, -1), (K-1, K, 1)]        # how far each part goes round, above and below, and the sign of its motion
        parts, mix = parts[:1] if K == 0 else parts, [[c, s], [s, -c]]
        H = np.zeros((2*len(parts)*N,)*2)
        S, P = self.w*(sig-1), self.w*pi
        for a, (l, q, way) in enumerate(parts):
            U, V = slice(2*a*N, (2*a+1)*N), slice((2*a+1)*N, (2*a+2)*N)
            H[U, U] = np.eye(N)+(J[l]*S)@J[l].T
            H[V, V] = -np.eye(N)-(J[q]*S)@J[q].T
            H[U, V] += way*np.diag(k)
            H[V, U] += way*np.diag(k)
            for b, (_, q2, _) in enumerate(parts):
                W = slice((2*b+1)*N, (2*b+2)*N)
                M = mix[a][b]*(J[l]*P)@J[q2].T
                H[U, W] += M
                H[W, U] += M.T
        return H, parts

    def waves(self, sig, pi, density=False):
        """The energies of all places. With `density` also how many of those below zero are at each distance, next to empty space."""
        levels, much = [], np.zeros(len(self.r))
        for K in range(self.top+1):
            if not len(self.k[K]):
                continue
            here = []
            for parity in (0, 1):
                H, parts = self.matrix(K, parity, sig, pi)
                if not density:
                    here.append(np.linalg.eigvalsh(H))
                    continue
                e, v = np.linalg.eigh(H)
                here.append(e)
                N = len(self.k[K])
                for a, (l, q, _) in enumerate(parts):
                    for j, part in ((l, v[2*a*N:(2*a+1)*N]), (q, v[(2*a+1)*N:(2*a+2)*N])):
                        psi = (self.J[K][j].T@part)**2
                        much += (2*K+1)*(psi[:, e < 0].sum(1)-psi[:, e >= 0].sum(1))/2
            levels.append(here)
        return (levels, much) if density else levels

    @staticmethod
    def reach(cut, e):
        """What a place with the energy `e` adds, if the pairs feel waves only up to about the energy `cut` (Julian Schwinger's way to draw that line softly)"""
        a = abs(e)
        return 2*(np.exp(-(a/cut)**2)*cut-a*math.sqrt(math.pi)*erfc(a/cut))

    def sea(self, levels, cut):
        """How much more all places below zero weigh than in empty space"""
        return float(sum((2*K+1)*sum(self.reach(cut, p).sum()-self.reach(cut, q).sum() for p, q in zip(now, free)) for K, (now, free) in enumerate(zip(levels, self.free)))/4/math.sqrt(math.pi))

    def turned(self, R):
        """Pairs that turn over within about `R`"""
        F = 2*np.arctan((R/self.r)**2)
        return np.cos(F), np.sin(F)


def pull_for(cut):
    """How strongly waves and pairs must act on each other for a sea with this reach to hold the pairs in step all by itself"""
    return 2*math.pi/math.sqrt(last(1/cut**2))


AT = np.arange(0, 5.01, .1)                                   # where we say how much of the charge there is
REACH = 1.2, 1.35, 1.5, 1.65, 1.8                             # up to which energy the pairs feel the waves
SIZES = tuple(round(.3+.1*k, 1) for k in range(28))


TRIED = dict(usual={}, wide=dict(wide=20., top=36, n=500), fast=dict(fast=12., n=500))        # a bigger ball, and faster waves
TRY = 1.2


def ball(sizes=SIZES, **how):
    b, rows, level = Ball(**how), [], 1.
    for R in sizes:
        levels, much = b.waves(*b.turned(R), density=True)
        level = min((float(e) for e in levels[0][0] if abs(e) < .9995), key=lambda e: abs(e-level+.08), default=1.)      # the one that sinks: a little below where it was
        low = sorted({round(float(e), 4) for now in levels[:4] for part in now for e in part if abs(e) < 2})
        rows.append(dict(size=R, level=level, sea=[b.sea(levels, cut) for cut in REACH], levels=low))
        if level > 0:                                           # it is still above zero, so the wave that is in it has to be put there
            e, v = np.linalg.eigh(b.matrix(0, 0, *b.turned(R))[0])
            i, n = int((e < 0).sum()), len(b.k[0])
            much = much+(b.J[0][0].T@v[:n, i])**2+(b.J[0][1].T@v[n:, i])**2
        rows[-1].update(whole=float(much@b.w), radius=math.sqrt(abs(float((much*b.w*b.r**2)[b.r < 8].sum()))), much=np.interp(AT, b.r, much).tolist())
    return dict(reach=list(REACH), pull=[pull_for(c) for c in REACH], at=AT.tolist(), rows=rows)


def tried():
    """One size, worked out in other ways"""
    pick = lambda q: {k: q[k] for k in ("size", "level", "sea", "whole", "radius")}
    return [dict(name=k, **pick(ball((.8, 1., TRY), **q)["rows"][-1])) for k, q in TRIED.items()]


# --- All of it --------------------------------------------------------------------------------------------
WIDTHS = .15, .2, .3, .4, .5, .6, .7, .75, .8, .85, .9, 1., 1.2, 1.5, 2., 3., 4.
PARTS = tuple(round(.05*k, 2) for k in range(41))
OTHERS = [dict(pull=p, firm=f, lean=m) for p, f, m in ((2., 2., .4), (2., 2., .6), (2.5, 2., .6), (3., 1., .6), (3., 4., .6), (4., 2., .6), (3., 2., .4), (3., 2., .8), (3., 2., 1.), (4., 4., 1.))]
PUSHES = [(way, q) for way in ("even", "half", "apart") for q in (.05, .1, .15, .2, .3)]
HARD = ("half", .45), ("half", .6), ("apart", .45), ("apart", .6)        # so hard that they bring enough energy to make many new waves and holes
GAPS = 4, 5, 6, 7, 8, 10, 12, 14, 17, 20, 24
CHECKS = dict(usual={}, fine=dict(n=480, dx=1/6), wide=dict(n=440), finest=dict(n=640, dx=.125))
SETTINGS = dict(pm=PM, electron=KEV, n=N, dx=DX, room=ROOM, pushed=PUSHED, rules=RULES, hole=HOLE)


def about(r, zero):
    """What one at rest is like"""
    if r.gone:
        return dict(gone=True)
    q = r.charge()
    level = min((float(e) for e in r.levels if abs(e) < .97), key=abs, default=1.)
    return dict(gone=False, weighs=r.energy()-float(zero), level=level, charge=float(q[abs(r.x) < r.n*r.dx/4].sum()), wide=math.sqrt(abs(float((q*r.x**2)[abs(r.x) < 20].sum()))), least=float(np.hypot(r.sig, r.pi).min()))


def apart(turn):
    """What two of them weigh at some distances"""
    rows, zero = [], empty()
    for gap in GAPS:
        near, back = two(turn, gap), two(turn, gap, False)
        rows.append(dict(gap=gap, **{k: dict(weighs=w.energy()-zero.sum(), waves=float(w.parts()[0]-zero[0])) for k, w in (("alike", near), ("other", back))}, shared=shared(near, zero.sum())))
    return rows


def make():
    say = lambda *a: print(*a, flush=True)
    r = Row(**RULES)
    sharp = [[w, r.twist(1, w).fill().near(0, 20), min(r.levels, key=abs)] for w in WIDTHS]
    part = [[t, r.twist(t, 3).fill().near(0, 20)] for t in PARTS]
    say("turned by hand")
    turn, hole = one(), one("hole")
    zero = empty().sum()
    others = [dict(**q, **about(one(**q), empty(**q).sum())) for q in OTHERS]
    checks = [dict(name=k, **about(one(**q), empty(**q).sum())) for k, q in CHECKS.items()]
    say("at rest", about(turn, zero), about(hole, 0), others, checks)
    pushes = []
    for kind, r in (("turn", turn), ("hole", hole)):
        for way, q in PUSHES:
            pushes.append(dict(kind=kind, **pushed(r, way, q)))
            say(pushes[-1])
    hard = [pushed(turn, *q) for q in HARD]
    say(hard)
    gaps = apart(turn)
    say(gaps)
    films = {k: meet(turn, gap, alike) for k, gap, alike in (("alike", 8, True), ("near", 5, False), ("far", 8, False))}
    for k, v in films.items():
        say(k, v[::10])
    full = dict(**ball(), checks=tried())
    say([(q["size"], round(q["level"], 3), [round(v, 3) for v in q["sea"]], round(q["whole"], 3), round(q["radius"], 3)) for q in full["rows"]])
    state = lambda r: dict(sig=r.sig.tolist(), pi=r.pi.tolist())
    return tidy(dict(set=SETTINGS, one=dict(**about(turn, zero), **state(turn)), hole=dict(**about(hole, 0), **state(hole)),
                     sharp=sharp, part=part, others=others, checks=checks, pushes=pushes, hard=hard, gaps=gaps, films=films, ball=full))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for whole charges are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for whole charges are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    need(isinstance(data, dict) and set(data) == {"set", "one", "hole", "sharp", "part", "others", "checks", "pushes", "hard", "gaps", "films", "ball"}, "something is missing")
    need(data["set"] == tidy(SETTINGS), "they were made in another world")
    for k, lo, hi in (("one", .6, .65), ("hole", .9, .91)):
        q = data[k]
        need(all(len(q[f]) == N and all(map(number, q[f])) for f in ("sig", "pi")) and number(q["weighs"], lo, hi) and number(q["charge"], .998, 1.001) and .4 < abs(q["level"]) < .8, "one at rest is missing")
    need([q[0] for q in data["sharp"]] == list(WIDTHS) and all(min(abs(q[1]), abs(q[1]-1)) < 1e-3 and number(q[2], -1, 1) for q in data["sharp"]), "a turn holds a part of a charge")
    held = [round(q[1]) for q in data["sharp"]]
    need(held == sorted(held) and abs(data["sharp"][0][1]) < 1e-3 < data["sharp"][-1][1], "a sharp turn doesn't lose its charge")
    need([q[0] for q in data["part"]] == list(PARTS) and all(abs(q[0]-q[1]) < .01 for q in data["part"]), "a part of a turn doesn't hold that part of a charge")
    need([{k: q[k] for k in RULES} for q in data["others"]] == [tidy(q) for q in OTHERS] and all(q["gone"] or number(q["weighs"], .2, 1) and number(q["charge"], .9, 1.001) for q in data["others"]), "how it depends on the rules is missing")
    of = {q["name"]: q for q in data["checks"]}
    need(set(of) == set(CHECKS) and all(abs(q["weighs"]-of["usual"]["weighs"]) < .012 for q in of.values()), "the grid matters")
    need([(q["kind"], q["way"], q["push"]) for q in data["pushes"]] == [(k, *q) for k in ("turn", "hole") for q in PUSHES] and all(number(q["left"], .7, 1.001) and number(q["rest"], .99, 1.001) and number(q["brings"], 0, 6) for q in data["pushes"]), "a push is missing")
    need(all(q["left"] > .97 and abs(q["turns"]-1) < 1e-6 for q in data["pushes"] if q["kind"] == "turn"), "a push takes some of a whole turn's charge")
    need(all(q["left"] < .96 for q in data["pushes"] if q["kind"] == "hole" and q["way"] != "even" and q["push"] > .12), "a push takes nothing from a wave in a hole")
    need([(q["way"], q["push"]) for q in data["hard"]] == list(HARD) and all(number(q["left"], -3, 3) and number(q["brings"], 4, 20) for q in data["hard"]) and all(q["left"] > .97 for q in data["hard"] if q["way"] == "half") and any(abs(q["left"]-1) > .3 for q in data["hard"]), "how hard one can push has changed")
    need([q["gap"] for q in data["gaps"]] == list(GAPS) and all(number(q[k][f]) for q in data["gaps"] for k in ("alike", "other") for f in ("weighs", "waves")), "how two act on each other is missing")
    for k, way in (("alike", -1), ("other", 1)):
        w = [q[k]["weighs"] for q in data["gaps"]]
        need(all((b-a)*way > 0 for a, b in zip(w, w[1:])), "two don't push or pull as they should")
    w = {q["gap"]: q["shared"] for q in data["gaps"]}
    need(all(map(number, w.values())) and w[4] < w[5] < w[6] > w[8] > w[24] and all(w[q["gap"]] < q["alike"]["weighs"]+1e-3 for q in data["gaps"]), "two that could share a place don't pull as they should")
    need(set(data["films"]) == {"alike", "near", "far"} and all(len(f) > 50 and all(len(q) == 4 and all(map(number, q)) for q in f) for f in data["films"].values()), "how two meet is missing")
    far = [q[2] for q in data["films"]["alike"][:45]]
    need(all(b > a for a, b in zip(far, far[1:])) and all(abs(q[1]-1) < .1 for q in data["films"]["alike"]), "two alike don't part")
    full = data["ball"]
    need(full["reach"] == list(REACH) and len(full["pull"]) == len(REACH) and [q["size"] for q in full["rows"]] == list(SIZES) and full["at"] == tidy(AT.tolist()), "full space is missing")
    for q in full["rows"]:
        need(number(q["level"], -1, 1) and len(q["sea"]) == len(REACH) and all(map(number, q["sea"])) and len(q["much"]) == len(full["at"]) and all(map(number, q["much"])) and number(q["radius"], 0, 6) and abs(q["whole"]-1) < .002, "a ball is missing, or its charge isn't one")
    need(all(b["level"] <= a["level"] for a, b in zip(full["rows"], full["rows"][1:])), "the place that belongs to the turn doesn't sink")
    least = [min(q["sea"][i]+max(q["level"], 0) for q in full["rows"]) for i in range(len(REACH))]
    need(least[0] < .75 and .93 < least[2] < .99 and least[-1] > .995, "whether a ball holds itself has changed")
    need([q["name"] for q in full["checks"]] == list(TRIED) and all(abs(q["level"]-full["checks"][0]["level"]) < .002 and all(abs(a-b) < .005 for a, b in zip(q["sea"], full["checks"][0]["sea"])) and abs(q["radius"]-full["checks"][0]["radius"]) < .03 for q in full["checks"]), "the ball depends on how it is worked out")


if __name__ == "__main__":
    data = make()
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    check(data)
    print("written", OUT.stat().st_size, file=sys.stderr)
