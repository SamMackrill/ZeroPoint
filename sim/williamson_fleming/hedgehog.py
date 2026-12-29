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


def magnetic(x, charges, soft=.25):
    """The magnetic field at x of charges that go along steadily. `soft` keeps it from getting too strong right at a charge."""
    out = np.zeros_like(x)
    for q, at, v in charges:
        if np.dot(v, v) < 1e-10:
            continue
        d = x-np.reshape(at, (3,)+(1,)*(x.ndim-1))
        r = stretched(d, v)
        g = 1/math.sqrt(1-min(float(np.dot(v, v)), .96))
        out += q*g*cross(np.reshape(v, (3,)+(1,)*(x.ndim-1))*np.ones_like(d), d)/((r*r).sum(0)+soft)**1.5
    return out


class World:
    """`charges` holds one [q, place, velocity] for each charge that is there now. `field` is an even electric field from far-off plates. `hands` are places where something keeps the pairs from agreeing, so that a charge stays there. `drag` slows everything, to let it settle. Without `wheels` every pair simply wants to point as its neighbours do. If `open` is False, nothing gets out at the edges."""
    def __init__(self, size=(40, 32, 32), m=.5, h=None, dt=.35, wheels=True, open=True, field=(0., 0., 0.)):
        self.n, self.m, self.h, self.dt, self.wheels, self.open, self.field = size, m, m if h is None else h, dt, wheels, open, field
        self.time, self.count, self.drag, self.grip, self.hands, self.charges, self.gone = 0., 0, 0., 5., [], [], []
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
        self.fixed = np.ones(size, f4)                       # 0 where pairs can't change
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
                s, t = d/np.maximum(r, 1e-9), b/np.maximum(np.sqrt((b*b).sum(0)), 1e-9)        # a charge may sit right on a place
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
        self.p[:] = -np.stack([np.cos(t), np.sin(t)*y/r, np.sin(t)*z/r])*agree
        self.charges = [[1, np.array([-apart/2, 0, 0]), np.zeros(3)], [-1, np.array([apart/2, 0, 0]), np.zeros(3)]]
        return self

    def loops(self, v):
        """Let the wheels round each square turn by v, all the same way round. Magnetic field lines made like that close on themselves."""
        for c in range(3):
            a, b, k = (c+1) % 3, (c+2) % 3, (v[c]*self.squares[c]).astype(np.float32)
            self.e[a] -= k-along(turn(self.u[b], k, -1), b, -1)
            self.e[b] += k-along(turn(self.u[a], k, -1), a, -1)

    def light(self, strong, x, way=1, wave=25., long=14., wide=12.):
        """Put in a beam of light around (x, 0, 0) that goes to the right (way 1) or left (-1), before anything else is there. `strong` is its electric field where it is strongest."""
        k = 2*math.pi/wave
        def turned(d):
            return strong/k*np.sin(k*d)*np.exp(-(d/long)**2/2-(np.hypot(self.x[1]+.5, self.x[2])/wide)**4/2)
        angle = 2*np.arctan2(self.u[1, 3], self.u[1, 0])+turned(self.x[0]-x)*self.edges[1]
        self.u[1, 0], self.u[1, 3] = np.cos(angle/2), np.sin(angle/2)
        v = np.zeros_like(self.e)
        v[2, 2] = -way*turned(self.x[0]+.5-x)
        self.loops(v)
        return self

    def shake(self, much, seed=1):
        """Set the wheels turning at random, a little, when there is nothing but light. The pairs turn a little too, so that no magnetic field line has an end."""
        self.loops(much/2*np.random.default_rng(seed).standard_normal(self.e.shape))
        self.w += cross(self.ends(), self.p)/(self.m**2*(self.p*self.p).sum(0))
        return self

    def ends(self):
        """How much magnetic field begins at each place, for each way that a pair can point. The rule keeps it as it is, except at the edges. There should be none, since nothing here could make it."""
        out = -self.m**2*cross(self.p, self.w)
        for a in range(3):
            out += self.e[a]-along(turn(self.u[a], self.e[a], -1), a, -1)
        return out

    def settle(self, time=30., after=0.):
        """Let it come to rest. The charges are held for the first part."""
        self.drag, hands = .3, self.hands
        self.hands = [c[1].copy() for c in self.charges]
        self.go(time)
        self.hands = hands
        self.go(after)
        self.drag, self.time = 0., 0.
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
            agree = agree-self.grip*np.exp(-((self.x-np.reshape(x, (3, 1, 1, 1)))**2).sum(0)*self.m**2/1.2).astype(np.float32)
        g = -(self.h**2/2)*((p*p).sum(0)-agree)*p
        f = np.zeros_like(self.e)
        for a in range(3):
            q = turn(u[a], along(p, a))
            k = (q-p)*self.edges[a]
            g += k-along(turn(u[a], k, -1), a, -1)
            f[a] = self.m**2*cross(p, q)
        slow = 1/(1+dt*self.drag)
        self.w = (self.w+dt*g)*slow/(1+.5*dt*self.f)*self.fixed
        if self.wheels:
            for c, r in enumerate(self.round()):
                a, b = (c+1) % 3, (c+2) % 3
                v = 2*r[1:]*self.squares[c]
                f[a] -= v-along(turn(u[b], v, -1), b, -1)
                f[b] += v-along(turn(u[a], v, -1), a, -1)
            for a, cut, v in self.out:                       # v is what the squares that stick out would add, about the way that the pairs there point
                n = p[(slice(None), *cut)]
                f[(a, slice(None), *cut)] -= v*n/np.sqrt((n*n).sum(0))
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
        up, z = n[2] >= 0, np.sqrt((1+abs(n[2]))/2)          # one way to write it down for pairs that point up, and another for those that point down
        k = np.stack([np.where(up, z, (n[0]-1j*n[1])/2/z), np.where(up, (n[0]+1j*n[1])/2/z, z)])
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
        return dict(magnetic=float((self.e**2).sum())/2, electric=4*sum(float(((r[1:]**2).sum(0)/np.maximum(1+r[0], 1e-6)*self.squares[c]).sum()) for c, r in enumerate(self.round())),
                    moving=m2*float((self.w**2).sum())/2, apart=m2*apart/2, unlike=m2*self.h**2/8*float((((self.p**2).sum(0)-1)**2).sum()))

    def energy(self):
        return sum(self.parts().values())

    def light_energy(self):
        """The part of the energy that is in light: in wheels that turn about the way that the pairs point"""
        return .5*float((self.electric()**2).sum()+(self.turning()**2).sum())

    def outside(self):
        """The energy of the charges' electric field beyond the edges, by the usual formula"""
        def level(x):
            return sum(q/np.sqrt(((x-np.reshape(c, (3,)+(1,)*(x.ndim-1)))**2).sum(0)) for q, c, _ in self.charges)
        out = 0.
        for c in range(3):
            a, b = (c+1) % 3, (c+2) % 3
            one, two = np.zeros((3, 1, 1)), np.zeros((3, 1, 1))
            one[a], two[b] = 1, 1
            for side in (0, -1):
                cut = [slice(None)]*3
                cut[a], cut[b], cut[c] = slice(0, -1), slice(0, -1), side
                x = self.x[(slice(None), *cut)]
                out += (1 if side else -1)*float((level(x+one/2+two/2)*flux([x, x+one, x+one+two, x+two], self.charges)).sum())/2
        return out


