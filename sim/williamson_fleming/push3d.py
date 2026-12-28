"""What keeps a charge going, in ordinary space? inertia.py asks it in a flat world, where a charge is a rod. Here it is a ball.

The charge goes along a straight line, and everything is the same all round that line. So p has a part away from the line and a part along
it, and one number H at each distance from the line and place along it gives how all the pairs turn:

    H^2 M/2 + G (|v|^2 + a^2 |curl v|^2)/2g + V(p),    dp/dt = v = curl H,    G = F^beta,    M = (F + p F')^slow

as in slow_pairs.py. `slow` is 0 where a charge doesn't slow light, and 1 where it does. How the charge is handed on is just as in inertia.py: it sits still, and now and then jumps
the way it is pulled, just so far that the energy stays what it was. It has no mass, and there is no law of force between two charges.

The grid is staggered, so the forces are exactly minus the slope of the energy that is added up: away from the line p and H are kept at
whole cells and along it at half cells. The wall far out lets the field through, and soaks up what reaches it.

    python -m sim.williamson_fleming.push3d            what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether as fa, full_aether_runs as fr
from sim.williamson_fleming.flat_light import growth
from sim.williamson_fleming.inertia import KEEP, MEET, RANDOM, fastest, speed, speeds

OUT = Path(__file__).with_name("output")/"push3d.json"
SOLVER = 1
TOP = 1.3688      # a ball of charge lines up the pairs most this many widths from its middle


def reach(x):
    """How much of a ball of charge is within x widths of its middle"""
    return math.erf(x/math.sqrt(2))-math.sqrt(2/math.pi)*x*math.exp(-x*x/2)


def size(align, width=.12):
    """The charge that lines pairs up by `align` at most"""
    return align*4*math.pi*(TOP*width)**2/reach(TOP)


class Round:
    def __init__(self, nr=64, nz=128, h=1/32, width=.12, slow=0., beta=1., a=.06, edge=.45, damp=20.):
        self.nr, self.nz, self.h, self.width, self.slow, self.beta, self.a, self.g = nr, nz, h, width, slow, beta, a, fa.W0**2
        i = np.arange(nr+1)[:, None]
        self.face, self.node = math.tau*i*h**3, math.tau*(i+.5)*h**3        # volume that goes with a value at a whole cell, and at a half
        self.r, self.z = (i+.5)*h, (np.arange(nz)-nz//2)*h                  # of the middles, where charge is
        self.ratio = i/(i+.5), (i+1)/(i+.5)
        # what curl curl does to one wave along z: it splits into a sum over shapes across and waves along
        s = np.sqrt(np.arange(1, nr+1))
        A = np.zeros((nr, nr))
        for j in range(1, nr+1):        # (1/r) d(r H)/dr at the middles j-1 and j
            A[j-1, j-1] = j/(j-.5)+(j/(j+.5) if j < nr else 0)
            if j < nr:
                A[j-1, j] = A[j, j-1] = -s[j-1]*s[j]/(j+.5)
        across, self.shapes = np.linalg.eigh(A/h**2)
        self.scale = s[:, None]
        self.up = across[:, None]+(2*np.sin(math.pi*np.arange(nz//2+1)/nz)/h)**2
        off = lambda x, last: np.clip(1-(last-abs(x))/edge, 0, None)**2*damp*(1+2*a*fa.W0)/self.g
        half = nz*h/2
        self.sigma = np.array([np.maximum(off(i*h, (nr+.5)*h), off(self.z, half)[None]), np.maximum(off(self.r, (nr+.5)*h), off(self.z+h/2, half)[None])])
        self.p, self.Pi, self.H = np.zeros((2, nr+1, nz)), np.zeros((nr+1, nz)), np.zeros((nr+1, nz))
        self.charges, self.outside, self.held, self.t, self.lost, self.gone = [], 0., 0., 0., 0., 0.

    # --- the grid
    def curl(self, H):
        """The turning that goes with H"""
        v = np.empty((2, *H.shape))
        v[0] = (np.roll(H, 1, 1)-H)/self.h
        v[1, :-1] = (self.ratio[1][:-1]*H[1:]-self.ratio[0][:-1]*H[:-1])/self.h
        v[1, -1] = 0
        return v

    def whirl(self, x):
        """curl of a field in the plane, which is the other way round to `curl`"""
        out = (np.roll(x[0], -1, 1)-x[0])/self.h
        out[1:] -= (x[1, 1:]-x[1, :-1])/self.h
        out[0] = 0
        return out

    def gather(self, r=None, z=None, both=None):
        """Squares brought to the middles of the cells: from whole cells out and half cells along, or from the corners"""
        def inward(x):
            y = self.ratio[0]*x
            y[:-1] += self.ratio[1][:-1]*x[1:]
            return y/2
        if both is not None:
            y = inward(both)
            return (y+np.roll(y, 1, 1))/2
        return inward(r)+(z+np.roll(z, 1, 1))/2

    def spread(self, F):
        """The other way: to where p's two parts are, and to the corners"""
        out = F.copy()
        out[1:] = (F[1:]+F[:-1])/2
        on = lambda x: (x+np.roll(x, -1, 1))/2
        return np.array([out, on(F)]), on(out)

    # --- the pairs
    def stiff(self, p):
        q = self.gather(p[0]**2, p[1]**2)
        if not q.max() < 1:
            raise FloatingPointError("Some pairs were pushed past full alignment")
        F = fa.stiffness(q, "share")
        return q, F, F**self.beta, (1-q)**-self.slow

    def turning(self, v):
        return self.gather(v[0]**2, v[1]**2)+self.a**2*self.gather(both=self.whirl(v)**2)

    def momentum(self, H, G, M):
        edges, corner = self.spread(G)
        v = self.curl(H)
        return self.spread(M)[1]*H+self.whirl(edges*v+self.a**2*self.curl(corner*self.whirl(v)))/self.g

    def solve(self, target, G, M, tolerance=1e-9):
        """H from the momentum, by conjugate gradients, with the answer for even G and M as the guess at each correction"""
        mid = lambda x: (x.min()+x.max())/2
        symbol = mid(M)+mid(G)*(self.up+self.a**2*self.up**2)/self.g

        def near(x):
            out = np.zeros_like(x)
            out[1:] = np.fft.irfft(self.shapes@(self.shapes.T@np.fft.rfft(x[1:]*self.scale, axis=1)/symbol), self.nz, axis=1)/self.scale
            return out
        dot = lambda x, y: float((self.face*x*y).sum())
        x = self.H
        r = target-self.momentum(x, G, M)
        r[0] = 0
        z = near(r)
        d, rz, first = z, dot(r, z), dot(target, near(target))
        for self.rounds in range(300):
            if rz <= tolerance**2*first:
                break
            w = self.momentum(d, G, M)
            w[0] = 0
            step = rz/dot(d, w)
            x, r = x+step*d, r-step*w
            z = near(r)
            new = dot(r, z)
            d, rz = z+new/rz*d, new
        self.H = x
        return x

    def pull_back(self, p, H, v, q, F, G, M):
        """How hard each pair pulls back: the slope of the energy with p"""
        f = F-self.beta*G*growth(q)*self.turning(v)/self.g
        if self.slow:
            f = f-self.slow*M/(1-q)*self.gather(both=H*H)
        return self.spread(f)[0]*p

    def rates(self, p, Pi):
        q, F, G, M = self.stiff(p)
        H = self.solve(Pi, G, M)
        v = self.curl(H)
        return v, -self.whirl(self.pull_back(p, H, v, q, F, G, M)+self.sigma*v)

    def total(self):
        q, F, G, M = self.stiff(self.p)
        H = self.solve(self.Pi, G, M)
        return float((self.node*fa.potential(q, "share")).sum()+(self.face*H*self.Pi).sum()/2)

    # --- charges
    def ball(self, at, align):
        """The density of a charge at a place along the line, at half cells along, where that part of p is kept"""
        out = self.across(align)*np.exp(-(self.z+self.h/2-at)**2/(2*self.width**2))/(math.sqrt(math.tau)*self.width)
        out[-1] = 0
        return out

    def across(self, align):
        out = np.exp(-self.r**2/(2*self.width**2))
        return size(align, self.width)*out*self.h/(self.node*out).sum()       # so that all of the charge is on the grid

    def lump(self, at, align):
        """The same over each whole cell along. This is just what `ball` adds up to when a charge is brought in from afar. With the density at the middle of
        the cell instead, a charge that leaves would leave a scrap behind, which pushes it on."""
        ends = np.array([math.erf((z-at)/(math.sqrt(2)*self.width)) for z in (*(self.z-self.h/2), self.z[-1]+self.h/2)])
        out = self.across(align)*np.diff(ends)/(2*self.h)
        out[-1] = 0
        return out

    def put(self, at, align):
        self.charges.append(dict(at=float(at), align=align, speed=0.))
        self.p = self.at_rest(self.charges)
        self.Pi, self.H = 0*self.Pi, 0*self.H

    def unswirl(self, x):
        """The field H for which x - curl H swirls nowhere"""
        H = np.zeros((self.nr+1, self.nz))
        H[1:] = np.fft.irfft(self.shapes@(self.shapes.T@np.fft.rfft(self.whirl(x)[1:]*self.scale, axis=1)/self.up), self.nz, axis=1)/self.scale
        return H

    def at_rest(self, charges, rounds=400):
        """The field of these charges once all is still. Its energy is least, so how hard the pairs pull back swirls nowhere."""
        rho = sum(self.lump(c["at"], c["align"]) for c in charges)
        even = rho.mean(1, keepdims=True)       # first any field with these charges: along the line, and the even part of it straight out
        p = np.zeros((2, self.nr+1, self.nz))
        p[0, 1:] = np.cumsum(self.node*even, 0)[:-1]/self.face[1:]*self.h
        p[1] = np.cumsum(rho-even, 1)*self.h
        p[1] -= p[1].mean(1, keepdims=True)
        p = p-self.curl(self.unswirl(p))
        for _ in range(rounds):
            q, F, *_ = self.stiff(p)
            H = self.unswirl(self.spread(F)[0]*p)
            p = p-self.curl(H)*2/(1+(F*(1+2*q*growth(q))).max())
            if abs(H).max() < 1e-14:
                break
        return p

    def pulls(self):
        """What pulls each charge along"""
        q, F, G, M = self.stiff(self.p)
        H = self.solve(self.Pi, G, M)
        self.F = self.spread(F)[0][1]
        W = self.pull_back(self.p, H, self.curl(H), q, F, G, M)[1]
        return np.array([(self.node*self.ball(c["at"], c["align"])*W).sum()+self.outside*size(c["align"], self.width) for c in self.charges])+self.held

    def hand(self, c, d):
        """Takes a charge a jump d further on, through a line of pairs along it."""
        self.p = self.p.copy()
        self.p[1] -= self.ball(c["at"]+d/2, c["align"])*d
        c["at"] += d

    def jump(self, share=1.):
        """All charges jump at once, each the way it is pulled, just so far that the energy is what it was. A `share` of 1/2 takes them to
        where the energy is least."""
        if not self.charges:
            return
        f, p, at, first = self.pulls(), self.p, [c["at"] for c in self.charges], self.total()
        way = f/np.array([(self.node*self.ball(c["at"], c["align"])**2*self.F).sum() for c in self.charges])
        pull = float((f*way).sum())
        if pull < 1e-26:
            return
        outside = float(((np.array([self.outside*size(c["align"], self.width) for c in self.charges])+self.held)*way).sum())

        def go(far):
            self.p = p
            for c, x, d in zip(self.charges, at, way):
                c["at"] = x
                self.hand(c, float(far*d))
            return self.total()-outside*far-first
        far = 1.
        for _ in range(8):
            off = go(far)/far
            if abs(off) < 1e-6*pull:
                break
            far *= pull/(pull+off)
        if share != 1:
            self.lost -= go(far*share)

    def advance(self, dt):
        """One Runge-Kutta step, with each charge handed on evenly through it at the rate it last went"""
        p, Pi = self.p, self.Pi

        def rate(p, Pi, later):
            v, push = self.rates(p, Pi)
            for c in self.charges:
                if c["speed"]:
                    v[1] -= self.ball(c["at"]+later*c["speed"], c["align"])*c["speed"]
            return v, push
        k1 = rate(p, Pi, 0)
        k2 = rate(p+dt/2*k1[0], Pi+dt/2*k1[1], dt/2)
        k3 = rate(p+dt/2*k2[0], Pi+dt/2*k2[1], dt/2)
        k4 = rate(p+dt*k3[0], Pi+dt*k3[1], dt)
        self.p, self.Pi = (y+dt/6*(a+2*b+2*c+d) for y, a, b, c, d in zip((p, Pi), k1, k2, k3, k4))
        for c in self.charges:
            c["at"] += dt*c["speed"]
        self.t += dt

    def step(self, dt, how="keep", jump=True):
        was = [c["at"] for c in self.charges]
        self.advance(dt)
        if jump:
            self.jump(1 if how == "keep" else .5)
        for c, x in zip(self.charges, was):
            c["speed"] = (c["at"]-x)/dt if how == "steady" else 0.

    def follow(self):
        """Moves the view on by whole cells once the charges' middle is 3 cells off"""
        by = round(float(np.mean([c["at"] for c in self.charges]))/self.h)
        if abs(by) >= 3:
            self.p, self.Pi, self.H = (np.roll(x, -by, -1) for x in (self.p, self.Pi, self.H))
            self.gone += by*self.h
            for c in self.charges:
                c["at"] -= by*self.h

    def carried(self):
        """How hard a slow charge is to get moving, from its field at rest: what it takes to turn the pairs, twice over, at speed 1. As
        (what H takes, the rest)"""
        c, p = self.charges[0], self.p
        q, F, G, M = self.stiff(p)
        ahead = (np.roll(p, -1, 2)-np.roll(p, 1, 2))/(2*self.h)
        v = -ahead
        v[1] += self.ball(c["at"], c["align"])
        H = self.unswirl(v)                     # v = curl H, so H is what makes it swirl
        v = self.curl(H)
        return float((self.face*self.spread(M)[1]*H*H).sum()), float((self.node*G*self.turning(v)).sum())/self.g

    def cancel(self):
        """Two unlike charges that have met cancel. Says whether they did."""
        if len(self.charges) != 2 or self.charges[0]["align"] != -self.charges[1]["align"] or abs(self.charges[0]["at"]-self.charges[1]["at"]) >= MEET:
            return False
        self.p, self.charges = self.p-self.at_rest(self.charges), []
        return True


