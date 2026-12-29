"""Let two of them meet: a plus and a minus, or two alike. Do they do what real electrons do?"""
from __future__ import annotations

import base64
import contextlib
import io
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from . import gpu_both
from .both import COMPTON, F, HBAR, HOLD, Space, Thing, cross, cut, seen, square, tidy, times, turn, undo

OUT = Path(__file__).with_name("output")/"meet.json"
TAU = 2*math.pi


def least(a, b):
    """The least turn that takes one way into another"""
    c = torch.cat([(1+(a*b).sum(0))[None], cross(a, b)])
    return c/torch.sqrt(square(c))


UP = torch.tensor([.0123, .0317, 1.], dtype=F)
UP = UP/torch.sqrt(square(UP))                                 # not quite upright, so that no place is just above another
OVER = torch.tensor([0., float(UP[2]), 0., -float(UP[0])], dtype=F)
OVER = OVER/torch.sqrt(square(OVER))                           # half a turn that takes up to down


def wide(q, f):
    """The same q at every place of f"""
    return q.reshape(-1, *[1]*(f.dim()-1)).expand(len(q), *f.shape[1:])


def raised(p):
    """The turn that makes each pair point up"""
    return least(p/torch.sqrt(square(p)).clamp(1e-12), wide(UP, p))


def about(angle):
    """A turn about up, by twice the angle"""
    return torch.cat([torch.cos(angle)[None], torch.sin(angle)*UP[:, None, None, None]])


def smooth(u, much, tol=1e-9):
    """The wheels of the other one turn about up. How far should this one be turned about up, at each place, so that it notices them as little as it can? `much` says where there is anything to notice. (Conjugate gradients.)"""
    way = [torch.atan2((q[1:]*UP[:, None, None, None]).sum(0), q[0]) for q in u]
    much = much/much.max()+1e-9
    edge = [(cut(much[None], a, 3)[0]+cut(much[None], a, 3, 1)[0])/2 for a in range(3)]

    def gather(f):
        out = torch.zeros_like(much)
        for a in range(3):
            cut(out, a, 3).add_(edge[a]*f[a])
            cut(out, a, 3, 1).sub_(edge[a]*f[a])
        return out
    size = torch.zeros_like(much)
    for a in range(3):
        cut(size, a, 3).add_(edge[a])
        cut(size, a, 3, 1).add_(edge[a])
    left = gather(way)
    goal = tol*sum((q*q*w).sum() for q, w in zip(way, edge))
    context = gpu_both.card()
    if context and context.has_fp64:
        return gpu_both.laplace(context, left, size, float(goal), 4000, edge=edge)
    x, z = torch.zeros_like(much), left/size
    d, old = z.clone(), (left*z).sum()
    for _ in range(4000):
        if old <= goal:
            break
        q = gather([cut(d, a, 3)-cut(d, a, 3, 1) for a in range(3)])
        k = old/(d*q).sum()
        x, left = x+k*d, left-k*q
        z = left/size
        new = (left*z).sum()
        d, old = z+new/old*d, new
    return x


