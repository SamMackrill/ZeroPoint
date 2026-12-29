"""Can one thing have both a charge and an electron's spin? A wave of pairs that turn together, in the middle of a charge.

In hedgehog.py a charge is a place that all pairs point away from, with one of Maxwell's wheels between each two neighbours. In its middle the pairs don't agree. Here a second thing runs through the same pairs: a wave that counts how far they have turned.
It is four numbers, s, at each place, as for a ball that pairs hold on to (belt.py). After one whole turn all four have changed sign, and only after two are they as they were. The wheels turn s too, by half of what they turn a pair. The wave costs energy where pairs agree, so it hides where they don't.

    energy = that of hedgehog.py + ½|rate of s|² + ½|s - u s'|² + ½ k² |p|² |s|²

All pairs in the wave turn at the same rate, each about an axis of its own. That is a wave which goes round for ever, and the rules keep how much turning there is, the spin.
Seen by someone who walks round the charge and keeps facing it, the wave has gone through half a swing after one round. So it fits together after two rounds, as the light does in Williamson and van der Mark's electron, and one quantum of it has spin ½. Hasenfratz and 't Hooft found that in 1976, and so did Jackiw and Rebbi. They meant it for a magnetic charge. We read it the other way round, as in hedgehog.py: their magnetic field is our electric field, and the other way round.
So the wave makes the thing a magnet. Its turning is what they would call electric charge, and it sits at a plus end and a minus end.

What looks the same all round an axis only needs two directions, the distance from it (r) and the height (z). H says how a pair turns on the way round. `Thing` finds the least energy for a given spin there, and `Space` lets it go on in full space.
A grid step is 1, and so are light speed and the wheels' own strength. The charge is then 4 pi, and Planck's constant over 2 pi must be 4 pi times 137 for an electron. So an electron's spin is 2 pi times 137. We report lengths in units of 1/m.

    python -m sim.williamson_fleming.both         all of it, then packed for the lab
"""
from __future__ import annotations

import base64
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch

OUT = Path(__file__).with_name("output")/"both.json"
TAU = 2*math.pi
ALPHA = 1/137.035999                                          # how strong an electron's charge is, squared, next to Planck's constant and light speed
HBAR = 4*math.pi/ALPHA
COMPTON = .38615927                                           # Planck's constant over 2 pi, over an electron's mass and light speed, in pm
HOLD = 3.                                                     # k/m
FINE = 56, .35                                                # n and m for things with little spin, which are small
SPINS = [.05, .2, .5, 1, 2, 5, 10, 20, 40]
FIRM = [1, 2.5, 6]                                            # h/m, for things with an electron's charge
KEPT = {HOLD: [(76, .26, 6), (64, .35, 4), (72, .2, 2.5)], 8.: [(56, .35, 6), (64, .35, 4), (72, .2, 2.5)], 20.: [(80, .25, 5.5), (72, .25, 4), (72, .2, 2.5)]}     # for each k/m and h/m: n, m and how wide to begin
RULES = [(h, k, *how) for k, row in KEPT.items() for h, how in zip(FIRM, row)]
LOOSE = [(.4, HOLD, 44, .5, 6), (.4, 8., 60, .35, 6), (.4, 20., 76, .27, 6)]     # pairs that agree so loosely that the magnet never settles
F = torch.float64


# --- Turns -------------------------------------------------------------------------------------
def times(a, b):
    a0, a1, a2, a3 = a
    b0, b1, b2, b3 = b
    return torch.stack([a0*b0-a1*b1-a2*b2-a3*b3, a0*b1+a1*b0+a2*b3-a3*b2, a0*b2+a2*b0+a3*b1-a1*b3, a0*b3+a3*b0+a1*b2-a2*b1])


def undo(a):
    return torch.stack([a[0], -a[1], -a[2], -a[3]])


def cross(a, b):
    return torch.stack([a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]])


def turn(u, v):
    t = 2*cross(u[1:], v)
    return v+u[0]*t+cross(u[1:], t)


def half(u):
    """Half the turn"""
    q = u+torch.cat([torch.ones_like(u[:1]), torch.zeros_like(u[1:])])
    return q/torch.sqrt(square(q)).clamp(1e-12)


def pure(v):
    return torch.cat([0*v[:1], v])


def square(v):
    return (v*v).sum(0)


def axis(s):
    """The axis that each place turns about, times |s|²"""
    a, b, c, d = s
    return torch.stack([2*(b*d+a*c), 2*(c*d-a*b), a*a-b*b-c*c+d*d])


def cut(f, a, dims, end=0):
    """Without the last place along a (end 0), or without the first (1)"""
    k = f.dim()-dims+a
    return f.narrow(k, end, f.shape[k]-1)