def in_the_open(width=.12, a=.06, g=fa.W0**2):
    """(energy of the field at rest, inertia) of a weak charge of size 1 with no walls, worked out on paper. The first part of the inertia is
    what its magnetic field takes, 4/3 of the energy. The second is what the pairs' own turning takes."""
    still = 1/(8*math.pi**1.5*width)
    return still, 4/3*still, (1+1.5*a*a/width**2)/(12*math.pi**1.5*width**3*g)


@dataclass(frozen=True)
class Case:
    align: float = .4
    other: float = 0.           # a second charge, `gap` further along
    gap: float = .8
    aim: float = .08            # a push that would give this speed, if speed just grew evenly
    push: float = 4.            # how long for
    ease: float = 0.            # two charges are held still at first, and the hold fades away over this long
    periods: float = 20.
    how: str = "keep"           # what a jump does: see inertia.py
    wait: float = .02           # time from one jump to the next
    random: bool = False        # the jumps come at random, `wait` apart on average
    slow: float = 0.            # 1 where a charge slows light
    width: float = .12
    cells: int = 32             # in each wavelength
    out: float = 2.             # how far out the wall is
    long: float = 0.            # how long the box is, if not twice that
    step: float = .02
    every: float = .2           # between the rows kept
    damp: float = 20.


