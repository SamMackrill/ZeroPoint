"""Does gravity have to be faster than light? Slowness that every new pair takes over from its neighbours.

Fleming says that heavy things slow the pairs around them, that gravity goes from pair to pair, and that it must do so at least 2×10¹⁰ times as fast as light, or orbits wouldn't last (The Zero-Point Universe, ch. 19).
Here we take the first two and see whether the third follows. How slow the pairs are at a place is u, the part that their pace has lost. Every new pair takes over from the pair that was there before, and from its six neighbours, and from nothing else:

    waves       new = old + the last change + 1.5·(average of the neighbours − old)
    averages    new = average of the neighbours

A star takes the same bit off the pace of the pairs in it, each time. Forgetting is a little off every new pair's slowness.
Lengths are in units in which a star is a soft ball 1.4 wide (one standard deviation). With one cell for each unit, light goes half a cell in one generation of pairs. A star is `heavy` (GM/c²), so that u settles to heavy/distance.
What goes round is drawn to where the pairs are slower, with ∂u/∂x as its acceleration in units of c². The study of slow light (fall.py) found that for things that shrink half as much as light slows.

    python -m sim.williamson_fleming.passing       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"passing.json"
SOLVER = 1
WIDTH, SPAN = 1.4, 5                               # how soft a star is, and how far out we count it
SIDES = (10, 20, 30)                               # how far from the star we look


def exact(point, time, path, heavy=1.):
    """How slow the pairs are at a point if the news goes at light speed: heavy/(distance·(1 − speed towards the point)), all as it was when the news set out. `path(t)` says where the star was, and how fast."""
    ago = 0.
    for _ in range(200):
        at, _v = path(time-ago)
        new = math.dist(point, (*at, 0.))
        if abs(new-ago) < 1e-12:
            break
        ago = new
    at, v = path(time-ago)
    away = np.array(point)-np.array([*at, 0.])
    return heavy/(ago-float(away[:2]@np.array(v)))


def pull(point, time, path, heavy=1., d=1e-3):
    """Which way the pairs get slower, by the same sum"""
    x, y, z = point
    return [(exact((x+d, y, z), time, path, heavy)-exact((x-d, y, z), time, path, heavy))/2/d, (exact((x, y+d, z), time, path, heavy)-exact((x, y-d, z), time, path, heavy))/2/d]


class Well:
    """How slow the pairs are round one star that stays in the plane z = 0. We only work out the half of space above it."""
    def __init__(self, box=(96, 72, 26), heavy=1., at=(0., 0.), waves=True, reach=math.inf, settled=True, fine=1.):
        import torch
        self.torch, self.fine, self.heavy, self.waves, self.reach = torch, fine, heavy, waves, reach
        self.n = tuple(round(v*fine) for v in box)
        self.step, self.time, self.moved = .5/fine, 0., 0.
        self.at = np.array(at, float)
        X, Y, Z = np.meshgrid(*((np.arange(m)+.5-(0 if a == 2 else m/2))/fine for a, m in enumerate(self.n)), indexing="ij")
        r = np.sqrt((X-at[0])**2+(Y-at[1])**2+Z**2)
        u = heavy*np.vectorize(math.erf)(r/WIDTH/math.sqrt(2))/r*np.exp(-r/reach) if settled else np.zeros(self.n)
        self.now, self.last = torch.tensor(u), torch.tensor(u)
        edge = np.ones(self.n, bool)
        edge[1:-1, 1:-1, :-1] = False
        self.edge = np.flatnonzero(edge)
        self.rim = np.stack([q.ravel()[self.edge] for q in (X, Y, Z)], 1)
        self.path = [self.at.copy()]
        self.ago = r.ravel()[self.edge]

    def outward(self):
        """What the cells at the edge get: what was half a cell nearer to where the star was when that wave set out. So waves go out as if there were no edge."""
        back = np.maximum(0., self.ago/self.step-1) if self.waves else np.zeros(len(self.edge))
        path = np.array(self.path[-1-int(back.max())-2:])
        m = np.maximum(0., len(path)-1-back)
        k = np.minimum(m.astype(int), max(0, len(path)-2))
        f = np.minimum(1., m-k)[:, None]
        star = path[k]*(1-f)+path[np.minimum(k+1, len(path)-1)]*f
        away = self.rim.copy()
        away[:, 0] += self.moved
        away[:, :2] -= star
        r = np.sqrt((away**2).sum(1))
        self.ago = r
        near = (r-self.step)/r
        q = away*near[:, None]
        q[:, :2] += star
        q[:, 0] -= self.moved
        q = q*self.fine+np.array([self.n[0]/2, self.n[1]/2, 0.])-.5
        q[:, 2] = np.maximum(q[:, 2], 0.)
        low = np.minimum(np.floor(q).astype(int), np.array(self.n)-2)
        part = q-low
        u, out = self.now.numpy(), 0.
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1):
                    w = np.prod([part[:, i] if s else 1-part[:, i] for i, s in enumerate((a, b, c))], 0)
                    out = out+w*u[low[:, 0]+a, low[:, 1]+b, low[:, 2]+c]
        return out*near*math.exp(-self.step/self.reach)

    def within(self, x, y):
        """Which cells a body takes in, and how much of it is in each"""
        span = math.ceil(SPAN*self.fine)
        out = []
        for c, m in ((x, self.n[0]), (y, self.n[1])):
            c = c*self.fine+m/2-.5
            i = round(c)
            w = np.exp(-((np.arange(i-span, i+span+1)-c)/self.fine)**2/2/WIDTH**2)
            out.append((slice(i-span, i+span+1), w/w.sum()))
        w = np.exp(-((np.arange(span+1)+.5)/self.fine)**2/2/WIDTH**2)
        (a, X), (b, Y) = out
        return (a, b, slice(0, span+1)), self.torch.tensor(X[:, None, None]*Y[None, :, None]*(w/w.sum())[None, None])

    def advance(self, to=None):
        """One generation of pairs hands on to the next. Then the star moves on, if it does."""
        t, u, v = self.torch, self.now, self.last
        rim = self.outward()
        c = u[1:-1, 1:-1, :-1]
        low = t.cat([u[1:-1, 1:-1, :1], u[1:-1, 1:-1, :-2]], 2)
        around = u[2:, 1:-1, :-1]+u[:-2, 1:-1, :-1]+u[1:-1, 2:, :-1]+u[1:-1, :-2, :-1]+u[1:-1, 1:-1, 1:]+low
        forget = (self.step/self.reach)**2
        near = .25 if self.waves else 1/6
        v[1:-1, 1:-1, :-1] = (.5-forget)*c-v[1:-1, 1:-1, :-1]+near*around if self.waves else near*around-forget*c
        v.view(-1)[t.tensor(self.edge)] = t.tensor(rim)
        spot, w = self.within(*self.at)
        v[spot] += 4*math.pi*self.heavy*near*self.fine*w/2
        self.now, self.last = v, u
        self.time += self.step
        if to is not None:
            self.at = np.array(to, float)
        self.path.append(self.at+[self.moved, 0.])

    def follow(self, x=None):
        """Keep a place near the middle, most often the star: move the box one cell along when it has gone that far"""
        h = 1/self.fine
        x = self.at[0] if x is None else x
        while x > .5*h:
            x -= h
            for u in (self.now, self.last):
                u[:-1] = u[1:].clone()
                a, b = (np.sqrt((((self.rim_x(i))**2+self.side))) for i in (self.n[0]-1, self.n[0]-2))
                u[-1] = u[-2]*self.torch.tensor(b/a)
            self.at[0] -= h
            self.moved += h

    def rim_x(self, i):
        return (i+.5-self.n[0]/2)/self.fine

    @property
    def side(self):
        y, z = np.meshgrid((np.arange(self.n[1])+.5-self.n[1]/2)/self.fine, (np.arange(self.n[2])+.5)/self.fine, indexing="ij")
        return y**2+z**2

    def feel(self, x, y):
        """How slow the pairs are in a body there, and how much slower they get along x and along y"""
        (a, b, c), w = self.within(x, y)
        u, h = self.now, 1/self.fine
        by = lambda d, e: float((w*u[a.start+d:a.stop+d, b.start+e:b.stop+e, c]).sum())
        return by(0, 0), np.array([(by(1, 0)-by(-1, 0))/2/h, (by(0, 1)-by(0, -1))/2/h])


# --- What we ask -------------------------------------------------------------------------------------
def grow(waves=True, fine=1., half=58, time=200):
    """A star is there all at once. When does the slowness get half as big as it will be, and what does it settle to? In a box that reaches `half` cells out from the star"""
    w = Well((2*half, 2*half, half), waves=waves, settled=False, fine=fine)
    far = SIDES if waves else (6, 12, 18)
    news, before = {}, dict.fromkeys(far, 0.)
    for n in range(round((time if waves else 2400)*2*fine)):
        w.advance()
        if n % 2 == 0 and waves or n % 20 == 0:
            for r in far:
                u = w.feel(r, 0.)[0]*r
                if r not in news and u > .5:
                    gap = w.step*(2 if waves else 20)
                    news[r] = w.time-gap*(u-.5)/(u-before[r])
                before[r] = u
    return dict(half=[[r, t] for r, t in news.items()], settled=dent(w))


def front(r=30):
    """How much of the slowness is there before light is? On a grid, a trace of it goes a whole cell in each generation, which is twice as fast as light. For each time before light gets there: the slowness, as a part of what it will be."""
    w, rows = Well((90, 90, 45), settled=False), []
    while w.time < r:
        if w.time >= r-10:
            rows.append([r-w.time, w.feel(r, 0.)[0]*r])
        w.advance()
    return rows


def dent(w):
    return [[r, w.feel(r, 0.)[0]] for r in range(4, 51, 2)]


def forget(reach):
    """Each new pair forgets a little. Does the dent e^(−distance/reach)/distance stay as it is?"""
    w = Well((116, 116, 58), reach=reach)
    for _ in range(400):
        w.advance()
    return dent(w)


def moving(speed, waves=True, fine=1.):
    """A star that has always gone at this speed. Where does the line of the pull cross the star's path, next to where the star is? Seen from straight out to the side, and from places ahead and behind."""
    w = Well((96, 88, 40), waves=waves, fine=fine)
    for _ in range(round((400 if waves else 3000)*2*fine)):
        w.advance((w.at[0]+speed*w.step, 0.))
        w.follow()
    out = []
    for r in SIDES:
        for turn in (0, 45, -45):
            x, y = r*math.sin(math.radians(turn)), r*math.cos(math.radians(turn))
            f = w.feel(w.at[0]+x, y)[1]
            # The star was speed·ago back when the news left, and the news has come `ago` far
            ago = (speed*x+math.sqrt((speed*x)**2+(1-speed**2)*r*r))/(1-speed**2)
            out.append([r, turn, x-f[0]/f[1]*y, -speed**2/(1-speed**2)*x, -speed*ago])
    return out