# --- The least energy for a given spin -----------------------------------------------------------
class Thing:
    """n steps from the axis to the wall, and 2n in height. `m`, `h` and `hold` are per step."""
    def __init__(self, n=40, m=.5, h=None, hold=None, charge=True):
        self.n, self.m, self.h, self.hold, self.charge = n, m, m if h is None else h, HOLD*m if hold is None else hold, charge
        r, z = torch.meshgrid(torch.arange(n, dtype=F)+.5, torch.arange(2*n, dtype=F)-n+.5, indexing="ij")
        far = torch.sqrt(r*r+z*z)
        self.r, self.z, self.far = r, z, far
        self.site = TAU*r                                     # how much room each place stands for, and each edge
        self.edge = [TAU*(cut(r, 0, 2)+.5), TAU*cut(r, 1, 2)]
        self.dist = [cut(r, 0, 2)+.5, cut(r, 1, 2)]
        zero, one = torch.zeros_like(r), torch.ones_like(r)
        up = torch.stack([zero, zero, one])
        self.k = torch.stack([zero, zero, zero, one])
        if charge:
            out, near = torch.stack([r/far, zero, z/far]), 1-torch.tanh(.5*m*far)**2
            self.p, self.H = out*torch.tanh(.8*m*far), z/far*out+near*(up-z/far*out)
        else:
            out, near = up, one
            self.p, self.H = up.clone(), up.clone()
        self.u = []
        for a in (0, 1):
            x, y = cut(out, a, 2), cut(out, a, 2, 1)
            c = cross(y, x)
            s = torch.sqrt(square(c)).clamp(1e-12)
            half = torch.asin(s.clamp(max=1))*(1-(cut(near, a, 2)+cut(near, a, 2, 1))/2)/2
            self.u.append(torch.cat([torch.cos(half)[None], torch.sin(half)*c/s]))
        self.s = torch.stack([torch.exp(-(far*m/2.5)**2/2), zero, zero, zero])
        self.a = torch.zeros(3, n, 2*n, dtype=F)              # how the wheels turn along, for a wave that turns by 1 in a unit of time

    def fields(self):
        return [self.p, self.s, self.H, *self.u]

    def mix(self, seed, width):
        """Begin from something uneven, so that nothing stays as it is only because it was even to begin with"""
        torch.manual_seed(seed)

        def soft(k):
            f = torch.randn(k, self.n, 2*self.n, dtype=F)
            for _ in range(int(3/self.m)):
                g = torch.nn.functional.pad(f[None], (1, 1, 1, 1), mode="replicate")[0]
                f = (2*g[:, 1:-1, 1:-1]+g[:, :-2, 1:-1]+g[:, 2:, 1:-1]+g[:, 1:-1, :-2]+g[:, 1:-1, 2:])/6
            return f/f.std()
        self.s = torch.stack([torch.exp(-(self.far*self.m/width)**2/2), *torch.zeros(3, self.n, 2*self.n, dtype=F)])
        shape, rim = torch.exp(-(self.far*self.m/width)**2/4), torch.tanh(self.r*self.m)
        q, b = .5*soft(4)*shape, .3*soft(3)*shape
        q[1:3] *= rim
        b[:2] *= rim
        self.s, self.p = self.s+q, self.p+b
        return self

    def still(self, p, s, H, ur, uz, parts=False):
        """The energy of all that doesn't turn"""
        u, m2, pp, ss, e = (ur, uz), self.m**2, square(p), square(s), {}
        e["agree"] = (self.site*m2*self.h**2/8*(pp-1)**2).sum()
        e["pairs"] = .5*m2*(sum((self.edge[a]*square(cut(p, a, 2)-turn(u[a], cut(p, a, 2, 1)))).sum() for a in (0, 1))+(TAU/self.r*square(cross(H, p))).sum())
        around = times(cut(ur, 1, 2), cut(uz, 0, 2, 1)), times(cut(uz, 0, 2), cut(ur, 1, 2, 1))
        flat = 4*(TAU*(cut(cut(self.r, 0, 2), 1, 2)+.5)*(1-(around[0]*around[1]).sum(0))).sum()
        up = .5*sum((self.edge[a]/self.dist[a]**2*square(cut(H, a, 2)-turn(u[a], cut(H, a, 2, 1)))).sum() for a in (0, 1))
        middle = .5*math.pi/4*((8*(torch.sqrt(square(H[:, 0]))-1))**2).sum()                                  # the thin column round the axis itself
        e["wheels"] = flat+up+middle
        e["hold"] = (self.site*.5*self.hold**2*pp*ss).sum()
        e["wave"] = .5*(sum((self.edge[a]*square(cut(s, a, 2)-times(u[a], cut(s, a, 2, 1)))).sum() for a in (0, 1))+(TAU/self.r/4*square(self.round(H, s))).sum())
        return e if parts else sum(e.values())

    def counting(self, s):
        """How the wave changes as all its pairs turn by 1, times 2"""
        return times(s, self.k)

    def round(self, H, s):
        """Twice what changes in s on the way round, by one radian"""
        return times(pure(H), s)-times(s, self.k)

    def moving(self, p, s, H, ur, uz, a):
        """Twice the energy of turning, for a rate of 1"""
        u = ur, uz
        t = (self.site*self.m**2*square(cross(a, p))).sum()+.25*(self.site*square(times(pure(a), s)-times(s, self.k))).sum()+(TAU/self.r*square(cross(H, a))).sum()
        return t+sum((self.edge[b]*square(cut(a, b, 2)-turn(u[b], cut(a, b, 2, 1)))).sum() for b in (0, 1))

    def gauss(self, x, steps):
        """How the wheels have to turn along: magnetic field lines may only begin and end where there is turning"""
        with torch.no_grad():
            p, s, H, *u = x
            m2, pp, ss, hh, r, a = self.m**2, square(p), square(s), square(H), self.site, self.a
            inv_r = getattr(self, "_inv_r", None)
            if inv_r is None:
                inv_r = self._inv_r = TAU/self.r
            back = [undo(q) for q in u]
            size = r*(.7*m2*pp+.25*ss)+.7*TAU/self.r*hh
            for b in (0, 1):
                cut(size, b, 2).add_(self.edge[b])
                cut(size, b, 2, 1).add_(self.edge[b])

            def rule(a):
                out = r*(m2*(pp*a-(p*a).sum(0)*p)+.25*ss*a)+inv_r*(hh*a-(H*a).sum(0)*H)
                for b in (0, 1):
                    d = self.edge[b]*(cut(a, b, 2)-turn(u[b], cut(a, b, 2, 1)))
                    cut(out, b, 2).add_(d)
                    cut(out, b, 2, 1).sub_(turn(back[b], d))
                return out
            want = .25*r*axis(s)
            left = want-rule(a)
            z = left/size
            d, old, goal = z.clone(), (left*z).sum(), 1e-16*(want**2/size).sum()
            for _ in range(steps):
                if old <= goal:
                    break
                q = rule(d)
                k = old/(d*q).sum()
                a, left = a+k*d, left-k*q
                z = left/size
                new = (left*z).sum()
                d, old = z+new/old*d, new
            self.a = a

    def eases(self, x):
        """How far each may go in one step"""
        r = self.site
        static = getattr(self, "_static_ease", None)
        if static is None:
            static = self._static_ease = (self.r/TAU, .25/(TAU*(cut(self.r, 0, 2)+.5)), .25/cut(r, 1, 2))
        return [1/r/(self.m**2+self.hold**2*square(x[1])/6), 1/r/(1+self.hold**2*square(x[0])/6), *static]

    def take(self, x):
        self.p, self.s, self.H, *self.u = x

    def settle(self, spin, steps=6000, tol=2e-5):
        """Roll down to the least energy for this spin, with some momentum, and stop whenever it would go uphill"""
        if spin:
            self.s = self.s*math.sqrt(spin/(.3*float((self.site*square(self.s)).sum())))
        else:
            self.s = 0*self.s
        x = [f.clone() for f in self.fields()]
        v, dt, first, mix, good = [torch.zeros_like(f) for f in x], .3, .3, .1, 0
        self.gauss(x, 400)
        for k in range(steps):
            x = [f.detach().requires_grad_() for f in x]
            if spin:
                self.gauss(x, 6)
            e = self.still(*x)
            if spin:
                e = e+spin**2/2/self.moving(*x, self.a)
            g = list(torch.autograd.grad(e, x, allow_unused=not spin))
            with torch.no_grad():
                ease = self.eases(x)
                g = [torch.zeros_like(f) if q is None else q for f, q in zip(x, g)]
                for j in (3, 4):
                    g[j] = g[j]-(g[j]*x[j]).sum(0)*x[j]
                f = [-q*c for q, c in zip(g, ease)]
                size = lambda y: math.sqrt(sum(float((q*q/c).sum()) for q, c in zip(y, ease)))
                self.push = size(f)
                if sum(float((q*w/c).sum()) for q, w, c in zip(f, v, ease)) >= 0:
                    scale = mix*size(v)/max(self.push, 1e-30)
                    v = [(1-mix)*w+scale*q for w, q in zip(v, f)]
                    good += 1
                    if good > 5:
                        dt, mix = min(1.1*dt, 3*first), .99*mix
                else:
                    v, good, dt, mix = [0*w for w in v], 0, dt/2, .1
                v = [w+dt*q for w, q in zip(v, f)]
                most = dt*max(float(w.abs().max()) for w in v)
                if most > .2:
                    v = [w*.2/most for w in v]
                x = [q+dt*w for q, w in zip(x, v)]
                for j in (3, 4):
                    x[j] = x[j]/torch.sqrt(square(x[j]))
            if self.push < tol*max(1, math.sqrt(spin)) and k > 50:
                break
        self.take([f.detach() for f in x])
        self.steps, self.spin = k, spin
        self.gauss(self.fields(), 3000)
        return self

    def height(self):
        """How high up the middle of the wave is. It may have slid along the axis while it settled."""
        w = self.site*square(self.s)
        return float((w*self.z).sum()/w.sum()) if self.spin else 0.

    def centred(self, **more):
        """Put it back in the middle, by whole steps, and let it settle again"""
        for _ in range(3):
            k = round(self.height())
            if not k:
                break
            slide = lambda f: torch.cat([f[..., k:], f[..., -1:].expand(*f.shape[:-1], k)], -1) if k > 0 else torch.cat([f[..., :1].expand(*f.shape[:-1], -k), f[..., :k]], -1)
            self.take([slide(f) for f in self.fields()])
            self.settle(self.spin, **more)
        return self

    # --- What it is like -----------------------------------------------------------------------
    def off(self):
        """How far above the middle of the wave a charge would have to sit to make the electric field that there is far out. We go by how much of the field runs through each ring round the axis."""
        z, n = self.z-self.height(), self.n
        far = torch.sqrt(self.r**2+z*z)
        c, ring = z/far, (far > .35*n) & (far < .8*n)
        side, through = 1-c*c, (self.H*self.p).sum(0)/torch.sqrt(square(self.p)).clamp(1e-9)-c
        shape = torch.stack([(side*f)[ring] for f in (-1/far, (far/n)**2, c*(n/far)**2, c*(far/n)**3, (5*c*c-1)*(n/far)**3)], 1)     # a shift, finer patterns that fade sooner, and what the walls send back
        return float(torch.linalg.lstsq(shape, through[ring][:, None]).solution[0])

    def report(self):
        """The energy with the field outside the walls, the magnet, how wide it all is, and where the spin sits"""
        x, spin, n, a = self.fields(), self.spin, self.n, self.a[:3]
        e = {k: float(v) for k, v in self.still(*x, True).items()}
        rate = spin/float(self.moving(*x, self.a)) if spin else 0.
        e["turning"] = spin*rate/2
        angle = (np.arange(20000)+.5)/20000*math.pi
        e["outside"] = float((math.pi*np.sin(angle)/np.minimum(n/np.sin(angle), n/abs(np.cos(angle)))).sum()*math.pi/20000) if self.charge else 0.
        total = sum(e.values())
        out = dict(spin=spin, energy=total/self.m, parts={k: v/self.m for k, v in e.items()}, steps=self.steps, push=self.push)
        high = self.height()
        z = self.z-high
        far = torch.sqrt(self.r**2+z*z)
        less = 1-square(self.p)
        out["middle"] = float((self.site*less*far).sum()/(self.site*less).sum())*self.m if self.charge else 0.
        if not spin:
            return out
        ss, pairs = square(self.s), self.p/torch.sqrt(square(self.p)).clamp(1e-9)
        # Far away the potential is that of a magnet, of finer patterns that fade sooner, and of what the walls send back
        ring = (far > .45*n) & (far < .85*n)
        c, even = z/far, torch.sqrt(self.r)/far
        waves = c, 1+0*c, (3*c*c-1)/2, (5*c**3-3*c)/2
        shape = torch.stack([(even*f)[ring] for f in (c/(4*math.pi*far**2), waves[1], *(w*(far/n)**q for w, l in ((c, 1), (waves[2], 2), (waves[3], 3)) for q in (l, -l-1) if (l, q) != (1, -2)))], 1)
        magnet = float(torch.linalg.lstsq(shape, (even*rate*(a*pairs).sum(0))[ring][:, None]).solution[0])
        size = float((self.site*ss*far).sum()/(self.site*ss).sum())
        off = self.off() if self.charge else 0.
        # The spin as momentum that goes round: in the wave, in the pairs, and in the crossed fields of the charge and the magnet
        turns, u = times(pure(a), self.s)-times(self.s, self.k), self.u
        wave = .25*float((self.site*(turns*self.round(self.H, self.s)).sum(0)).sum())
        some = self.m**2*float((self.site*(cross(a, self.p)*cross(self.H, self.p)).sum(0)).sum())
        cross_ = sum(float((self.edge[b]*((cut(a, b, 2)-turn(u[b], cut(a, b, 2, 1)))*(cut(self.H, b, 2)-turn(u[b], cut(self.H, b, 2, 1)))).sum(0)).sum()) for b in (0, 1))
        goes = rate/spin
        out |= dict(rate=rate/self.m, size=size*self.m, magnet=magnet*self.m, g=4*total*magnet/(4*math.pi*2*spin), wide=total*size/(2*spin), off=off*self.m,
                    ring=float((self.site*ss*self.r).sum()/(self.site*ss*z.abs()).sum()), high=high*self.m, shares=[wave*goes, some*goes, cross_*goes])
        return out


