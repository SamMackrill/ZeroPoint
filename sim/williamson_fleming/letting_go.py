"""Can light make its own charge? The flat world of flat_light.py, where a pair turned too far lets go.

A pair can only be turned so far. Past a set limit it comes apart: its two ends join the neighbours' ends, and a new pair starts
in its place, turned by just the limit. Where many side by side let go, there are ends left over with no partner:

    |(p, u)| > limit   ->   (p, u) limit/|(p, u)|          charge = div p

Charge is only passed from place to place, so plus and minus always come in equal amounts. Fleming says the two charges
are in the zepton "all along", and that light with enough energy sets them free: "a simple energy transition from virtual to stable
or meta-stable particles" (The Zero-Point Universe, pp. 46-47). A limit on how far a pair can be turned, and ends that join their
neighbours, are this lab's own way to put that into equations.

The light is a ring that closes in on one spot, with p = curl(psi z) and

    psi = -shape(r) sin(k(r - radius) + turn) cos(m angle)

With m = 1 the pairs in the middle all point along y as it passes.

    python -m sim.williamson_fleming.letting_go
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

from sim.williamson_fleming import flat_light as fl, full_aether as fa, full_aether_runs as fr

OUT = Path(__file__).with_name("output")/"letting_go.json"
ONE = .9                # charge is given as a share of the charge that lines up this much of the pairs
BLUR = .05              # charge is added up after blurring it by this much, so that specks as small as the grid don't count
SOLVER = 4
ROOM = .15              # how far the limit must be above what a whole charge itself lines up, or the pairs beside it can't come back to it
HOP, HEED = .01, .2      # for a charge that stays whole: how far it goes at once, and how near a pair must be to move it
NEAR = .6                # how far from the middle a charge already there sits
WIPES = 8               # how many rings it takes to wipe charge away here
FADE = .35              # how strong the last wiping ring is, over the first


class LetGo(fl.Flat):
    def __init__(self, limit=.8, **k):
        super().__init__(**k)
        self.limit, self.passed, self.spent = limit, 0., 0.

    def held_back(self, p, u):
        """(p, u, how much was let go at each place) with every pair past the limit brought back to it."""
        q = np.sqrt((p**2).sum(0)+u*u)
        if not q.max() > self.limit:
            return p, u, 0*q
        k = np.minimum(1, self.limit/np.maximum(q, 1e-12))-1
        f = np.fft.fft2(k*np.array([*p, u]))
        f[:, self.n//2] = f[:, :, self.n//2] = 0           # the grid's shortest waves have no slope, so they can't carry charge
        f[:, 0, 0] = 0                                     # and a field right across the box would have no charge to end on
        d = np.fft.ifft2(f).real
        return p+d[:2], u+d[2], -k*q

    def rates(self, p, u, S, s):
        # Within a step too, the pairs pull as if they were at the limit. Without this the answers settle half as fast.
        return super().rates(*self.held_back(p, u)[:2], S, s)

    def let_go(self, count=False):
        """Pairs past the limit come back to it. `count` also adds up the energy that costs."""
        before = self.total() if count else 0
        self.p, self.u, gone = self.held_back(self.p, self.u)
        self.passed += float(gone.sum())*self.h**2
        if count and gone.any():
            self.spent += before-self.total()

    def step(self, dt, count=False):
        self.advance(dt)
        self.let_go(count)

    def total(self):
        return float(sum(e.sum() for e in self.energy()))*self.h**2

    def rho(self, blur=0.):
        f = np.fft.fft2(self.p[0])*self.kx+np.fft.fft2(self.p[1])*self.ky
        return np.fft.ifft2(f*np.exp(-self.k2*blur**2/2)).real

    def ring(self, strength, turn=90., m=1, wavelength=1.5, radius=1.1, thick=.25):
        """A ring of light closing in on the middle, its pairs lined up by `strength` at most to start with."""
        k = math.tau/wavelength
        w = k/math.sqrt(1+k*k/self.g+(self.a*k*k)**2/self.g)
        r, angle = np.hypot(self.x, self.y), np.arctan2(self.y, self.x)
        shape = np.exp(-(r-radius)**2/(2*thick**2))*np.minimum(r/.2, 1)**2*np.cos(m*angle)
        psi = -shape*np.sin(k*(r-radius)+math.radians(turn))
        p = np.array([self.d(psi, self.ky), -self.d(psi, self.kx)])
        size = strength/np.sqrt((p**2).sum(0)).max()
        self.p = self.p+size*p
        B = -size*w*shape*np.cos(k*(r-radius)+math.radians(turn))
        self.B = self.B+B-B.mean()                         # a field even all over the box moves nothing and could never leave
        self.let_go()
        self.S = self.own_momentum(self.B, self.stiff(self.p, self.u)[2])

    def at_rest(self, rho, rounds=40):
        """The field this charge has once all is still. Its energy is least, so the pairs' pull F p swirls nowhere. For one round
        charge that is `settled`. For a plus beside a minus the pairs between them give way a little more."""
        p0 = p = self.settled(rho)
        psi = 0*rho
        for _ in range(rounds):
            F = self.stiff(p, 0*rho)[1]
            swirl = np.fft.fft2(F*p[1])*self.kx-np.fft.fft2(F*p[0])*self.ky
            psi = psi-swirl/self.up/((F.min()+F.max())/2)
            p = p0+np.array([np.fft.ifft2(psi*self.ky).real, -np.fft.ifft2(psi*self.kx).real])
        return p

    def left(self, first=0.):
        """(plus charge, how far the charge points along y, the most it lines up the pairs once all is still). `first` is what was there before."""
        rho, one = self.rho(BLUR)-first, charge_of_one()
        still = np.sqrt((self.at_rest(self.rho())**2).sum(0))
        return float(rho[rho > 0].sum())*self.h**2/one, float((rho*self.y).sum())*self.h**2/one, float(still.max())


class Whole(LetGo):
    """A charge that stays in one piece. Pairs past the limit still give way, but only as far as they can without leaving ends over.
    What they would have handed on beside the charge is added up and moves the whole of it instead, in hops of `hop`. `heed` is how near
    to the charge a pair must be to count. Bits elsewhere are too small to be a charge, so with none there to start with nothing is left."""

    tries = 40

    def __init__(self, limit=.8, hop=HOP, heed=HEED, **k):
        super().__init__(limit, **k)
        self.hop, self.heed, self.at, self.align, self.owed, self.path, self.freed = hop, heed, None, 0., np.zeros(2), [], 0.

    def put(self, x, y, align):
        if abs(align)+ROOM > self.limit:
            raise ValueError("A charge can only stay whole if the pairs beside it are well within the limit")
        self.p, self.at, self.align, self.path = self.p+self.settled(self.charge(x, y, align)), np.array([x, y], float), align, [(x, y)]

    def held_back(self, p, u):
        # Taking away the ends turns some pairs past the limit again, so go round until all are within 1% of it.
        self.given, all = 0*p, 0*u
        for _ in range(self.tries):
            a, b, gone = super().held_back(p, u)
            if not gone.any():
                break
            self.given, all, f = self.given+a-p, all+gone, np.fft.fft2(a-p)
            ends = (f[0]*self.kx+f[1]*self.ky)/self.up
            p, u = a+np.array([np.fft.ifft2(ends*k).real for k in (self.kx, self.ky)]), b
            if ((p**2).sum(0)+u*u).max() < (1.01*self.limit)**2:
                break
        return p, u, all

    def let_go(self, count=False):
        super().let_go()
        if not ((self.p**2).sum(0)+self.u**2).max() < (1.05*self.limit)**2:
            raise FloatingPointError("Some pairs could not be brought back to the limit without leaving ends")
        if self.at is None or not self.given.any():
            return
        far = lambda d: (d+self.length/2) % self.length-self.length/2
        beside = np.exp(-(far(self.x-self.at[0])**2+far(self.y-self.at[1])**2)/(2*self.heed**2))
        self.owed -= (self.given*beside).sum((1, 2))*self.h**2/(self.align/ONE*charge_of_one())
        for _ in range(int(math.hypot(*self.owed)/self.hop)):
            before, step = self.total() if count else 0, self.owed*self.hop/math.hypot(*self.owed)
            self.p = self.p-self.charge(*(self.at+step/2), self.align)*step[:, None, None]
            self.at, self.owed = self.at+step, self.owed-step
            self.path.append(tuple(self.at))
            if count:
                self.freed += before-self.total()


def charge_of_one(align=ONE, width=.12):
    top = 1.5852010652
    return math.tau*align*width*top/(1-math.exp(-top*top/2))


SHARES = (.2, .3, .4, .5, .6, .7, .8, .9)       # how hard the light turns the pairs to start with, over the limit

LONG = (.2, .4, .6, .8)                         # half-lengths of trains of light, whose strength falls off as a Gaussian


@dataclass(frozen=True)
class Case:
    strength: float = .72
    limit: float = .8
    turn: float = 90.
    m: int = 1
    rings: int = 1
    beta: float = 1.
    thick: float = .25
    radius: float = 1.1
    wavelength: float = 1.5
    n: int = 96
    length: float = 4.
    step: float = .02
    periods: float = 8.         # for each ring
    count: bool = False
    charge: float = 0.          # start with a charge that lines up this much of the pairs, `off` below the middle
    off: float = NEAR
    wipe: bool = False          # after the first ring, send weaker and weaker ones
    flip: float = 180.          # how much later than the last each of those is, in degrees of a turn
    whole: bool = False         # the charge stays in one piece
    hop: float = HOP
    heed: float = HEED


def can_hold(p, length=4., rounds=160):
    """Turns per T0 of the quickest weak light that a still field p can keep, tipping the pairs along z, and how much of it is
    within 0.9 of the middle. Light quicker than every wave in open space (full_aether.band_top) can't get away.
    Weak light obeys F u = w^2 M u, and Lanczos's method finds the greatest w."""
    n = p.shape[1]
    w = LetGo(n=n, length=length)
    q, F, G = w.stiff(p, 0*p[0])
    near = 1/w.up+float(G.min()+G.max())/2*(1-w.a**2*(w.kx**2+w.ky**2).real)/w.g
    keep = np.ones((n, n))
    keep[n//2] = keep[:, n//2] = keep[0, 0] = 0             # the shortest waves have no slope here, so they'd seem too quick
    only = lambda x: np.fft.ifft2(np.fft.fft2(x)*keep).real
    x = only(np.random.default_rng(1).normal(size=(n, n))*np.exp(-(w.x**2+w.y**2)/.5))
    m = w.light_momentum(x, G)
    size = math.sqrt((x*m).sum())
    x, m, V, W, on, off = x/size, m/size, [], [], [], []
    for _ in range(rounds):
        V.append(x.ravel())
        W.append(m.ravel())
        y = only(w.solve(w.light_momentum, only(F*x), 0*x, near, G, 1e-7, True)).ravel()
        on.append(float(y@W[-1]))
        for _ in range(2):
            y = y-(np.array(W)@y)@np.array(V)
        m = w.light_momentum(y.reshape(n, n), G)
        size = math.sqrt(y@m.ravel())
        off.append(size)
        x, m = y.reshape(n, n)/size, m/size
    e, Z = np.linalg.eigh(np.diag(on)+np.diag(off[:-1], 1)+np.diag(off[:-1], -1))
    u = (Z[:, -1]@np.array(V)).reshape(n, n)**2
    return math.sqrt(e[-1])/math.tau, float(u[np.hypot(w.x, w.y) < .9].sum()/u.sum())


def run(c: Case):
    """Rows of [t, plus charge, how far it points along y, the most it lines up, energy, let go so far], every half T0. If a charge
    was there to start with, the first two are what the light has added to it, and a seventh says how much of it is still in its place.
    For a charge that stays whole, `path` holds each place it has been and `after` where it is as each ring has gone by."""
    w = Whole(c.limit, c.hop, c.heed, n=c.n, length=c.length, beta=c.beta) if c.whole else LetGo(c.limit, n=c.n, length=c.length, beta=c.beta)
    rows, t, every, sent, after = [], 0., round(.5/c.step), 0., []
    if c.whole and c.charge:
        w.put(0, -c.off, c.charge)
    elif c.charge:
        w.p = w.settled(w.charge(0, -c.off, c.charge))
    first, place = w.rho(BLUR), np.hypot(w.x, w.y+c.off) < NEAR*2/3
    kept = lambda: [float(w.rho(BLUR)[place].sum()/first[place].sum())] if c.charge else []
    note = lambda: rows.append([t, *w.left(first), w.total(), w.passed, *kept()])
    for k in range(c.rings):
        weaker = 1-(1-FADE)*k/(c.rings-1) if c.wipe else 1
        before = w.total()
        w.ring(c.strength*weaker, c.turn+(c.flip*k%360)*c.wipe, c.m, c.wavelength, c.radius, c.thick)
        sent += w.total()-before
        note()
        for i in range(1, round(c.periods/c.step)+1):
            w.step(c.step, c.count)
            t += c.step
            if i % every == 0:
                note()
        if c.whole and c.charge:
            after.append([round(float(x), 5) for x in w.at])
    rho = w.rho()
    still = float(fa.potential((w.at_rest(rho)**2).sum(0), "share").sum())*w.h**2
    more = dict(path=[[round(float(x), 5) for x in q] for q in w.path], after=after, sent=sent, freed=w.freed) if c.whole else {}
    return dict(rows=[[float(f"{x:.6g}") for x in r] for r in rows], still=still, spent=w.spent, **more), rho


def cases():
    out = {"base": Case(), "budget": Case(step=.005, count=True), "again": Case(rings=8, periods=6.), "law/0": Case(beta=0.)}
    out |= {f"turn/{t}": Case(turn=float(t)) for t in range(0, 360, 45) if t != 90}
    out |= {f"strength/{s}": Case(strength=round(s*.8, 3)) for s in SHARES if s != .9}
    out |= {f"limit/{q}": Case(limit=q, strength=round(.9*q, 3)) for q in (.5, .6, .7)}
    out |= {f"shape/{m}": Case(m=m) for m in (0, 2, 3)}
    out |= {f"long/{q}/{t}": Case(thick=q, turn=t, radius=2.8, wavelength=.75, n=228, length=9.5, periods=6.) for q in LONG for t in (0., 90.)}
    out |= {"check/coarse": Case(n=64), "check/fine": Case(n=144), "check/step": Case(step=.01), "check/box": Case(n=120, length=5.)}
    # Light that goes round in circles, which leaves nothing by itself, meets a charge.
    hit = Case(m=0, charge=.4, periods=4.)
    out |= {"hit": hit, "hit/again": replace(hit, rings=6), "hit/turn": replace(hit, turn=0.), "hit/coarse": replace(hit, n=64), "hit/fine": replace(hit, n=144),
            "hit/far": replace(hit, n=144, length=6., radius=2.), "hit/late": replace(hit, turn=270.), "hit/step": replace(hit, step=.01), "hit/box": replace(hit, n=120, length=5.)}
    out |= {f"hit/strength/{s}": replace(hit, strength=round(s*.8, 3)) for s in SHARES if s != .9}
    out |= {f"hit/charge/{q}": replace(hit, charge=q) for q in (.2, .6)}
    # The same, with a charge that stays in one piece.
    whole = replace(hit, whole=True, rings=10)
    out |= {"whole": whole, "whole/turn": replace(whole, turn=0., rings=6), "whole/late": replace(whole, turn=270., rings=3), "whole/weak": replace(whole, strength=.24, rings=1),
            "whole/across": replace(whole, m=1, rings=3), "whole/four": replace(whole, m=2, rings=3), "whole/light": replace(whole, charge=.2, rings=6), "whole/heavy": replace(whole, charge=.6, rings=6),
            "whole/far": replace(whole, off=.9), "whole/close": replace(whole, off=.3, rings=6),
            "whole/budget": replace(whole, step=.005, rings=3, count=True)}
    out |= {f"whole/check/{k}": replace(whole, rings=3, **q) for k, q in dict(coarse=dict(n=64), fine=dict(n=144), step=dict(step=.01), box=dict(n=120, length=5.),
            long=dict(hop=.02), short=dict(hop=.005), near=dict(heed=.1), wide=dict(heed=.3)).items()}
    return out | {"wipe": Case(rings=1+WIPES, periods=4., wipe=True), "wipe/slow": Case(rings=1+WIPES, periods=6., wipe=True), "wipe/coarse": Case(n=64, rings=1+WIPES, periods=4., wipe=True),
                  "wipe/same": Case(rings=1+WIPES, periods=4., wipe=True, flip=0.)}


CHECKS = [("base", "As shown (96 × 96, steps of 0.02 T₀)"), ("check/coarse", "Grid of 64 × 64"), ("check/fine", "Grid of 144 × 144"), ("check/step", "Steps half as long"),
          ("check/box", "A bigger box, 5 λ₀ across"), ("law/0", "Lined-up pairs no harder to turn (β = 0)")]


PATHS = "far", "base", "close"        # whole charges that start 0.9, 0.6 and 0.3 from the middle


def pack(runs, left):
    """What the lab needs: [charge of each kind, how far it points along y, let go, lined up by it] for each run, and a few extras."""
    at = lambda q: [round(x, 5) for x in (*(q["rows"][-1][i] for i in (1, 2, 5, 3)), *q["rows"][-1][6:])]
    got = {k: at(q) for k, q in runs.items() if not k.startswith("whole")}
    paths = {k.removeprefix("whole").strip("/") or "base": q for k, q in runs.items() if k.startswith("whole")}
    got["strength/0.9"] = got["turn/90"] = got["base"]
    got["hit/strength/0.9"] = got["hit/charge/0.4"] = got["hit"]
    after = lambda name: runs[name]["rows"][(k := len(runs[name]["rows"])//cases()[name].rings)-1::k]       # how it stands as each ring has gone by
    # How far the charge lies to one side swings with the timing of the wave, much like a sine. Two timings a quarter turn apart then give its size.
    mean = lambda a, b: (a+b)/2
    long = [[round(2*math.sqrt(2*math.log(2))*q/.75, 2), *(round(f(*(got[f"long/{q}/{t}"][i] for t in (0., 90.))), 5) for i, f in ((2, mean), (0, mean), (1, math.hypot)))] for q in LONG]
    first = runs["budget"]["rows"][0][4]
    return dict(shares=SHARES, runs=got, long=long, checks=CHECKS, budget=dict(spent=runs["budget"]["spent"]/first, still=runs["budget"]["still"]/first),
                again=[[round(x, 5) for x in (q[1], q[2], q[3])] for q in after("again")], kept=[round(q[6], 5) for q in after("hit/again")],
                whole=dict(paths=[[k, [q[:2] for q in paths[k]["path"]]] for k in PATHS], after={k: q["after"] for k, q in paths.items()},
                           freed=paths["budget"]["freed"]/paths["budget"]["sent"]),
                wipe=[round(q[1], 5) for q in after("wipe")], wiping=dict(rings=WIPES, apart=4., last=FADE), rows=runs["base"]["rows"],
                holds=[round(x, 5) for x in (*held_by(left["base"]), can_hold(lone(ONE))[0])],
                again_held=[[round(x, 5) for x in held_by(left[f"check/{k}"], cases()[f"check/{k}"].length)] for k in ("coarse", "fine", "box")])


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that make sense."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The letting-go results are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and isinstance(data.get("runs"), dict), "a part is missing")
    need(set(data["runs"]) == {k for k in cases() if not k.startswith("whole")} | {"strength/0.9", "turn/90", "hit/strength/0.9", "hit/charge/0.4"}, "a run is missing")
    for name, q in data["runs"].items():
        need(isinstance(q, list) and len(q) == 4+name.startswith("hit") and all(map(number, q)) and q[0] >= 0 and q[2] >= 0 and 0 <= q[3] < 1, name)
        need(abs(q[1]) <= 2*q[0]+1e-4, f"{name} points further than its charge allows")
        need(q[2] > 0 or q[0] < 1e-6, f"{name} has charge though nothing let go")
    for t in range(0, 180, 45):
        a, b = data["runs"][f"turn/{t}"], data["runs"][f"turn/{t+180}"]
        need(abs(a[0]-b[0]) < 1e-3 and abs(a[1]+b[1]) < 1e-3, "turning the light upside down should swap the two kinds of charge")
    need(list(data.get("shares", [])) == list(SHARES) and [list(q) for q in data.get("checks", [])] == [list(q) for q in CHECKS], "they were made with other settings")
    need(isinstance(data.get("long"), list) and len(data["long"]) == len(LONG) and all(len(q) == 4 and all(map(number, q)) for q in data["long"]), "the long trains are missing")
    need(isinstance(data.get("holds"), list) and len(data["holds"]) == 3 and all(map(number, data["holds"])) and fa.band_top(.06) < data["holds"][0] < data["holds"][2] < 3
         and 0 < data["holds"][1] <= 1, "what the charge could hold is wrong")
    need(isinstance(data.get("again_held"), list) and len(data["again_held"]) == 3 and all(abs(q[0]-data["holds"][0]) < .002 for q in data["again_held"]), "what the charge could hold depends on the grid")
    need(isinstance(data.get("again"), list) and len(data["again"]) == 8 and all(len(q) == 3 and all(map(number, q)) for q in data["again"]), "the rings in a row are missing")
    need(isinstance(data.get("rows"), list) and len(data["rows"]) == 17 and all(len(q) == 6 and all(map(number, q)) for q in data["rows"]), "the main run is missing")
    for k, n in (("kept", 6), ("wipe", 1+WIPES)):
        need(isinstance(data.get(k), list) and len(data[k]) == n and all(number(x) and 0 < x < 1 for x in data[k]), f"the rings of {k} are missing")
    need(max(data["wipe"][-1], data["runs"]["wipe/slow"][0], data["runs"]["wipe/coarse"][0]) < data["wipe"][0]/2, "wiping doesn't take the charge away")
    need(data["runs"]["wipe/same"][0] > data["wipe"][0], "fading rings that aren't turned over should leave the charge")
    need(data["runs"]["hit/far"][4] < .55, "the ring from further out should break the charge up too")
    need(all(abs(data["runs"][f"hit/{k}"][4]-data["runs"]["hit"][4]) < .02 for k in ("coarse", "fine", "step", "box")), "how far a charge is broken up depends on the grid")
    w = data.get("whole")
    need(isinstance(w, dict) and isinstance(w.get("after"), dict) and isinstance(w.get("paths"), list) and [q[0] for q in w["paths"]] == list(PATHS), "the paths of whole charges are missing")
    spots = lambda q: isinstance(q, list) and q and all(isinstance(p, list) and len(p) == 2 and all(map(number, p)) for p in q)
    for name, c in cases().items():
        if name.startswith("whole"):
            need(spots(q := w["after"].get(name[6:] or "base")) and len(q) == c.rings, f"{name} is missing")
    from_middle = lambda name, k=-1: math.hypot(*w["after"][name][k])
    for name, path in w["paths"]:
        need(spots(path) and math.dist(path[-1], w["after"][name][-1]) < 1e-4 and all(math.dist(p, q) < 1.01*HOP for p, q in zip(path, path[1:])), f"the path {name} has a gap")
    need(from_middle("base") < .1 and from_middle("close") < .1, "light that goes round in circles should bring a whole charge to its middle")
    need(all(math.dist(w["after"][f"check/{k}"][2], w["after"]["base"][2]) < .02 for k in ("coarse", "fine", "step", "long", "short")), "the path of a whole charge depends on the grid")
    need(w["after"]["weak"] == [[0, -NEAR]], "weak light should leave a whole charge where it was")
    need(number(w.get("freed")) and 0 < w["freed"] < 1, "the hops should free energy")
    need(data.get("wiping") == dict(rings=WIPES, apart=4., last=FADE), "the wiping was made with other settings")
    b = data.get("budget")
    need(isinstance(b, dict) and all(number(b.get(k)) and 0 < b[k] < 1 for k in ("spent", "still")) and b["spent"]+b["still"] < 1, "the energies don't add up")


def lone(align, n=64, length=4.):
    w = LetGo(n=n, length=length)
    return w.settled(w.charge(0, 0, align))


def held_by(rho, length=4.):
    """What `can_hold` says of the still field of this charge."""
    return can_hold(LetGo(n=len(rho), length=length).at_rest(rho.astype(float)), length)


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    new = {k: v for k, v in asdict(c).items() if k not in ("charge", "off", "wipe", "flip", "whole", "hop", "heed") or v != getattr(Case, k) or c.whole and k in ("hop", "heed")}
    new |= {} if c.m else {"even field": 0}
    key = hashlib.sha1(json.dumps([SOLVER, new], sort_keys=True).encode()).hexdigest()[:12]
    path = fr.CACHE/f"letgo_{key}.npz"
    if not path.exists():
        try:
            got, rho = run(c)
        except FloatingPointError as e:
            got, rho = dict(broke=str(e)), np.zeros((1, 1))
        np.savez(path, got=json.dumps(got), rho=rho.astype("f4"))
    d = np.load(path)
    return name, json.loads(str(d["got"])), d["rho"]


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a = a.parse_args()
    jobs, runs = [(k, c) for k, c in cases().items() if k.startswith(a.only)], {}
    left = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, got, rho in pool.map(one, jobs):
            runs[name], left[name] = got, rho
            print(name, got.get("broke") or [round(q, 4) for q in got["rows"][-1]], flush=True)
    if not a.only:
        data = pack(runs, left)
        check(data)
        OUT.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")


if __name__ == "__main__":
    main()
