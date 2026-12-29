"""Push an electron along. Does it do what a real one does?"""
from __future__ import annotations

import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import torch

from . import gpu_both
from .both import F, HBAR, HOLD, Space, Thing, cross, cut, seen, square, turn, undo

OUT = Path(__file__).with_name("output")/"along.json"


class Moving(Space):
    """The same, between far-off plates that push the charge along with an even field `plates`. The grid steps along with it, but the pairs stay where they are."""
    def __init__(self, look, n, m, h, hold, magnet=(0., 0., 0.)):
        self.speed, self.plates, self.magnet, self.gap = torch.zeros(3, dtype=F), torch.zeros(3, dtype=F), torch.tensor(magnet, dtype=F), 0.
        super().__init__(look, n, m, h, hold)
        self.place, self.lag = self.where(), torch.zeros(3, dtype=F)
        c = torch.arange(n, dtype=F)-(n-1)/2
        self.edge = torch.nonzero(self.rim.flatten() > 0)[:, 0]
        card = gpu_both.card()
        self.card = card and gpu_both.Steps(card, n)

    def where(self):
        """The middle of the charge, from where it began"""
        return self.middle()+torch.tensor(self.slid, dtype=F)

    def from_there(self, p):
        """Things that go along are shorter that way, and so are their fields"""
        v2 = float(square(self.speed))
        if v2 < 1e-12:
            return p
        v = self.speed.reshape(3, *[1]*(p.dim()-1))
        return p+(1/math.sqrt(1-v2)-1)/v2*(p*v).sum(0)*v

    def far_off(self, a, b, side):
        return (1 if (a+1) % 3 == b else -1)*float(self.plates[3-a-b])

    def follow(self):
        super().follow()
        if self.gap:
            new = self.where()
            self.speed = self.speed+min(1., self.gap*self.m/4)*((new-self.place)/self.gap-self.speed)
            self.place = new

    def beyond(self):
        super().beyond()
        if not hasattr(self, "edge"):
            return
        # What the wheels near the walls should do, for a charge that goes along steadily and holds a magnet
        x, mid, v = self.x.reshape(3, -1)[:, self.edge], self.middle(), self.speed
        fast = 1/math.sqrt(1-float(square(v)))
        self.wind = []
        for a in range(3):
            d = x-mid[:, None]
            d[a] += .5
            r = self.from_there(d)
            far = torch.sqrt(square(r)+.25)
            at = self.magnet@r
            self.wind.append(-fast*cross(v[:, None].expand_as(d), d)[a]/far**3-(3*at*r[a]/far**2-self.magnet[a])/far**3/4/math.pi)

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

    def go(self, time, dt=.25, open=True):
        self.gap = 8*dt
        if not (self.card and open):
            return super().go(time, dt, open)
        left = round(time/dt)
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
            left -= min(left, 8)
        self.card.save(self)
        self.time += round(time/dt)*dt
        return self

    # --- What it is like -----------------------------------------------------------------------
    def clock(self):
        """How the pairs in the wave stand now: one turn for all of them (a 3 by 3 table), and how much further they have turned for each step along x, y and z. We look at the pairs as the wave has turned them, so the wheels don't matter. At rest they then point away from the middle, all turned by the same."""
        much = torch.sqrt(square(self.s))
        q = turn(undo(self.s)/much.clamp(1e-12), self.p)
        q = q/torch.sqrt(square(q)).clamp(1e-12)
        x = self.x-self.middle()[:, None, None, None]
        there = self.from_there(x)
        there = there/torch.sqrt(square(there)).clamp(1e-9)
        weight = much**2*(torch.sqrt(square(x)) < self.n/2-6)*torch.sqrt(square(self.p))
        lag = self.lag                                       # begin where we left off
        for _ in range(60):                                  # the slope that brings them most nearly in step
            a = (lag[:, None, None, None]*x).sum(0)
            c, s = torch.cos(a), torch.sin(a)
            back = torch.stack([c*q[0]+s*q[1], c*q[1]-s*q[0], q[2]])
            u, size, v = torch.linalg.svd(torch.einsum("axyz,bxyz,xyz->ab", back, there, weight))
            way = u@torch.diag(torch.tensor([1., 1., float(torch.sign(torch.linalg.det(u@v)))], dtype=F))@v
            want = torch.einsum("ab,bxyz->axyz", way, there)
            left, flat = want[0]*back[1]-want[1]*back[0], weight*(want[0]**2+want[1]**2)
            more = (weight*left*x).sum((1, 2, 3))/(flat*x*x).sum((1, 2, 3))
            lag = lag+more
            if float(more.abs().max()) < 1e-7:
                break
        self.lag = lag
        return way, lag.tolist(), float((want*back*weight).sum()/weight.sum())

    def widths(self):
        """How far the wave is from its own middle, along x, y and z: the root of the average square"""
        ss = square(self.s)
        x = self.x-self.heart()[:, None, None, None]
        return torch.sqrt((x*x*ss).sum((1, 2, 3))/ss.sum()).tolist()

    def runs(self):
        """How much goes along x, y and z in all, and how much runs round its middle, about each of them"""
        flow = torch.stack(self.flow())
        x = self.x-self.heart()[:, None, None, None]
        return flow.sum((1, 2, 3)).tolist(), cross(x, flow).sum((1, 2, 3)).tolist()