class Two(Space):
    """Two on one grid of `size`, `apart` along x from each other. Each is a dict: `q` is 1 for a plus and -1 for a minus. `turns` is which way its pairs turn (1 or -1), `round` how far it has been turned round its own upright axis to begin with (in whole turns of a pair), and `over` turns it upside down.
    We write each so that all pairs point up. Then, away from the other one, the wheels turn about up only, and what the two do simply adds up. Each is first turned about up in such a way that it notices the other's wheels as little as it can: otherwise they would begin with a jolt."""
    def __init__(self, look, size, m, h, hold, ones, apart, magnet=0., off=0.):
        self.m, self.h, self.hold, self.time, self.charge, self.slid = m, h, hold, 0., True, [0, 0, 0]
        self.magnet, self.offs = magnet, off
        self.lay(size)
        self.ones = [dict(q=1, turns=1, round=0., over=False) | one for one in ones]
        for i, one in enumerate(self.ones):
            one["x"], one["v"] = torch.tensor([(i-.5)*apart, 0., 0.], dtype=F), torch.zeros(3, dtype=F)
        parts = [self.stand(look, one) for one in self.ones]
        far = torch.stack([torch.sqrt(square(self.x-one["x"][:, None, None, None])) for one in self.ones])
        near = far.argmin(0)
        long = torch.stack([torch.sqrt(square(p)) for p, *_ in parts])
        self.p = wide(UP, self.x)*long.prod(0)
        w, s, v, u, e = [], [], [], [], []
        for i, (p, *q) in enumerate(parts):
            g = about(smooth(parts[1-i][4], square(q[1])+self.m**2*(1-long[i]**2).clamp(0)*(far[i] < apart/2)))
            w.append(turn(g, q[0]))
            s.append(times(g, q[1]))
            v.append(times(g, q[2]))
            u.append([times(times(cut(g, a, 3, 1-i), q[3][a]), undo(cut(g, a, 3, 1-i))) for a in range(3)])
            e.append([turn(cut(g, a, 3), q[4][a]) for a in range(3)])
        self.w, self.s, self.v = sum(w), sum(s), sum(v)
        self.u = [times(b, a) for a, b in zip(*u)]
        self.e = [a+b for a, b in zip(*e)]
        self.mend()
        self.edge = torch.nonzero(self.rim.flatten() > 0)[:, 0]
        self._edge_x = self.x.reshape(3, -1)[:, self.edge].contiguous()
        card = gpu_both.card()
        self.card = card and self.on_card(card, tuple(size))
        self._on_card = False
        self._card_loaded = False
        self.last, self.looks, self.share = None, 0, 1.
        self.beyond()

    on_card = gpu_both.Steps

    def misfit(self):
        """Magnetic field lines may only begin and end where there is turning. By how much do they not, at each place? It stays as it is as time goes on, so what is there at the start would act like a thing of its own, nailed to the grid."""
        f = self.m**2*cross(self.p, self.w)+.5*times(self.v, undo(self.s))[1:]
        for a in range(3):
            cut(f, a, 3).add_(self.e[a])
            cut(f, a, 3, 1).sub_(turn(undo(self.u[a]), self.e[a]))
        return f*(self.rim == 0)

    def mend(self, tol=1e-12):
        """Make them fit, with as little change as can be (conjugate gradients)"""
        pp, ss, back, left = self.m**2*square(self.p), .25*square(self.s), [undo(u) for u in self.u], self.misfit()

        def steps(f):
            return [cut(f, a, 3)-turn(self.u[a], cut(f, a, 3, 1)) for a in range(3)]

        def rule(f):
            out = (pp+ss)*f-self.m**2*(self.p*f).sum(0)*self.p
            for a, d in enumerate(steps(f)):
                cut(out, a, 3).add_(d)
                cut(out, a, 3, 1).sub_(turn(back[a], d))
            return out
        size = .7*pp+ss+6
        context = gpu_both.card()
        if context and context.has_fp64:
            x = gpu_both.mend(context, self, pp+ss, size, left, tol)
        else:
            x = torch.zeros_like(left)
            z = left/size
            d, old = z.clone(), (left*z).sum()
            goal = tol*old
            for _ in range(1000):
                if old <= goal:
                    break
                q = rule(d)
                k = old/(d*q).sum()
                x, left = x+k*d, left-k*q
                z = left/size
                new = (left*z).sum()
                d, old = z+new/old*d, new
        self.e = [e-d for e, d in zip(self.e, steps(x))]
        self.w, self.v = self.w-cross(x, self.p), self.v-.5*times(torch.cat([0*x[:1], x]), self.s)

    def stand(self, look, one):
        """One of them by itself on this grid"""
        side = float(one["x"][0])
        p, w, s, v, u, e = self.read_off(look, side)
        flip = torch.tensor([0., 1., 0., 0.], dtype=F)[:, None, None, None]
        g = raised(p) if one["q"] > 0 else times(wide(OVER, p), raised(p))
        half = math.pi*one["round"]
        right = torch.tensor([math.cos(half), 0., 0., math.sin(half)], dtype=F)[:, None, None, None].expand_as(s)
        if one["turns"] < 0:
            right = times(right, flip.expand_as(s))
        p, w = one["q"]*turn(g, p), one["q"]*turn(g, w)
        s, v = times(times(g, s), right), times(times(g, v), right)
        for a in range(3):
            here = cut(g, a, 3)
            u[a] = times(times(here, u[a]), undo(cut(g, a, 3, 1)))
            e[a] = turn(here, e[a])
        if one["over"]:                                      # half a turn about x: what was at (y, z) is now at (-y, -z)
            p, w, s, v = (f.flip(2, 3) for f in (p, w, s, v))
            u, e = [f.flip(2, 3) for f in u], [f.flip(2, 3) for f in e]
            for a in (1, 2):                                 # and these edges now run the other way
                u[a] = undo(u[a])
                e[a] = -turn(u[a], e[a])
        return p, w, s, v, u, e

    def sources(self):
        """Where their fields seem to come from, for someone far away. Once a plus and a minus have gone into each other, not all of their charge is left (`share`)."""
        return [(one["q"]*self.share, one["x"]+torch.tensor([0., 0., -self.offs if one["over"] else self.offs], dtype=F)) for one in self.ones] if self.share else []

    def beyond(self):
        super().beyond()
        if not hasattr(self, "edge"):
            return
        x = getattr(self, "_edge_x", None)
        if x is None:
            x = self.x.reshape(3, -1)[:, self.edge]
        self.wind = [torch.zeros_like(x[0]) for _ in range(3)]
        for one, (much, from_) in zip(self.ones, self.sources()):
            v = one["v"]
            magnet = torch.tensor([0., 0., much*(-1 if one["over"] else 1)*self.magnet], dtype=F)
            for a in range(3):
                q = x-one["x"][:, None]
                q[a] += .5
                d = q-(from_-one["x"])[:, None]
                near = torch.sqrt(square(q)+.25)
                self.wind[a] += -much*cross(v[:, None].expand_as(d), d)[a]/torch.sqrt(square(d)+.25)**3-(3*(magnet@q)*q[a]/near**2-magnet[a])/near**3/4/math.pi

    def calm(self, dt):
        """Near the walls the wheels are led to turn as they would in open space, so that waves get out"""
        n = self.p.reshape(3, -1)[:, self.edge]
        n = n/torch.sqrt(square(n)).clamp(1e-9)
        k = .5*dt*self.rim.flatten()[self.edge]
        for a in range(3):
            full = torch.nn.functional.pad(self.e[a], [0, 0]*(2-a)+[0, 1])
            f = full.reshape(3, -1)
            f[:, self.edge] = (f[:, self.edge]+k*self.wind[a]*n)/(1+k)
            self.e[a] = cut(full, a, 3).clone()

    # --- Where they are -------------------------------------------------------------------------
    def sides(self):
        """The two halves of the grid, left and right of the middle between them"""
        q = self.apart_weight()
        mid = float((self.x[0]*q).sum()/q.sum().clamp(1e-12))
        return [self.x[0] < mid, self.x[0] >= mid]

    def apart_weight(self):
        """How much the pairs disagree at each place"""
        q = (1-square(self.p)).clamp(0)**2
        return q*(q > 1e-3)

    def middle(self):
        """The middle of all that is there, or that of the grid once hardly anything is"""
        q = self.apart_weight()
        return (self.x*q).sum((1, 2, 3))/q.sum() if float(q.sum()) > 1 else torch.zeros(3, dtype=F)

    def places(self):
        """Where each of them is now, from where the pairs agree least on its side. If hardly anything is left there, where it was last."""
        q, out = self.apart_weight(), []
        for one, side in zip(self.ones, self.sides()):
            k = q*side
            out.append((self.x*k).sum((1, 2, 3))/k.sum() if float(k.sum()) >= 1 else one["x"])
        return out

    def follow(self):
        """See where they are now, and move the grid along if both of them have gone off"""
        was = list(self.slid)
        super().follow()
        moved = torch.tensor([b-a for a, b in zip(was, self.slid)], dtype=F)
        gap = self.time-(self.time if self.last is None else self.last)
        for one in self.ones:
            one["x"] = one["x"]-moved
        for one, new in zip(self.ones, self.places()):
            if new is one["x"]:
                continue
            if gap:
                one["v"] = (one["v"]+min(1., gap*self.m/4)*((new-one["x"])/gap-one["v"])).clamp(-.9, .9)
            one["x"] = new
        self.last = self.time
        if self.ones[0]["q"] != self.ones[1]["q"] and self.looks % 2 == 0 and self.share:
            # Where the waves are strong, pairs point anyhow, and there are many charges next to each other that cancel. So we count what is left on each side, and take the mean over a while.
            q, x = self.charges()
            left = float(((x[0] < float(self.middle()[0]))*q).sum())*self.ones[0]["q"]
            self.share += min(1., gap*self.m/4)*(max(0., min(1., left))-self.share)
            if self.share < .05:                             # they are gone for good
                self.share = 0.
        self.looks += 1

    def charges(self):
        """Every cube with a charge in it, and how much. It is always a whole number. As in hedgehog_world.js."""
        n = self.p/torch.sqrt(square(self.p)).clamp(1e-9)
        up = n[2] >= 0
        z = torch.sqrt((1+n[2].abs())/2)
        x, y, o = n[0]/2/z, n[1]/2/z, torch.zeros_like(z)
        spinor = torch.stack([torch.where(up, z, x), torch.where(up, o, -y), torch.where(up, x, z), torch.where(up, y, o)])
        angle = []
        for a in range(3):
            (U, A, B, C), (p, q, r, s), (a0, b0, c0, d0) = undo(self.u[a]), cut(spinor, a, 3, 1), cut(spinor, a, 3)
            xr, xi, yr, yi = U*p-C*q+B*r-A*s, U*q+C*p+A*r+B*s, U*r-B*p-A*q+C*s, U*s+A*p-B*q-C*r
            angle.append(torch.atan2(a0*xi-b0*xr+c0*yi-d0*yr, a0*xr+b0*xi+c0*yr+d0*yi))
        total = 0.
        for c in range(3):
            a, b = (c+1) % 3, (c+2) % 3
            v = cut(angle[a], b, 3)+cut(angle[b], a, 3, 1)-cut(angle[a], b, 3, 1)-cut(angle[b], a, 3)
            v = v-TAU*torch.round(v/TAU)
            total = total+cut(v, c, 3, 1)-cut(v, c, 3)
        total = torch.round(total/TAU)*(self.rim[:-1, :-1, :-1] < .1)
        some = torch.nonzero(total)
        return total[tuple(some.T)], self.x[(slice(None), *some.T)]+.5

    @contextlib.contextmanager
    def resident(self, save=True):
        """Keep state on the graphics card across blocks, reading only small summaries."""
        if not (self.card and getattr(self.card, "context", None) and self.card.context.has_fp64):
            yield
            return
        self._on_card = True
        self._card_loaded = False
        try:
            yield
        finally:
            loaded = self._card_loaded
            self._on_card = False
            self._card_loaded = False
            if save and loaded:
                self.card.save(self)

    def _follow_on_card(self):
        if self.ones[0]["q"] != self.ones[1]["q"]:
            # Opposite charges cancel in total spin: match CPU reduction order for places/middle,
            # while still counting exact integer charges on the card (no u readback).
            self.p = self.card.read("p")
            q = self.apart_weight()
            q_sum = float(q.sum())
            middle = (self.x*q).sum((1, 2, 3))/q.sum() if q_sum > 1 else torch.zeros(3, dtype=F)
            if float(middle.abs().max()) >= .7:
                self.card.save(self)
                self._on_card = False
                self._card_loaded = False
                try:
                    self.follow()
                finally:
                    self.card.load(self)
                    self._on_card = True
                    self._card_loaded = True
                return
            gap = self.time-(self.time if self.last is None else self.last)
            mid = float((self.x[0]*q).sum()/q.sum().clamp(1e-12))
            for one, side in zip(self.ones, (self.x[0] < mid, self.x[0] >= mid)):
                k = q*side
                if float(k.sum()) < 1:
                    continue
                new = (self.x*k).sum((1, 2, 3))/k.sum()
                if gap:
                    one["v"] = (one["v"]+min(1., gap*self.m/4)*((new-one["x"])/gap-one["v"])).clamp(-.9, .9)
                one["x"] = new
            self.last = self.time
            if self.looks % 2 == 0 and self.share:
                left = self.card.charges_left(float(middle[0]))*self.ones[0]["q"]
                self.share += min(1., gap*self.m/4)*(max(0., min(1., left))-self.share)
                if self.share < .05:
                    self.share = 0.
            self.looks += 1
            return
        _, mid_x, middle = self.card.track_middle()
        if float(middle.abs().max()) >= .7:
            self.card.save(self)
            self._on_card = False
            self._card_loaded = False
            try:
                self.follow()
            finally:
                self.card.load(self)
                self._on_card = True
                self._card_loaded = True
            return
        gap = self.time-(self.time if self.last is None else self.last)
        places, _, _ = self.card.sides_stats(self, mid_x, need_sv=False)
        for one, new in zip(self.ones, places):
            if new is one["x"]:
                continue
            if gap:
                one["v"] = (one["v"]+min(1., gap*self.m/4)*((new-one["x"])/gap-one["v"])).clamp(-.9, .9)
            one["x"] = new
        self.last = self.time
        self.looks += 1

    def go(self, time, dt=.25, open=True):
        if not (self.card and open):
            return super().go(time, dt, open)
        if not self._on_card and getattr(self.card, "context", None) and self.card.context.has_fp64:
            with self.resident(save=True):
                return self.go(time, dt, open)
        left = round(time/dt)
        if self._on_card:
            unlike = self.ones[0]["q"] != self.ones[1]["q"]
            while left:
                if not self._card_loaded:
                    # First follow uses original unrounded float64 fields, matching legacy go().
                    self.follow()
                    self.card.load(self)
                    self._card_loaded = True
                else:
                    self._follow_on_card()
                if unlike:
                    self.beyond()
                    self.card.walls(self)
                else:
                    self.card.walls_two(self)
                step = min(left, 8)
                self.card.go(step, dt, finish=False)
                self.time += step*dt
                left -= step
            return self
        self.card.load(self)
        while left:
            if float(self.middle().abs().max()) >= .7:       # only then does the grid have to move
                self.card.save(self)
                self.follow()
                self.card.load(self)
            else:
                self.follow()
            self.beyond()
            self.card.walls(self)
            self.card.go(min(left, 8), dt)
            self.p = self.card.read("p")
            if self.looks % 2 == 0:
                self.u = self.card.read("u")
            self.time += min(left, 8)*dt
            left -= min(left, 8)
        self.card.save(self)
        return self

