"""What polarises the aether? A wave that does it by itself.

To Ray Fleming, charge is the ability to polarise the aether, and what does that he leaves open. In both.py we put it in by hand: a place that all pairs point away from. The wave with the spin was a second thing, and the two were only loosely tied. So the charge slipped to one end.
Here there is one thing only: a wave that turns. Whatever turns in it, the wheels between the pairs take up and pass on outwards. So the wave polarises the aether all round it, and its charge is where the wave is.

The wave is Paul Dirac's of 1928. It is two waves that go at light speed, one turning right-handed and one left-handed about the way that it goes. Where the pairs agree, they keep turning the one into the other, and that gives it weight. Where they don't, both run free. So the wave stays in a hole that it makes in the pairs itself.

`Still` works out one at rest, which is the same all round. `Free` lets one go in full space.
Everything is in units in which hbar, the speed of light and the weight that the wave has where all pairs agree are 1.

    python -m sim.williamson_fleming.polarise        all of it, then packed for the lab
"""
from __future__ import annotations

import base64
import functools
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from . import topple
from .both import tidy
from .meet import filed
from .topple import sheets

F, C = torch.float64, torch.complex128
OUT = Path(__file__).with_name("output")/"polarise.json"
PM, KEV, ALPHA = .386159, 510.999, 1/137.036                   # hbar/mc of an electron in pm, what it weighs, and how strong its charge is, squared
PULL, FIRM = 6., .25                                           # our usual rules: how strongly the wave and the pairs act on each other, and how firmly pairs agree