def one(job):
    """One thing: its spin, and how to begin"""
    torch.set_num_threads(1)
    spin, n, m, h, hold, seed, width, tol = job
    t = Thing(n, m, h*m, hold*m)
    if seed:
        t.mix(seed, width)
    t.settle(spin, tol=tol).centred(tol=tol)
    return job, t.report(), [f.numpy() for f in (*t.fields(), t.a)]


# --- In full space, as time goes on ---------------------------------------------------------------
def seen(t, rate=None):
    """What someone sees who has walked round the axis to a place, by distance from the axis (-1, 0, 1, 2 ...) and height, all in the browser's sense: a wheel there takes the other way round."""
    if rate is None:
        rate = t.report().get("rate", 0.)*t.m

    def whole(f, odd):
        """From places half a step off to whole steps. `odd` are those that change sign across the axis."""
        g = torch.cat([f.flip(1)*torch.tensor([-1. if o else 1. for o in odd], dtype=F)[:, None, None], f], 1)
        k = f.shape[1]
        return (9*(g[:, k-2:2*k-2]+g[:, k-1:2*k-1])-g[:, k-3:2*k-3]-g[:, k:2*k])/16
    p, s, a, H = t.p, t.s, t.a[:3]*rate, t.H
    v = -.5*(times(pure(a), s)-rate*t.counting(s))
    side, turned = (1, 1, 0), (0, 1, 1, 0)

    def angles(u):
        half = torch.acos(u[0].clamp(-1, 1))
        return -2*u[1:]*torch.where(half > 1e-7, half/torch.sin(half.clamp(1e-12)), 1.)
    rates = [turn(undo(half(t.u[b])), cut(a, b, 2)-turn(t.u[b], cut(a, b, 2, 1))) for b in (0, 1)]     # as they look from halfway along each edge, so that it doesn't matter which end we call the first
    even = torch.tensor([1., 1, 0], dtype=F)[:, None, None]
    start = lambda f: torch.cat([(2*even-1)*f[:, :1], even*(4*f[:, :1]-f[:, 1:2])/3, f], 1)[:, :-1]        # nothing points along the axis off to a side
    way = (H-torch.stack([0*t.r, 0*t.r, 0*t.r+1]))/t.r
    return dict(p=whole(p, side), w=whole(-cross(a, p), side), s=whole(s, turned), v=whole(v, turned),
                Ar=start(angles(t.u[0])), Af=-whole(way, (0, 0, 1)), Az=whole(angles(t.u[1]), side),
                Er=start(rates[0]), Ef=whole(cross(a, H)/t.r, (0, 0, 1)), Ez=whole(rates[1], side))