# --- The runs ------------------------------------------------------------------------------------
# Everything is in units of 1/m and m, and with an electron's charge and weight 1/m is about 0.4 pm.
BOX, WIDE, SHOWN = (52, 40, 40), (68, 40, 40), (40, 28)          # the walls stay well away from them, and the films show the middle
RUNS = {
    # What the second one is like next to the first (a plus whose pairs turn one way), how far apart they begin, how big the grid is, how long it goes on, and m, which is how fine the grid is
    "vanish": (dict(q=-1, turns=-1), 15, BOX, 250, .4),
    "alike": (dict(), 15, BOX, 250, .4),
    "stay": (dict(q=-1), 15, BOX, 250, .4),
    "alike/turns": (dict(turns=-1), 15, BOX, 250, .4),
    "alike/round": (dict(round=1.), 15, BOX, 250, .4),
    "alike/over": (dict(over=True), 15, BOX, 250, .4),
    "alike/coarse": (dict(), 15, BOX, 250, .5),
    "far/alike": (dict(), 28, WIDE, 300, .5),
    "far/vanish": (dict(q=-1, turns=-1), 28, WIDE, 300, .5),
} | {f"near/{apart}": (dict(), apart, BOX, 100, .5) for apart in range(18, 25)} | {"near/vanish": (dict(q=-1, turns=-1), 20, BOX, 100, .5)}
FILMS, FRAMES, OTHERS = ("vanish", "alike", "stay"), .8, 4.8   # we look that often
WHAT = "time energy count x0 y0 z0 x1 y1 z1 wave0 wave1 share grid_x grid_y".split()
AT = {k: i for i, k in enumerate(WHAT)}
MOST = .03                                                     # as strong a field as the films can show, in 1/step² (as in the live picture)


