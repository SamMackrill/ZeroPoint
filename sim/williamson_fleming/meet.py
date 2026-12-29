"""Let two of them meet: a plus and a minus, or two alike. Do they do what real electrons do?"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from . import gpu_both
from .both import F, HBAR, HOLD, Space, Thing, cross, cut, seen, square, times, turn, undo

OUT = Path(__file__).with_name("output")/"meet.json"
TAU = 2*math.pi


def least(a, b):
    """The least turn that takes one way into another"""
    c = torch.cat([(1+(a*b).sum(0))[None], cross(a, b)])
    return c/torch.sqrt(square(c))


UP = torch.tensor([.0123, .0317, 1.], dtype=F)
UP = UP/torch.sqrt(square(UP))                                 # not quite upright, so that no place is just above another


def raised(d):
    """The turn that makes a pair at d from the middle of a plus point up, when it pointed straight away from there"""
    up = UP.reshape(3, *[1]*(d.dim()-1)).expand_as(d)
    to = torch.tensor([0., 0., 1.], dtype=F).reshape(3, *[1]*(d.dim()-1)).expand_as(d)
    return times(least(up, to), least(d/torch.sqrt(square(d)), up))


class Two(Space):
    """Two on one grid of `size`, `apart` along x from each other. Each is a dict: `q` is 1 for a plus and -1 for a minus. `turns` is which way its pairs turn (1 or -1), `round` how far it has been turned round its own upright axis to begin with (in whole turns of a pair), and `over` turns it upside down.
    We write each so that far away all pairs point up. Then the turns of the wheels simply add up."""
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
        self.p = torch.where(near == 0, parts[0][0]/long[0].clamp(1e-12), parts[1][0]/long[1].clamp(1e-12))*long.prod(0)
        self.w, self.s, self.v = (sum(q[i] for q in parts) for i in (1, 2, 3))
        self.u = [times(b, a) for a, b in zip(*(q[4] for q in parts))]
        self.e = [a+b for a, b in zip(*(q[5] for q in parts))]
        self.edge = torch.nonzero(self.rim.flatten() > 0)[:, 0]
        card = gpu_both.card()
        self.card = card and gpu_both.Steps(card, tuple(size))
        self.last, self.looks = None, 0
        self.there = self.charges()
        self.beyond()

    def stand(self, look, one):
        """One of them by itself on this grid"""
        side = float(one["x"][0])
        p, w, s, v, u, e = self.read_off(look, side)
        d = self.x-torch.tensor([side, 0., 0.], dtype=F)[:, None, None, None]
        flip = torch.tensor([0., 1., 0., 0.], dtype=F)[:, None, None, None]

        def give(d):
            return raised(d) if one["q"] > 0 else times(flip.expand(4, *d.shape[1:]), raised(d))
        g = give(d)
        half = math.pi*one["round"]
        right = torch.tensor([math.cos(half), 0., 0., math.sin(half)], dtype=F)[:, None, None, None].expand_as(s)
        if one["turns"] < 0:
            right = times(right, flip.expand_as(s))
        p, w = one["q"]*turn(g, p), one["q"]*turn(g, w)
        s, v = times(times(g, s), right), times(times(g, v), right)
        for a in range(3):
            step = torch.zeros(3, 1, 1, 1, dtype=F)
            step[a] = 1
            here = cut(g, a, 3)
            u[a] = times(times(here, u[a]), undo(give(cut(d, a, 3)+step)))
            e[a] = turn(here, e[a])
        if one["over"]:                                      # half a turn about x: what was at (y, z) is now at (-y, -z)
            p, w, s, v = (f.flip(2, 3) for f in (p, w, s, v))
            u, e = [f.flip(2, 3) for f in u], [f.flip(2, 3) for f in e]
            for a in (1, 2):                                 # and these edges now run the other way
                u[a] = undo(u[a])
                e[a] = -turn(u[a], e[a])
        return p, w, s, v, u, e

    def sources(self):
        """Where their fields seem to come from, for someone far away. For a plus and a minus that touch, what counts is how far apart the two charges are, and once they are gone there is nothing."""
        off = [torch.tensor([0., 0., -self.offs if one["over"] else self.offs], dtype=F) for one in self.ones]
        if self.ones[0]["q"] == self.ones[1]["q"]:
            return [(one["q"], one["x"]+o) for one, o in zip(self.ones, off)]
        q, x = self.there
        middle, apart = sum(one["x"] for one in self.ones)/2, (q*x).sum(1)/2
        far = float(torch.sqrt(square(apart)))
        return [(one["q"], middle+one["q"]*apart+min(1., far*self.m/5)*o) for one, o in zip(self.ones, off)] if far > .1 else []

    def beyond(self):
        super().beyond()
        if not hasattr(self, "edge"):
            return
        x = self.x.reshape(3, -1)[:, self.edge]
        self.wind = [torch.zeros_like(x[0]) for _ in range(3)]
        for one, (_, from_) in zip(self.ones, self.sources()):
            v = one["v"]
            magnet = torch.tensor([0., 0., one["q"]*(-1 if one["over"] else 1)*self.magnet], dtype=F)
            for a in range(3):
                q = x-one["x"][:, None]
                q[a] += .5
                d = q-(from_-one["x"])[:, None]
                near = torch.sqrt(square(q)+.25)
                self.wind[a] += -one["q"]*cross(v[:, None].expand_as(d), d)[a]/torch.sqrt(square(d)+.25)**3-(3*(magnet@q)*q[a]/near**2-magnet[a])/near**3/4/math.pi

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

    def follow(self):
        """See where they are now, from where the pairs agree least on each side"""
        q = self.apart_weight()
        for one, side in zip(self.ones, self.sides()):
            k = q*side
            if float(k.sum()) < 1:
                continue
            new = (self.x*k).sum((1, 2, 3))/k.sum()
            if self.last is not None and self.time > self.last:
                gap = self.time-self.last
                one["v"] = (one["v"]+min(1., gap*self.m/4)*((new-one["x"])/gap-one["v"])).clamp(-.9, .9)
            one["x"] = new
        self.last = self.time
        if self.looks % 2 == 0:
            self.there = self.charges()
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

    def go(self, time, dt=.25, open=True):
        if not self.card:
            return super().go(time, dt)
        left = round(time/dt)
        self.card.load(self)
        while left:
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