AIMS = (.08, .33, .65, .98, 1.31, 1.96, 2.61, 3.27)      # as in the flat world
SIZES = (.1, .2, .4, .6, .8, .9)
SLOWED = {.2: (.65, 1.31, 2.61), .4: (.33, .65, 1.31, 1.96), .6: (.2, .33, .5, .65), .8: (.1, .15, .2, .3), .9: (.05, .08, .1, .15)}
SETTLE = (.005, .01, .02, .04)
LONG = (.33, .65, .98, 1.31, 1.96, 3.27)        # pushes after which it is followed for longer
GAPS = (.2, .3, .4, .6, .8, 1., 1.25, 1.5)


def cases():
    out = {"base": Case()}
    out |= {f"aim/{v:g}": Case(aim=v) for v in AIMS[1:]}
    out |= {f"size/{a:g}": Case(align=a) for a in SIZES if a != .4}
    out |= {f"slowed/{a:g}": Case(align=a, slow=1., aim=.03) for a in SIZES}
    out |= {f"slowed/{a:g}/{v:g}": Case(align=a, slow=1., aim=v, periods=10.) for a, vs in SLOWED.items() for v in vs}
    out |= {f"keep/{w:g}": Case(wait=w) for w in KEEP}
    out |= {f"settle/{w:g}": Case(how="settle", wait=w, step=min(w, .02)) for w in SETTLE}
    out |= {f"random/{w:g}": Case(random=True, wait=w, step=w/4 if w < .08 else .02) for w in RANDOM}
    roomy = dict(cells=24, out=6., long=16., periods=40.)       # in a smaller box, echoes off the walls make a fast charge waver
    out |= {f"long/{v:g}": Case(aim=v, **roomy) for v in LONG} | {f"long/{k}": Case(**{**roomy, **q}) for k, q in dict(wide=dict(aim=1.96, width=.24), harder=dict(aim=3.27, width=.24), fine=dict(aim=1.96, cells=32), slowed=dict(aim=.65, slow=1.)).items()}
    checks = dict(coarse=dict(cells=24), fine=dict(cells=48), step=dict(step=.01), often=dict(step=.01, wait=.01), still=dict(damp=0.), steady=dict(how="steady"), wide=dict(out=3.), wider=dict(out=4.))
    out |= {f"check/{k}": Case(**q) for k, q in checks.items()} | {f"fast/{k}": Case(aim=AIMS[-1], **checks[k]) for k in ("fine", "step", "often", "steady", "wide")}
    free = dict(aim=0, push=0, ease=.5, periods=3., step=.01, wait=.01, every=.02, out=3.)
    out |= {"unlike": Case(other=-.4, **free), "alike": Case(other=.4, gap=.4, **free), "uneven": Case(other=.2, gap=.4, **free)}
    out |= {f"{k}/{j}": replace(out[k], **q) for k in ("unlike", "alike", "uneven") for j, q in dict(fine=dict(cells=48), box=dict(out=4.), often=dict(step=.005, wait=.005)).items()}
    return out