def ready(spin, n, m, h=1, hold=HOLD, width=6., tol=2e-5):
    """One at rest, settled, and put in full space"""
    t = Thing(math.ceil(.71*n)+5, m, h*m, hold*m).mix(1, width).settle(spin, tol=tol).centred(tol=tol)
    r = t.report()
    return r, Moving(seen(t), n, m, h*m, hold*m, magnet=(0., 0., r["magnet"]/m))


def ride(job):
    """Push it for a while, let go of it and watch, and so on. Speeds are what we aim at."""
    torch.set_num_threads(int(os.environ.get("ALONG_THREADS", 1)))
    name, spin, n, m, h, hold, width, push, way, speeds, coast, dt = job
    r, s = ready(spin, n, m, h, hold, width)
    mass = r["energy"]*m
    way = torch.tensor(way, dtype=F)
    rows, had, turned, last, pace = [], 0., 0., (0., s.clock()[0]), r["rate"]*m      # `last` is when we last looked, and how the pairs in the wave stood then
    begun = time.time()

    def look(pushed):
        nonlocal turned, last, pace
        along, round_ = s.runs()
        now, lag, sharp = s.clock()
        k, gone = now@last[1].T, s.time-last[0]
        more = math.atan2(float(k[0, 1]-k[1, 0]), float(k[0, 0]+k[1, 1]))
        more += math.tau*round((pace*gone-more)/math.tau)    # whole turns that we didn't see
        turned += more
        if gone:
            pace, last = more/gone, (s.time, now)
        rows.append([s.time*m, had, *(s.where()*m).tolist(), turned, *(q/m for q in lag), sharp, *(w*m for w in s.widths()), s.energy()/m, *(p/m for p in along), s.spin()[2], *now[2].tolist(), *round_, pushed])
    look(0)
    tick = round(5/m/dt/8)*8*dt
    for v in speeds:
        want = v/math.sqrt(1-v*v)*mass/4/math.pi              # field times time
        ramp = 20/m
        while had < want-1e-9:
            now = min(push*m*m, max((want-had)/ramp, .02*push*m*m), float(torch.linalg.norm(s.plates))+push*m*m*tick/ramp, (want-had)/tick)
            s.plates = way*now
            s.go(tick, dt)
            had += now*tick
            look(now/m/m)
        s.plates = 0*way
        for _ in range(round(coast/m/tick)):
            s.go(tick, dt)
            look(0)
        print(f"{time.time()-begun:6.0f} s", name, v, [round(q, 4) for q in rows[-1]], flush=True)
    return job, r, rows