def ready(box, m):
    """One with an electron's charge and spin, at rest and settled, on a round grid that reaches from there to the far corners of the box, for all runs in such a box and on such a grid"""
    apart, (wide, deep, _) = max(q[1] for q in RUNS.values() if (q[2], q[4]) == (box, m)), box
    t = Thing(math.ceil(math.hypot((wide+apart)/2, deep/2)/m)+6, m, m, HOLD*m).mix(1, 6).settle(HBAR/2, tol=2e-5).centred(tol=2e-5)
    return t.report() | dict(poles=poles(t)), seen(t)


def poles(t):
    """How the electric field of a lopsided one differs from that of a point, far from its middle: how far off it seems to be, and how much it is drawn out along that line (in 1/m and 1/m²)"""
    z = t.z-t.height()
    far = torch.sqrt(t.r**2+z*z)
    c, ring = z/far, (far > .35*t.n) & (far < .8*t.n)
    side, through = 1-c*c, (t.H*t.p).sum(0)/torch.sqrt(square(t.p)).clamp(1e-9)-c
    shape = torch.stack([(side*f)[ring] for f in (-1/far, -1.5*c/far**2, (1-5*c*c)/2/far**3, (far/t.n)**2, c*(far/t.n)**3)], 1)
    return [float(v)*t.m**(k+1) for k, v in enumerate(torch.linalg.lstsq(shape, through[ring][:, None]).solution[:2])]