class Space:
    """All of it on a grid in space, n steps wide each way (even), from what `seen` gives. Near the walls everything is slowed down, so that waves get out. The grid goes along if the charge moves, so that it never comes near the walls. `off` is how far along the spin the electric field seems to come from."""
    def __init__(self, look, n, m, h, hold, charge=True, off=0.):
        self.n, self.m, self.h, self.hold, self.off, self.time = n, m, h, hold, off, 0.
        self.lay((n, n, n))
        self.p, self.w, self.s, self.v, self.u, self.e = self.read_off(look)
        if not charge:                                       # the wave by itself, among pairs that all agree
            self.p, self.w = torch.zeros_like(self.p), torch.zeros_like(self.w)
            self.p[2] = 1
            self.u = [torch.cat([torch.ones_like(q[:1]), torch.zeros_like(q[1:])]) for q in self.u]
            self.e = [torch.zeros_like(q) for q in self.e]
        self.charge, self.slid = charge, [0, 0, 0]
        self.beyond()

    def lay(self, size):
        """The grid, and how much its walls slow things down"""
        self.x = torch.stack(torch.meshgrid(*(torch.arange(k, dtype=F)-(k-1)/2 for k in size), indexing="ij"))
        self.far = torch.sqrt(square(self.x))
        near = torch.stack([k/2-q.abs() for k, q in zip(size, self.x)]).amin(0)
        self.rim = (1-near/6).clamp(0, 1)**2

    def read_off(self, look, side=0.):
        """What `seen` gives, at each place of the grid, for one that stands at x = `side`"""
        n = self.x.shape[3]
        at = lambda *q: self.look_up(look, *q)
        x, y = self.x[0]-side, self.x[1]
        u, e = [], []
        for a in range(3):
            X, Y = (cut(q, a, 3)+(.5 if a == b else 0) for b, q in enumerate((x, y)))
            pair = []
            for k in "AE":
                if a == 2:
                    pair.append(at(k+"z", X, Y, n-1)[0])
                else:
                    f, c, s = at(k+"r", X, Y, n)
                    g = at(k+"f", X, Y, n)[0]
                    pair.append(f*(s if a else c)+g*(c if a else -s))
            size = torch.sqrt(square(pair[0]))
            u.append(torch.cat([torch.cos(size/2)[None], -torch.sin(size/2)*pair[0]/size.clamp(1e-12)]))
            e.append(-turn(half(u[a]), pair[1]))
        return *(at(k, x, y, n)[0].contiguous() for k in "pwsv"), u, e

    def look_up(self, look, name, x, y, rows):
        """What `seen` gives at (x, y), turned round to there"""
        first = look["p"].shape[2]//2-self.x.shape[3]//2
        f = look[name][:, :, first:first+rows]
        # Each (x, y) selects a whole column along z with the same cubic weights.
        x, y = x[..., 0], y[..., 0]
        r = torch.sqrt(x*x+y*y).clamp(1e-9)
        c, s = (x/r)[..., None], (y/r)[..., None]
        low = r.long().clamp(max=f.shape[1]-4)
        k = (r-low)[..., None]
        g = sum(f[:, low+i, :]*w for i, w in enumerate((-k*(k-1)*(k-2)/6, (k*k-1)*(k-2)/2, -k*(k+1)*(k-2)/2, k*(k*k-1)/6)))
        if len(g) == 4:
            return torch.stack([g[0], c*g[1]-s*g[2], s*g[1]+c*g[2], g[3]]), c, s
        return torch.stack([c*g[0]-s*g[1], s*g[0]+c*g[1], g[2]]), c, s

    def far_off(self, a, b, side):
        """What comes in from outside through the squares that stick out of a wall, besides the charge's own field (along.py)"""
        return 0.

    def from_there(self, p):
        """Where p is, as the charge sees it (along.py)"""
        return p

    def calm(self, dt):
        """What the edges do to the wheels (along.py)"""

    def follow(self):
        """If the middle of the charge is off by most of a step, move the grid a step that way. What comes in at the edge is what was there before."""
        for a, x in enumerate(self.middle().tolist()):
            if abs(x) < .7:
                continue
            ahead = x > 0

            def move(f):
                k, n = a+1, f.shape[a+1]
                return torch.cat([f.narrow(k, 1, n-1), f.narrow(k, n-1, 1)] if ahead else [f.narrow(k, 0, 1), f.narrow(k, 0, n-1)], k)
            self.p, self.w, self.s, self.v = (move(f) for f in (self.p, self.w, self.s, self.v))
            self.u, self.e = [move(f) for f in self.u], [move(f) for f in self.e]
            self.move_more(move, a, ahead)
            self.slid[a] += 1 if ahead else -1

    def move_more(self, move, a, ahead):
        """What else goes along with the grid (apart.py)"""

    def middle(self):
        """Where the pairs agree least: the middle of the charge"""
        q = (1-square(self.p)).clamp(0)**2
        q = q*(q > 1e-4)
        return (self.x*q).sum((1, 2, 3))/q.sum() if self.charge else torch.zeros(3, dtype=F)

    def source(self):
        """Where the electric field seems to come from, for someone far away"""
        if not self.off:
            return self.middle()
        way = torch.tensor(self.spin(), dtype=F)
        return self.middle()+self.off*way/torch.sqrt(square(way)).clamp(1e-9)

    def sources(self):
        """All of the charges, and where their fields seem to come from"""
        return [(1, self.source())]

    def beyond(self):
        """What the edges would feel in open space: each square that sticks out has as much of the charge's field going through it as it fills of the sky seen from there"""
        if not self.charge:
            return
        there = self.sources()

        def sky(p, q, r):
            a, b, c = (torch.sqrt(square(v)) for v in (p, q, r))
            return 2*torch.atan2((p*cross(q, r)).sum(0), a*b*c+(p*q).sum(0)*c+(q*r).sum(0)*a+(r*p).sum(0)*b)
        self.push = []
        for a in range(3):
            push = torch.zeros_like(cut(self.x[0], a, 3))
            for b in range(3):
                if b == a:
                    continue
                for side in (0, 1):
                    last, f = side*(self.x.shape[b+1]-1), self.far_off(a, b, side)
                    along, over = torch.zeros(3, 1, 1, dtype=F), torch.zeros(3, 1, 1, dtype=F)
                    along[a] = over[b] = 1
                    for q, mid in there:
                        p = cut(self.x, a, 3).select(b+1, last)-mid[:, None, None]
                        if not side:
                            p = p-over
                        one, two, three, four = (self.from_there(q) for q in (p, p+along, p+along+over, p+over))
                        f = f+q*(sky(one, two, three)+sky(one, three, four))
                    # The square is run round the right way or the wrong way, as a, b and the third way follow each other
                    push.select(b, last).add_(f if side else -f)
            self.push.append(push)

    def along(self, u, s, a):
        """The next place's wave along a, as it looks from here"""
        return times(u[a], cut(s, a, 3, 1))

    def still(self, p, s, u):
        m2 = self.m**2
        e = m2*self.h**2/8*((square(p)-1)**2).sum()+.5*self.hold**2*(square(p)*square(s)).sum()
        for a in range(3):
            e = e+.5*m2*square(cut(p, a, 3)-turn(u[a], cut(p, a, 3, 1))).sum()+.5*square(cut(s, a, 3)-self.along(u, s, a)).sum()
            b = (a+1) % 3
            one, two = times(cut(u[a], b, 3), cut(u[b], a, 3, 1)), times(cut(u[b], a, 3), cut(u[a], b, 3, 1))
            e = e+4*(1-(one*two).sum(0)).sum()
        return e

    def energy(self):
        return float(self.still(self.p, self.s, self.u)+.5*self.m**2*square(self.w).sum()+.5*square(self.v).sum()+sum(.5*square(q).sum() for q in self.e))

    def spin(self):
        return [float(q.sum())/2 for q in times(undo(self.s), self.v)[1:]]

    def shake(self, much, seed=1):
        torch.manual_seed(seed)
        self.s = self.s+much*torch.randn(self.s.shape, dtype=F)*torch.sqrt(square(self.s))
        return self

    def go(self, time, dt=.25, open=True):
        slow = 1/(1+dt*self.rim*(.5 if open else 0))
        for step in range(round(time/dt)):
            if step % 8 == 0:
                if self.charge:
                    self.follow()
                self.beyond()
            self.step(dt, slow)
        return self

    def step(self, dt, slow):
        x = [self.p.requires_grad_(), self.s.requires_grad_(), *(q.requires_grad_() for q in self.u)]
        g = torch.autograd.grad(self.still(x[0], x[1], x[2:]), x)
        with torch.no_grad():
            self.w = (self.w-dt*g[0]/self.m**2)*slow
            self.v = (self.v-dt*g[1])*slow
            self.p, self.s = self.p.detach()+dt*self.w, self.s.detach()+dt*self.v
            for a in range(3):
                u = self.u[a] = self.u[a].detach()
                self.e[a] = self.e[a]-.5*dt*times(g[2+a], undo(u))[1:]
                if self.charge:
                    q = cut(x[0].detach(), a, 3)
                    self.e[a] = self.e[a]+dt*self.push[a]*q/torch.sqrt(square(q)).clamp(1e-9)
            self.calm(dt)
            for a in range(3):
                u = self.u[a]
                half = self.e[a]*dt/2
                size = torch.sqrt(square(half)+1e-30)
                u = times(torch.cat([torch.cos(size)[None], torch.sin(size)/size*half]), u)
                self.u[a] = u/torch.sqrt(square(u))
        self.time += dt

    def heart(self):
        """The middle of the wave"""
        ss = square(self.s)
        return (self.x*ss).sum((1, 2, 3))/ss.sum()

    def kept(self, within):
        """How much spin there is nearer to the middle of the wave than `within`"""
        f = times(undo(self.s), self.v)[3]/2
        return float(f[torch.sqrt(square(self.x-self.heart()[:, None, None, None])) < within].sum())

    def whole(self):
        """The charge, from how the wheels turn round the squares of a box well outside the wave, about the way that the pairs point"""
        k, out = self.n//6, 0.
        n = self.p/torch.sqrt(square(self.p)).clamp(1e-9)
        for c in range(3):
            a, b = (c+1) % 3, (c+2) % 3
            one, two = times(cut(self.u[a], b, 3), cut(self.u[b], a, 3, 1)), times(cut(self.u[b], a, 3), cut(self.u[a], b, 3, 1))
            f = 2*(times(one, undo(two))[1:]*cut(cut(n, a, 3), b, 3)).sum(0)
            for side, sign in ((k, -1), (self.n-1-k, 1)):
                g = f.select(c, side)
                out += sign*float(g[k:self.n-1-k, k:self.n-1-k].sum())
        return -out/4/math.pi

    def flow(self):
        """Which way the energy runs at each place, and how much of it"""
        def along(f, act):
            """How f changes along each way, from both sides, with the wheels allowed for"""
            out = []
            for a in range(3):
                g = torch.zeros_like(f)
                cut(g, a, 3).add_(.5*(act(self.u[a], cut(f, a, 3, 1))-cut(f, a, 3)))
                cut(g, a, 3, 1).add_(.5*(cut(f, a, 3, 1)-act(undo(self.u[a]), cut(f, a, 3))))
                out.append(g)
            return out
        dp, ds, e, b = along(self.p, turn), along(self.s, times), [], []
        for a in range(3):                                   # what the wheels do, brought to the places from the edges and squares around them
            g = torch.zeros_like(self.p)
            cut(g, a, 3).add_(.5*self.e[a])
            cut(g, a, 3, 1).add_(.5*turn(undo(self.u[a]), self.e[a]))
            e.append(g)
        for c in range(3):
            i, j = (c+1) % 3, (c+2) % 3
            f = 2*times(times(cut(self.u[i], j, 3), cut(self.u[j], i, 3, 1)), undo(times(cut(self.u[j], i, 3), cut(self.u[i], j, 3, 1))))[1:]
            g, over = torch.zeros_like(self.p), torch.zeros_like(self.p[0])
            one = turn(undo(cut(self.u[i], j, 3)), f)
            for x, y, q in ((0, 0, f), (1, 0, one), (0, 1, turn(undo(cut(self.u[j], i, 3)), f)), (1, 1, turn(undo(cut(self.u[j], i, 3, 1)), one))):
                cut(cut(g, i, 3, x), j, 3, y).add_(q)
                cut(cut(over, i, 3, x), j, 3, y).add_(1)
            b.append(g/over.clamp(1))
        flow = []
        for i in range(3):
            j, k = (i+1) % 3, (i+2) % 3
            flow.append(-(self.v*ds[i]).sum(0)-self.m**2*(self.w*dp[i]).sum(0)-(e[j]*b[k]).sum(0)+(e[k]*b[j]).sum(0))
        return flow

    def around(self):
        """The angular momentum about the upright line through its middle, from how all the energy flows. It should be the same as the spin."""
        flow, (x, y, _) = self.flow(), self.heart()
        return float(((self.x[0]-x)*flow[1]-(self.x[1]-y)*flow[0]).sum())

    def size(self):
        """How far the wave is from its own middle, on average"""
        ss = square(self.s)
        return float((ss*torch.sqrt(square(self.x-self.heart()[:, None, None, None]))).sum()/ss.sum())