# --- The runs. A charge's middle is 1/m wide, and a grid step is m of that. We watch every four steps, when we know where the charges are. ---
M, LOOK = .5, 1.4
APART = (12, 16, 20, 24)                                     # in grid steps: how far apart we hold a plus and a minus, or two alike
DROP = (12, 16, 20, 24)                                      # how far apart we let go of them, with wheels and without
SPEEDS = (.2, .4, .6)                                        # that we lead a charge up to before we let go
RINGS = (3, 6, 12)                                           # half the width of square rings of wheels that we lead a charge through
WAY = 20.                                                    # from so far before to so far after
STRONG = (.2, .3, .35, .4, .5, .6)                           # the electric field of the light
SHAPES = dict(waves=dict(wave=18.), pulse=dict(long=9.), narrow=dict(wide=7.))   # other beams of light
PUSH = .03                                                   # and of plates that push a charge
ROOMS = (8, 16, 26, 40)                                      # how much more room we give some runs, to see what the edges do


def alone(m=M, size=40):
    """A charge at rest: its energy, and the electric field on a line through it, square by square"""
    s = World((size,)*3, m).fill([(1, 0., 0., 0.)]).settle(20, 30)
    f, i = s.electric()[0], (size-1)//2
    at = s.charges[0][1]
    x = [float(s.x[0, i+k, 0, 0]-at[0]) for k in range(1, size//2-2)]
    c = [[s.charges[0][0], at, np.zeros(3)]]
    want = []
    for k in range(1, size//2-2):
        p = s.x[:, i+k, i, i]
        want.append(float(flux([p, p+(0, 1, 0), p+(0, 1, 1), p+(0, 0, 1)], c)))
    return dict(m=m, energy=s.energy()+s.outside(), at=[v*m for v in x], field=[float(f[i+k, i, i])/m**2 for k in range(1, size//2-2)], says=[v/m**2 for v in want])


def held(q, apart):
    """What it costs to hold a plus and a charge q so far apart: how far they are, and the energy"""
    s = World((apart+26, 30, 30)).fill([(1, -apart/2, 0., 0.), (q, apart/2, 0., 0.)]).settle(44.8)
    a, b = (c[1] for c in s.charges)
    return [float(np.linalg.norm(a-b)), s.energy()+s.outside()]


def drop(apart, wheels, room=0, open=True):
    """A plus and a minus let go at rest: how long until they meet"""
    if wheels:
        s = World((apart+44+room, 32+room, 32+room), open=open).fill([(1, -apart/2, 0., 0.), (-1, apart/2, 0., 0.)]).settle(28)
        s.hands = []
    else:
        s = World((apart+36, 40, 40), wheels=False).fan(apart)
        for _, x, _ in s.charges:                            # nothing else would hold the two apart while the rest settles
            s.fixed[((s.x-x.reshape(3, 1, 1, 1))**2).sum(0) < 9] = 0
        s.drag = .3
        s.go(2.8)
        s.drag, s.time, s.fixed = 0., 0., np.ones(s.n, np.float32)
    while s.charges and s.time < 250:
        s.go(LOOK)
    return s.time


def lead(s, x, speed, over=28.):
    """Take a charge that rests at x along with a hand, faster and faster"""
    start, v = s.time, 0.
    while v < speed-1e-9:
        v = min(speed, speed*(s.time+s.dt-start)/over)
        x += s.dt*v
        s.hands = [(x, 0., 0.)]
        s.step()
    return x


def thrown(speed, room=0):
    """A charge that is led up to a speed and let go. How fast it goes from then on, over each 14 units of time."""
    x = -32.
    s = World((88, 28+room, 28+room)).fill([(1, x, 0., 0.)]).settle(28)
    lead(s, x, speed)
    s.hands = []
    s.go((-s.count % 4)*s.dt)
    out = []
    for _ in range(5):
        was = s.charges[0][1][0]
        s.go(14)
        out.append(float(s.charges[0][1][0]-was)/14)
    return out


def pushed(m=M, size=(92, 28, 28)):
    """A charge at rest between far-off plates that push it. How fast it goes, for each 20 steps in time."""
    s, out = World(size, m, field=(PUSH*m*m/M/M, 0, 0)).fill([(1, 13.-size[0]/2, 0., 0.)]).settle(28), []
    s.hands = [s.charges[0][1].copy()]
    while s.charges and s.charges[0][1][0] < size[0]/2-16:
        s.grip = max(0., 5*(1-s.time/14))
        t, was = s.time, s.charges[0][1][0]
        s.go(7)
        if s.charges:
            out.append([(s.time+t)/2*m, float(s.charges[0][1][0]-was)/7])
    return out


def ring(s, r):
    """The edges of a square ring round the x axis: (site, direction, which way round)"""
    n, i = s.n, s.n[0]//2
    a, b, c, d = n[1]//2-r, n[1]//2+r, n[2]//2-r, n[2]//2+r
    return [((i, y, z), 1, w) for z, w in ((c, 1), (d, -1)) for y in range(a, b)]+[((i, y, z), 2, w) for y, w in ((b, 1), (a, -1)) for z in range(c, d)]


def led(sign, speed=.3):
    """Lead a charge that was at rest through rings of wheels. How often the wheels of each ring turn, all together and about the way that their pairs point, and what the magnetic field of such a charge says."""
    s = World((int(2*WAY)+30, 37, 37)).fill([(sign, -WAY, 0., 0.)]).settle(28)
    rings = [ring(s, r) for r in RINGS]
    x, turned, says = -WAY, [0.]*len(RINGS), [0.]*len(RINGS)
    places = [np.array([s.x[(slice(None), *i)]+.5*np.eye(3)[a] for i, a, _ in q]).T for q in rings]
    while x < WAY-1e-9:
        v = speed*min(1., (s.time+s.dt)/28)
        x += s.dt*v
        s.hands = [(x, 0., 0.)]
        s.step()
        w = s.turning()
        for j, q in enumerate(rings):
            turned[j] += s.dt*sum(k*float(w[(a, *i)]) for i, a, k in q)
            b = magnetic(places[j], [[sign, np.array([x, 0., 0.]), np.array([v, 0., 0.])]], 0.)
            says[j] += s.dt*sum(k*float(b[a, n]) for n, (i, a, k) in enumerate(q))
    return [[len(q), t/2/math.pi, y/2/math.pi] for q, t, y in zip(rings, turned, says)]


def meet(apart=14):
    """A plus and a minus let go, with nothing let out at the edges. When they meet, the energy before and after, and how much of it is light then."""
    s = World((60, 44, 44), open=False).fill([(1, -apart/2, 0., 0.), (-1, apart/2, 0., 0.)]).settle(28)
    e, track = s.energy(), []
    while s.charges and s.time < 200:
        track.append([s.time, float(np.linalg.norm(s.charges[0][1]-s.charges[-1][1]))])
        s.go(LOOK)
    when = s.time
    s.go(14)
    return dict(apart=apart*M, time=when*M, before=e, after=s.energy(), light=s.light_energy()/s.energy(), left=int(np.abs(s.whole()).sum()), track=[[t*M, d*M] for t, d in track])


def beams(strong, both=True, seed=1, much=.02, time=70., **shape):
    """Light against light, or on its own, with the wheels shaken a little at random. The most plus and minus charges at once, and how many are left at the end. We take the smaller of the counts at two looks in a row, so that one that only flickers up doesn't count, and leave out the edges. They needn't be the same charges at both looks."""
    s = World((96, 40, 40)).light(strong, -24., **shape)
    if both:
        s.light(strong, 24., -1, **shape)
    s.shake(much, seed)
    s.beyond()
    most, n = [0, 0], [0, 0]
    while s.time < time:
        s.go(LOOK)
        q, was = s.whole()[RIM:-RIM, RIM:-RIM, RIM:-RIM], n
        n = [int((q > 0).sum()), int((q < 0).sum())]
        most = max(most, [min(a, b) for a, b in zip(was, n)], key=sum)
    return most+n


def shaped(k):
    return beams(STRONG[-2], **SHAPES[k])


def jobs():
    """Every run, with the name that it goes by"""
    out = [("alone", alone, ()), ("fine", alone, (.35, 56)), ("finest", alone, (.25, 72))]
    out += [(f"held/{q}/{d}", held, (q, d)) for q in (-1, 1) for d in APART]+[(f"drop/{d}/{k}", drop, (d, bool(k))) for d in DROP for k in (1, 0)]+[(f"thrown/{v}", thrown, (v,)) for v in SPEEDS]
    out += [("pushed", pushed, ()), ("pushedfine", pushed, (.35, (128, 36, 36))), ("led/1", led, (1,)), ("led/-1", led, (-1,)), ("meet", meet, ())]
    out += [("roomyalone", alone, (M, 40+ROOMS[2])), ("roomythrown", thrown, (SPEEDS[1], ROOMS[2])), ("shut", drop, (DROP[1], True, ROOMS[2], False))]+[(f"rooms/{r}", drop, (DROP[1], True, r)) for r in ROOMS]
    out += [(f"two/{e}", beams, (e,)) for e in STRONG]+[(f"one/{e}", beams, (e, False)) for e in STRONG]+[("again", beams, (STRONG[-2], True, 2)), ("calm", beams, (STRONG[-2], True, 1, .002))]+[(f"shapes/{k}", shaped, (k,)) for k in SHAPES]
    return out


def run(job):
    name, what, given = job
    return name, what(*given)


def build(workers=3):
    from concurrent.futures import ProcessPoolExecutor
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        for name, got in pool.map(run, jobs()):
            print(name, json.dumps(tidy(got))[:200], flush=True)
            at, *keys = name.split("/")
            if keys:
                out.setdefault(at, []).append([keys[0] if at == "shapes" else float(keys[0]) if len(keys) == 1 else [float(k) for k in keys], got])
            else:
                out[at] = got
    for k in ("fine", "finest", "roomyalone"):
        out[k] = {"m": out[k]["m"], "energy": out[k]["energy"]}
    held = [[k, [round(x, 5) for x in v]] for k, v in out["held"]]          # we want small differences between these
    return tidy(out) | {"held": held}


def world():
    return dict(m=M, apart=list(APART), drop=list(DROP), speeds=list(SPEEDS), rings=list(RINGS), way=WAY, strong=list(STRONG), push=PUSH, rooms=list(ROOMS))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for charges in real space are damaged: {why}")
    def numbers(x, *shape):
        if not shape:
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        return isinstance(x, list) and len(x) == shape[0] and all(numbers(v, *shape[1:]) for v in x)
    need(isinstance(data, dict) and set(data) == {"alone", "fine", "finest", "held", "drop", "thrown", "pushed", "pushedfine", "led", "meet", "two", "one", "again", "calm", "shapes", "roomyalone", "roomythrown", "shut", "rooms", "set"}, "something is missing")
    need(data["set"] == world(), "they were made in another world")
    a = data["alone"]
    need(set(a) == {"m", "energy", "at", "field", "says"} and all(numbers(a[k], len(a["at"])) for k in ("at", "field", "says")) and all(abs(f/w-1) < .015 for x, f, w in zip(a["at"], a["field"], a["says"]) if x > 2.5), "the field should fall to a quarter when the distance doubles")
    need(numbers(data["roomyalone"]["energy"]) and abs(data["roomyalone"]["energy"]/a["energy"]-1) < .001, "more room should make no difference to a charge at rest")
    need(all(numbers(data[k]["energy"]) and abs(data[k]["energy"]/4/math.pi/data[k]["m"]/1.238-1) < .012 for k in ("alone", "fine", "finest")), "a charge should have the energy that others have worked out")
    h = data["held"]
    need(numbers([v for _, v in h], 2*len(APART), 2) and [k for k, _ in h] == [[q, d] for q in (-1, 1) for d in APART], "a pair that was held apart is missing")
    for q, rows in ((-1, h[:len(APART)]), (1, h[len(APART):])):
        rows = [v for _, v in rows]
        need(all(abs((b[1]-a[1])/(4*math.pi*q*(1/b[0]-1/a[0]))-1) < .1 for a, b in zip(rows, rows[1:])), "the pull and the push should be those of charges")
    d = data["drop"]
    need([k for k, _ in d] == [[a, k] for a in DROP for k in (1, 0)] and all(numbers(v) and 0 < v < 250 for _, v in d) and all(d[i][1] > 3*d[i+1][1] for i in range(0, len(d), 2)), "without wheels a plus and a minus should rush together")
    rooms = data["rooms"]
    need([k for k, _ in rooms] == list(ROOMS) and numbers([v for _, v in rooms], len(ROOMS)) and numbers(data["shut"]) and all(abs(v/data["shut"]-1) < .15 for v in [d[2][1], *(v for _, v in rooms)]), "the edges shouldn't matter to when a plus and a minus meet")
    need(all(numbers(v, 5) and max(v[1:])-min(v[1:]) < .05 and v[-1] > .7*s for s, v in [*data["thrown"], [SPEEDS[1], data["roomythrown"]]]) and len(data["thrown"]) == len(SPEEDS), "a charge that is let go should go on")
    need(all(isinstance(data[k], list) and len(data[k]) > 6 and numbers(data[k], len(data[k]), 2) and .7 < data[k][-1][1] < 1 for k in ("pushed", "pushedfine")), "a charge that was pushed is missing")
    need([k for k, _ in data["led"]] == [1, -1] and all(numbers(v, len(RINGS), 3) for _, v in data["led"]) and all(abs(t/w-1) < .02 for _, v in data["led"] for _, t, w in v[1:]), "the wheels should turn as the magnetic field says")
    need(all(abs(x[1]+y[1]) < .01 < abs(x[1]) for x, y in zip(data["led"][0][1], data["led"][1][1])), "a minus should turn the wheels the other way")
    m = data["meet"]
    need(set(m) == {"apart", "time", "before", "after", "light", "left", "track"} and all(numbers(v) for k, v in m.items() if k != "track") and numbers(m["track"], len(m["track"]), 2) and m["left"] == 0 and abs(m["after"]/m["before"]-1) < .03 and .1 < m["light"] < .4, "no charge should be left when a plus and a minus meet")
    need(all(numbers([v for _, v in data[k]], len(STRONG), 4) for k in ("two", "one")) and numbers(data["again"], 4) and numbers(data["calm"], 4) and [k for k, _ in data["shapes"]] == list(SHAPES) and all(numbers(v, 4) for _, v in data["shapes"]), "a run with light is missing")
    need(not any(sum(v[:2]) for _, v in data["one"]) and sum(data["two"][0][1][:2]) == 0 < data["two"][-1][1][0] and all(abs(v[0]-v[1]) < 2 for _, v in data["two"]), "two beams should make charges and one alone shouldn't")


def main():
    data = json.loads(json.dumps(build()))
    data["set"] = world()
    OUT.with_suffix(".tmp").write_text(json.dumps(data), encoding="utf-8")
    check(data)
    OUT.with_suffix(".tmp").unlink()
    fr.save(OUT, data)


if __name__ == "__main__":
    main()