def coulomb(apart, off, long):
    """How much harder than two points two of them push each other, side by side and both off the same way (`poles`), by Coulomb's law"""
    return 1+3*(off**2-long)/apart**2


def seen_size(m):
    return [2*round(b/m/2) for b in SHOWN]


def _encode_shot(much, count, field, full, rate):
    show = lambda f: base64.b64encode(torch.floor(255.99*f.clamp(0, 1)).T.numpy().astype("u1").tobytes()).decode()
    root = lambda f: .5+.5*torch.sign(f)*torch.sqrt(f.abs())
    return [show(torch.sqrt(much/full)), show(root(count/full/rate)), show(root(field/MOST))]


def shot(s, full):
    """What the plane is like in which the two stand, seen from above, in 8 bits: how much of the waves there is (the root of its share of `full`), how much of it turns one way or the other, and the magnetic field that goes up or down through the plane"""
    sz = seen_size(s.m)
    if getattr(s, "_card_loaded", False):
        if s.card.can_shot(sz):
            much, count, field = s.card.shot_slice(sz)
            return _encode_shot(much, count, field, full, s.rate)
        s.card.save(s)
    k, (nx, ny) = s.x.shape[3]//2, sz
    a, b = (s.x.shape[1]-nx)//2, (s.x.shape[2]-ny)//2
    at = slice(a, a+nx), slice(b, b+ny)
    p, e = s.p[:, *at, k], (s.e[2][:, *at, k]+s.e[2][:, *at, k-1])/2
    much, count = square(s.s[:, *at, k]), times(undo(s.s[:, *at, k]), s.v[:, *at, k])[3]
    field = (e*p).sum(0)/torch.sqrt(square(p)).clamp(.05)
    return _encode_shot(much, count, field, full, s.rate)