# --- The runs ------------------------------------------------------------------------------------
KEEP = {"small": (2, 36, .5, 1, HOLD, 2.5), "middle": (40, 40, .5, 1, HOLD, 2.5), "electron": (HBAR/2, 36, .8, 1, HOLD, 6), "right": (HBAR/2, 48, .25, 6, 8., 2.5)}     # spin, n, m, h/m, k/m and how wide to begin, for those that go on in space. The last one has about the right magnet.


LAST = [("small", 0, 150, False), ("small", .2, 150, False), ("middle", 0, 150, False), ("electron", 0, 100, False), ("electron", .1, 100, False), ("right", 0, 100, False), ("small", 0, 150, True)]     # name, how hard a jolt, how long, and whether the charge is left out


def lasting(job):
    """How it goes on for `time`, after a shake of so much. `alone` leaves the charge out."""
    torch.set_num_threads(1)
    name, much, time, alone = job
    spin, n, m, h, hold, width = KEEP[name]
    t = Thing(n, m, h*m, hold*m).mix(1, width).settle(spin).centred()
    r = t.report()
    s = Space(seen(t), n, m, h*m, hold*m, charge=not alone, off=r["off"]/m)
    if much:
        s.shake(much)
    rows = []
    while True:
        rows.append([s.time*m, s.energy()/m, s.kept(n/2-3), s.spin()[2], s.size()*m, 0. if alone else s.whole(), s.around()])
        if s.time >= time/m-1e-6:
            return job, r, rows
        s.go(time/m/20, min(.25, 1/hold))