class Still:
    """One at rest. `u` and `w` are the two parts of the wave times the distance from the middle, `p` says how far the pairs agree (1 far away), and `v` is what it costs a charge to be there.
    `u` and `p` are known at whole steps, `w` half a step further in. `charge` is next to an electron's. `like` is one with other rules to start from. With `many` = 2 there are two of them in the same hole, one with its spin up and one with it down. Otherwise it starts from a wave in a hole and lets that settle slowly."""
    def __init__(self, pull=PULL, firm=FIRM, charge=1., n=480, reach=24., like=None, many=1, *, seed=None):
        self.pull, self.firm, self.e, self.n, self.dr, self.many = pull, firm, ALPHA*charge**2, n, reach/n, many
        self.r, self.mid = (np.arange(n)+1)*self.dr, (np.arange(n)+.5)*self.dr
        self.up, self.down = -self.mid/self.r/self.dr, (self.mid+self.dr)/self.r/self.dr
        self.up[0] = 0                                          # right in the middle there is none of the second part
        if seed is not None:
            # A wide, weakly bound state may be nowhere near the compact default guess.
            # Only the initial iterate changes. All branches use the same Newton equations.
            if like is not None:
                raise ValueError("choose either an earlier solution or a new starting profile")
            self.x, self.rate = seed(self)
        elif like:
            u, w, p, v = (np.interp(self.r, like.r, f) for f in (like.u, like.at_steps(), like.p, like.v))
            self.x, self.rate = np.stack([u, np.interp(self.mid, like.mid, like.w), p*self.r, v*self.r], 1), like.rate
        else:
            p = 1-1.2*np.exp(-(self.r/2.5)**2)
            u = self.r*np.exp(-self.r/1.5)
            w = .6*self.mid**2*np.exp(-self.mid/1.5)
            much = math.sqrt((u@u+w@w)*self.dr)
            self.x, self.rate = np.stack([u/much, w/much, p*self.r, 0*p], 1), .6
            while self.newton(hold=True) > 1e-6:
                pass
            for k in range(400):
                was = self.x[:, 2].copy()
                for j in range(3):
                    self.newton(slow=2., was=was)
                if np.abs(self.x[:, 2]-was).max() < 1e-3:
                    break
        for k in range(40):
            if self.newton() < 1e-10:
                break
        else:
            raise ArithmeticError("it doesn't settle")
        self.u, self.w = self.x[:, 0], self.x[:, 1]
        self.p, self.v = self.x[:, 2]/self.r, self.x[:, 3]/self.r

    def newton(self, slow=None, was=None, hold=False):
        """One step of Newton's rule for everything at once, from the outside in. With `hold` the hole stays as it is, with `slow` it can change only slowly."""
        n, r, dr, x = self.n, self.r, self.dr, self.x
        F, E, k2, d2 = self.many*self.pull**2/4/math.pi, self.many*self.e, self.firm**2/2, 1/dr**2
        u, w, q, g = x.T
        next_ = lambda f, end: np.append(f[1:], end)
        last = lambda f: np.append(0, f[:-1])
        p, v = q/r, g/r
        W2, w1 = (w**2+next_(w, 0)**2)/2, next_(w, 0)
        pm, vm = np.append(p[0], (p[1:]+p[:-1])/2), np.append(v[0], (v[1:]+v[:-1])/2)
        miss = np.stack([(v+p-self.rate)*u+self.up*w+next_(np.append(0, self.down[:-1]), 0)*w1,
                         (vm-pm-self.rate)*w+self.up*u+np.append(0, self.down[:-1])*last(u),
                         (next_(q, r[-1]+dr)-2*q+last(q))*d2-k2*p*(p*p-1)*r-F*(u*u-W2)/r,
                         (next_(g, E)-2*g+last(g))*d2+E*(u*u+W2)/r], 1)
        here, out, in_ = np.zeros((n, 4, 4)), np.zeros((n, 4, 4)), np.zeros((n, 4, 4))
        first = np.arange(n) == 0
        rm = np.append(1, r[:-1])
        here[:, 0, 0], here[:, 0, 1], here[:, 0, 2], here[:, 0, 3] = v+p-self.rate, self.up, u/r, u/r
        out[:, 0, 1] = next_(np.append(0, self.down[:-1]), 0)
        here[:, 1, 0], here[:, 1, 1], here[:, 1, 2], here[:, 1, 3] = self.up, vm-pm-self.rate, -w/r*np.where(first, 1, .5), w/r*np.where(first, 1, .5)
        in_[:, 1, 0], in_[:, 1, 2], in_[:, 1, 3] = np.append(0, self.down[:-1]), np.where(first, 0, -w/rm/2), np.where(first, 0, w/rm/2)
        here[:, 2, 0], here[:, 2, 1], here[:, 2, 2] = -2*F*u/r, F*w/r, -2*d2-k2*(3*p*p-1)
        out[:, 2, 1], out[:, 2, 2], in_[:, 2, 2] = F*w1/r, d2, np.where(first, 0, d2)
        here[:, 3, 0], here[:, 3, 1], here[:, 3, 3] = 2*E*u/r, E*w/r, -2*d2
        out[:, 3, 1], out[:, 3, 3], in_[:, 3, 3] = E*w1/r, d2, np.where(first, 0, d2)
        if slow:
            miss[:, 2] -= (q-was)/slow
            here[:, 2, 2] -= 1/slow
        if hold:
            miss[:, 2:], here[:, 2:], out[:, 2:], in_[:, 2:] = 0, np.eye(4)[2:], 0, 0
        side = np.zeros((n, 4, 2))
        side[:, :, 0], side[:, 0, 1], side[:, 1, 1] = -miss, u, w
        for i in range(n-2, -1, -1):
            f = np.linalg.solve(here[i+1].T, out[i].T).T
            here[i] -= f@in_[i+1]
            side[i] -= f@side[i+1]
        step = np.zeros((n, 4, 2))
        step[0] = np.linalg.solve(here[0], side[0])
        for i in range(1, n):
            step[i] = np.linalg.solve(here[i], side[i]-in_[i]@step[i-1])
        both = lambda s: 2*(u@s[:, 0]+w@s[:, 1])*dr
        rate = -((u@u+w@w)*dr-1+both(step[:, :, 0]))/both(step[:, :, 1])
        step = step[:, :, 0]+rate*step[:, :, 1]
        size = np.abs(step).max()
        part = min(1, .3/size)
        self.x, self.rate = x+part*step, self.rate+part*rate
        return size

    def at_steps(self):
        return (self.w+np.append(self.w[1:], 0))/2

    def report(self):
        """What there is to know about it. The energy is next to what the wave weighs where all pairs agree, lengths are in pm for one that weighs what an electron does, and g is 2.002 for a real one."""
        r, dr, w = self.r, self.dr, self.at_steps()
        much, slope = self.u**2+w**2, np.diff(np.append(self.p, 1))/dr
        hole = 4*math.pi/self.pull**2*((slope**2/2*(r+dr/2)**2).sum()+(self.firm**2/8*(self.p**2-1)**2*r**2).sum())*dr
        field = self.many*(much*self.v).sum()*dr/2
        energy = self.many*self.rate+hole-field
        size, within = math.sqrt((much*r**2).sum()*dr), (np.cumsum(much)-much/2)*dr
        return {k: float(v) for k, v in dict(pull=self.pull, firm=self.firm, charge=math.sqrt(self.e/ALPHA), energy=energy, rate=self.rate, hole=hole/energy, field=field/energy, g=8/3*energy*(r*self.u*w).sum()*dr,
                    size=size, pm=size*energy*PM, half=np.interp(.5, within, r)*energy*PM, least=self.p.min(), other=(w**2).sum()*dr).items()}


