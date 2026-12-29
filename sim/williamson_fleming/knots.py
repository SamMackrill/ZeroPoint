"""Can a knot in the way that the pairs point hold itself together? Pairs in three dimensions without charges and without wheels, that all point up far away.

In 1867 William Thomson, later Lord Kelvin, thought that atoms are knotted rings in the aether. In 1997 John Williamson and Martin van der Mark drew the electron as light that goes twice round a loop. Here we ask whether pairs can make such a ring that lasts.
Pick a way to point, say east. The places where pairs point east make a closed loop, or now and then two. So do the places where they point west, and the loops of the two ways are linked like a chain. They can only come apart if somewhere the pairs round one small place come to point every way there is. In our study of charges in real space that is a charge.
But a ring can still shrink until it is smaller than the gap between two pairs. If pairs only want to point as their neighbours do, it does. So we also let it cost energy when the four pairs round a small square take in much of the sky. In our study of charges in real space that is just the field that pairs make, if there are no wheels to make up for it. It is as strong as the square is small, so it keeps the ring from shrinking.
The mathematics is that of Ludvig Faddeev, who thought of it in 1975. With Antti Niemi he found in 1997 that such rings hold together. That these are Fleming's pairs is our own idea.

    energy = sum over neighbours |p - p'|² + sum over small squares (how much of the sky the four pairs take in)²

in units in which both parts weigh the same. That sets the unit of length. For energies we use the unit of others who have worked on this, 32π²√2.
To let a ring settle, we let the pairs swing, and stop them all whenever they begin to swing against what drives them. What the pairs weigh when they turn doesn't matter for where they end up. We choose it so that waves nowhere go faster than light.

    python -m sim.williamson_fleming.knots       all of it, then packed for the lab
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy
from sim.williamson_fleming.hedgehog import cross

OUT = Path(__file__).with_name("output")/"knots.json"
UNIT = 32*math.pi**2*math.sqrt(2)
STEP = .3                                                    # a step in time, in grid steps
SWING = .4                                                   # and one by the whole equation
NEAR = 3.5                                                   # how far from the middle we count spin as the knot's own
# How we start each. (a, b) is a ring: `a` counts how often the pairs twist on the way round it, and b how often the loops go round before they close. `knot` is a trefoil.
KINDS = dict(one=dict(a=1, b=1), two=dict(a=2, b=1), double=dict(a=1, b=2), three=dict(a=3, b=1, size=1.7), seven=dict(knot=(2, 1, 3, 2), size=2.2))
WIDE = dict(one=11., two=12., double=12., three=13., seven=16.)   # how wide a box we give it
OTHERS = dict(one=1.204, two=1.967, double=1.13*1.967, three=2.754, seven=5.242)   # what Paul Sutcliffe got for the energy in 2007


def dot(a, b):
    return (a*b).sum(0)


def cut(a, s):
    """All of space, but only the part s along direction a"""
    q = [slice(None)]*4
    q[a+1] = s
    return tuple(q)


def map_(x, a=1, b=1, knot=None, size=1.4):
    """Two complex numbers for each place. Their ratio says which way the pair there points."""
    r = np.sqrt(dot(x, x))+1e-9
    f = math.pi*np.exp(-(r/size/1.6)**1.5)
    one, two = (x[0]+1j*x[1])/r*np.sin(f), np.cos(f)+1j*np.sin(f)*x[2]/r
    if knot:
        c, d, p, q = knot
        return one**c*two**d, one**p+two**q
    return one**a, two**b


def steep(f, h):
    """How f changes along each of the three directions of space, but 0 at the edges"""
    out = []
    for a in range(3):
        d = np.zeros_like(f)
        d[(..., *cut(a, slice(1, -1))[1:])] = (f[(..., *cut(a, slice(2, None))[1:])]-f[(..., *cut(a, slice(None, -2))[1:])])/2/h
        out.append(d)
    return out


def pointing(over, under):
    """The way that a pair points: up where `over` is 0, and down where `under` is 0"""
    m, w = abs(over)**2+abs(under)**2, 2*over*np.conj(under)
    return (np.stack([w.real, w.imag, abs(under)**2-abs(over)**2])/m).astype(np.float32)


class Pairs:
    """`p` is the way that each pair points, on a grid with steps of h. At the edges they all point up. If they are `bare`, what the squares take in costs nothing."""
    def __init__(self, wide, h=.25, bare=False):
        n = (np.ones(3)*np.asarray(wide)/h).round().astype(int)+1
        self.h, self.bare, self.dt, self.time, self.settling, self.last = h, bare, STEP*h, 0., False, math.inf
        self.x = np.stack(np.meshgrid(*[(np.arange(k)-(k-1)/2)*h for k in n], indexing="ij"))
        self.p = np.zeros((3, *n), np.float32)
        self.p[2] = 1
        self.v = np.zeros_like(self.p)

    def ring(self, **kind):
        self.p = pointing(*map_(self.x+.013, **kind))
        return self.shut()

    def two_rings(self, first, second, turn=0.):
        """Two single rings at two places. `turn` is by how much all pairs of the second are turned round first."""
        a, b = map_(self.x-np.reshape(first, (3, 1, 1, 1))+.013)
        c, d = map_(self.x-np.reshape(second, (3, 1, 1, 1))+.013)
        self.p = pointing(a*d+np.exp(1j*turn)*c*b, b*d)
        return self.shut()

    def shut(self):
        for a in range(3):
            for s in (0, -1):
                self.p[cut(a, s)] = np.array([0, 0, 1.]).reshape(3, 1, 1)
        return self

    def shake(self, much, seed):
        """Turn the pairs at random by about `much`, in patches about 1 wide"""
        n, rng = self.p.shape[1:], np.random.default_rng(seed)
        k = sum(np.reshape(np.fft.fftfreq(m, self.h)*2*math.pi, [-1 if i == a else 1 for i in range(3)])**2 for a, m in enumerate(n))
        f = np.stack([np.fft.ifftn(np.fft.fftn(rng.standard_normal(n))*np.exp(-k*.18)).real for _ in range(3)])
        self.p = (self.p+much*f/f.std()*np.exp(-dot(self.x, self.x)/16)).astype(np.float32)
        self.p /= np.sqrt(dot(self.p, self.p))
        self.v[:] = 0
        return self.shut()

    def slide(self, much, turn=0.):
        """Shift the upper half by `much` one way and the lower half the other way, all smoothly and less further out. `turn` says which way."""
        x, h = self.x, self.h
        away = np.zeros_like(x)
        away[:2] = much*np.tanh(x[2])*np.exp(-dot(x, x)/12)*np.array([math.cos(turn), math.sin(turn)]).reshape(2, 1, 1, 1)
        n = np.array(self.p.shape[1:])
        at = (x-away)/h+((n-1)/2).reshape(3, 1, 1, 1)
        self.p = sample(self.p, at.reshape(3, -1)).reshape(self.p.shape).astype(np.float32)
        self.p /= np.sqrt(dot(self.p, self.p))
        self.v[:] = 0
        return self.shut()

    def sky(self):
        """For each square, the two triangles that we cut it into: their corners, and what each takes in is 2 atan2(over, under)"""
        lo, hi, out = slice(None, -1), slice(1, None), []
        for a, b in ((1, 2), (2, 0), (0, 1)):
            at = [tuple(q) for q in ([slice(None)]*4 for _ in range(4))]
            for i, (s, t) in enumerate(((lo, lo), (hi, lo), (hi, hi), (lo, hi))):
                q = list(at[i])
                q[a+1], q[b+1] = s, t
                at[i] = tuple(q)
            A, B, C, D = (self.p[q] for q in at)
            out.append([((at[0], at[1], at[2]), (A, B, C)), ((at[0], at[2], at[3]), (A, C, D))])
        return out

    def push(self):
        """The two parts of the energy, and which way each pair is pushed"""
        p, h, g = self.p, self.h, np.zeros_like(self.p)
        near = sky = 0.
        for a in range(3):
            d = p[cut(a, slice(1, None))]-p[cut(a, slice(None, -1))]
            near += float((d*d).sum())*h
            g[cut(a, slice(None, -1))] += 2*h*d
            g[cut(a, slice(1, None))] -= 2*h*d
        if not self.bare:
            for square in self.sky():
                parts, all_ = [], 0.
                for at, t in square:
                    side = cross(t[1], t[2])
                    over, under = dot(t[0], side), 1+dot(t[0], t[1])+dot(t[1], t[2])+dot(t[2], t[0])
                    all_ = all_+2*np.arctan2(over, under)
                    parts.append((at, t, side, over, under))
                sky += float((all_*all_).sum())/h
                for at, t, side, over, under in parts:
                    k = -4*all_/h/(over*over+under*under+1e-9)
                    for i, c in enumerate((side, cross(t[2], t[0]), cross(t[0], t[1]))):
                        g[at[i]] += k*(under*c-over*(t[(i+1) % 3]+t[(i+2) % 3]))
        g = g/h**3
        g -= dot(g, p)*p
        for a in range(3):
            g[cut(a, 0)] = g[cut(a, -1)] = 0
        return near/UNIT, sky/UNIT, g

    def weighed(self, g):
        """How fast the pairs start to turn if they are pushed by g. Where neighbours differ much they are heavier, just so that nothing goes faster than light."""
        if self.bare:
            return g
        m = np.zeros((6, *self.p.shape[1:]), np.float32)
        m[0] = m[3] = m[5] = 1
        for d in steep(self.p, self.h):
            c = cross(d, self.p)
            for k, (i, j) in enumerate(((0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2))):
                m[k] += c[i]*c[j]
        a, b, c, d, e, f = m
        A, B, C, D, E, F = d*f-e*e, c*e-b*f, b*e-c*d, a*f-c*c, b*c-a*e, a*d-b*b
        return np.stack([A*g[0]+B*g[1]+C*g[2], B*g[0]+D*g[1]+E*g[2], C*g[0]+E*g[1]+F*g[2]])/(a*A+b*B+c*C)

    def step(self):
        """One step. It gives back the energy before. If the pairs are `settling`, stop them all when they have begun to swing against what drives them. (Not whenever the energy rises: it does that by rounding too, and then a knot that slides very slowly would never get anywhere.) Where a knot comes undone the pairs jump, and the energy with them, so then take shorter steps for a while."""
        near, sky, g = self.push()
        if self.settling:
            jump = near+sky > 1.0002*self.last
            if jump or float((self.v*g).sum()) < 0:
                self.v[:] = 0
            self.dt = max(self.dt/2, STEP*self.h/64) if jump else min(1.1*self.dt, STEP*self.h)
            self.last = near+sky
        self.v += self.dt/2*self.weighed(g)
        self.v -= dot(self.v, self.p)*self.p
        self.v *= np.minimum(1, .3/self.dt/np.maximum(np.sqrt(dot(self.v, self.v)), 1e-9))
        self.p = self.p+self.dt*self.v
        self.p /= np.sqrt(dot(self.p, self.p))
        self.time += self.dt
        return near+sky

    def settle(self, steps=250, watch=None):
        """Let it come to rest. It gives back the energy at each step, or what `watch` says after each step."""
        self.settling, self.last, out = True, math.inf, []
        for _ in range(steps):
            e = self.step()
            out.append(watch() if watch else e)
        self.settling, self.dt = False, STEP*self.h
        return out

    def turned(self, rate, near=math.inf):
        """Set the pairs turning about the upright, `rate` times in 2π units of time, those further off than `near` ever slower. The loops then run round the ring just as fast."""
        self.v = (rate*np.exp(-(dot(self.x, self.x)/near**2)**2)*np.stack([-self.p[1], self.p[0], 0*self.p[0]])).astype(np.float32)
        return self

    def drive(self):
        """How fast each pair speeds up, by the whole equation. `weighed` leaves out how the weight of the pairs changes as they turn, which matters if they turn fast. Here it is all in, so energy and spin are kept."""
        p, v, h = self.p, self.v, self.h
        f = self.push()[2]/2
        for a, (d, w) in enumerate(zip(steep(p, h), steep(v, h))):
            c, q = cross(d, p), cross(w, p)+cross(d, v)
            much = dot(v, c)
            f = f+much*(cross(v, d)-q)-steep(much*cross(p, v), h)[a]-dot(q, v)*c
        out = self.weighed(f-dot(f, p)*p)-dot(v, v)*p
        for a in range(3):
            out[cut(a, 0)] = out[cut(a, -1)] = 0
        return out.astype(np.float32)

    def swing(self):
        """One step by the whole equation (Runge and Kutta's of fourth order)."""
        p, v, t, ks = self.p, self.v, SWING*self.h, []
        for part in (0, .5, .5, 1):
            if ks:
                self.p, self.v = p+part*t*ks[-1][0], v+part*t*ks[-1][1]
            ks.append((self.v, self.drive()))
        self.p, self.v = (q+t/6*(ks[0][i]+2*ks[1][i]+2*ks[2][i]+ks[3][i]) for i, q in enumerate((p, v)))
        self.p /= np.sqrt(dot(self.p, self.p))
        self.v -= dot(self.v, self.p)*self.p
        self.time += t

    def moving(self):
        """The energy of the pairs' turning"""
        return float(sum((dot(self.v, c)**2).sum() for c in (cross(d, self.p) for d in steep(self.p, self.h)))+dot(self.v, self.v).sum())*self.h**3/UNIT

    def spin(self, within=math.inf):
        """The spin about the upright, in these units. `within` counts only what is no further from the middle than that."""
        p, v, w = self.p, self.v, np.stack([-self.p[1], self.p[0], 0*self.p[0]])
        t = dot(v, w)
        for d in steep(p, self.h):
            c = cross(d, p)
            t = t+dot(v, c)*dot(w, c)
        return 2*float((t*(dot(self.x, self.x) < within**2)).sum())*self.h**3/UNIT

    def energy(self):
        return sum(self.push()[:2])

    def field(self):
        """How much of the sky each square takes in: the field that the pairs make"""
        out = np.zeros_like(self.p)
        for c, square in enumerate(self.sky()):
            q = [slice(None, -1)]*3
            q[c] = slice(None)
            out[(c, *q)] = sum(2*np.arctan2(dot(t[0], cross(t[1], t[2])), 1+dot(t[0], t[1])+dot(t[1], t[2])+dot(t[2], t[0])) for _, t in square)
        return out

    def charges(self):
        """How many charges there are: small cubes of the grid round which the pairs point every way there is. There a line of pairs that point one way can end, so nothing ties the loops any more."""
        f = self.field()
        out = sum(np.roll(f[c], -1, c)-f[c] for c in range(3))[:-1, :-1, :-1]
        return int(np.abs(np.rint(out/4/math.pi)).sum())

    def linked(self):
        """How often the loop of all pairs that point one way is linked with that of any other. In a smooth world it is a whole number (Whitehead 1947)."""
        f, h = self.field(), self.h
        # The fluxes sit on squares. Bring them to the middles of the cubes, and look for what they go round.
        b = np.stack([(f[c]+np.roll(f[c], -1, c))/2 for c in range(3)])/h**2
        k = np.stack(np.meshgrid(*[np.fft.fftfreq(n, h)*2*math.pi for n in b.shape[1:]], indexing="ij"))
        s, k2 = np.stack([np.fft.fftn(v) for v in b]), dot(k, k)
        k2[0, 0, 0] = 1
        a = np.stack([np.fft.ifftn(v).real for v in 1j*cross(k, s)/k2])
        return -float((a*b).sum())*h**3/16/math.pi**2


def sample(f, x):
    """f at any places x (3 by many), in grid steps"""
    i = np.clip(np.floor(x).astype(int), 0, np.array(f.shape[1:])[:, None]-2)
    u, out = x-i, 0.
    for k in range(8):
        b = np.array([k >> a & 1 for a in range(3)])
        out = out+np.prod(np.where(b[:, None], u, 1-u), 0)*f[(slice(None), *(i+b[:, None]))]
    return out


def loop(s, way, start, step=.4, most=4000):
    """The loop of all pairs that point in the direction `way`, found near a place to start from. A list of places, or None if it runs off."""
    p, d = s.p, np.stack([np.gradient(s.p, axis=a+1) for a in range(3)])
    side = np.linalg.svd(np.asarray(way)[None])[2][1:]
    def slopes(x):
        return np.stack([sample(d[a], x[:, None])[:, 0] for a in range(3)])
    def back(x, times):
        """Go to the nearest place where they point just that way. It also gives back which way the loop runs there."""
        for _ in range(times):
            move = np.linalg.pinv(side@slopes(x).T, rcond=1e-3)@(side@sample(p, x[:, None])[:, 0])
            x = x-move*min(1, 1/max(1e-9, np.linalg.norm(move)))
            if np.any(x < 1) or np.any(x > np.array(p.shape[1:])-2):
                return None, None
        t = np.cross(*(side@slopes(x).T))
        return (x, t/np.linalg.norm(t)) if sample(p, x[:, None])[:, 0]@way > .5 else (None, None)
    x, t = back(np.array(start, float), 40)
    if x is None:
        return None
    out, far = [x], 0.
    while len(out) < most:
        k = step
        while True:                                          # shorter steps where it bends, so that we don't change over to another loop that comes near
            y, u = back(x+k*t, 3)
            if y is not None and u@t > .9 and np.linalg.norm(y-x) < 1.5*k:
                break
            k /= 2
            if k < step/20:
                return None
        x, t, far = y, u, far+k
        if far > 3 and np.linalg.norm(x-out[0]) < k*.75:
            return np.array(out)
        out.append(x)
    return None


def loops(s, way):
    """All the loops of pairs that point that way"""
    # Only a cube whose corners point to either side of that way, both up and down and left and right, can have such a pair in it.
    out, tried, there = [], [], np.tensordot(way, s.p, 1)[:-1, :-1, :-1] > 0
    for k in np.linalg.svd(np.asarray(way)[None])[2][1:]:
        v = np.tensordot(k, s.p, 1)
        corners = np.stack([v[a:v.shape[0]-1+a, b:v.shape[1]-1+b, c:v.shape[2]-1+c] for a in (0, 1) for b in (0, 1) for c in (0, 1)])
        there &= (corners.min(0) <= 0) & (corners.max(0) >= 0)
    for x in np.argwhere(there)+.5:
        if any(np.linalg.norm(q-x, axis=1).min() < 2 for q in out) or any(np.linalg.norm(q-x) < 3 for q in tried):
            continue
        tried.append(x)
        q = loop(s, way, x)
        if q is not None and all(np.linalg.norm(r-q[0], axis=1).min() > .8 for r in out):
            out.append(q)
    return out


def link(a, b):
    """How often two closed loops are linked, by the formula of Gauss"""
    da, db = np.roll(a, -1, 0)-a, np.roll(b, -1, 0)-b
    r = (a+da/2)[:, None]-(b+db/2)[None]
    return float((np.cross(da[:, None], db[None])*r).sum(-1).__truediv__(np.linalg.norm(r, axis=-1)**3).sum())/4/math.pi


def rounds(q, middle):
    """How often a closed loop goes round the upright line through the middle"""
    a = np.arctan2(q[:, 1]-middle[1], q[:, 0]-middle[0])
    d = np.roll(a, -1)-a
    return int(round(float(((d+math.pi) % (2*math.pi)-math.pi).sum())/2/math.pi))


def length(q):
    return float(np.linalg.norm(np.roll(q, -1, 0)-q, axis=1).sum())


def colours(q):
    """A whole number that tells knots apart: 1 for a loop that isn't knotted, and 3 for a trefoil (the "determinant" of the knot). Look at the loop from one side. Where it crosses itself, twice the number of the upper strand should be the sum of the numbers of the two lower ones. We count the ways to do that."""
    q = (q-q.mean(0))@np.linalg.qr(np.random.default_rng(5).standard_normal((3, 3)))[0]
    n, r = len(q), np.roll(q, -1, 0)-q
    i, j = np.triu_indices(n, 2)
    cross2 = lambda a, b: a[:, 0]*b[:, 1]-a[:, 1]*b[:, 0]
    w = cross2(r[i], r[j])
    w = np.where(w == 0, 1e-30, w)
    s, t = cross2(q[j]-q[i], r[j])/w, cross2(q[j]-q[i], r[i])/w
    hit = (s >= 0) & (s < 1) & (t >= 0) & (t < 1) & ~((i == 0) & (j == n-1))
    i, j, s, t = i[hit], j[hit], s[hit], t[hit]
    if len(i) < 3:
        return 1
    first = q[i, 2]+s*r[i, 2] > q[j, 2]+t*r[j, 2]            # is the first one on top?
    under, over = np.where(first, j+t, i+s), np.where(first, i+s, j+t)
    cuts, m = np.sort(under), np.zeros((len(i), len(i)))
    for k, (a, b) in enumerate(zip(under, over)):            # Strand number c ends at cut number c
        c = int(np.searchsorted(cuts, a))
        for strand, v in ((int(np.searchsorted(cuts, b)) % len(cuts), 2), (c, -1), ((c+1) % len(cuts), -1)):
            m[k, strand] += v
    return int(round(abs(np.linalg.det(m[1:, 1:]))))


def toward(lean, turn):
    """A direction: how far it leans over from straight up, and which way"""
    return np.array([math.sin(lean)*math.cos(turn), math.sin(lean)*math.sin(turn), math.cos(lean)])


# --- The runs --------------------------------------------------------------------------------------
# In degrees. Nearer to upright the loops are long, and run through parts where all pairs point nearly the same way. At 140 the double loop just falls in two, so there we can't follow it.
LEANS = tuple(v for v in range(20, 180, 10) if v != 140)
WAYS = tuple(.7+i*math.pi/3 for i in range(6))               # and which way they lean
SHAKES, SEEDS = (.3, .4, .5), (1, 2, 3, 4, 5, 6)             # how hard we shake the double loop, and how often
NUDGE, WAY = 1., math.pi/4                                   # how far we slide the upper half of a knot one way and its lower half the other way, and which way
TOPPLE = ((.3, 12.), (.3, 17.), (.25, 17.), (.2, 17.), (.3, 22.))   # grids and boxes to watch the double loop fall over in
SPUN = dict(wide=27., h=.3, rate=.5, near=4., time=22)       # how we set a knot turning
TIP = .15                                                    # how far we slide its halves for that
LATER = 2000                                                 # how many steps we watch it for after shaking it
FINE = dict(one=.15, two=.15, double=.15, three=.2, seven=.2)   # finer grids
LIVE = (.3, .36)                                             # the grids of the live picture
TURNS = (0, 90, 180)                                         # by how much we turn all pairs of the second ring first
ABOVE, BESIDE = 4., 6.                                       # how far apart two rings start
HBAR = 197.327/1.43996*8*math.pi/UNIT                        # Planck's constant over 2 pi in our units, if a charge from which all pairs point away is that of an electron


def rest(name, h=.25, wide=None):
    """Let one settle: its energy in two parts, and how often its loops are linked"""
    s = Pairs(wide or WIDE[name], h).ring(**KINDS[name])
    s.settle()
    near, sky, _ = s.push()
    return dict(energy=near+sky, sky=sky, linked=s.linked())


def middle(s):
    return (np.array(s.p.shape[1:])-1)/2


def turns(s, lean=100):
    """How often each loop goes round, for pairs that lean over by so much two opposite ways"""
    return [sorted(abs(rounds(q, middle(s))) for q in loops(s, toward(math.radians(lean), t))) for t in (.7, .7+math.pi)]


def shape(name):
    """For each lean and each way to lean, the loops of pairs that point that way: how often each goes round, how long it is, and which knot. How often the loops of two ways are linked, and how wide the ring is where pairs point straight down."""
    s = Pairs(WIDE[name]).ring(**KINDS[name])
    s.settle()
    out = [[lean, [[[abs(rounds(q, middle(s))), length(q)*s.h, colours(q)] for q in loops(s, toward(math.radians(lean), t))] for t in WAYS]] for lean in LEANS]
    a, b = (loops(s, toward(math.radians(100), t)) for t in (.7, 3.8))
    core = [q for q in loops(s, toward(math.radians(179), .7))]
    return dict(loops=out, link=abs(sum(link(i, j) for i in a for j in b)), core=float(np.mean([np.hypot(*(q-middle(s)).T[:2]).mean() for q in core]))*s.h)


def after(s, steps):
    """Let it settle: the energy at first, the most charges there were at any step, and at the end the energy, the charges, how often the loops are linked, and how often each goes round"""
    e, most = s.energy(), max([s.charges(), *s.settle(steps, s.charges)])
    return dict(start=e, most=most, end=s.energy(), charges=s.charges(), linked=s.linked(), rounds=turns(s))


def shaken(much, seed):
    """The double loop, shaken and left to settle. If it comes back, we watch it for longer: after how many steps has it fallen over, if at all?"""
    s = Pairs(WIDE["double"]).ring(**KINDS["double"])
    s.settle()
    out = after(s.shake(much, seed), 500)
    if out["charges"]:
        return out
    return {**out, **later(s)}


def later(s):
    """Watch it settle on until its loops go round once. It gives back the steps that took, or 0 if it hasn't, and the energy at the end."""
    for n in range(100, LATER+1, 100):
        if s.settle(100)[-1] < 2.2 and turns(s) == [[1], [1]]:
            s.settle(500)
            return dict(fell=n, last=s.energy())
    return dict(fell=0, last=s.energy())


def nudged(name, h=.25):
    """A knot whose upper and lower halves were slid apart sideways, left to settle"""
    s = Pairs(WIDE[name], h).ring(**KINDS[name])
    s.settle()
    return after(s.slide(NUDGE, WAY), 3000)


def apart(s):
    """How far one of the two rings on which pairs point straight down lies to the side of the other. None if there aren't two any more."""
    q = [v.mean(0) for v in loops(s, toward(math.radians(178), .7))]
    return float(np.hypot(*(q[0]-q[1])[:2]))*s.h if len(q) == 2 else None


def topple(h, wide):
    """Slide the halves of the double loop apart by very little, and let it swing on by itself"""
    s = Pairs(wide, h).ring(**KINDS["double"])
    s.settle()
    return watched(s.slide(TIP, WAY))


def spun(name, tip=0.):
    """Set the pairs near a knot turning about the upright, slide its halves apart by `tip`, and leave it to itself. The box is so wide that no wave comes back from its edges in this time."""
    s = Pairs(SPUN["wide"], SPUN["h"]).ring(**KINDS[name])
    s.settle()
    if tip:
        s.slide(tip, WAY)
    return watched(s.turned(SPUN["rate"], SPUN["near"]), SPUN["time"], name == "double")


def watched(s, time=60, two=True):
    """For each unit of time as it swings: how far apart its two rings are (until they are one, if it has `two`), the spin that is still near it, and all the energy that there is"""
    s.time, apart_, spin, energy = 0., [], [], []
    for t in range(time+1):
        while s.time < t-1e-6:
            s.swing()
        gap = apart(s) if two else 0
        if gap is None:
            break
        apart_.append(gap), spin.append(s.spin(NEAR)), energy.append(s.energy()+s.moving())
    return dict(apart=apart_, spin=spin, energy=energy, fell=t if two and gap is None else 0)


def bare(name, h=.25):
    """If what the squares take in costs nothing: the energy and how many pairs' worth of space points down, until none does"""
    s = Pairs(WIDE[name], h).ring(**KINDS[name])
    s.settle()
    s.bare, s.time, track = True, 0., []
    s.v[:] = 0
    while s.time < 12 and (not track or track[-1][2] > 0):
        e = s.step()
        track.append([s.time, e, float((s.p[2] < 0).sum())*h**3])
    return dict(time=s.time, track=track[::4]+[track[-1]])


def joined(way, turn):
    """Two single rings, one above the other (2) or side by side (0), let go"""
    far, wide = ABOVE if way == 2 else BESIDE, [12., 12., 12.]
    wide[way] += far
    s, d = Pairs(wide), np.eye(3)[way]*far/2
    return after(s.two_rings(d, -d, math.radians(turn)), 700)


def turning(name):
    """If all pairs turn about the upright at once, the loops run round. How fast do they have to go at the ring's own distance for half of Planck's constant (over 2 pi), next to light? We take the ring as it is at rest."""
    s = Pairs(WIDE[name]).ring(**KINDS[name])
    s.settle()
    s.turned(1)                                              # once in 2 pi
    weight = dot(s.v, s.v)+sum(dot(s.v, cross(d, s.p))**2 for d in steep(s.p, s.h))
    has = s.spin()
    away = math.sqrt(float((weight*(s.x[0]**2+s.x[1]**2)).sum()/weight.sum()))
    return dict(spin=has, away=away, speed=HBAR/2/has*away)


def jobs():
    """Every run, with the name that it goes by"""
    out = [(f"{what.__name__}/{k}", what, (k,)) for k in KINDS for what in (rest, shape)]+[(f"fine/{k}", rest, (k, h)) for k, h in FINE.items()]
    out += [(f"live/{h}", rest, ("one", h)) for h in LIVE]+[("roomy", rest, ("one", .25, 16.))]+[(f"bare/{k}", bare, (k,)) for k in ("one", "double", "seven")]
    out += [(f"turning/{k}", turning, (k,)) for k in ("one", "double", "three")]+[(f"nudged/{k}", nudged, (k,)) for k in KINDS]
    out += [(f"topple/{h}/{w}", topple, (h, w)) for h, w in TOPPLE]+[("spun/one", spun, ("one",)), ("spun/double", spun, ("double", TIP))]+[(f"shaken/{m}/{n}", shaken, (m, n)) for m in SHAKES for n in SEEDS]
    return out+[(f"{k}/{t}", joined, (w, t)) for k, w in (("above", 2), ("beside", 0)) for t in TURNS]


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
            if at in ("shaken", "topple", "above", "beside"):
                out.setdefault(at, []).append([*map(float, keys), got])
            elif keys:
                out.setdefault(at, {})[keys[0]] = got
            else:
                out[at] = got
    return tidy(out)


def world():
    return dict(fine=FINE, live=list(LIVE), ways=list(WAYS), shakes=list(SHAKES), seeds=list(SEEDS), nudge=NUDGE, topple=[list(v) for v in TOPPLE], spun=SPUN, tip=TIP, near=NEAR, later=LATER, turns=list(TURNS), above=ABOVE, beside=BESIDE, hbar=HBAR, others=OTHERS)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for knots of pairs are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for knots of pairs are damaged: {why}")
    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    def count(x):
        return number(x, 0) and x == int(x)
    def settled(x, times):
        return set(x) == {"energy", "sky", "linked"} and number(x["energy"], 0) and number(x["sky"], .4*x["energy"], .6*x["energy"]) and number(x["linked"], times-.03*times, times+.03*times)
    need(isinstance(data, dict) and set(data) == {"rest", "fine", "live", "roomy", "shape", "bare", "turning", "nudged", "topple", "spun", "shaken", "above", "beside", "set"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(world()))), "they were made in another world")
    times, E = dict(one=1, two=2, double=2, three=3, seven=7), {k: v["energy"] for k, v in data["rest"].items()}
    need(all(set(data[k]) == set(KINDS) and all(settled(v, times[n]) for n, v in data[k].items()) for k in ("rest", "fine")), "a knot is missing, or its loops aren't linked as they should be")
    need(all(0 < v["energy"]/OTHERS[n]-1 < .035 and abs(v["energy"]/E[n]-1) < .007 for n, v in data["fine"].items()), "a knot should have about the energy that others have worked out")
    need(set(data["live"]) == {str(h) for h in LIVE} and all(settled(v, 1) and abs(v["energy"]/E["one"]-1) < .01 for v in [*data["live"].values(), data["roomy"]]), "the grid and the room should make little difference")
    need(E["two"] < E["double"] < 2*E["one"], "the double loop should cost more than a ring with two twists, and less than two rings")
    shapes = data["shape"]
    need(set(shapes) == set(KINDS) and all(number(v["link"], times[n]-.02, times[n]+.02) and number(v["core"], .8, 3) and [a for a, _ in v["loops"]] == list(LEANS) and all(len(ways) == len(WAYS) and all(q and all(len(l) == 3 and count(l[0]) and number(l[1], 5, 80) and count(l[2]) for l in q) for q in ways) for _, ways in v["loops"]) for n, v in shapes.items()), "the loops of a knot are missing")
    def all_loops(name, says):
        need(all([[l[0], l[2]] for l in q] == says(a) for a, ways in shapes[name]["loops"] for q in ways), f"the loops of `{name}` aren't as the lab says")
    all_loops("double", lambda a: [[2, 1]] if a < 140 else [[1, 1], [1, 1]])
    for n in ("one", "two", "three"):
        all_loops(n, lambda a: [[1, 1]])
    need(all(all([[l[0], l[2]] for l in q] in ([[[2, 3]]] if a >= 60 else [[[1, 1], [1, 1]]] if a <= 40 else [[[2, 3]], [[1, 1], [1, 1]]]) for q in ways) for a, ways in shapes["seven"]["loops"]), "most loops of the trefoil should be trefoils")
    need(set(data["bare"]) == {"one", "double", "seven"} and all(number(v["time"], 0, 6) and all(len(r) == 3 and all(number(x, 0) for x in r) for r in v["track"]) and v["track"][-1][2] == 0 < v["track"][0][2] for v in data["bare"].values()), "without the cost of a field a knot should shrink until it is gone")
    need(set(data["turning"]) == {"one", "double", "three"} and all(set(v) == {"spin", "away", "speed"} and number(v["spin"], 0) and number(v["away"], 1, 5) and number(v["speed"], 3) for v in data["turning"].values()), "a knot should have to turn faster than light")
    def came(v, name="double", within=.002):
        """Did it end as that knot, with no charge at any time after we let go?"""
        return v["most"] == v["charges"] == 0 and abs(v["end"]/(E[name] if name else 2*E["one"])-1) < within and abs(v["linked"]-2) < .03 and v["rounds"] == {"double": [[2], [2]], "two": [[1], [1]], None: [[0, 0], [0, 0]]}[name]
    def whole(v):
        return set(v)-{"fell", "last"} == {"start", "most", "end", "charges", "linked", "rounds"} and number(v["start"], 0) and number(v["end"], 0, v["start"]) and count(v["most"]) and count(v["charges"]) and v["charges"] <= v["most"] and number(v["linked"], -.1, 7.1)
    rows = data["shaken"]
    need([r[:2] for r in rows] == [[m, n] for m in SHAKES for n in SEEDS] and all(whole(v) for *_, v in rows), "a run with shaking is missing")
    need(all(came(v) != (v["most"] > 0) for *_, v in rows), "the double loop should come back at first just if no charges came up")
    need(all(("fell" in v) == came(v) for *_, v in rows) and all(count(v["fell"]) and v["fell"] and abs(v["last"]/E["two"]-1) < .01 for *_, v in rows if came(v)), "the double loop should fall over later on")
    need(any(came(v) and v["start"] > 2*E["double"] for *_, v in rows), "the double loop should stand hard shaking")
    n = data["nudged"]
    need(set(n) == set(KINDS) and all(whole(v) and v["most"] == 0 and abs(v["end"]/E["two" if k == "double" else k]-1) < .01 and abs(v["linked"]-times[k]) < .03*times[k] for k, v in n.items()) and n["double"]["rounds"] == [[1], [1]], "every knot but the double loop should come back if we slide its halves apart")
    t = data["topple"]
    def swung(v):
        return set(v) == {"apart", "spin", "energy", "fell"} and all(len(v[k]) == len(v["apart"]) and all(number(x) for x in v[k]) for k in v if k != "fell") and count(v["fell"]) and v["fell"] in (0, len(v["apart"])) and max(v["energy"])/min(v["energy"]) < 1.002
    need([[h, w] for h, w, _ in t] == [list(v) for v in TOPPLE] and all(swung(v) and number(v["fell"], 15, 60) and v["apart"][-1] > .4 for *_, v in t), "the double loop should fall over, whatever the grid and the box")
    need(max(v["fell"] for _, w, v in t if w > 12) < min(v["fell"] for _, w, v in t if w == 12), "it should fall over sooner in a bigger box")
    n = data["spun"]
    need(set(n) == {"one", "double"} and all(swung(v) and 0 < v["spin"][10] < .5*v["spin"][0] for v in n.values()) and len(n["one"]["spin"]) == SPUN["time"]+1 and 15 < n["double"]["fell"] <= SPUN["time"], "a knot that turns should give off its spin, and the double loop should still fall over")
    for way, ends in (("above", ("double",)*3), ("beside", (None, "two", "two"))):
        need([t for t, _ in data[way]] == list(TURNS) and all(whole(v) and came(v, end, .005) for (_, v), end in zip(data[way], ends)), "two rings should end up as the study says")


def main():
    data = json.loads(json.dumps(build()))
    data["set"] = json.loads(json.dumps(tidy(world())))
    OUT.with_suffix(".tmp").write_text(json.dumps(data), encoding="utf-8")
    check(data)
    OUT.with_suffix(".tmp").unlink()
    fr.save(OUT, data)


if __name__ == "__main__":
    main()