EVEN = [(1, HOLD, 50, .7), (2.5, 8., 56, .35), (6, 8., 60, .25)]     # h/m, k/m, n and m, for things with an electron's charge that begin quite even, and so stay even


def GRIDS(e):
    """Spin, how wide to begin, n, m, h/m and k/m of the runs that check the grid: finer, coarser, and with the walls nearer or further away"""
    one = 1, HOLD
    return (2, 2.5, 40, .5, *one), (2, 2.5, 80, .25, *one), (2, 2.5, 40, .35, *one), (40, 4, 40, .5, *one), (e, 6, 76, .26, *one), (e, 6, 56, .5, *one), (e, 6, 60, .8, *one), (e, 6, 80, .25, 1, 8.), (e, 6, 56, .35, 1, 20.), (e, 2.5, 60, .3, 6, 8.), (e, 2.5, 96, .15, 6, 8.), (e, 2.5, 96, .15, 6, 20.)


def lump(job):
    """The same wave without a charge. It digs a hole of its own among the pairs, if there is enough of it."""
    torch.set_num_threads(1)
    spin, n, m, width = job
    return Thing(n, m, charge=False).mix(1, width).settle(spin).centred().report()


def lowest(found):
    return min(found, key=lambda r: r["energy"])


def run(workers=3):
    """Everything that the lab shows, all in units of 1/m"""
    e = HBAR/2
    jobs = [(0, *FINE, 1, HOLD, 0, 2.5, 2e-6)]
    jobs += [(s, *FINE, 1, HOLD, seed, w, 2e-5) for s in SPINS for seed, w in ((1, 2.5), (2, 3.))]
    jobs += [(s, 40, .5, 1, HOLD, seed, w, 2e-5) for s in (100, 250) for seed, w in ((1, 4), (2, 5), (3, 3.5))]
    jobs += [(e, 40, .5, 1, HOLD, seed, w, 2e-5) for seed, w in ((1, 6), (2, 5), (3, 4), (4, 6), (5, 5))]
    jobs += [(e, n, m, h, k, seed, w, 1e-5) for h, k, n, m, w in RULES+LOOSE if (h, k) != (1, HOLD) for seed in (1, 2)]
    jobs += [(s, n, m, h, k, 1, w, 1e-5) for s, w, n, m, h, k in GRIDS(e)]
    jobs += [(e, n, m, h, k, 0, 2.5, 1e-5) for h, k, n, m in EVEN]
    out = dict(set=dict(hold=HOLD, spins=SPINS, electron=e, compton=COMPTON), found=[], alone=[], last={})
    begun = time.time()
    lumps = [(s, 40, .5, w) for s, w in ((40, 4), (e, 6))]                                    # less of it than that would spread out for good
    with ProcessPoolExecutor(workers) as pool:
        rest, alone = [pool.submit(lasting, j) for j in LAST], [pool.submit(lump, j) for j in lumps]
        for job, r, _ in pool.map(one, jobs):
            out["found"].append(dict(job=job[:7], **r))
            print(f"{time.time()-begun:5.0f} s", job, {k: round(r[k], 3) for k in ("energy", "size", "g", "push") if k in r}, flush=True)
        for q in alone:
            out["alone"].append(q.result())
            print(f"{time.time()-begun:5.0f} s", "without a charge", {k: round(out["alone"][-1][k], 3) for k in ("spin", "energy", "size")}, flush=True)
        for q in rest:
            (name, much, _, alone), r, rows = q.result()
            out["last"][f"{name}/{much}"+("/alone" if alone else "")] = dict(start=r, rows=rows)
            print(f"{time.time()-begun:5.0f} s", name, much, alone, rows[0], rows[-1], flush=True)
    return out


