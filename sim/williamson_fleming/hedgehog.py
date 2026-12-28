"""Can a charge in real space be nothing but the way that the pairs point? Pairs in three dimensions, with a wheel between each two neighbours.

Fleming's pairs point at a charge: minus end first at a plus, and plus end first at a minus. Here we put in no charges. A charge is a place that the pairs all round it point away from, or towards.
On their own such pairs pull a plus and a minus together just as hard at any distance, and that is wrong for charges. So we put a wheel between each two neighbours, as Maxwell did in 1861. A wheel can turn either pair's way of pointing into the other's, and then the two agree though they point in different ways. The wheels don't like it if their turns don't cancel round a small square.
The mathematics is that of Gerard 't Hooft and Alexander Polyakov, who found in 1974 that such a thing holds together. They meant it for a magnetic charge. We read it the other way round: what they call magnetic is our electric field, and the other way round. For Maxwell's equations that makes no difference.

On each corner of a grid stands an average over many pairs, p. Its direction is the way that they point, and its length says how well they agree. On each edge there is a wheel u, a turn in space (kept as a quaternion). e is how fast a wheel turns and w how fast the pairs do.

    energy = ½e² + 4(1 - what is left of the turns round each square) + m²(½w² + ½|p - u p'|² + h²(|p|² - 1)²/8)

m sets how wide the middle of a charge is, about 1/m, and h how much the pairs want to agree. Everything else follows from this line: light, charges in whole numbers, and how they push and pull each other.
Here a grid step is 1, and so is light speed. In what we report, lengths and times are in units of 1/m.

    python -m sim.williamson_fleming.hedgehog       all of it, then packed for the lab
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"hedgehog.json"
RIM = 6                                                      # how many steps wide the edges are


def along(f, a, s=1):
    """The value one step further along a. The last three axes are space."""
    return np.roll(f, -s, a-3)


def times(a, b):
    """One turn after another"""
    return np.stack([a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]-(a[2]*b[3]-a[3]*b[2]),
                     a[0]*b[2]+a[2]*b[0]-(a[3]*b[1]-a[1]*b[3]), a[0]*b[3]+a[3]*b[0]-(a[1]*b[2]-a[2]*b[1])])


def undo(a):
    return np.stack([a[0], -a[1], -a[2], -a[3]])


def cross(a, b):
    return np.stack([a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]])


def turn(u, v, way=1):
    """v as the wheel u passes it on, or (way -1) back again"""
    t = 2*cross(u[1:], v)
    return v-way*u[0]*t+cross(u[1:], t)


def patch(corners, q=1):
    """How much of the sky, in steradians, a square takes up as seen from 0. That is the flux through it of a charge there."""
    def three(a, b, c):
        la, lb, lc = (np.sqrt((v*v).sum(0))+1e-12 for v in (a, b, c))
        return 2*np.arctan2((a*cross(b, c)).sum(0), la*lb*lc+(a*b).sum(0)*lc+(b*c).sum(0)*la+(c*a).sum(0)*lb)
    a, b, c, d = corners
    return q*(three(a, b, c)+three(a, c, d))


def stretched(x, v):
    """Places as they are for something that goes along at v, where they are stretched along its way"""
    v2 = float(np.dot(v, v))
    if v2 < 1e-10:
        return x
    g = 1/math.sqrt(1-min(v2, .96))
    return x+(g-1)/v2*sum(x[a]*v[a] for a in range(3))*np.reshape(v, (3,)+(1,)*(x.ndim-1))


def flux(corners, charges):
    """The flux through squares of all charges, that each go along steadily"""
    out = 0.
    for q, x, v in charges:
        at = np.reshape(x, (3,)+(1,)*(corners[0].ndim-1))
        out = out+patch([stretched(c-at, v) for c in corners], q)
    return out


def magnetic(x, charges):
    """The magnetic field at x of charges that go along steadily"""
    out = np.zeros_like(x)
    for q, at, v in charges:
        if np.dot(v, v) < 1e-10:
            continue
        d = x-np.reshape(at, (3,)+(1,)*(x.ndim-1))
        r = stretched(d, v)
        g = 1/math.sqrt(1-min(float(np.dot(v, v)), .96))
        out += q*g*cross(np.reshape(v, (3,)+(1,)*(x.ndim-1))*np.ones_like(d), d)/((r*r).sum(0)+.25)**1.5
    return out


class World:
    """`charges` holds one [q, place, velocity] for each charge that is there now. `field` is an even electric field from far-off plates. `hands` are places where something keeps the pairs from agreeing, so that a charge stays there. `drag` slows everything, to let it settle. Without `wheels` every pair simply wants to point as its neighbours do. If `open` is False, nothing gets out at the edges."""
    def __init__(self, size=(40, 32, 32), m=.5, h=None, dt=.35, wheels=True, open=True, field=(0., 0., 0.)):
        self.n, self.m, self.h, self.dt, self.wheels, self.open, self.field = size, m, m if h is None else h, dt, wheels, open, field
        self.time, self.count, self.drag, self.hands, self.charges, self.gone = 0., 0, 0., [], [], []
        line = [np.arange(k)-(k-1)/2 for k in size]
        self.x = np.stack(np.meshgrid(*line, indexing="ij"))
        f4 = np.float32
        self.u, self.e = np.zeros((3, 4, *size), f4), np.zeros((3, 3, *size), f4)
        self.p, self.w = np.zeros((3, *size), f4), np.zeros((3, *size), f4)
        self.u[:, 0] = 1
        self.p[2] = 1
        self.edges, self.squares = np.ones((3, *size), f4), np.ones((3, *size), f4)        # 0 for those that would stick out
        for a in range(3):
            last = [slice(None)]*3
            last[a] = -1
            self.edges[(a, *last)] = 0
            for b in range(3):
                if b != a:
                    self.squares[(b, *last)] = 0
        near = np.min(np.stack([np.minimum(self.x[a]-line[a][0], line[a][-1]-self.x[a]) for a in range(3)]), 0)
        self.f = (np.clip(1-near/RIM, 0, 1)**2*open).astype(f4)
        self.rim = np.nonzero(self.f > 0)
        self.beyond()

    # --- What is there at first ----------------------------------------------------------------
    def fill(self, charges, seed=1):
        """Put in charges (q, x, y, z). To begin with all pairs point the same way, and the wheels do the rest. Then let it settle with `settle`."""
        self.charges = [[q, np.array(c, float), np.zeros(3)] for q, *c in charges]
        up, agree = np.array([.0123, .0317, 1.]), np.ones(self.n)
        up = (up/np.linalg.norm(up)).reshape(3, 1, 1, 1)*np.ones_like(self.x)
        angle = np.zeros((3, *self.n))
        for q, c, _ in self.charges:
            d = self.x-c.reshape(3, 1, 1, 1)
            r = np.sqrt((d*d).sum(0))
            agree *= np.tanh(.8*self.m*r)
            for a in range(3):
                b = d.copy()
                b[a] += 1
                s, t = d/r, b/np.sqrt((b*b).sum(0))
                angle[a] += 2*q*np.arctan2((s*cross(t, up)).sum(0), 1+(s*t).sum(0)+(t*up).sum(0)+(up*s).sum(0))
        for a in range(3):                                   # the far-off plates
            angle[a] += self.field[(a+1) % 3]*self.x[(a+2) % 3]
        rng = np.random.default_rng(seed)
        self.u[:, 0], self.u[:, 1:3], self.u[:, 3] = np.cos(angle/2), 0, np.sin(angle/2)
        self.u[:, 0] = np.where(self.edges > 0, self.u[:, 0], 1)
        self.u[:, 3] *= self.edges
        self.e = (.02*rng.standard_normal(self.e.shape)*(1-agree)*self.edges[:, None]).astype(np.float32)
        self.p[:] = 0
        self.p[2] = agree
        self.beyond()
        return self

    def fan(self, apart):
        """For pairs without wheels: a plus and a minus on the x axis, with the pairs pointing away from one and towards the other"""
        x, y, z = self.x
        r = np.sqrt(y*y+z*z)+1e-9
        t = np.arctan2(r, x+apart/2)-np.arctan2(r, x-apart/2)
        agree = np.tanh(.8*self.m*np.hypot(r, x+apart/2))*np.tanh(.8*self.m*np.hypot(r, x-apart/2))
        self.p[:] = np.stack([np.cos(t), np.sin(t)*y/r, np.sin(t)*z/r])*agree
        self.charges = [[1, np.array([-apart/2, 0, 0]), np.zeros(3)], [-1, np.array([apart/2, 0, 0]), np.zeros(3)]]
        return self

    def settle(self, time=30., hold=True):
        self.drag, hands = .3, self.hands
        self.hands = [c[1].copy() for c in self.charges] if hold else hands
        self.go(time)
        self.drag, self.hands, self.time = 0., hands, 0.
        for c in self.charges:
            c[2][:] = 0
        return self

    # --- The edges -----------------------------------------------------------------------------
    def beyond(self):
        """What the edges would feel from open space, given where the charges are and how they go"""
        self.out = []
        if not (self.wheels and self.open):
            return
        there = self.charges+self.gone
        for a in range(3):
            for b in range(3):
                if a == b:
                    continue
                sign = 1 if (a+1) % 3 == b else -1
                for side in (0, -1):
                    cut = [slice(None)]*3
                    cut[b] = side
                    x = self.x[(slice(None), *cut)].copy()
                    if side == 0:
                        x[b] -= 1
                    one, two = np.zeros((3, 1, 1)), np.zeros((3, 1, 1))
                    one[a], two[b] = 1, 1
                    self.out.append((a, cut, (-1 if side == 0 else 1)*(sign*self.field[3-a-b]+flux([x, x+one, x+one+two, x+two], there))))
        self.wind = []
        x = self.x[(slice(None), *self.rim)]
        for a in range(3):
            y = x.copy()
            y[a] += .5
            self.wind.append(magnetic(y, there)[a].astype(np.float32))

    # --- One step after another ------------------------------------------------------------------
    def round(self):
        """What is left of the turns round each square"""
        out = []
        for c in range(3):
            a, b = (c+1) % 3, (c+2) % 3
            out.append(times(times(self.u[a], along(self.u[b], a)), undo(times(self.u[b], along(self.u[a], b)))))
        return out

    def step(self):
        dt, u, p = self.dt, self.u, self.p
        agree = 1.
        for x in self.hands:
            agree = agree-5*np.exp(-((self.x-np.reshape(x, (3, 1, 1, 1)))**2).sum(0)*self.m**2/1.2).astype(np.float32)
        g = -(self.h**2/2)*((p*p).sum(0)-agree)*p
        f = np.zeros_like(self.e)
        for a in range(3):
            q = turn(u[a], along(p, a))
            k = (q-p)*self.edges[a]
            g += k-along(turn(u[a], k, -1), a, -1)
            f[a] = self.m**2*cross(p, q)
        slow = 1/(1+dt*self.drag)
        self.w = (self.w+dt*g)*slow/(1+.5*dt*self.f)
        if self.wheels:
            for c, r in enumerate(self.round()):
                a, b = (c+1) % 3, (c+2) % 3
                v = 2*r[1:]*self.squares[c]
                f[a] -= v-along(turn(u[b], v, -1), b, -1)
                f[b] += v-along(turn(u[a], v, -1), a, -1)
            for a, cut, v in self.out:                       # in the edges the pairs all point along z, and v is what the squares that stick out would add
                f[(a, 2, *cut)] -= v
            self.e = (self.e+dt*f)*self.edges[:, None]*slow
            if self.open:
                k = self.f[self.rim]*.5*dt
                n = p[(slice(None), *self.rim)]
                n = n/np.sqrt((n*n).sum(0))
                for a in range(3):
                    s = (slice(None), *self.rim)
                    self.e[a][s] = (self.e[a][s]+k*self.wind[a]*n)/(1+k)
                self.e *= self.edges[:, None]
            half = self.e*(dt/2)
            z = np.sqrt((half*half).sum(1))+1e-12
            r = np.concatenate([np.cos(z)[:, None], (np.sin(z)/z)[:, None]*half], 1)
            for a in range(3):
                t = times(r[a], u[a])
                u[a] = t/np.sqrt((t*t).sum(0))
        self.p = p+dt*self.w
        self.time += dt
        self.count += 1
        if self.count % 4 == 0:
            self.follow(4*dt)
            self.beyond()

    def go(self, time):
        for _ in range(round(time/self.dt)):
            self.step()
        return self

    # --- What there is to see --------------------------------------------------------------------
    def pointing(self):
        return self.p/np.maximum(np.sqrt((self.p**2).sum(0)), 1e-6)

    def electric(self):
        """The electric field through each square"""
        n = self.pointing()
        return np.stack([2*(r[1:]*n).sum(0) for r in self.round()])*self.squares

    def turning(self):
        """How fast each wheel turns about the way that the pairs point: the magnetic field along each edge"""
        return (self.e*self.pointing()[None]).sum(1)

    def whole(self):
        """The charge in each cube: how often the pairs round it point every way there is, with the wheels allowed for. It is always a whole number."""
        n = self.pointing().astype(float)
        z = np.sqrt(np.maximum((1+n[2])/2, 1e-12))
        k = np.stack([z+0j, (n[0]+1j*n[1])/2/z])
        angle = []
        for a in range(3):
            u, q = self.u[a], along(k, a)
            s = u[0]*q[0]+1j*(u[3]*q[0]+(u[1]-1j*u[2])*q[1])
            t = u[0]*q[1]+1j*((u[1]+1j*u[2])*q[0]-u[3]*q[1])
            angle.append(np.angle(np.conj(k[0])*s+np.conj(k[1])*t))
        out = np.zeros(self.n)
        for c in range(3):
            a, b = (c+1) % 3, (c+2) % 3
            v = angle[a]+along(angle[b], a)-along(angle[a], b)-angle[b]
            v = (v-2*math.pi*np.rint(v/2/math.pi))*self.squares[c]
            out += (along(v, c)-v)/2/math.pi
        out[-1], out[:, -1], out[:, :, -1] = 0, 0, 0
        return np.rint(out).astype(int)

    def follow(self, dt):
        """See where the charges are now and how fast they go. One that has left through an edge goes on steadily, as far as the edges know."""
        q = self.whole()
        found = [(int(q[tuple(i)]), self.x[(slice(None), *i)]+.5) for i in np.argwhere(q)]
        inside = [n/2-1-.7*RIM for n in self.n]
        found = [(k, x) for k, x in found if all(abs(x[a]) < inside[a] for a in range(3))]
        lost = np.maximum(0, 1-(self.p**2).sum(0))**2
        keep = []
        for c in self.gone:
            c[1] = c[1]+c[2]*dt
        for c in self.charges:
            near = [t for t in found if t[0] == c[0]]
            t = min(near, key=lambda t: float(((t[1]-c[1])**2).sum())) if near else None
            if t is not None and np.linalg.norm(t[1]-c[1]) < 3*dt+3:
                found = [o for o in found if o is not t]
                lo = [max(0, int(t[1][a]-self.x[(a, 0, 0, 0)]-3/self.m)) for a in range(3)]
                box = tuple(slice(lo[a], lo[a]+int(6/self.m)+2) for a in range(3))
                x = self.x[(slice(None), *box)]
                weight = lost[box]*np.exp(-((x-t[1].reshape(3, 1, 1, 1))**2).sum(0)*self.m**2/1.5)
                at = (x*weight).sum((1, 2, 3))/weight.sum()
                v = c[2]+min(1., dt/4)*((at-c[1])/dt-c[2])
                keep.append([c[0], at, v*min(1., .97/max(1e-9, float(np.linalg.norm(v))))])
                continue
            c[1] = c[1]+c[2]*dt
            if any(abs(c[1][a]) >= inside[a] for a in range(3)):
                self.gone.append(c)
        self.charges = keep+[[k, x.astype(float), np.zeros(3)] for k, x in found]

    def parts(self):
        """Where the energy is: in wheels that turn, in squares that don't close, in pairs that turn or change, in neighbours that don't agree through their wheel, and in pairs that don't agree at one place"""
        m2 = self.m**2
        apart = sum(float((((turn(self.u[a], along(self.p, a))-self.p)*self.edges[a])**2).sum()) for a in range(3))
        return dict(magnetic=float((self.e**2).sum())/2, electric=4*sum(float(((1-r[0])*self.squares[c]).sum()) for c, r in enumerate(self.round())),
                    moving=m2*float((self.w**2).sum())/2, apart=m2*apart/2, unlike=m2*self.h**2/8*float((((self.p**2).sum(0)-1)**2).sum()))

    def energy(self):
        return sum(self.parts().values())