def make(c: Case):
    n = round(c.out*c.cells)
    return Round(n, round(c.long*c.cells) or 2*n, 1/c.cells, width=c.width, slow=c.slow, damp=c.damp)


def run(c: Case):
    w = make(c)
    w.charges = [dict(at=-c.gap/2 if c.other else 0., align=c.align, speed=0.)]+([dict(at=c.gap/2, align=c.other, speed=0.)] if c.other else [])
    w.p = w.at_rest(w.charges)
    first, inertia = w.total(), w.carried() if not c.other else (0, 0)
    force = c.aim*sum(inertia)/(size(c.align, c.width)*c.push) if c.push else 0.
    rows, met, broke, every, wait, hold, dice = [], None, None, round(c.every/c.step), round(c.wait/c.step), w.pulls() if c.other else 0, np.random.default_rng(1)

    def note():
        rows.append([w.t, w.total()-first, w.lost, *(q["at"]+w.gone for q in w.charges)])
    note()
    for k in range(1, round(c.periods/c.step)+1):
        w.outside = force if k*c.step <= c.push+1e-9 else 0.
        w.held = -hold*(1+math.cos(math.pi*w.t/c.ease))/2 if c.other and w.t < c.ease else 0
        try:
            w.step(c.step, c.how, dice.random() < 1/wait if c.random else k % wait == 0)
        except FloatingPointError:
            broke = w.t
            break
        if w.charges:
            w.follow()
            if w.cancel():
                met = w.t
        if k % every == 0:
            note()
    return dict(still=first, inertia=inertia, force=force, met=met, broke=broke, rows=rows)


