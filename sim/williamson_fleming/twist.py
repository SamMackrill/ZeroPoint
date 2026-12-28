"""What if a charge is a twist in the pairs? A flat world of pairs that only want to stand as their neighbours do.

In "Is magnetism spinning pairs?" Fleming's pairs point at a charge. They turn as it goes by, but the same way for plus and minus, and a compass can tell the two apart.
Here a charge is something else. Go once round it, and the pairs you meet turn once round as well: anticlockwise for a plus and clockwise for a minus. No pair points at anything. They only differ from place to place.
Joseph Larmor, whom Fleming quotes, tried something of the kind in 1894. That such twists in a flat world behave as charges do is well known. It was worked out for thin films of superfluid helium.

What stands at each place is an average over many pairs, ψ. Its direction is the way that they stand, and its length says how well they agree. In the middle of a twist they can't agree at all, and ψ is 0.

    ∂²ψ/∂t² = ∇²ψ + (m - |ψ|²)ψ

The first part says that pairs want to stand as their neighbours do, and are slow to get going. The second says that they would rather agree (m is 1, but less where something loosens them). The charges, light, and how they push and pull on each other all come from this one line.

Lengths are in units of about the size of the middle of a twist, and light speed is 1. Angles grow anticlockwise. A plus twist is +1, a minus twist -1.
At the edges we let the pairs do what they would in open space, given where the charges are. That takes the waves in and keeps the edges from pulling on the charges.

    python -m sim.williamson_fleming.twist       all of it, in about a minute, then packed for the lab
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"twist.json"
GRID, SIZE, RIM = .5, (110., 80.), 10.                       # the grid's step, how big the world is, and how wide its edges are
APART = (12, 16, 24, 32, 40)                                  # how far apart we hold a plus and a minus
SPEEDS = (.1, .3, .5, .7, .9)                                # of a charge that nobody pushes
SIDE = (0., .3, .6, .8)                                      # of two like charges side by side
FIELDS = (.03, .06, .12)                                     # of plates that push a charge: how much the pairs turn from place to place
STRONG = (.2, .3, .4, .5, .6, .8, 1., 1.3)                   # how strong the light is that we try to make charges with, in the same units
WAVE = 2*math.pi/.5                                          # how long its waves are
ROUND = (32., .6)                                             # a plus and a minus that go round each other: how far apart they start, and how fast
PLACES = (3, 6, 12, -6)                                      # how far above its way (or below) we watch the pairs as a charge is led by
WAY = 20.                                                    # it is led from so far before them to so far after
SHAPES = dict(usual={}, finer=dict(step=GRID/2), shorter=dict(long=5.), waves=dict(wave=9.), narrower=dict(wide=5.))   # other beams of light
NARROW = dict(wave=25., long=16., wide=4.)                   # a narrow beam of long waves


def core(r):
    """How well the pairs agree at a distance r from the middle of a twist: a fit that is good to about one part in a hundred"""
    q = r*r
    return np.sqrt(q*(.34+.07*q)/(1+.41*q+.07*q*q))


def around(q, x, y, vx, vy):
    """How the pairs stand at (x, y) from a charge that goes steadily, as a complex number of length 1. Then how fast they turn, and how far off the charge is, stretched along its way as anything is that is made of these waves."""
    v2 = vx*vx+vy*vy
    if v2 < 1e-12:
        r = np.sqrt(x*x+y*y+1e-9)
        return (x+1j*q*y)/r, 0*r, r
    v, g = math.sqrt(v2), 1/math.sqrt(1-min(v2, .98))
    along, across = g*(x*vx+y*vy)/v, (y*vx-x*vy)/v
    r = np.sqrt(along**2+across**2+1e-9)
    p = (along*vx-across*vy)/v+1j*q*(along*vy+across*vx)/v
    return p/r, q*g*v*across/r**2, r


def wrap(a):
    return (a+math.pi) % (2*math.pi)-math.pi


class World:
    """`charges` holds one row [q, x, y, vx, vy] for each twist that is there now. `field` is how much the pairs turn from place to place because of far-off plates. `hands` are places where something loosens the pairs, so that a twist stays there. If `open` is False, nothing gets out at the edges."""
    def __init__(self, size=SIZE, field=(0., 0.), step=GRID, open=True):
        nx, ny = (round(v/step) for v in size)
        self.step, self.size, self.field, self.dt, self.time, self.n = step, size, field, .5*step, 0., 0
        self.x, self.y = np.meshgrid((np.arange(nx)-(nx-1)/2)*step, (np.arange(ny)-(ny-1)/2)*step)
        self.p = np.exp(1j*(field[0]*self.x+field[1]*self.y))
        self.v = np.zeros_like(self.p)
        near = np.minimum(size[0]/2-np.abs(self.x), size[1]/2-np.abs(self.y))
        f = np.clip(1-near/RIM, 0, 1)**2*open
        self.edge = np.nonzero(f > 0)
        self.f, self.ex, self.ey = f[self.edge], self.x[self.edge], self.y[self.edge]
        self.charges, self.gone, self.hands = [], [], []
        self.beyond()

    def bend(self):
        p = np.pad(self.p, 1, mode="edge")
        return (4*(p[1:-1, 2:]+p[1:-1, :-2]+p[2:, 1:-1]+p[:-2, 1:-1])+p[2:, 2:]+p[2:, :-2]+p[:-2, 2:]+p[:-2, :-2]-20*self.p)/6/self.step**2

    def beyond(self):
        """What the pairs at the edges would do in open space"""
        p, w = np.exp(1j*(self.field[0]*self.ex+self.field[1]*self.ey)), 0.
        for q, x, y, vx, vy in self.charges+self.gone:
            a, b, _ = around(q, self.ex-x, self.ey-y, vx, vy)
            p, w = p*a, w+b
        self.out, self.outgoing = p, 1j*w*p

    def put(self, q, x, y, vx=0., vy=0.):
        """Put in a twist that goes steadily, as if it had always done so"""
        a, w, r = around(q, self.x-x, self.y-y, vx, vy)
        later = around(q, self.x-x-vx*1e-3, self.y-y-vy*1e-3, vx, vy)[2]
        f = core(r)
        self.v = self.v*a*f+self.p*a*((core(later)-f)/1e-3+1j*w*f)
        self.p = self.p*a*f
        self.charges.append([q, x, y, vx, vy])
        self.beyond()
        return self

    def light(self, strong, x, way=1, wave=WAVE, long=8., wide=9.):
        """Put in a beam of light around (x, 0) that goes to the right (way 1) or left (-1). `strong` is how much the pairs turn from place to place where it is strongest."""
        k = 2*math.pi/wave
        def turned(d):
            return strong/k*np.sin(k*d)*np.exp(-(d/long)**2/2-(self.y/wide)**4/2)
        d = self.x-x
        turn = np.exp(1j*turned(d))
        self.p = self.p*turn
        self.v = self.v*turn-1j*way*(turned(d+1e-3)-turned(d-1e-3))/2e-3*self.p
        return self

    def go(self, time):
        for _ in range(round(time/self.dt)):
            m = 1.
            for x, y in self.hands:
                m = m-1.5*np.exp(-((self.x-x)**2+(self.y-y)**2)/3)
            e, dt = self.edge, self.dt
            self.v += dt*(self.bend()+(m-np.abs(self.p)**2)*self.p)
            self.v[e] = (self.v[e]+dt*self.f*(.6*self.outgoing+.3*(self.out-self.p[e])))/(1+.6*dt*self.f)
            self.p += dt*self.v
            self.time += dt
            self.n += 1
            if self.n % 4 == 0:
                self.follow(4*dt)
                self.beyond()
        return self

    def twists(self):
        """Every place round which the pairs make a whole turn, as (q, x, y)"""
        a, s, out = np.angle(self.p), self.step, []
        A, B, C, D = a[:-1, :-1], a[:-1, 1:], a[1:, 1:], a[1:, :-1]
        n = np.rint((wrap(B-A)+wrap(C-B)+wrap(D-C)+wrap(A-D))/2/math.pi).astype(int)
        for j, i in zip(*np.nonzero(n)):
            u = v = .5                                       # find where ψ is 0 inside the square, by Newton's method
            P, Q, R, S = self.p[j, i], self.p[j, i+1], self.p[j+1, i], self.p[j+1, i+1]
            for _ in range(6):
                z, a1, b1 = P*(1-u)*(1-v)+Q*u*(1-v)+R*(1-u)*v+S*u*v, (Q-P)*(1-v)+(S-R)*v, (R-P)*(1-u)+(S-Q)*u
                det = (np.conj(a1)*b1).imag
                if abs(det) < 1e-12:
                    break
                u, v = u-(np.conj(z)*b1).imag/det, v-(np.conj(a1)*z).imag/det
            u, v = min(1.5, max(-.5, u)), min(1.5, max(-.5, v))
            out.append((int(n[j, i]), float(self.x[0, i]+u*s), float(self.y[j, 0]+v*s)))
        return out

    def outside(self, x, y):
        return abs(x) > self.size[0]/2-.7*RIM or abs(y) > self.size[1]/2-.7*RIM

    def follow(self, dt):
        """See where the twists are now and how fast they go. One that has left through an edge goes on steadily, as far as the edges know."""
        new, keep = [t for t in self.twists() if not self.outside(*t[1:])], []
        for c in self.gone:
            c[1] += c[3]*dt
            c[2] += c[4]*dt
        for c in self.charges:
            like = [t for t in new if t[0] == c[0]]
            t = min(like, key=lambda t: (t[1]-c[1])**2+(t[2]-c[2])**2) if like else None
            if t and math.hypot(t[1]-c[1], t[2]-c[2]) < 3*dt+1:
                new.remove(t)
                k = min(1., dt/2)
                vx, vy = c[3]+k*((t[1]-c[1])/dt-c[3]), c[4]+k*((t[2]-c[2])/dt-c[4])
                cut = min(1., .98/max(1e-9, math.hypot(vx, vy)))
                keep.append([c[0], t[1], t[2], vx*cut, vy*cut])
                continue
            c[1] += c[3]*dt
            c[2] += c[4]*dt
            if self.outside(c[1], c[2]):
                self.gone.append(c)
        self.charges = keep+[[*t, 0., 0.] for t in new]

    def energy(self):
        return self.step**2*float(np.sum(np.abs(self.v)**2-(np.conj(self.p)*self.bend()).real+(np.abs(self.p)**2-1)**2/2))/2

    def turning(self, x, y):
        """How fast the pairs turn at (x, y)"""
        i, j = (x-self.x[0, 0])/self.step, (y-self.y[0, 0])/self.step
        a, b = min(self.p.shape[1]-2, max(0, int(i))), min(self.p.shape[0]-2, max(0, int(j)))
        u, v = i-a, j-b
        def at(q):
            return q[b, a]*(1-u)*(1-v)+q[b, a+1]*u*(1-v)+q[b+1, a]*(1-u)*v+q[b+1, a+1]*u*v
        p = at(self.p)
        return float((np.conj(p)*at(self.v)).imag/abs(p)**2)


def held(apart):
    """What it costs to hold a plus and a minus so far apart, once the pairs have settled"""
    s = World((200., 200.))
    s.hands = [(-apart/2, 0.), (apart/2, 0.)]
    s.put(1, -apart/2, 0.).put(-1, apart/2, 0.)
    for _ in range(60):
        s.go(1)
        s.v *= .5
    a, b = sorted(c[1] for c in s.charges)
    return [b-a, s.energy()]


def coast(speed, time=60., **kw):
    """How fast a charge that nobody pushes still goes after a while"""
    s = World(**kw).put(1, -.5*speed*time, .13, speed)
    s.go(time/2)
    a = s.charges[0][1]
    s.go(time/2)
    return (s.charges[0][1]-a)/time*2


def side(speed, start=6., end=24.):
    """How long two like charges side by side take to get from one distance to the other, with the way that they go together"""
    s = World((150., 80.)).put(1, -45. if speed else 0., -start/2, speed).put(1, -45. if speed else 0., start/2, speed)
    was = start
    while True:
        s.go(.5)
        now = abs(s.charges[0][2]-s.charges[1][2])
        if now >= end:
            return s.time-.5*(now-end)/(now-was)
        was = now


def pushed(field, time=70., step=GRID):
    """A charge at rest between far-off plates. How fast it goes, on average over each five units of time."""
    s, out, was = World((130., 80.), (0., field), step=step).put(1, -45., 0.), [], -45.
    while s.time < time and s.charges:
        s.go(5)
        if s.charges:
            out.append((s.charges[0][1]-was)/5)
            was = s.charges[0][1]
    return out


def led(sign, speed=.3, step=GRID):
    """Lead a charge that was at rest past some pairs. How much each of them turns in all, and what it would turn by if it turned as fast as the magnetic field of the charge is strong, by the usual formula. The edges are too far off to have a say."""
    s, x, turned, says = World((200., 160.), step=step).put(sign, -WAY, 0.), -WAY, [0.]*len(PLACES), [0.]*len(PLACES)
    while x < WAY-1e-9:
        v = speed*min(1., (s.time+.5)/20)
        x += .5*v
        s.hands = [(x, 0.)]
        s.go(.5)
        for i, y in enumerate(PLACES):
            turned[i] += .5*s.turning(0, y)
            says[i] += .5*float(around(sign, -x, y, v, 0.)[1])
    return [list(q) for q in zip(turned, says)]


def meet(apart=24., wait=12.):
    """A plus and a minus let go. When they meet, how fast they go just before, and the energy at the start and a while after they are gone, with nothing let out at the edges. `light` is the part of it that is then in pairs turning together, and not in how well they agree."""
    s = World(open=False).put(1, -apart/2, 0.).put(-1, apart/2, 0.)
    e, fast = s.energy(), 0.
    while s.charges:
        fast = max(fast, *(math.hypot(*c[3:]) for c in s.charges))
        s.go(1)
    when = s.time
    s.go(wait)
    r = np.maximum(np.abs(s.p), 1e-9)
    turning = sum(np.sum(((np.conj(s.p)*q).imag/r)**2) for q in (s.v, *np.gradient(s.p, s.step)))*s.step**2/2
    return dict(apart=apart, time=when, fast=fast, before=e, after=s.energy(), light=float(turning)/s.energy(), left=len(s.charges))


def circle(apart, speed, **kw):
    """A plus and a minus that start out round each other: how long until they meet, and how many turns that takes"""
    s, turns, was = World(**kw).put(1, -apart/2, 0., 0., -speed).put(-1, apart/2, 0., 0., speed), 0., 0.
    while len(s.charges) == 2:
        a, b = sorted(s.charges, key=lambda c: -c[0])
        now, near = math.atan2(b[2]-a[2], b[1]-a[1]), math.hypot(b[1]-a[1], b[2]-a[2])
        turns, was = turns+wrap(now-was)/2/math.pi, now
        s.go(.5)
    if s.charges or s.gone or near > 5:
        raise ValueError("They didn't meet")
    return [s.time, turns]


def beams(strong, both=True, time=70., step=GRID, **shape):
    """Light against light, or on its own. The most plus and minus charges that were there at once, looking after each step, and how many are left at the end."""
    s, most = World((120., 80.), step=step).light(strong, -28., **shape), [0, 0]
    if both:
        s.light(strong, 28., -1, **shape)
    while s.time < time:
        s.go(s.dt)
        n = [q for q, x, y in s.twists() if not s.outside(x, y)]
        most = max(most, [n.count(1), n.count(-1)], key=sum)
    return most+[len(s.charges)]


def build():
    return dict(held=[held(d) for d in APART], coast=[coast(v) for v in SPEEDS], fine=coast(SPEEDS[-1], step=GRID/2), side=[side(v) for v in SIDE], pushed=[pushed(f) for f in FIELDS], pushedfine=pushed(FIELDS[-1], step=GRID/2),
                led={"plus": led(1), "minus": led(-1)}, meet=meet(), round=circle(*ROUND), roundwide=circle(*ROUND, size=(200., 200.)), two=[beams(e) for e in STRONG], one=[beams(e, False) for e in STRONG],
                shapes={k: beams(.8, **q) for k, q in SHAPES.items()}, narrow=[beams(STRONG[-1], False, **NARROW), beams(STRONG[-1], False, step=GRID/2, **NARROW)])


def world():
    return dict(grid=GRID, size=list(SIZE), apart=list(APART), speeds=list(SPEEDS), side=list(SIDE), fields=list(FIELDS), strong=list(STRONG), round=list(ROUND), wave=WAVE, places=list(PLACES), way=WAY)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for charges as twists are damaged: {why}")
    def numbers(x, *shape):
        if not shape:
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        return isinstance(x, list) and len(x) == shape[0] and all(numbers(v, *shape[1:]) for v in x)
    need(isinstance(data, dict) and set(data) == {"held", "coast", "fine", "side", "pushed", "pushedfine", "led", "meet", "round", "roundwide", "two", "one", "shapes", "narrow", "set"}, "something is missing")
    need(data["set"] == world(), "they were made in another world")
    h = data["held"]
    need(numbers(h, len(APART), 2) and all(abs((b[1]-a[1])/math.log(b[0]/a[0])/2/math.pi-1) < .1 for a, b in zip(h, h[1:])), "the pull should go down as 1 over the distance")
    need(numbers(data["coast"], len(SPEEDS)) and all(abs(a/b-1) < .02 for a, b in zip(data["coast"][:-1], SPEEDS)) and numbers(data["fine"]) and abs(data["fine"]/SPEEDS[-1]-1) < .01, "a charge that nobody pushes should go on as it was")
    q = data["side"]
    need(numbers(q, len(SIDE)) and all(abs(t/q[0]*math.sqrt(1-v*v)-1) < .06 for v, t in zip(SIDE, q)), "charges that go along together should part more slowly")
    need(isinstance(data["pushed"], list) and len(data["pushed"]) == len(FIELDS) and all(isinstance(q, list) and numbers(q, len(q)) and len(q) > 8 and .5 < q[-1] < 1 for q in [*data["pushed"], data["pushedfine"]]), "a charge that was pushed is missing")
    need(set(data["led"]) == {"plus", "minus"} and all(numbers(q, len(PLACES), 2) and all(abs(a/b-1) < .03 for a, b in q) for q in data["led"].values()), "the pairs should turn as a compass says")
    need(all(a[0]*b[0] < 0 for a, b in zip(data["led"]["plus"], data["led"]["minus"])), "a minus should turn the pairs the other way")
    m = data["meet"]
    need(set(m) == {"apart", "time", "fast", "before", "after", "light", "left"} and all(numbers(v) for v in m.values()) and m["left"] == 0 and abs(m["after"]/m["before"]-1) < .02 and .9 < m["light"] <= 1, "hardly anything but light should be left when a plus and a minus meet")
    need(all(numbers(data[k], 2) and data[k][0] > 0 and .1 < data[k][1] < 1 for k in ("round", "roundwide")), "a plus and a minus should fall in before they have been round each other once")
    need(all(isinstance(data[k], list) for k in ("two", "one", "narrow")) and isinstance(data["shapes"], dict) and all(isinstance(q, list) and all(type(v) is int and v >= 0 for v in q) for q in [*data["two"], *data["one"], *data["shapes"].values(), *data["narrow"]]), "charges come in whole numbers")
    need(numbers(data["two"], len(STRONG), 3) and numbers(data["one"], len(STRONG), 3) and all(q[0] == q[1] for q in data["two"]), "charges should come in equal numbers")
    need(not any(sum(q) for q in data["one"]) and sum(data["two"][0]) == 0 < data["two"][-1][0], "two beams should make charges and one alone shouldn't")
    need(isinstance(data["shapes"], dict) and set(data["shapes"]) == set(SHAPES) and all(numbers(q, 3) and q[0] == q[1] > 0 for q in data["shapes"].values()), "two beams of any of these shapes should make charges")
    need(numbers(data["narrow"], 2, 3) and all(q[0] == q[1] > 0 for q in data["narrow"]), "a narrow beam should make charges by itself")


def main():
    data = json.loads(json.dumps(tidy(build())))
    data["set"] = world()
    check(data)
    fr.save(OUT, data)
    print(json.dumps(data))


if __name__ == "__main__":
    main()