def stopped(speed, fine=1.):
    """It goes steadily, and then stops dead. Where does the pull point, seen from the side, next to where it stopped?"""
    w = Well((96, 88, 40), fine=fine)
    for _ in range(round(400*2*fine)):
        w.advance((w.at[0]+speed*w.step, 0.))
        w.follow()
    rows = []
    for n in range(round(61*2*fine)):
        if n % round(4*fine) == 0:
            rows.append([n*w.step, *(-(f := w.feel(w.at[0], r)[1])[0]/f[1]*r for r in SIDES)])
        w.advance()
    return rows


def came(point, back, h):
    """Where something was when light that is now at `point` left it. `back` says where it was at each step of `h` until now."""
    ago = 0.
    for _ in range(100):
        i = max(0., len(back)-1-ago/h)
        k = int(i)
        at = back[k]*(1-(i-k))+back[min(k+1, len(back)-1)]*(i-k)
        new = float(np.linalg.norm(at-point))
        if abs(new-ago) < 1e-9:
            break
        ago = new
    return at


def flow(speed, apart=20., box=(96, 96, 34), side=36):
    """Two stars are led round the same circle at a steady speed. How much energy goes out through a box around them in each turn, and how much does it take to keep them going? Both as a part of the gap: how much nearer such stars would get in a turn if that energy came from their going round."""
    a = apart/2
    turn = round(2*math.pi*a/speed*2)                   # steps in a turn
    heavy, pace = 4*a*speed**2, 2*math.pi/turn
    where = lambda n: [np.array([math.cos(pace*n), math.sin(pace*n)])*s*a for s in (1, -1)]
    wells = [Well(box, heavy, p) for p in where(-turn)]
    middle = [m//2 for m in box[:2]]
    (x0, x1), (y0, y1), z1 = *((m-side, m+side) for m in middle), side-10
    out = work = 0.
    before = None
    for n in range(-turn+1, turn+1):
        at = where(n)
        for w, p in zip(wells, at):
            w.advance(p)
        if n < 0:
            continue
        now = sum(w.now for w in wells)[x0-1:x1+1, y0-1:y1+1, :z1+1].clone()
        if before is not None and len(before) == 2:
            # Out of each side goes −(how fast u changes)·(how fast u goes down outwards)/4π. The half below adds as much again.
            v, u = (now-before[0])/2/.5, before[1]
            half = lambda f, g, p, q: float(((g+q)/2*(p-f)).sum())
            much = half(u[0, 1:-1, :-1], v[0, 1:-1, :-1], u[1, 1:-1, :-1], v[1, 1:-1, :-1])-half(u[-2, 1:-1, :-1], v[-2, 1:-1, :-1], u[-1, 1:-1, :-1], v[-1, 1:-1, :-1])
            much += half(u[1:-1, 0, :-1], v[1:-1, 0, :-1], u[1:-1, 1, :-1], v[1:-1, 1, :-1])-half(u[1:-1, -2, :-1], v[1:-1, -2, :-1], u[1:-1, -1, :-1], v[1:-1, -1, :-1])
            much -= half(u[1:-1, 1:-1, -2], v[1:-1, 1:-1, -2], u[1:-1, 1:-1, -1], v[1:-1, 1:-1, -1])
            out += 2*much/4/math.pi*.5
        before = [*(before or [])[-1:], now]
        if n:
            for k, p in enumerate(at):
                go = np.array([-p[1], p[0]])*pace/.5
                work -= heavy*float(go@sum(w.feel(*p)[1] for w in wells))*.5
    return [q*2*apart/heavy**2 for q in (out*turn/(turn-1), work)]+[waves(speed, apart)]


def circle(speed, turns=10, thrown=False, own=True, apart=20., fine=1., rush=0., box=(96, 96, 34)):
    """Two stars alike go round each other. Each feels the pairs where it is, its own dent and all. Or, when it is `thrown`, each is pulled to where the other was when light that gets here now left it. With `rush`, both also go through space together at that speed.
    After every half turn, or every 1/16 of one when it is thrown: how many turns so far, how far apart they are, and the time."""
    a = apart/2
    heavy = 4*a*speed**2
    at = [np.array([a, 0.]), np.array([-a, 0.])]
    wells = [] if thrown else [Well(box, heavy, p, fine=fine) for p in at]
    h, back = .5/fine, []
    where = lambda t: [np.array([math.cos(speed/a*t), math.sin(speed/a*t)])*s*a+[rush*t, 0.] for s in (1, -1)]
    start = round(200/h)
    for w in wells:
        w.moved, w.path = -rush*200, [w.at-[rush*200, 0.]]

    def advance():
        middle = (at[0][0]+at[1][0])/2
        for w, p in zip(wells, at):
            w.advance(p-[w.moved, 0.])
            w.follow(middle-w.moved)

    for n in range(start):
        at = where((n+1-start)*h)
        back.append(at)
        advance()

    def pulls():
        if not thrown:
            here = lambda w, p: w.feel(p[0]-w.moved, p[1])[1]
            return [here(wells[1-k], p)+(here(wells[k], p) if own else 0) for k, p in enumerate(at)]
        out = []
        for k, p in enumerate(at):
            d = came(p, [q[1-k] for q in back[-1000:]], h)-p
            out.append(heavy*d/np.linalg.norm(d)**3)
        return out
    f = pulls()
    v = []
    for p, q in zip(at, f):
        r = np.linalg.norm(p)
        v.append(np.array([-p[1], p[0]])/r*math.sqrt(-float(q@p))+[rush, 0.])
    angle, last, time, rows, part = 0., 0., 0., [[0., float(np.linalg.norm(at[0]-at[1])), 0.]], math.pi/(8 if thrown else 1)
    while angle < turns*2*math.pi:
        v = [a_+b*h/2 for a_, b in zip(v, f)]
        at = [p+q*h for p, q in zip(at, v)]
        time += h
        back.append(at)
        advance()
        f = pulls()
        v = [a_+b*h/2 for a_, b in zip(v, f)]
        d = at[0]-at[1]
        new = math.atan2(d[1], d[0])
        q = (new-last+math.pi) % (2*math.pi)-math.pi
        if math.floor((angle+q)/part) > math.floor(angle/part):
            rows.append([(angle+q)/2/math.pi, float(np.linalg.norm(d)), time])
        angle, last = angle+q, new
        if np.linalg.norm(d) > 3*apart:
            rows.append([angle/2/math.pi, float(np.linalg.norm(d)), time])
            break
    return rows


def waves(speed, apart=20.):
    """How much nearer two such stars get in each turn, as a part of the gap, if the energy in the waves that they send out comes from their going round. Worked out far away, by the sum."""
    a = apart/2
    turn = 2*math.pi*a/speed
    c, phase = np.meshgrid(np.linspace(0, 1, 41), np.arange(96)/96*2*math.pi)
    s = np.sqrt(1-c**2)

    def far(t):
        out = 0.
        for k in (0., math.pi):
            ago = np.zeros_like(c)
            for _ in range(60):
                ago = -a*s*np.cos(speed/a*(t-ago)+k-phase)
            out = out+1/(1+speed*s*np.sin(speed/a*(t-ago)+k-phase))
        return out
    d = turn/2000
    change = np.mean([((far(t+d)-far(t-d))/2/d)**2 for t in np.arange(12)/12*turn], 0)
    power = float(np.trapezoid(change.mean(0), c[0]))      # for heavy = 1, and stars that weigh 1
    return 4*a*power*turn


def planet(drift, speed=.15, far=14., turns=6):
    """A light planet goes round a star, and both rush through space at `drift`. How far apart they are after every half turn."""
    w = Well((96, 80, 30), speed**2*far)
    for _ in range(800 if drift else 0):
        w.advance((w.at[0]+drift*w.step, 0.))
        w.follow()
    p, h = np.array([w.at[0]+w.moved+far, 0.]), w.step
    here = lambda: w.feel(p[0]-w.moved, p[1])[1]
    f = here()
    v = np.array([drift, math.sqrt(-f[0]*far)])
    angle, last, rows = 0., 0., [[0., far]]
    while angle < turns*2*math.pi:
        v = v+f*h/2
        p = p+v*h
        w.advance((w.at[0]+drift*h, 0.))
        w.follow()
        f = here()
        v = v+f*h/2
        d = p-[w.at[0]+w.moved, 0.]
        new = math.atan2(d[1], d[0])
        q = (new-last+math.pi) % (2*math.pi)-math.pi
        if math.floor((angle+q)/math.pi) > math.floor(angle/math.pi):
            rows.append([(angle+q)/2/math.pi, float(np.linalg.norm(d))])
        angle, last = angle+q, new
    return rows


def old_place(speed):
    """How many turns until a small planet is twice as far from its star, if it is pulled as it would have been where it was when light left. For low speeds, (√2 − 1)/2π over its speed."""
    p, v, h, back = np.array([1., 0.]), np.array([0., speed]), .002/speed, []
    angle = 0.

    def force():
        back.append(p)
        i = max(0., len(back)-1-np.linalg.norm(p)/h)
        k, f = int(i), i-int(i)
        q = back[k]*(1-f)+back[min(k+1, len(back)-1)]*f
        return -speed**2*q/np.linalg.norm(q)**3
    f = force()
    while np.linalg.norm(p) < 2:
        v = v+f*h/2
        new = p+v*h
        angle += math.atan2(p[0]*new[1]-p[1]*new[0], float(p@new))
        p = new
        f = force()
        v = v+f*h/2
    return angle/2/math.pi


# The Sun's GM/c² (m), how far it is (m), light speed (m/s), a year (s), and how long a pair with the energy of an electron and a positron may last (ħ/2 over that energy, s)
SUN, ROUND, C, YEAR, LASTS = 1476.625, 1.495979e11, 2.99792458e8, 3.15576e7, 1.054572e-34/2/(2*8.187106e-14)


def earth():
    """What it would mean for Earth. `double` is how long until it would be twice as far from the Sun, if it were pulled as it would have been where it was 8 minutes ago. `average` is how long the news of the Sun would take if pairs only averaged."""
    speed = math.sqrt(SUN/ROUND)
    late = ROUND/C
    # The slowness is half as big as it will be when distance/√(4Dt) is .4769. Light goes half a cell while a pair lasts, so D = (2c·lasts)²/6/lasts.
    return dict(speed=speed, late=late, double=.75*ROUND**2/SUN/C/YEAR, average=late**2*6/4/4/.476936**2/LASTS/YEAR, slow=SUN/ROUND, edge=SUN/6.957e8)


# --- The runs ----------------------------------------------------------------------------------------
SPEEDS, ORBITS, REACHES = (.1, .3, .5), (.1, .125, .15, .2), (10, 20)


def cases():
    out = {"grow": (grow, {}), "grow/average": (grow, dict(waves=False)), "grow/fine": (grow, dict(fine=1.5)), "grow/wide": (grow, dict(half=120, time=190)), "front": (front, {})}
    out |= {f"forget/{r}": (forget, dict(reach=float(r))) for r in REACHES}
    out |= {f"moving/{v}": (moving, dict(speed=v)) for v in SPEEDS}
    out |= {"moving/fine": (moving, dict(speed=.3, fine=1.5)), "moving/average": (moving, dict(speed=.03, waves=False)), "stopped": (stopped, dict(speed=.3)), "stopped/fine": (stopped, dict(speed=.3, fine=1.5))}
    out |= {f"circle/{v}": (circle, dict(speed=v)) for v in ORBITS}
    out |= {f"old/{v}": (circle, dict(speed=v, thrown=True)) for v in ORBITS}
    out |= {f"flow/{v}": (flow, dict(speed=v)) for v in ORBITS}
    return out | {"circle/fine": (circle, dict(speed=.15, turns=5, fine=1.5)), "circle/wide": (circle, dict(speed=.15, turns=5, box=(144, 144, 51))), "circle/other": (circle, dict(speed=.15, own=False)), "rush": (circle, dict(speed=.1, rush=.2)), "planet/0": (planet, dict(drift=0.)), "planet/0.2": (planet, dict(drift=.2))}


def cached(name):
    f, how = cases()[name]
    return fr.CACHE/f"passing_{hashlib.sha1(json.dumps([SOLVER, f.__name__, how], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(name)
    if not path.exists():
        f, how = cases()[name]
        fr.save(path, f(**how))
    return name, json.loads(path.read_text(encoding="utf-8"))


def pack(runs):
    return tidy(dict(sides=SIDES, speeds=SPEEDS, orbits=ORBITS, runs=runs, shrink=[shrink(runs[f"circle/{v}"]) for v in ORBITS], planet=[old_place(v) for v in ORBITS], earth=earth()))


def shrink(rows):
    """How much nearer they get in each turn, as a part of the gap, from the second turn to the fourth. Then how fast they go in those turns, and how much nearer the waves that they send out should bring them at that speed."""
    some = np.array([r for r in rows if .9 < r[0] < 4.1])
    speed = float(math.pi*some[:, 1].mean()*(some[-1, 0]-some[0, 0])/(some[-1, 2]-some[0, 2]))
    return -float(np.polyfit(some[:, 0], np.log(some[:, 1]), 1)[0]), speed, waves(speed)


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for slowness handed on from pair to pair are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    table = lambda q, wide: isinstance(q, list) and len(q) > 1 and all(isinstance(r, list) and len(r) == wide and all(map(number, r)) for r in q)
    need(isinstance(data, dict) and set(data) == {"sides", "speeds", "orbits", "runs", "shrink", "planet", "earth"} and isinstance(data["runs"], dict) and isinstance(data["earth"], dict), "a part is missing")
    need((data["sides"], data["speeds"], data["orbits"]) == (list(SIDES), list(SPEEDS), list(ORBITS)), "they were made with other settings")
    runs = data["runs"]
    need(set(runs) == set(cases()), "a run is missing")
    for name, q in runs.items():
        kind = name.split("/")[0]
        if kind == "grow":
            need(isinstance(q, dict) and set(q) == {"half", "settled"} and len(q["half"]) == 3 and table(q["half"], 2) and table(q["settled"], 2), name)
        elif kind == "flow":
            need(isinstance(q, list) and len(q) == 3 and all(map(number, q)), name)
        else:
            need(table(q, dict(moving=5, stopped=4, circle=3, old=3, rush=3, planet=2, forget=2, front=2)[kind]), name)
    for name in ("grow", "grow/fine", "grow/wide"):
        need(all(abs(t/r-1) < .04 for r, t in runs[name]["half"]), "the news should go at light speed")
        need(all(abs(u*r-1) < .05 for r, u in runs[name]["settled"] if r <= 40), "the slowness should go down as 1/distance")
    need(all(abs(u*r-1) < .005 for r, u in runs["grow/wide"]["settled"] if 8 <= r <= 40), "the slowness should go down as 1/distance before the edge can have a say")
    need(all(abs(u) < .03 for ahead, u in runs["front"] if ahead >= 5), "next to nothing should get there before light")
    near, mid, far = (t for _, t in runs["grow/average"]["half"])
    need(3.5 < mid/near < 4.6 and 8 < far/near < 10.5, "averages alone should spread as ink does")
    for reach in REACHES:
        need(all(abs(u*r*math.exp(r/reach)-1) < .06 for r, u in runs[f"forget/{reach}"] if r <= 30), "forgetting should make the reach finite")
    for v in SPEEDS:
        need(all(abs(x-says) < .12*abs(was) for _, _, x, says, was in runs[f"moving/{v}"]), "the pull should point to where the star is now")
    for k, r in enumerate(SIDES):
        late, early = (np.array([p[k+1] for p in runs["stopped"] if ok(p[0])]) for ok in (lambda t: t > r+8, lambda t: 0 < t < r-6))
        need(np.abs(late).max() < .3 and early[-1] > .25*(r-10), "the news that the star has stopped should come at light speed")
    for v in ORBITS:
        need(runs[f"circle/{v}"][-1][0] > 9.9 and 14 < runs[f"circle/{v}"][-1][1] < 20, "stars drawn to slow pairs should keep going round")
        need(runs[f"old/{v}"][-1][0] < 1 and runs[f"old/{v}"][-1][1] > 55, "stars drawn to where the other was should fly apart")
        out, work, says = runs[f"flow/{v}"]
        need(says > 0 and abs(out/says-1) < .07 and abs(work/says-1) < .02, "the energy that goes out should be what the waves should carry")
    need(all(abs(a[1]/b[1]-1) < .01 for a, b in zip(runs["circle/wide"], runs["circle/0.15"])), "a wider box should give the same")
    need(all(abs(r[1]/20-1) < .04 for r in runs["rush"]) and all(abs(r[1]/14-1) < .12 for r in runs["planet/0"]+runs["planet/0.2"]), "they should keep their orbits as they rush through space")
    need(len(data["shrink"]) == len(ORBITS) and all(len(q) == 3 and all(map(number, q)) and .9 < q[0]/q[2] < 1.1 for q in data["shrink"]), "they should come nearer by as much as their waves carry off")
    need(len(data["planet"]) == len(ORBITS) and all(.05 < q*v < .09 for q, v in zip(data["planet"], ORBITS)), "Fleming's planet should fly off")
    e = data["earth"]
    need(set(e) == {"speed", "late", "double", "average", "slow", "edge"} and all(map(number, e.values())) and 1150 < e["double"] < 1250 and 490 < e["late"] < 505 and e == json.loads(json.dumps(tidy(earth()))), "the numbers for Earth are off")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(name, json.dumps(tidy(q))[:400], flush=True)
    if not a.only:
        data = pack(runs)
        check(json.loads(json.dumps(data)))
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