def ride(name, look):
    """One of the runs: how each was at rest, all that we looked at, and the film of it"""
    torch.set_num_threads(int(os.environ.get("MEET_THREADS", 2)))
    (one, apart, box, long, m), (r, look), begun = RUNS[name], look, time.time()
    s = Two(look, [2*round(b/m/2) for b in box], m, m, HOLD*m, [dict(), one], round(apart/m), magnet=r["magnet"]/m, off=r["off"]/m)
    dt, rows, film, full = min(.25, .75/HOLD/m), [], [], float(square(s.s).max())
    s.rate, tick = r["rate"]*m/2, max(1, round((FRAMES if name in FILMS else OTHERS)/m/dt/8))*8*dt

    def record():
        slid = torch.tensor(s.slid, dtype=F)
        if s._card_loaded:
            e, cnt, pl, waves, _, _ = s.card.measure_row(s)
            rows.append([s.time*m, e/m, cnt/2, *(m*v for x in pl for v in (x+slid).tolist()), *waves, s.share, *(m*slid[:2]).tolist()])
        else:
            ss = square(s.s)
            rows.append([s.time*m, s.energy()/m, s.spin()[2], *(m*v for x in s.places() for v in (x+slid).tolist()), *(float((ss*side).sum()) for side in s.sides()), s.share, *(m*slid[:2]).tolist()])
        if name in FILMS:
            film.append(shot(s, full))
        if len(rows) % (30 if name in FILMS else 5) == 1:
            print(f"{time.time()-begun:6.0f} s {name}", [round(q, 3) for q in rows[-1]], flush=True)

    with s.resident(save=False):
        while True:
            record()
            if s.time*m >= long-1e-6:
                break
            s.go(tick, dt)
    return dict(start={k: r[k] for k in ("energy", "rate", "wide", "off", "size", "poles")}, size=seen_size(m), rows=rows, film=film)