# --- For the browser -------------------------------------------------------------------------------
SHOWN = {"small": (28, .5), "middle": (32, .6), "electron": (36, 1.)}         # how big the browser's grid is, and its m


def state(name):
    """What the browser starts from: how things are at each distance from the axis and each height, in whole numbers of 16 bits"""
    size, m = SHOWN[name]
    n = max(size, 30)
    t = Thing(n, m).mix(1, KEEP[name][-1]).settle(KEEP[name][0]).centred()
    r, wide, first, rows = t.report(), math.ceil((size/2+1)*2**.5)+3, n-size//2, {}
    for k, f in seen(t).items():
        g = f[:, :wide, first:first+size-(k[-1] == "z")].permute(2, 1, 0).numpy()
        most = float(abs(g).max()) or 1.
        rows[k] = dict(at=float(f"{most/32000:.6g}"), v=base64.b64encode(np.rint(g/most*32000).astype("<i2").tobytes()).decode())
    return dict(size=[size]*3, m=m, h=m, hold=HOLD*m, wide=wide, rows=rows, spin=t.spin, rate=r["rate"]*m, magnet=[0, 0, r["magnet"]/m], off=tidy(r["off"]/m),
                g=tidy(r["g"], 3), wave=tidy(r["size"]/m, 4), middle=tidy(r["middle"]/m, 4))


def tidy(v, d=4):
    if isinstance(v, dict):
        return {k: tidy(q, d) for k, q in v.items()}
    if isinstance(v, (list, tuple)):
        return [tidy(q, d) for q in v]
    return float(f"{v:.{d}g}") if isinstance(v, float) else v


def pack(raw):
    """What the lab and the page need"""
    found, e = raw["found"], raw["set"]["electron"]
    pick = lambda s, h=1, k=HOLD, n=None, m=.5: [r for r in found if r["spin"] == s and list(r["job"][3:5]) == [h, k] and r["job"][2] == m and (n is None or r["job"][1] == n)]
    out = dict(set=raw["set"], bare=pick(0, m=FINE[1])[0]["energy"], spins=[lowest(pick(s, n=FINE[0], m=FINE[1])) for s in SPINS]+[lowest(pick(s, n=40)) for s in (100, 250)]+pick(e, n=76, m=.26),
               electron=[{k: r[k] for k in ("energy", "size", "g")} for r in pick(e, n=40)], rules=[dict(h=h, hold=k, **{q: lowest(pick(e, h, k, n, m))[q] for q in ("energy", "rate", "size", "g", "wide", "off")}) for h, k, n, m, _ in RULES],
               loose=[dict(h=h, hold=k, **{q: r[q] for q in ("energy", "size", "g", "wide")}) for h, k, n, m, _ in LOOSE for r in pick(e, h, k, n, m)],
               even=[dict(h=h, hold=k, **{q: r[q] for q in ("energy", "size", "off")}) for h, k, n, m in EVEN for r in pick(e, h, k, n, m)],
               grid=[dict(spin=s, n=n, m=m, h=h, hold=k, **{q: pick(s, h, k, n, m)[0][q] for q in ("energy", "size", "g", "off")}) for s, _, n, m, h, k in GRIDS(e)],
               alone=[{k: r[k] for k in ("spin", "energy", "size")} for r in raw["alone"]],
               last={k: dict(rate=v["start"]["rate"], g=v["start"]["g"], rows=v["rows"]) for k, v in raw["last"].items()})
    return dict(tidy(out), states={k: state(k) for k in SHOWN})