def between(align, other, cells=32, out=4.):
    """The pull of one still charge on another at each of GAPS, over what the inverse-square law gives for two charges of these sizes. None where pairs between them would
    pass full alignment."""
    got = []
    for gap in GAPS:
        w = make(Case(cells=cells, out=out))
        w.charges = [dict(at=-gap/2, align=align, speed=0.), dict(at=gap/2, align=other, speed=0.)]
        try:
            w.p = w.at_rest(w.charges)
            got.append(float(w.pulls()[1])*4*math.pi*gap*gap/(size(align)*size(other)))
        except FloatingPointError:
            got.append(None)
    return got


LAW = {"weak": (.02, .02), "unlike": (.4, -.4), "alike": (.4, .4), "weak/fine": (.02, .02, 48), "weak/box": (.02, .02, 32, 3.)}


def one(job):
    kind, name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = fr.CACHE/f"push3d_{hashlib.sha1(json.dumps([SOLVER, kind, {k: v for k, v in asdict(c).items() if v is not False and (v or k != 'long')} if kind == 'run' else [c, GAPS]], sort_keys=True).encode()).hexdigest()[:12]}.json"
    if not path.exists():
        path.write_text(json.dumps(run(c) if kind == "run" else between(*c)), encoding="utf-8")
    return kind, name, json.loads(path.read_text(encoding="utf-8"))