def run(raw):
    """All of the runs, one after another. Each is written to the file `raw` once it has ended, so that one can stop and go on."""
    done, looks = json.loads(raw.read_text()) if raw.exists() else {}, {}
    for name, (_, _, box, _, m) in RUNS.items():
        if name in done:
            continue
        key = box, m
        if key not in looks:
            looks[key] = ready(box, m)
        done[name] = ride(name, looks[key])
        raw.write_text(json.dumps(done))
    return done

# --- For the browser -------------------------------------------------------------------------------
COLS = 16


def sheets(film, size, fine=(45, 45, 45)):
    """All the pictures of a film side by side, as three big ones (WebP): for each of the three things that `shot` gives, and how `fine` each has to be"""
    from PIL import Image
    (nx, ny), rows, out = size, -(-len(film)//COLS), []
    for k in range(3):
        big = np.full((rows*ny, COLS*nx), 0 if k == 0 else 127, "u1")
        for i, q in enumerate(film):
            y, x = i//COLS*ny, i % COLS*nx
            big[y:y+ny, x:x+nx] = np.frombuffer(base64.b64decode(q[k]), "u1").reshape(ny, nx)
        file = io.BytesIO()
        Image.fromarray(big).save(file, "WEBP", quality=fine[k], method=6)
        out.append(base64.b64encode(file.getvalue()).decode())
    return out


def gaps(rows):
    """Over time, how far apart the two are"""
    q = np.array(rows)
    return q[:, AT["time"]], np.sqrt(sum((q[:, AT[a+"1"]]-q[:, AT[a+"0"]])**2 for a in "xyz"))


def says(run, way):
    """How far apart they should be at the end by Coulomb's law, if they push (`way` 1) or pull (-1) each other and begin at rest. Each weighs what its energy says."""
    t, d = gaps(run["rows"])
    apart, fast, step = d[0], 0., .5
    for _ in range(round(t[-1]/step)):
        fast += step*way*8*math.pi/run["start"]["energy"]/apart**2*coulomb(apart, *run["start"]["poles"])
        apart += step*fast
    return float(apart-d[0]), float(d[-1]-d[0])


def pack(raw):
    """What the lab and the page need"""
    out = dict(set=dict(compton=COMPTON, spin=HBAR/2, rows=WHAT), runs={}, films={})
    for name, (one, apart, _, _, m) in RUNS.items():
        r = raw[name]
        every = max(1, round(4.8/(r["rows"][1][0]-r["rows"][0][0])))
        out["runs"][name] = dict(one=one, apart=apart, m=m, start=r["start"], rows=r["rows"][::every])
        if name in FILMS:
            out["films"][name] = dict(size=r["size"], m=m, count=len(r["film"]), cols=COLS, step=r["rows"][1][0], sheets=sheets(r["film"], r["size"]))
    return tidy(out)


def check(data):
    """Raise ValueError unless every number and picture the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for two that meet are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for two that meet are damaged: {why}")

    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and set(data) == {"set", "runs", "films"}, "something is missing")
    need(data["set"] == tidy(dict(compton=COMPTON, spin=HBAR/2, rows=WHAT)), "they were made in another world")
    need(set(data["runs"]) == set(RUNS) and set(data["films"]) == set(FILMS), "a run is missing")
    for name, r in data["runs"].items():
        one, apart, _, long, m = RUNS[name]
        need([r["one"], r["apart"], r["m"]] == tidy([one, apart, m]), "a run was made with other numbers")
        rows = r["rows"]
        need(all(number(r["start"][k]) for k in ("energy", "rate", "wide", "off", "size")) and all(len(q) == len(WHAT) and all(number(v) for v in q) for q in rows), "part of a run is missing")
        need(abs(rows[-1][0]-long) < 5 and all(b[0] > a[0] for a, b in zip(rows, rows[1:])), "a run stops too soon")
    left = {k: r["rows"][-1][AT["energy"]]/r["rows"][0][AT["energy"]] for k, r in data["runs"].items()}
    count = {k: r["rows"][-1][AT["count"]]/HBAR for k, r in data["runs"].items()}
    need(left["vanish"] < .15 and abs(count["vanish"]) < .02, "a plus and a minus should wipe each other out")
    need(left["stay"] > .4 and count["stay"] > .4, "if their counts add up, a lump should stay")
    for k in ("alike", "alike/round", "alike/over", "alike/coarse"):
        need(left[k] > .6, "two alike should melt into one that stays")
    for k, way in (("far/alike", 1), ("far/vanish", -1)):
        r = data["runs"][k]
        need(len(r["start"]["poles"]) == 2 and all(number(v) for v in r["start"]["poles"]), "how lopsided one is, is missing")
        should, did = says(r, way)
        need(.85 < did/should < 1.15, "from far off they should push and pull as Coulomb's law says")
    near = {RUNS[k][1]: gaps(r["rows"])[1] for k, r in data["runs"].items() if k.startswith("near/") and k != "near/vanish"}
    need(near[18][-1] < near[18][0] and near[24][-1] > near[24][0], "two alike should pull each other in from near by, and push from further off")
    for name, q in data["films"].items():
        need(q["size"] == seen_size(q["m"]) and q["cols"] == COLS and q["count"] > 200 and number(q["step"]) and len(q["sheets"]) == 3, "part of a film is missing")
        for text in q["sheets"]:
            try:
                file = base64.b64decode(text, validate=True)
            except ValueError as error:
                raise ValueError(f"The results for two that meet are damaged: a film can't be read ({error!r})") from error
            need(file[:4] == b"RIFF" and file[8:12] == b"WEBP" and int.from_bytes(file[4:8], "little")+8 == len(file), "a film can't be read")


if __name__ == "__main__":
    kept = pack(run(Path(os.environ.get("MEET_RAW", OUT.with_name("meet_raw.json")))))
    for k, r in kept["runs"].items():
        print(k, r["start"], *r["rows"][::6], sep="\n  ")
    check(kept)
    OUT.write_text(json.dumps(kept, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