def lines(x):
    """Dirac's little matrices along x (three numbers, or three fields), for a wave of two parts"""
    return lambda f: torch.stack([x[2]*f[0]+(x[0]-1j*x[1])*f[1], (x[0]+1j*x[1])*f[0]-x[2]*f[1]])


class Free:
    """One in full space. `right` and `left` are the two waves, and `p` says how far the pairs agree, `q` how fast that changes. The box is a cube, and it goes along with the electron (`at` is how far it has gone). What gets to its walls is soaked up.
    In between the pairs' turning of the one wave into the other, both go at light speed, and that part is exact (it is worked out wave by wave). What its own electric field does to it (a thousandth of its energy) is left out here. `quick` keeps only about seven digits of everything, which takes half as long."""
    def __init__(self, still, n=64, box=28., dt=.1, up=(0, 0, 1.), quick=False):
        self.n, self.dx, self.dt, self.time, self.at = n, box/n, dt, 0., torch.zeros(3, dtype=F)
        self.pull, self.firm = still.pull, still.firm
        x = (torch.arange(n, dtype=F)-n/2+.5)*self.dx
        self.x = torch.stack(torch.meshgrid(x, x, x, indexing="ij"))
        r = torch.sqrt((self.x**2).sum(0))
        lay = lambda f, place, edge: torch.from_numpy(np.interp(r.numpy(), np.append(0, place), np.append(f[0], f), right=edge))
        root = math.sqrt(4*math.pi)
        big, small = lay(still.u/still.r/root, still.r, 0.), lay(np.where(still.mid < still.dr, 0, still.w/still.mid)/root, still.mid, 0.)
        self.p, self.q = lay(still.p, still.r, 1.), torch.zeros_like(r)
        z, y = up[2], complex(up[0], up[1])                     # a spin that points along `up`
        way = torch.tensor([math.sqrt((1+z)/2), y/math.sqrt(2*(1+z)) if z > -1 else 1], dtype=C)[:, None, None, None]
        k = 2*math.pi*torch.fft.fftfreq(n, self.dx, dtype=F)
        self.k = torch.stack(torch.meshgrid(k, k, k, indexing="ij"))
        self.kk = (self.k**2).sum(0)
        self.right = self.left = big*way
        other = 1j*small*lines(self.x/r)(way.expand(2, n, n, n))
        self.right, self.left = (self.right+other)/math.sqrt(2), (self.left-other)/math.sqrt(2)
        much = math.sqrt(float(self.much().sum())*self.dx**3)
        self.right, self.left = self.right/much, self.left/much
        size = torch.sqrt(self.kk)
        self.stay, self.go = torch.cos(size*dt/2).to(C), -1j*torch.sin(size*dt/2)/size.clamp(1e-9)*self.k
        wall = ((3-(box/2-self.x.abs().amax(0)))/3).clamp(0, 1)**2
        self.rub, self.soak = 1-.15*wall, 1-.05*wall
        self.fast = self.stay**2+(self.go**2).sum(0), 2*self.stay*self.go         # two half steps in one
        if quick:
            self.kk, self.p, self.q, self.rub, self.soak = (f.float() for f in (self.kk, self.p, self.q, self.rub, self.soak))
            self.right, self.left, self.stay, self.go = (f.to(torch.complex64) for f in (self.right, self.left, self.stay, self.go))
            self.fast = tuple(f.to(torch.complex64) for f in self.fast)

    def much(self):
        """How much of the wave there is at each place. That is how much charge there is, too."""
        return (self.right.abs()**2+self.left.abs()**2).sum(0)

    def agree(self):
        return 2*(self.right.conj()*self.left).sum(0).real

    def bend(self, p):
        half = self.kk[..., :self.n//2+1]
        return torch.fft.irfftn(-half*torch.fft.rfftn(p-1), s=p.shape)

    def fly(self, half=True):
        """Half a step at light speed, or a whole one"""
        stay, go = (self.stay, self.go) if half else self.fast
        for name, sign in (("right", 1), ("left", -1)):
            a = torch.fft.fftn(getattr(self, name), dim=(1, 2, 3))
            setattr(self, name, torch.fft.ifftn(stay*a+sign*lines(go)(a), dim=(1, 2, 3)))

    def force(self):
        return self.bend(self.p)-self.firm**2/2*self.p*(self.p**2-1)-self.pull**2*self.agree()

    def act(self, push=None):
        """What the pairs and the wave do to each other in a step. The wave's turning doesn't change how much it pulls on the pairs, so one look at that is enough."""
        d = self.dt
        self.p = self.p+d/2*self.q
        c, s = torch.cos(d*self.p), -1j*torch.sin(d*self.p)
        turn = self.soak if push is None else self.soak*torch.exp(-1j*d*push)
        self.q = self.q*self.rub+d*self.force()
        self.right, self.left = turn*(c*self.right+s*self.left), turn*(c*self.left+s*self.right)
        self.p = self.p+d/2*self.q
        self.time += d

    def step(self, *pushes):
        """One step, or one for each of `pushes`: how much a field pushes the charge at each place, as what it costs to be there"""
        for k, push in enumerate(pushes or (None,)):
            self.fly(half=k == 0)
            self.act(push)
        self.fly()

    def follow(self):
        """Move the box after the wave, by whole places"""
        d = self.much()
        for a in range(3):
            k = round(float((d*self.x[a]).sum()/d.sum())/self.dx)
            if k:
                self.at[a] += k*self.dx
                self.right, self.left = (torch.roll(f, -k, a+1) for f in (self.right, self.left))
                self.p, self.q = (torch.roll(f, -k, a) for f in (self.p, self.q))

    def slope(self, f):
        a = torch.fft.fftn(f, dim=(-3, -2, -1))
        return [torch.fft.ifftn(1j*k*a, dim=(-3, -2, -1)) for k in self.k]

    def run_of(self):
        """How the wave, and so the charge, runs"""
        out = []
        for a in range(3):
            to = [0, 0, 0]
            to[a] = 1
            out.append(((self.right.conj()*lines(to)(self.right))-(self.left.conj()*lines(to)(self.left))).sum(0).real)
        return torch.stack(out)

    def report(self):
        """What it is like now: its energy, how much of the wave is left, how it moves, its spin as one who goes along with it sees it, and its shape"""
        if self.p.dtype != F:                                   # look at it with all digits
            own = self.right, self.left, self.p, self.q
            self.right, self.left, self.p, self.q = own[0].to(C), own[1].to(C), own[2].to(F), own[3].to(F)
            out = self.report()
            self.right, self.left, self.p, self.q = own
            return out
        v, x = self.dx**3, self.x
        right, left, hole = self.slope(self.right), self.slope(self.left), [f.real for f in self.slope(self.p-1)]
        dense = self.p*self.agree()+(.5*self.q**2+.5*sum(f**2 for f in hole)+self.firm**2/8*(self.p**2-1)**2)/self.pull**2
        run, spin, flow = [], [], self.slope
        for a in range(3):
            to = [0, 0, 0]
            to[a] = 1
            dense = dense+((self.right.conj()*lines(to)(right[a])-self.left.conj()*lines(to)(left[a])).sum(0)*-1j).real
            run.append(((self.right.conj()*right[a]+self.left.conj()*left[a]).sum(0)*-1j).real-self.q*hole[a]/self.pull**2)
            spin.append(.5*float((self.right.conj()*lines(to)(self.right)+self.left.conj()*lines(to)(self.left)).sum().real)*v)
        energy, P = float(dense.sum())*v, torch.stack([f.sum() for f in run])*v
        heart = torch.stack([(dense*q).sum() for q in x])*v/energy
        y = x-heart[:, None, None, None]
        S = torch.tensor(spin, dtype=F)+torch.stack([(y[(a+1) % 3]*run[(a+2) % 3]-y[(a+2) % 3]*run[(a+1) % 3]).sum() for a in range(3)])*v
        weight = math.sqrt(energy**2-float(P@P))
        S = (energy*S-P*float(S@P)/(energy+weight))/weight
        d = self.much()
        count = float(d.sum())*v
        mid = torch.stack([(d*q).sum() for q in x])*v/count
        y = x-mid[:, None, None, None]
        shape, axes = torch.linalg.eigh(torch.einsum("axyz,bxyz,xyz->ab", y, y, d)*v/count)
        gap = (1-self.p).clamp(0)
        gap = torch.stack([(gap*q).sum() for q in x])/gap.sum()
        return dict(time=self.time, energy=energy, weight=weight, count=count, speed=(P/energy).tolist(), spin=S.tolist(), at=(self.at+mid).tolist(), hole=(gap-mid).tolist(), sizes=shape.sqrt().tolist(), long=axes[:, 2].tolist(), least=float(self.p.min()))


# --- The runs ------------------------------------------------------------------------------------
RAW = Path(os.environ.get("POLARISE_RAW", OUT.with_name("polarise_raw")))
MADE = 1                                                       # goes up if the runs would come out differently, so that old and new ones don't get mixed
WHAT = "time energy count jx jy jz x y z short middle long ax ay az weight vx vy vz far".split()       # as in topple.py up to `az`, so that the lab can play both. The charge is the wave here, so it is always in its middle (x y z).
AT = {k: i for i, k in enumerate(WHAT)}
PLACES, STEP, FAST = 16, 1., 1.                                # a film has so many places each way, so far from each other, and shows how fast the charge runs, up to light speed
FOR = 12.                                                      # how long a push lasts
WAYS = {"even": lambda z: 1, "half": lambda z: (1+torch.tanh(z))/2, "twist": torch.tanh}       # all of it, only its upper half, or the upper half one way and the lower half the other


def shot(s, full):
    """A picture in three dimensions round the middle of the wave, in 8 bits: how much of it there is (the root of its share of `full`), and how fast it runs along x, y and z, next to light"""
    much = s.much()
    mid = torch.stack([(much*q).sum() for q in s.x])/much.sum()
    at = (torch.arange(PLACES, dtype=F)-(PLACES-1)/2)*STEP
    where = (torch.stack(torch.meshgrid(at, at, at, indexing="ij"), -1)+mid)*2/s.dx/(s.n-1)
    f = torch.cat([torch.sqrt(much/full)[None], .5+.5*s.run_of()/(much+2e-3*full)/FAST]).to(F)
    f = torch.nn.functional.grid_sample(f[None], where.flip(-1)[None], align_corners=True)[0]
    return base64.b64encode(torch.floor(255.99*f.clamp(0, 1)).numpy().astype("u1").tobytes()).decode()


def ride(way="even", push=0., pull=PULL, firm=FIRM, n=80, box=42., dt=.1, long=300., tick=20., film=False, until=0.):
    """One that is let go. A field pushes its charge along x for a while, all of it or not (`WAYS`): `push` at most. It ends early if less than a part `until` of its energy is left."""
    torch.set_num_threads(int(os.environ.get("POLARISE_THREADS", 4)))
    begun, look = time.time(), at_rest(pull, firm) if pull in LINES.get(firm, ()) else Still(pull, firm)
    if n is None:
        n, box = room(**{k: look.report()[k] for k in ("size", "firm")}).values()
    s = Free(look, n, box, dt, quick=True)
    full, rows, shots, ticks, pushed, end = float(s.much().max()), [], [], round(tick/dt), round(FOR/dt), round(long/dt)
    k = 0
    while True:
        if k % 20 == 0:
            s.follow()
        if k % ticks == 0 or k == pushed:                       # (the row right after the push tells how much energy it brought)
            r = s.report()
            row = [k*dt, r["energy"], r["count"], *r["spin"], 0., 0., 0., *r["sizes"], *r["long"], r["weight"], *r["speed"], math.hypot(*r["at"])]
            if k % ticks == 0:
                rows.append(row)
                if film:
                    shots.append(shot(s, full))
            if k == pushed:
                after = row
            if r["energy"] < until*rows[0][AT["energy"]]:
                break
        if k == end:
            break
        go = min(e for e in (20*(k//20+1), ticks*(k//ticks+1), pushed, end) if e > k)
        field = (-push*WAYS[way](s.x[2]+s.at[2])*s.x[0]).to(s.p.dtype) if push and k < pushed else None
        s.step(*(None if field is None else field*math.sin(math.pi*(j+.5)*dt/FOR)**2 for j in range(k, go)))
        k = go
    out = dict(way=way, push=push, start=look.report(), n=n, box=box, dt=dt, after=after, rows=rows, film=shots)
    print(f"{time.time()-begun:5.0f} s", dict(way=way, push=push, pull=pull, firm=firm, n=n, box=box, dt=dt), "brought", round(brings(out), 1), "keV, count", *(round(q[AT["count"]], 3) for q in rows[::max(1, len(rows)//8)]), "spin", round(turns(rows[-1]), 4), flush=True)
    return out


def turns(row):
    """Its spin, as one who goes along with it sees it, in units of hbar"""
    return math.hypot(*row[AT["jx"]:AT["jz"]+1])


def brings(r):
    """How much energy the push brings, in keV, for one that weighs what an electron does"""
    return (r["after"][AT["energy"]]/r["rows"][0][AT["energy"]]-1)*KEV


LINES = {.1: (3.6, 4, 4.5, 5, 5.5, 6, 7, 8, 9, 10, 12, 14, 17, 20), .25: (4.5, 5, 5.5, 6, 6.5, 7, 8, 9, 10, 12, 14, 17, 20), .5: (6, 6.5, 7, 7.5, 8, 9, 10, 12, 14, 17, 20), 1.: (8.5, 9, 9.5, 10, 11, 12, 14, 17, 20), 2.: (12, 13, 14, 15, 17, 20)}
STRONG = tuple(range(13))                                      # how strong its charge is, next to an electron's
SWEEPS = (PULL, FIRM), (10., .5)                                # the rules for which we tried other charges
FILMS = dict(even=dict(way="even", push=.12, long=400), half=dict(way="half", push=.12, long=600), twist=dict(way="twist", push=.06, long=600), apart=dict(way="twist", push=.12, long=400))
RUNS = {
    **{f"film/{k}": dict(tick=2.5, film=True, **q) for k, q in FILMS.items()},
    "rest/usual": dict(long=600),
    **{f"push/{way}/{q:g}": dict(way=way, push=q) for way, all_ in (("even", (.03, .06, .12, .24, .48)), ("half", (.03, .06, .09, .12, .18, .24)), ("twist", (.015, .03, .045, .06, .08, .12))) for q in all_},
    **{f"check/{k}": dict(way="half", push=.12, **q) for k, q in dict(usual={}, wide=dict(n=108, box=56.7), fine=dict(n=112), quick=dict(dt=.05)).items()},
    # Does each one last, if a tiny push on its upper half stirs it? The size of the box goes with that of the electron.
    **{f"last/{pull:g}/{firm:g}": dict(way="half", push=.01, pull=pull, firm=firm, n=None, long=400, until=.8) for firm, pulls in LINES.items() for pull in pulls},
}


def room(size, firm):
    """How many places, and how wide a box, for one of this size"""
    box = max(28., 8.4*size)
    return dict(n=next(n for n in (64, 72, 80, 96, 108, 128) if box/n <= (.45 if firm >= 1 else .56)), box=box)


def held(r):
    """Does the wave hold itself, or would it weigh less if it ran free?"""
    return r["energy"] < 1 and r["pm"] < 3


@functools.lru_cache(None)
def at_rest(pull, firm, many=1):
    """One at rest for one of the rules in `LINES`, found from the next one that holds on more tightly"""
    tighter = [q for q in LINES[firm] if q > pull]
    start = at_rest(tighter[0], firm, many) if tighter else at_rest(pull, firm) if many > 1 else None
    return Still(pull, firm, like=start, many=many, **(dict(n=960, reach=60.) if firm < .2 else {}))        # pairs that agree loosely make a wide hole


def rules():
    """What one at rest is like for other rules, and for a stronger charge. `two` is what two of them weigh in one hole, one with its spin up and one with it down, next to two that are far apart."""
    lines_, strong = [], []
    for firm, pulls in LINES.items():
        for pull in reversed(pulls):                            # from the ones that hold on tightest
            r = at_rest(pull, firm).report()
            r = dict(**r, two=at_rest(pull, firm, 2).report()["energy"]/2/r["energy"])
            if not held(r):
                raise ArithmeticError(f"nothing holds for pull {pull:g}, firm {firm:g}")
            lines_.append(r)
    for pull, firm in SWEEPS:
        s = None
        for charge in STRONG:
            try:
                s = Still(pull, firm, charge, like=s)
            except ArithmeticError:
                break
            strong.append(s.report())
    return lines_, strong


def run(raw, jobs=RUNS):
    return topple.run(raw, jobs, ride, MADE)


# --- For the browser -------------------------------------------------------------------------------
SET = dict(pm=PM, electron=KEV, alpha=ALPHA, pull=PULL, firm=FIRM, rows=WHAT, places=PLACES, step=STEP, fast=FAST, long=FOR)


def pack(runs):
    """What the lab needs"""
    about = lambda r: dict(way=r["way"], push=r["push"], brings=brings(r), energy=r["start"]["energy"], pull=r["start"]["pull"], firm=r["start"]["firm"], n=r["n"], box=r["box"], dt=r["dt"])
    ends = lambda r: dict(**about(r), count=r["rows"][-1][AT["count"]], spin=turns(r["rows"][-1]), weight=r["rows"][-1][AT["weight"]]/r["rows"][0][AT["weight"]], speed=math.hypot(*r["rows"][-1][AT["vx"]:AT["vz"]+1]))
    group = lambda name: [r for k, r in runs.items() if k.startswith(name+"/")]
    lines_, strong = rules()
    for q in lines_:                                            # until when it had more than four fifths of its energy, and how much was left then
        rows = runs[f"last/{q['pull']:g}/{q['firm']:g}"]["rows"]
        q.update(lasts=rows[-1][0], left=rows[-1][AT["energy"]]/rows[0][AT["energy"]])
    s = Still(n=240)
    return tidy(dict(set=SET, still=dict(**s.report(), n=s.n, reach=s.n*s.dr, rows=np.stack([s.u, s.w, s.p, s.v], 1).tolist()), lines=lines_, strong=strong,
                     films={k.split("/")[1]: dict(**about(r), rows=r["rows"], sheets=sheets(r["film"])) for k, r in runs.items() if k.startswith("film/")},
                     rest=ends(runs["rest/usual"]), pushes=[ends(r) for r in group("push")], checks=[dict(name=k.split("/")[1], **ends(r)) for k, r in runs.items() if k.startswith("check/")]))


def check(data):
    """Raise ValueError unless every number and picture the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for a wave that polarises the aether are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for a wave that polarises the aether are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    named = lambda part: {k.split("/", 1)[1]: q for k, q in RUNS.items() if k.startswith(part+"/")}

    def about(r, job):
        need((r["way"], r["push"], r["pull"], r["firm"]) == (job.get("way", "even"), job.get("push", 0.), job.get("pull", PULL), job.get("firm", FIRM)), "a run is another one")
        need(number(r["brings"], -1) and number(r["energy"], .1, 1), "what one weighs, or what its push brought, is missing")
    need(isinstance(data, dict) and set(data) == {"set", "still", "lines", "strong", "films", "rest", "pushes", "checks"}, "something is missing")
    need(data["set"] == tidy(SET), "they were made in another world")
    one = data["still"]
    need(len(one["rows"]) == one["n"] and all(len(q) == 4 and all(map(number, q)) for q in one["rows"]) and number(one["pm"], 1.1, 1.3) and number(one["g"], 2.2, 2.4)
         and (one["pull"], one["firm"], one["charge"]) == (PULL, FIRM, 1) and number(one["energy"], .9, .95) and number(one["rate"], .7, .8) and number(one["field"], 0, .01) and number(one["reach"], 10), "the one at rest is missing")
    need([(q["pull"], q["firm"]) for q in data["lines"]] == [(k, firm) for firm, pulls in LINES.items() for k in reversed(pulls)] and all(q["energy"] < 1 and number(q["pm"], .7, 2.5) and number(q["g"], 2, 2.8) and number(q["two"], .7, .95) and number(q["lasts"], FOR, 400) and number(q["left"], 0, 1.01) and number(q["least"], -1.5, 1) for q in data["lines"]), "how it depends on the rules is missing")
    need(all(number(q["energy"], .5, 1.1) for q in data["strong"]) and {(q["pull"], q["firm"]) for q in data["strong"]} == set(SWEEPS), "how it depends on its charge is missing")
    for rule in SWEEPS:
        tried = [q["charge"] for q in data["strong"] if (q["pull"], q["firm"]) == rule]
        need(tried == list(STRONG[:len(tried)]) and len(tried) > 8, "how it depends on its charge is missing")
    need(set(data["films"]) == set(named("film")), "a film is missing")
    for name, job in named("film").items():
        r = data["films"][name]
        about(r, job)
        need(abs(r["rows"][-1][0]-job["long"]) < 1e-6 and all(len(q) == len(WHAT) and all(map(number, q)) for q in r["rows"]) and all(q[0] > p[0] for p, q in zip(r["rows"], r["rows"][1:])), "part of a film is missing")
        need(len(r["sheets"]) == 4 and all(filed(text) == [PLACES**2, PLACES*len(r["rows"])] for text in r["sheets"]), "part of a film is missing, or can't be read")
    for part, name in (("pushes", "push"), ("checks", "check")):
        need(len(data[part]) == len(named(name)), "a run is missing")
        for r, job in zip(data[part], named(name).values()):
            about(r, job)
            need(number(r["count"], 0, 1.001) and number(r["spin"], 0, .51) and number(r["weight"], 0, 1.05) and number(r["speed"], 0, 1), "how one ends is missing")
    about(data["rest"], {})
    need(data["rest"]["count"] > .999 and .4995 < data["rest"]["spin"] < .5005, "one at rest doesn't last")
    even = [q for q in data["pushes"] if q["way"] == "even"]
    need(all(q["count"] > (.99 if q["brings"] < 200 else .85) and abs(q["spin"]-.5) < (.005 if q["brings"] < 200 else .05) for q in even), "one that is pushed evenly doesn't stay whole")
    need(all(q["count"] < .99 for q in data["pushes"] if q["way"] != "even" and q["brings"] > 20), "an uneven push tears nothing off")
    of = {q["name"]: q for q in data["checks"]}
    need(set(of) == set(named("check")) and all(abs(q["count"]-of["usual"]["count"]) < .02 for q in of.values()), "the grid matters")


if __name__ == "__main__":
    kept = pack(run(RAW/"runs.json"))
    check(kept)
    OUT.write_text(json.dumps(kept, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