CHECKS = [["base", "As above"], ["check/coarse", "Coarser grid, 24 cells to a wavelength"], ["check/fine", "Finer grid, 48 cells"], ["check/step", "Half the time step"], ["check/often", "Half the step, jumps twice as often"],
          ["check/steady", "No jumps: always where nothing pulls it"], ["check/still", "Nothing soaked up at the edges"], ["check/wide", "Wall 3 λ₀ out"], ["check/wider", "Wall 4 λ₀ out"]]
JUMPS = dict(keep="base", slow="keep/0.4", stuck="keep/0.5", random="random/0.04", settle="settle/0.02")


def pack(runs, law):
    """What the lab needs, laid out as inertia.py does it. New here are `law`, the pull between two charges, `long`, the speed for 40 T0 after hard
    pushes, and `open`, how hard a weak charge is to get moving with no walls."""
    all_ = cases()

    def at(c, q):
        after, late = (speed(q["rows"], *t) for t in ((c.push, c.push+2), (c.periods-4, c.periods)))
        return dict(still=q["still"], foretold=sum(q["inertia"]), took=c.aim*sum(q["inertia"])/after if after > 1e-3 else 0, speed=after, late=late, top=fastest(q["rows"], 3), far=q["rows"][-1][3])
    tidy = lambda x: {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else [tidy(v) for v in x] if isinstance(x, (list, tuple)) else float(f"{x:.5g}") if isinstance(x, float) else x
    still, pairs = runs["check/still"], ("unlike", "alike", "uneven")
    return tidy(dict(
        ours=dict(align=Case().align, size=size(Case().align), force=runs["base"]["force"], push=Case().push, wait=Case().wait, meet=MEET), pushes=[[v, "base" if v == AIMS[0] else f"aim/{v:g}"] for v in AIMS], sizes=SIZES, checks=CHECKS,
        slowed=[[a, [[v, f"slowed/{a:g}/{v:g}"] for v in vs]] for a, vs in SLOWED.items()],
        runs={k: at(all_[k], q) for k, q in runs.items() if not all_[k].other and q["broke"] is None}, broke={k: [q["broke"], fastest(q["rows"], 3)] for k, q in runs.items() if q["broke"] is not None},
        jumps={k: [[r[0], r[3]] for r in runs[v]["rows"][::2]] for k, v in JUMPS.items()}, long={k: speeds(runs[f"long/{k}"]["rows"], 3, 10)[::5] for k in (*map("{:g}".format, LONG), "wide", "harder", "fine", "slowed")},
        two={k: [[r[0], *r[3:]] for r in runs[k]["rows"][:81:2]] for k in pairs}, tops={k: [fastest(q["rows"][:81], i, 5) for i in (3, 4)] for k, q in runs.items() if all_[k].other},
        met=runs["unlike"]["met"], meets=[runs[f"unlike/{k}"]["met"] for k in ("fine", "box", "often")], ends={k: q["rows"][50][3:] for k, q in runs.items() if k.split("/")[0] in ("alike", "uneven")},
        law=dict(gaps=GAPS, **law), open=in_the_open(), budget=dict(work=still["force"]*size(Case().align)*next(r for r in still["rows"] if abs(r[0]-Case().push) < 1e-6)[3], kept=still["rows"][-1][1])))


def slowing(q):
    """How much of its speed a charge loses between 8 to 18 T0 and the last 10. Averages, because the speed wavers."""
    mean = lambda a, b: float(np.mean([v for t, v in q if a <= t <= b]))
    return 1-mean(q[-1][0]-10, q[-1][0])/mean(8, 18)


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for a charge in 3D are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    numbers = lambda x, n: isinstance(x, list) and len(x) == n and all(map(number, x))
    need(isinstance(data, dict) and all(isinstance(data.get(k), dict) for k in ("runs", "ours", "broke", "law", "long", "jumps", "two", "tops", "ends", "budget")), "a part is missing")
    runs, ours, base, broke = data["runs"], data["ours"], Case(), data["broke"]
    need(set(broke) == {"slowed/0.8/0.3", "slowed/0.9/0.15"} and set(runs) == {k for k, c in cases().items() if not c.other}-set(broke), "a run is missing")
    need({k: ours.get(k) for k in ("align", "push", "wait", "meet")} == dict(align=base.align, push=base.push, wait=base.wait, meet=MEET) and list(data.get("sizes", [])) == list(SIZES) and [list(q) for q in data.get("checks", [])] == CHECKS
         and data.get("pushes") == [[v, "base" if v == AIMS[0] else f"aim/{v:g}"] for v in AIMS] and data.get("slowed") == [[a, [[v, f"slowed/{a:g}/{v:g}"] for v in vs]] for a, vs in SLOWED.items()] and list(data["law"].get("gaps", [])) == list(GAPS), "they were made with other settings")
    need(number(ours.get("size")) and abs(ours["size"]/size(base.align)-1) < 1e-4 and number(ours.get("force")) and abs(ours["force"]*ours["size"]*base.push/runs["base"]["foretold"]/base.aim-1) < 1e-3, "the size of the charge, or of the push")
    for name, q in runs.items():
        need(isinstance(q, dict) and set(q) == {"still", "foretold", "took", "speed", "late", "top", "far"} and all(map(number, q.values())) and q["still"] > 0 and q["foretold"] > 0, name)
    need(numbers(data.get("open"), 3) and all(abs(a/b-1) < 1e-3 for a, b in zip(data["open"], in_the_open())), "what a charge should take in the open")
    of = lambda a, slowed=False: runs[f"slowed/{a:g}" if slowed else "base" if a == base.align else f"size/{a:g}"]
    need(all(abs(of(a, s)["took"]/of(a, s)["foretold"]-1) < .04 for a in SIZES for s in (False, True)), "a charge should be as hard to get moving as its field at rest foretells")
    need(all(abs(runs[f"check/{k}"]["took"]/runs["base"]["took"]-1) < .02 and abs(runs[f"check/{k}"]["late"]/runs["base"]["late"]-1) < .02 for k in ("coarse", "fine", "step", "often", "steady", "still")), "the main result depends on the grid, the step or the edges")
    need(all(abs(runs[k]["late"]/runs[k]["speed"]-1) < .1 for k in ("base", "check/still", "check/wide", "check/wider")), "it should keep its speed")
    # Weigh the box against no box: the first part of the inertia is 4/3 of the energy
    need(all(abs(runs[k]["foretold"]/size(base.align)**2/sum(data["open"][1:])-1) < x for k, x in (("base", .045), ("check/wider", .02))), "how hard it is to get moving should close in on what it is in the open")
    need(1.35 < of(.9)["foretold"]/of(.9)["still"] < 1.5 and 2.3 < of(.9, True)["foretold"]/of(.9, True)["still"] < 2.5, "how much heavier a charge is if it slows light")
    need(abs(data["budget"].get("kept", 0)/data["budget"].get("work", 1)-1) < .01, "the energies don't add up")
    fast = [runs[k] for _, k in data["pushes"]]
    for (x, _), q in zip(data["pushes"], fast):
        need(abs(q["speed"]*math.sqrt(1+x*x)/x-1) < .05, f"speed after a push of {x:g} should lie near the curve relativity gives")
    need(all(a["speed"] < b["speed"] < 1 and a["top"] < b["top"] for a, b in zip(fast, fast[1:])) and fast[-2]["top"] < 1 and 1.02 < fast[-1]["top"] < 1.035, "only the hardest push should take it a little past light speed")
    need(all(abs(runs[f"fast/{k}"]["speed"]/fast[-1]["speed"]-1) < .02 and abs(runs[f"fast/{k}"]["top"]/fast[-1]["top"]-1) < .02 for k in ("fine", "step", "often", "steady")), "the fastest run depends on the grid or the step")
    slowed = {k: v for k, v in runs.items() if k.count("/") == 2}
    need(all(q["top"] < .8 for k, q in slowed.items() if not k.startswith("slowed/0.2")) and all(q["top"] < .5 for k, q in slowed.items() if k.startswith("slowed/0.6")) and .09 < runs["slowed/0.9/0.1"]["late"] < .1 and .1 < broke["slowed/0.9/0.15"][1] < .11 and .18 < runs["slowed/0.8/0.2"]["late"] < .2 and .23 < broke["slowed/0.8/0.3"][1] < .25,
         "a charge that slows light should break the pairs sooner the stronger it is")
    long = data["long"]
    need(set(long) == {*map("{:g}".format, LONG), "wide", "harder", "fine", "slowed"} and all(isinstance(q, list) and len(q) > 30 and all(numbers(p, 2) for p in q) for q in long.values()), "the long runs are missing")
    lost = {k: slowing(q) for k, q in long.items()}
    need(all(abs(lost[k]) < x for k, x in (("0.33", .02), ("0.65", .02), ("wide", .04))) and lost["1.96"] > .06 and lost["3.27"] > .06 and abs(lost["fine"]-lost["1.96"]) < .01, "a fast charge should slow down, but not a slow one or a wide one")
    need(all(runs[f"keep/{w:g}"]["late"] > max(.85*runs[f"keep/{w:g}"]["speed"], .2*runs["base"]["late"]) for w in KEEP if w <= .4) and all(abs(runs[f"keep/{w:g}"]["late"]) < .02*runs["base"]["late"] for w in KEEP if w >= .5), "it should coast with jumps up to 0.4 T0 apart and stop from 0.5")
    for row, waits in (("settle", SETTLE), ("random", RANDOM)):
        far = [runs[f"{row}/{w:g}"]["far"] for w in waits]
        need(all(a > b for a, b in zip(far, far[1:])) and runs[f"{row}/{waits[-1]:g}"]["late"] < .05*runs["base"]["late"] and far[0] < runs["base"]["far"], f"{row}: it should go further the closer together the jumps are")
    jumps, two, met = data["jumps"], data["two"], data.get("met")
    need(set(jumps) == set(JUMPS) and all(isinstance(q, list) and len(q) == 51 and all(numbers(p, 2) for p in q) and abs(q[-1][1]-runs[JUMPS[k]]["far"]) < 1e-3 for k, q in jumps.items()), "the paths are missing")
    need(set(two) == {"unlike", "alike", "uneven"} and all(isinstance(q, list) and len(q) == 41 and all(len(p) in (1, 3) and all(map(number, p)) for p in q) for q in two.values()), "the pairs of charges are missing")
    need(number(met) and numbers(data.get("meets"), 3) and all(abs(m-met) < .03 for m in data["meets"]) and all((len(p) == 3) == (p[0] < met-1e-9) for p in two["unlike"]) and all(len(p) == 3 for k in ("alike", "uneven") for p in two[k]), "two opposite charges should meet, and alike ones shouldn't")
    ends, tops = data["ends"], data["tops"]
    need(all(numbers(ends.get(k+j), 2) and all(abs(x-y) < .03 for x, y in zip(ends[k+j], ends[k])) for k in ("alike", "uneven") for j in ("", "/fine", "/box", "/often")) and all(numbers(tops.get(k+j), 2) and all(abs(x/y-1) < .05 for x, y in zip(tops[k+j], tops[k])) for k in two for j in ("", "/fine", "/box", "/often")), "how two charges go depends on the grid or the box")
    law = data["law"]
    need(all(numbers(law.get(k), len(GAPS)) for k in LAW), "the pull between two charges is missing")
    near = [i for i, g in enumerate(GAPS) if .6 <= g <= 1]
    need(all(abs(law["weak"][i]-1) < .011 for i in near) and all(abs(a/b-1) < .003 for a, b in zip(law["weak"], law["weak/fine"])) and all(a >= b-1e-3 for a, b in zip(law["weak"], law["weak/box"])) and all(law["alike"][i] > law["weak"][i] > law["unlike"][i] for i in range(3, 6)), "the pull should fall with the square of the distance")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a = a.parse_args()
    runs, law = {}, {}
    with ProcessPoolExecutor(a.workers) as pool:
        for kind, name, q in pool.map(one, [("law", k, c) for k, c in LAW.items() if k.startswith(a.only)]+[("run", k, c) for k, c in cases().items() if k.startswith(a.only)]):
            if kind == "law":
                law[name] = q
                print("law", name, [v and round(v, 4) for v in q], flush=True)
                continue
            c, runs[name] = cases()[name], q
            line = f"{name}: still {q['still']:.5f} inertia {q['inertia'][0]:.5f}+{q['inertia'][1]:.5f}"
            if q["broke"] is not None:
                line += f" | broke at {q['broke']:.2f}"
            if c.other:
                print(line, "met", q["met"], [[round(x, 3) for x in r] for r in q["rows"][::16]], flush=True)
            elif q["rows"][-1][0] >= c.push+2:
                v = speed(q["rows"], c.push, c.push+2)
                late = f"{speed(q['rows'], c.periods-4, c.periods):.5f}" if q["broke"] is None else "-"
                print(line, f"| speed {v:.5f} .. {late} aim {c.aim} top {fastest(q['rows'], 3):.4f}", flush=True)
            else:
                print(line, f"top {fastest(q['rows'], 3):.4f}", flush=True)
    if not a.only:
        data = pack(runs, law)
        check(data)                         # the last good results stay until the new ones pass
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