def look(kept):
    """The tables of `state` again, as `Space` wants them"""
    wide, high, out = kept["wide"], kept["size"][2], {}
    for k, f in kept["rows"].items():
        v = np.frombuffer(base64.b64decode(f["v"]), dtype="<i2").astype(float)*f["at"]
        out[k] = torch.tensor(v.reshape(high-(k[-1] == "z"), wide, -1)).permute(2, 1, 0)
    return out


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for a charge that holds a wave are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for a charge that holds a wave are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    need(isinstance(data, dict) and set(data) == {"set", "bare", "spins", "electron", "rules", "loose", "even", "grid", "alone", "last", "states"}, "something is missing")
    e = data["set"]["electron"]
    need(data["set"] == tidy(dict(hold=HOLD, spins=SPINS, electron=HBAR/2, compton=COMPTON)), "they were made in another world")
    need(number(data["bare"], 15.3, 15.7), "the charge by itself has the wrong weight")
    spins = data["spins"]
    need([r["spin"] for r in spins] == tidy([*SPINS, 100, 250, HBAR/2]), "a spin is missing")
    for r in spins:
        need(all(number(r[k], 0) for k in ("energy", "rate", "size", "g", "wide")) and r["rate"] < 2*HOLD and len(r["shares"]) == 3 and all(number(x, 0, 1) for x in r["shares"]) and abs(sum(r["shares"])-1) < .02, "part of what we say about a spin is missing, or the wave isn't held")
    need(all(p["energy"] < q["energy"] for p, q in zip(spins, spins[1:])), "more spin should take more energy")
    need(spins[0]["shares"][2] > .6 and spins[-1]["shares"][0] > .6, "most of the spin should be in the crossed fields for a strong charge, and in the wave for an electron's")
    need(1.6 < spins[0]["g"] < 2.4 and 5 < spins[-1]["g"] < 7, "the magnet should be about right for a strong charge, and about three times too strong for an electron's")
    rules = {(r["h"], r["hold"]): r for r in data["rules"]}
    need(len(data["rules"]) == len(RULES) and set(rules) == {q[:2] for q in RULES}, "a rule is missing")
    for r in spins:                                              # a weak charge sits at one end of the wave, a strong one in the middle
        need(number(r["off"]) and (abs(r["off"]) < .15 if r["spin"] <= 100 else abs(r["off"]) > .6*r["size"]), "it should be lopsided if its charge is weak, and only then")
    need(all(2.8 < abs(r["off"])*r["energy"]/2/e*COMPTON < 4 for r in rules.values()), "with an electron's charge the field should come from about 3.4 pm off the middle, whatever the rules")
    need([(r["h"], r["hold"]) for r in data["even"]] == [q[:2] for q in EVEN] and all(abs(r["off"]) < .15 and 1.01 < r["energy"]/rules[r["h"], r["hold"]]["energy"] < 1.04 for r in data["even"]), "an even one should weigh a little more")
    need(all(number(r["rate"]) and .8 < r["rate"]*e/r["energy"] < .95 for r in rules.values()), "most of the weight should come from what turns, whatever the rules")
    need(len(data["loose"]) == 2*len(LOOSE) and all(1.8 < r["wide"]*COMPTON < 2.5 for r in [*rules.values(), *data["loose"]]), "the size should hardly depend on the rules")
    need(all(rules[h, HOLD]["g"] > rules[h, 8.]["g"] > rules[h, 20.]["g"] for h in FIRM) and 1.7 < rules[6, 8.]["g"] < 2.4, "the harder the wave is held, the weaker the magnet should be, and once about right")
    need(len(data["electron"]) == 5 and all(abs(r["energy"]/spins[-1]["energy"]-1) < .02 for r in data["electron"]), "it should settle down to the same thing, however it begins")
    need(len(data["grid"]) == len(GRIDS(e)) and all(number(r[k], 0) for r in data["grid"] for k in ("energy", "size", "g")), "a check of the grid is missing")
    need(len(data["alone"]) == 2 and all(number(r["energy"], 0) and r["energy"]+data["bare"] > next(s["energy"] for s in spins if s["spin"] == r["spin"]) for r in data["alone"]), "the wave and the charge should weigh less together than apart")
    need(set(data["last"]) == {"small/0", "small/0.2", "middle/0", "electron/0", "electron/0.1", "right/0", "small/0/alone"}, "a run over time is missing")
    for k, v in data["last"].items():
        q, alone = v["rows"], k.endswith("alone")
        need(len(q) == 21 and all(len(r) == 7 and all(number(x) for x in r) for r in q), "part of a run over time is missing")
        need(abs(q[-1][3]/q[0][3]-1) < (.05 if alone else .005), "the pairs should go on turning")
        if alone:
            need(all(abs(r[6]) < .01*r[3] for r in q), "without a charge there should be no spin")
        else:
            need(all(.93 < r[5] < 1.02 and abs(r[5]/q[0][5]-1) < .02 and r[6] > .85*q[0][3] for r in q) and abs(q[-1][4]/q[0][4]-1) < .15, "it should keep its charge, its spin and its size")
    need(set(data["states"]) == set(SHOWN), "a picture is missing")
    for name, s in data["states"].items():
        need(s["size"] == [SHOWN[name][0]]*3 and s["m"] == SHOWN[name][1] and all(number(s[k], 0) for k in ("h", "hold", "spin", "rate", "g", "wave", "middle")) and number(s["off"]) and len(s["magnet"]) == 3 and all(number(v) for v in s["magnet"]) and s["rate"] < 2*s["hold"], "part of a picture is missing")
        need(set(s["rows"]) == {"p", "w", "s", "v", "Ar", "Af", "Az", "Er", "Ef", "Ez"} and all(number(f["at"], 0) for f in s["rows"].values()), "part of a picture is missing")
        for k, f in s["rows"].items():
            try:
                long = len(base64.b64decode(f["v"], validate=True))
            except ValueError as error:
                raise ValueError(f"The results for a charge that holds a wave are damaged: a picture can't be read ({error!r})") from error
            need(long == 2*(4 if k in "sv" else 3)*s["wide"]*(s["size"][2]-(k[-1] == "z")), "a picture has the wrong length")


def tell(data):
    print("bare", data["bare"])
    for r in data["spins"]:
        print({k: r[k] for k in ("spin", "energy", "rate", "size", "g", "wide", "ring", "shares")})
    for k in ("electron", "rules", "loose", "even", "grid", "alone"):
        print(k, *data[k], sep="\n  ")
    for k, v in data["last"].items():
        print(k, v["g"], v["rows"][0], v["rows"][10], v["rows"][-1], sep="\n  ")


if __name__ == "__main__":
    raw = Path(os.environ.get("BOTH_RAW", OUT.with_name("both_raw.json")))
    if not raw.exists():
        raw.write_text(json.dumps(run()))
    packed = pack(json.loads(raw.read_text()))
    tell(packed)
    check(packed)
    OUT.write_text(json.dumps(packed, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
