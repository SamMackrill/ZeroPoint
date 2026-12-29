"""Could protons be knots in Fleming's pairs? Pairs that hold on to their neighbours, tied so that nothing can comb them out.

In "Two whole turns" (`belt.py`) pairs can be turned any way, and each wants to stay as it is compared with its neighbours. Here every pair is turned about the line that runs from it to one place. Far away it isn't turned at all, and right at that place it is turned by one whole turn, so that it is as it was. Then no small change can comb the pairs out.
Tony Skyrme found this in 1961, and took such knots for protons and neutrons. We write the way a pair is turned as four numbers whose squares add up to one: the cosine of half the angle, and its sine times the line that it is turned about. (So a pair and the same pair after one whole turn count as two ways here. After two they are the same.)

    energy = over neighbours, how much they differ, squared + over small squares of the grid, how much of all the ways to be turned the pairs round it take in, squared + 2 hold² (1 - the cosine)

The first two are as in our study of knots (`knots.py`). The last is as in `keep.py`: each pair would rather not be turned, and by itself it swings at the rate `hold`. In one unit of time light goes one unit of length. Energies are over 12π², the least that one knot could have without a hold.

    python -m sim.williamson_fleming.nuclei       all of it, then packed for the lab
"""
from __future__ import annotations

import json
import math

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr, knots
from sim.williamson_fleming.atom import tidy
from sim.williamson_fleming.knots import cut, dot

OUT = knots.OUT.with_name("nuclei.json")
UNIT, STEP = 12*math.pi**2, .4
STIFF = 1.     # It costs more if two neighbours differ by very much, so that a knot can't slip through between them. On a fine grid that never matters.
# What we know of a proton, and of the lightest thing that pulls protons and neutrons together, the pion: energies in MeV, lengths in fm
PROTON, SIZE, PION, HC = 938.27, .841, 138., 197.327
S3 = math.sqrt(3)
B7 = 7/math.sqrt(5)
# Which way round the pairs are turned in each direction from the middle, as one number over another. The fits are those of Conor Houghton, Nicholas Manton and Paul Sutcliffe (1998).
MAPS = {1: lambda z: (z, 1+0*z), 2: lambda z: (z*z, 1+0*z), 3: lambda z: (z**3-S3*1j*z, S3*1j*z*z-1), 4: lambda z: (z**4+2*S3*1j*z*z+1, z**4-2*S3*1j*z*z+1),
        5: lambda z: (z*(z**4+3.94*z*z+3.07), 3.07*z**4-3.94*z*z+1), 6: lambda z: (z**4+.16j, z*z*(.16j*z**4+1)), 7: lambda z: (B7*z**6-7*z**4-B7*z*z-1, z*(z**6+B7*z**4+7*z*z-B7)), 8: lambda z: (z**6-.14, z*z*(.14*z**6+1))}


def times(a, b):
    """First turned as b says, and then as a says"""
    return np.stack([a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2], a[0]*b[2]+a[2]*b[0]+a[3]*b[1]-a[1]*b[3], a[0]*b[3]+a[3]*b[0]+a[1]*b[2]-a[2]*b[1]])


def solve(c, s, f):
    """x, if (c - s) x = f, for a matrix of ten numbers s[i, j] at each place, the same across, and a number c"""
    a, y, x = {k: (c if k[0] == k[1] else 0)-v for k, v in s.items()}, list(f), [None]*4
    for k in range(4):
        for i in range(k+1, 4):
            w = a[k, i]/a[k, k]
            for j in range(i, 4):
                a[i, j] = a[i, j]-w*a[k, j]
            y[i] = y[i]-w*y[k]
    for k in (3, 2, 1, 0):
        for j in range(k+1, 4):
            y[k] = y[k]-a[k, j]*x[j]
        x[k] = y[k]/a[k, k]
    return np.stack(x)


class Pairs:
    """Pairs on a grid that can be turned any way. `p` says how each is turned, and `v` how fast that changes."""
    def __init__(self, wide, h, hold, bare=False):
        self.h, self.hold, self.bare, self.time = h, hold, bare, 0.
        n = [2*round(w/2/h)+1 for w in (wide if isinstance(wide, (tuple, list)) else (wide,)*3)]
        self.x = np.stack(np.meshgrid(*((np.arange(k)-(k-1)/2)*h for k in n), indexing="ij")).astype(np.float32)
        self.p = np.zeros((4, *n), np.float32)
        self.p[0] = 1
        self.v = 0*self.p

    # --- Tying ---------------------------------------------------------------------------------------
    def tie(self, count, size=None, at=(0, 0, 0), turn=0., about=(0, 0, 1), mirror=False, squeeze=1.):
        """Tie a knot, or several in one, on top of what is there. First we turn it about an axis. `squeeze` makes it shorter along x."""
        size, x = size or 1.15*count**.4, self.x-np.array(at, np.float32)[:, None, None, None]
        x = np.stack([x[0]*squeeze, x[1], x[2]])
        r = np.sqrt(dot(x, x))+1e-6
        a, b = MAPS[count]((x[0]+1j*x[1])/(r+x[2]+1e-6))
        n, w, f = np.abs(a)**2+np.abs(b)**2, 2*np.conj(b)*a, 2*np.arctan((size/r)**2)*np.exp(-.7*np.maximum(0, r-size))
        line = np.stack([w.real, w.imag, np.abs(b)**2-np.abs(a)**2])/n
        q = np.concatenate([np.cos(f)[None], (-1 if mirror else 1)*np.sin(f)*line])
        t = np.array([math.cos(turn/2), *(math.sin(turn/2)*np.array(about)/np.linalg.norm(about))])[:, None, None, None]
        q = times(times(t, q), t*np.array([1, -1, -1, -1])[:, None, None, None])
        self.p = times(q, self.p).astype(np.float32)
        return self.trim()

    def trim(self):
        for a in range(3):
            for e in (0, -1):
                self.p[cut(a, e)] = np.array([1, 0, 0, 0], np.float32)[:, None, None]
                self.v[cut(a, e)] = 0
        self.p /= np.sqrt(dot(self.p, self.p))
        self.v -= dot(self.v, self.p)*self.p
        return self

    # --- Energy ---------------------------------------------------------------------------------------
    def push(self):
        """The energy in neighbours, in the field and in the hold, and which way it pushes each pair"""
        p, h = self.p, self.h
        g, near, field = np.zeros_like(p), 0., 0.
        for a in range(3):
            lo, hi = cut(a, slice(None, -1)), cut(a, slice(1, None))
            d = (p[hi]-p[lo])/h
            c = dot(d, d)*h*h
            near += float((c*(1+c/12+STIFF*c*c)).sum())/h**2
            d *= 2*(1+c/6+3*STIFF*c*c)/h
            g[lo] += d
            g[hi] -= d
            for b in range(a+1, 3) if not self.bare else ():
                k = [tuple(slice(None) if c not in (a, b) else (slice(1, None) if (i if c == a else j) else slice(None, -1)) for c in (-1, 0, 1, 2)) for i, j in ((0, 0), (1, 0), (0, 1), (1, 1))]
                q = [p[s] for s in k]
                u, w = (q[1]-q[0]+q[3]-q[2])/2/h, (q[2]-q[0]+q[3]-q[1])/2/h
                uu, ww, uw = dot(u, u), dot(w, w), dot(u, w)
                field += float((uu*ww-uw*uw).sum())
                s, t = (ww*u-uw*w)/h, (uu*w-uw*u)/h
                g[k[0]] += s+t
                g[k[1]] += t-s
                g[k[2]] += s-t
                g[k[3]] -= s+t
        up = 2*self.hold**2*float((1-p[0]).sum())
        g[0] += 2*self.hold**2
        for a in range(3):
            g[cut(a, 0)] = g[cut(a, -1)] = 0
        g -= dot(g, p)*p
        return *(e*h**3/UNIT for e in (near, field, up)), g

    def energy(self):
        return sum(self.push()[:3])

    def dense(self):
        """How many knots there are in one unit of space, at each place but those on the edges"""
        p = self.p
        d = [p[tuple(slice(None) if b == -1 else slice(2, None) if b == a else slice(1, -1) for b in (-1, 0, 1, 2))]-p[tuple(slice(None) if b == -1 else slice(None, -2) if b == a else slice(1, -1) for b in (-1, 0, 1, 2))] for a in range(3)]
        m = np.moveaxis(np.stack([p[:, 1:-1, 1:-1, 1:-1], *d]), (0, 1), (-2, -1))
        return -np.linalg.det(m)/(2*self.h)**3/2/math.pi**2

    def count(self):
        """The knots, less those of the other kind. The grid gives a little less than a whole number, as it cuts corners."""
        return float(self.dense().sum())*self.h**3

    # --- Coming to rest -------------------------------------------------------------------------------
    def stiff(self):
        """How much harder than far away it is to set each pair going, on average over the ways that it can go"""
        s = np.ones(self.p.shape[1:], np.float32)
        for a in range(3) if not self.bare else ():
            lo, hi = cut(a, slice(None, -1)), cut(a, slice(1, None))
            d = (self.p[hi]-self.p[lo])/self.h
            d = dot(d, d)/2
            s[lo[1:]] += d
            s[hi[1:]] += d
        return s

    def settle(self, steps, dt=.18):
        """Let the pairs swing, and stop them all whenever they swing against what drives them"""
        v, track, dt = 0*self.p, [], dt*self.h
        for _ in range(steps):
            *e, g = self.push()
            if float((v*g).sum()) < 0:
                v[:] = 0
            v += dt*g/self.stiff()
            v -= dot(v, self.p)*self.p
            self.p += dt*v
            self.p /= np.sqrt(dot(self.p, self.p))
            track.append(sum(e))
        self.v[:] = 0
        return track

    # --- Swinging freely -------------------------------------------------------------------------------
    def drive(self):
        """How fast each pair speeds up, by the whole equation"""
        p, v, h = self.p, self.v, self.h
        f, c = self.push()[3]/2, np.ones(p.shape[1:], np.float32)
        s = {(i, j): np.zeros_like(c) for i in range(4) for j in range(i, 4)}
        for a in range(3) if not self.bare else ():
            lo, hi = cut(a, slice(None, -1)), cut(a, slice(1, None))
            u, w, v0, v1 = (p[hi]-p[lo])/h, (v[hi]-v[lo])/h, v[lo], v[hi]
            uu, uw, a0, a1, b0, b1 = dot(u, u), dot(u, w), dot(u, v0), dot(u, v1), dot(w, v0), dot(w, v1)
            q = (u*(dot(v0, v0)+dot(v1, v1))-a0*v0-a1*v1)/2/h
            f[lo] -= q+uw*v0-(w*a0+u*b0)/2
            f[hi] += q-uw*v1+(w*a1+u*b1)/2
            c[lo[1:]] += uu/2
            c[hi[1:]] += uu/2
            for (i, j), m in s.items():
                t = u[i]*u[j]/2
                m[lo[1:]] += t
                m[hi[1:]] += t
        x, y = solve(c, s, f), solve(c, s, p)
        x -= (dot(v, v)+dot(p, x))/dot(p, y)*y
        for a in range(3):
            x[cut(a, 0)] = x[cut(a, -1)] = 0
        return x.astype(np.float32)

    def swing(self):
        """One step by the whole equation, a shorter one while any pair turns fast"""
        p0, v0, dt, k = self.p, self.v, STEP*self.h/max(1., math.sqrt(float(dot(self.v, self.v).max()))), []
        for part in (0, .5, .5, 1):
            if k:
                self.p, self.v = p0+part*dt*k[-1][0], v0+part*dt*k[-1][1]
            k.append((self.v, self.drive()))
        self.p, self.v = (o+dt/6*(k[0][i]+2*k[1][i]+2*k[2][i]+k[3][i]) for i, o in enumerate((p0, v0)))
        self.p /= np.sqrt(dot(self.p, self.p))
        self.v -= dot(self.v, self.p)*self.p
        self.time += dt

    def both(self, a, b):
        """What we sum over space for the energy of turning, if a and b are how fast the pairs turn, and for the spin, if b is how they would go if all turned at once"""
        t = dot(a, b)
        for c in range(3) if not self.bare else ():
            lo, hi = cut(c, slice(None, -1)), cut(c, slice(1, None))
            u = (self.p[hi]-self.p[lo])/self.h
            for z in (lo, hi):
                t[z[1:]] += (dot(u, u)*dot(a[z], b[z])-dot(u, a[z])*dot(u, b[z]))/2
        return t

    def moving(self):
        return float(self.both(self.v, self.v).sum())*self.h**3/UNIT

    def round(self):
        """How each pair would go if all lines that pairs are turned about went round the upright, once in 2π units of time. For one knot that looks as if the whole knot went round."""
        return np.stack([0*self.p[0], -self.p[2], self.p[1], 0*self.p[0]])

    def turned(self, rate):
        self.v = rate*self.round()
        self.time = 0.
        return self

    def spin(self, within=math.inf):
        return 2*float((self.both(self.v, self.round())*(dot(self.x, self.x) < within**2)).sum())*self.h**3/UNIT

    # --- Putting knots together, and looking at them ------------------------------------------------------
    def put(self, other, at, turn=0., about=(0, 0, 1), mirror=False, speed=0.):
        """Add a copy of what is in another, smaller world, turned about an axis and on its way along x"""
        n, m = (np.array(s.p.shape[1:]) for s in (self, other))
        a = (n-m)//2+np.rint(np.array(at)/self.h).astype(int)
        k, own = ((slice(None), *(slice(max(0, x)-y, min(e, x+w)-y) for x, w, e, y in zip(a, m, n, by))) for by in ((0, 0, 0), a))     # What sticks out of this world is left out
        t = np.array([math.cos(turn/2), *(math.sin(turn/2)*np.array(about)/np.linalg.norm(about))])[:, None, None, None]
        q = times(times(t, other.p*np.array([1, *(-1 if mirror else 1,)*3])[:, None, None, None]), t*np.array([1, -1, -1, -1])[:, None, None, None])
        v = 0*q
        v[:, 1:-1] = -speed*(q[:, 2:]-q[:, :-2])/2/self.h
        q, v = q[own], v[own]
        self.v[k] = times(v, self.p[k])+times(q, self.v[k])
        self.p[k] = times(q, self.p[k])
        return self.trim()

    def shake(self, much, seed, wide=1.):
        """Turn all pairs at random, but those less than about `wide` apart much alike"""
        rng = np.random.default_rng(seed)
        q = np.zeros_like(self.p)
        for c in range(1, 4):
            f = np.fft.rfftn(rng.standard_normal(self.p.shape[1:]))
            for a, n in enumerate(self.p.shape[1:]):
                w = 2*math.pi*(np.fft.rfftfreq(n, self.h) if a == 2 else np.fft.fftfreq(n, self.h))
                f *= np.exp(-w**2*wide**2/4)[tuple(slice(None) if b == a else None for b in range(3))]
            q[c] = np.fft.irfftn(f, self.p.shape[1:])
        q *= much/np.sqrt((q*q).mean()*3)
        q[0] = 1
        self.p = times(q/np.sqrt(dot(q, q)), self.p).astype(np.float32)
        return self.trim()

    def spread(self, dense=None):
        """How wide the knots reach along x, y and z, counting those of either kind"""
        q = np.abs(self.dense() if dense is None else dense)
        return [float(math.sqrt((q*self.x[a, 1:-1, 1:-1, 1:-1]**2).sum()/q.sum())) for a in range(3)]


def holes(s, rays=1500, least=.35):
    """In how many directions from the middle there is a hole in the shell: where we meet much less than on average, and less than in any direction near by"""
    q, n = s.dense(), np.arange(rays)
    z, turn = 1-(2*n+1)/rays, n*math.pi*(3-math.sqrt(5))
    way = np.stack([np.sqrt(1-z*z)*np.cos(turn), np.sqrt(1-z*z)*np.sin(turn), z])
    r = np.arange(0, (min(q.shape)-3)/2, .5)
    at = way[:, :, None]*r+((np.array(q.shape)-1)/2)[:, None, None]
    lo = at.astype(int)
    f, out = at-lo, 0
    for c in np.ndindex(2, 2, 2):
        out = out+q[tuple(lo[a]+c[a] for a in range(3))]*np.prod([f[a] if c[a] else 1-f[a] for a in range(3)], 0)
    met = (out*r*r).sum(1)
    near = way.T@way > math.cos(math.radians(14))
    low = np.array([met[i] <= met[near[i]].min() for i in range(rays)]) & (met < least*met.mean())
    return int(low.sum())


# --- One knot, by its own equation -------------------------------------------------------------------------
def alone(hold, step=.004, far=9.):
    """One round knot in endless space without a grid: how far pairs are turned, by their distance from the middle, and from that its energy, its radius, and how much spin it has for each unit of the rate that it turns at"""
    m2 = hold*hold

    def bend(r, f, d):
        s, c = np.sin(f), np.cos(f)
        return (m2*r*r*s+2*s*c*(1-d*d+s*s/r**2)-2*r*d)/(r*r+2*s*s)
    n, low, high = round(far/step), .5, 5.
    for _ in range(9):
        # Start with many slopes in the middle at once. Too steep, and pairs are turned the other way further out. Not steep enough, and they are turned back again.
        slope = np.linspace(low, high, 65)
        r = step/50
        f, d, ends = math.pi-slope*r, -slope, np.zeros(65, int)
        track = [(r, f, d)]
        for i in range(n):
            h = step
            k = [(d, bend(r, f, d))]
            for part in (.5, .5, 1):
                k.append((d+part*h*k[-1][1], bend(r+part*h, f+part*h*k[-1][0], d+part*h*k[-1][1])))
            go = ends == 0
            f, d, r = np.where(go, f+h/6*(k[0][0]+2*k[1][0]+2*k[2][0]+k[3][0]), f), np.where(go, d+h/6*(k[0][1]+2*k[1][1]+2*k[2][1]+k[3][1]), d), r+h
            ends = np.where(go & (f < 0), i+1, np.where(go & (d > 0), -i-1, ends))
            track.append((r, f, d))
        steep = np.nonzero((ends > 0) | ((ends == 0) & (f < 1e-6)))[0][0]
        low, high = slope[steep-1], slope[steep]
    r, f, d = np.array([t[0] for t in track]), np.array([t[1][steep] for t in track]), np.array([t[2][steep] for t in track])
    stop = np.nonzero((d > 0) | (f < 0) | (f < 1e-4))[0]
    r, f, d = (x[:stop[0]] if len(stop) else x for x in (r, f, d))
    s2, total = np.sin(f)**2, lambda y: float(((y[1:]+y[:-1])/2*np.diff(r)).sum())
    return dict(hold=hold, energy=total(r*r*d*d+2*(d*d+1)*s2+s2*s2/r**2+2*m2*r*r*(1-np.cos(f)))/3/math.pi, radius=math.sqrt(-2/math.pi*total(r*r*s2*d)), heft=16*math.pi/3*total(r*r*s2*(1+d*d+s2/r**2))/UNIT,
                line=[[float(a), math.degrees(2*b)] for a, b in zip(r[::50], f[::50])])


def scale(one):
    """What our units are if one knot weighs as much as a proton, and a pair by itself swings as fast as a pion's wave: lengths in fm, energies in MeV. And how fast the knot has to turn for a proton's spin."""
    fm, mev = one["hold"]*HC/PION, PROTON/one["energy"]
    spin = HC/fm/mev/2
    return dict(fm=fm, mev=mev, radius=one["radius"]*fm, spin=spin, rate=spin/one["heft"])


# --- The runs --------------------------------------------------------------------------------------------
HOLD, GRID = .7, .2
KNOTS = range(1, 9)
WIDE = {1: 8., 2: 8.4, 3: 8.8, 4: 9.2, 5: 9.6, 6: 10., 7: 10.4, 8: 11.}
FINE = (.2, .15, .12)
AWAY = (1.6, 2., 2.4, 2.8, 3.2, 4., 4.8, 5.6, 6.4)
TURNS = {"same": (0, (0, 0, 1)), "quarter": (90, (0, 0, 1)), "across": (180, (0, 0, 1)), "along": (180, (1, 0, 0))}
SPUN = dict(wide=18., near=3., time=16, runs=[[.7, .3], [.7, .7], [.7, 1.2], [0., .3]])
HIT = dict(wide=(16., 14., 8.), start=2.6, time=18, runs=[["across", .2, 0], ["across", .4, 0], ["same", .4, 0], ["across", .3, 1.6]])
WIPE = dict(wide=(12., 9., 9.), start=1., time=16, speed=.2)
FOUR, CUBES, SHAKEN = (1, 2, 3, 4, 5, 6), (0, 90), dict(much=(.3, .5), kinds=(1, 2, 4, 7), seeds=(1, 2, 3))


def one_knot(h=GRID, hold=HOLD):
    s = Pairs(WIDE[1], h, hold).tie(1)
    s.settle(400)
    return s


def looked_at(s):
    q = s.dense()
    return dict(energy=s.energy(), count=float(q.sum())*s.h**3, spread=s.spread(q), holes=holes(s), middle=float(q[tuple(k//2 for k in q.shape)]/q.max()))


def rest(count, h):
    s = Pairs(WIDE[count], h, HOLD).tie(count)
    track = s.settle(450 if h > .13 else 600)
    return dict(looked_at(s), still=abs(track[-1]-track[-60]), parts=list(s.push()[:3]))


def pull(name, h=GRID):
    """The energy of two knots this far apart, less that of each alone. They keep their shapes."""
    turn, about = TURNS[name]
    one, out = one_knot(h), []
    for d in AWAY:
        s = Pairs((round(d/h)*h+8.8, 8., 8.), h, HOLD).put(one, (-d/2, 0, 0)).put(one, (d/2, 0, 0), math.radians(turn), about)
        out.append(s.energy()-2*one.energy())
    return out


def join(name):
    """Two knots near each other, let go and settling"""
    turn, about = TURNS[name]
    one = one_knot()
    s = Pairs((14., 9., 8.), GRID, HOLD).put(one, (-1.4, 0, 0)).put(one, (1.4, 0, 0), math.radians(turn), about)
    first = s.energy()
    s.settle(700)
    return dict(looked_at(s), start=first)


def four(seed):
    """Four single knots at the corners of a pyramid, each turned at random, let go and settling"""
    rng, one, s = np.random.default_rng(seed), one_knot(), Pairs(10., GRID, HOLD)
    for c in ((1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)):
        s.put(one, np.array(c)*1.4, rng.uniform(0, 2*math.pi), rng.standard_normal(3))
    first = s.energy()
    s.settle(2500)
    return dict(looked_at(s), start=first)


def cubes(turn):
    """Two cubes of four next to each other, the second one turned about the line between them, let go and settling"""
    s = Pairs(WIDE[4], GRID, HOLD).tie(4)
    s.settle(450)
    both = Pairs((13.6, 9.2, 9.2), GRID, HOLD).put(s, (-1.8, 0, 0)).put(s, (1.8, 0, 0), math.radians(turn), (1, 0, 0))
    first = both.energy()
    both.settle(1500)
    return dict(looked_at(both), start=first)


def shaken(count, much, seed):
    """Shake a knot at rest and let it settle again"""
    s = Pairs(WIDE[count], GRID, HOLD).tie(count)
    s.settle(450)
    s.shake(much, seed)
    first = s.energy()
    s.settle(1200)
    return dict(looked_at(s), start=first)


def each(s, time, look):
    """What `look` says at each unit of time, while it swings"""
    s.time, out = 0., []
    for t in range(time+1):
        while s.time < t-1e-6:
            s.swing()
        out.append(look(s))
    return {k: [v[k] for v in out] for k in out[0]}


def spun(hold, rate):
    """One knot, set turning. No wave comes back from the edges of the box in this time to where we count the spin."""
    s = Pairs(SPUN["wide"], GRID, hold).tie(1)
    s.settle(400)
    s.turned(rate)
    return each(s, SPUN["time"], lambda s: dict(spin=s.spin(SPUN["near"]), all=s.spin(), energy=s.energy()+s.moving(), count=s.count()))


def hit(name, speed, aside):
    """Two knots run at each other, each this fast, and `aside` from each other's paths"""
    turn, about = TURNS[name]
    one, s, d = one_knot(), Pairs(HIT["wide"], GRID, HOLD), HIT["start"]
    s.put(one, (-d, -aside/2, 0), speed=speed).put(one, (d, aside/2, 0), math.radians(turn), about, speed=-speed)
    return each(s, HIT["time"], lambda s: dict(spread=s.spread(), energy=s.energy()+s.moving(), count=s.count()))


def wipe():
    """A knot and its mirror image, pushed towards each other, and how many there are of both kinds"""
    one, s = one_knot(), Pairs(WIPE["wide"], GRID, HOLD)
    s.put(one, (-WIPE["start"], 0, 0), speed=WIPE["speed"]).put(one, (WIPE["start"], 0, 0), mirror=True, speed=-WIPE["speed"])
    return each(s, WIPE["time"], lambda s: dict(both=float(np.abs(s.dense()).sum())*s.h**3, energy=s.energy()+s.moving(), count=s.count()))


def bare():
    """One knot, once a field costs nothing any more. It shrinks until it slips through between the pairs."""
    s = one_knot(.12)
    s.bare, out = True, []
    while len(out) < 60 and (not out or out[-1][1] > .05):
        out.append([s.time, s.count(), math.hypot(*s.spread())])
        for _ in range(3):
            s.swing()
    return out


def run(job):
    name, f, args = job
    return name, f(*args)


def jobs():
    return [("spun/%s/%s" % tuple(v), spun, v) for v in SPUN["runs"]]+[("hit/%s/%s/%s" % tuple(v), hit, v) for v in HIT["runs"]]+[("wipe", wipe, ()), ("bare", bare, ())]+[("four/%s" % v, four, (v,)) for v in FOUR]+\
        [("rest/%s/%s" % (h, n), rest, (n, h)) for h in reversed(FINE) for n in reversed(KNOTS)]+[("pull/"+k, pull, (k,)) for k in TURNS]+[("join/"+k, join, (k,)) for k in ("across", "same")]+[("cubes/%s" % v, cubes, (v,)) for v in CUBES]+\
        [("shaken/%s/%s/%s" % (n, m, k), shaken, (n, m, k)) for n in SHAKEN["kinds"] for m in SHAKEN["much"] for k in SHAKEN["seeds"]]


def world():
    return dict(hold=HOLD, grid=GRID, wide={str(k): v for k, v in WIDE.items()}, fine=FINE, away=AWAY, turns=TURNS, spun=SPUN, hit=HIT, wipe=WIPE, four=FOUR, cubes=CUBES, shaken=SHAKEN, proton=PROTON, size=SIZE, pion=PION, hc=HC, stiff=STIFF)


def build(workers=3):
    from concurrent.futures import ProcessPoolExecutor
    one = alone(HOLD)
    out = {"alone": dict(one, scale=scale(one))}
    with ProcessPoolExecutor(workers) as pool:
        for name, got in pool.map(run, jobs()):
            print(name, json.dumps(tidy(got))[:300], flush=True)
            at, _, key = name.partition("/")
            if key:
                out.setdefault(at, {})[key] = got
            else:
                out[at] = got
    return tidy(out)


def limit(rest, count):
    """The energy that a grid without gaps would give, from the two finest: what is wrong goes with the step squared"""
    (b, e), (c, f) = ((h, rest["%s/%s" % (h, count)]["energy"]) for h in FINE[1:])
    return f+(f-e)*c*c/(b*b-c*c)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for protons as knots are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for protons as knots are damaged: {why}")
    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    def rows(v, long, *keys):
        return set(v) == set(keys) and all(len(v[k]) == long and all(len(y) == 3 and all(map(number, y)) if k == "spread" else number(y) for y in v[k]) for k in keys)
    parts = {"alone", "spun", "hit", "wipe", "bare", "four", "rest", "pull", "join", "cubes", "shaken", "set"}
    need(isinstance(data, dict) and set(data) == parts, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(world()))), "they were made in another world")
    a, s = data["alone"], data["alone"]["scale"]
    need(number(a["energy"], 1.34, 1.35) and all(number(s[k]) and s[k] > 0 for k in ("fm", "mev", "radius", "spin", "rate")) and abs(s["radius"]/SIZE-1) < .03 and s["rate"] < .5*HOLD, "one knot should be as big as a proton, and turn slower than a pair swings")
    need(len(a["line"]) > 20 and a["line"][0][1] > 359 and a["line"][-1][1] < 1 and all(p[1] > q[1] and p[0] < q[0] for p, q in zip(a["line"], a["line"][1:])), "pairs should be turned less and less further out")
    rest, one = data["rest"], {h: data["rest"]["%s/1" % h]["energy"] for h in FINE}
    need(set(rest) == {"%s/%s" % (h, k) for h in FINE for k in KNOTS}, "a knot is missing")
    for h in FINE:
        for k in KNOTS:
            v = rest["%s/%s" % (h, k)]
            need(all(number(v[x]) for x in ("energy", "count", "middle", "still")) and len(v["spread"]) == len(v["parts"]) == 3 and all(number(x, 0) for x in v["spread"]+v["parts"]), "part of a knot is missing")
            need(v["still"] < 2e-3 and abs(sum(v["parts"])/v["energy"]-1) < .002 and abs(v["count"]/k-1) < .12, "a knot hasn't settled, or got lost")
            need(k == 1 or v["holes"] == 2*k-2 and v["middle"] < .05 and .85*k*one[h] < v["energy"] < .98*k*one[h], "knots should join into a hollow shell with two more holes for each")
    need(abs(limit(rest, 1)/a["energy"]-1) < .004, "a fine grid should give what the equation gives")
    pull = data["pull"]
    need(set(pull) == set(TURNS) and all(len(v) == len(AWAY) and all(number(x) for x in v) for v in pull.values()), "how two knots pull is missing")
    need(min(pull["across"]) < -.015 and pull["across"][0] > 0 and min(pull["same"]) > 0 and min(pull["along"]) > 0 and all(-.03 < x < 0 for x in pull["across"][1:]), "two knots should pull only if one is turned half round across the line between them, and push close up")
    j = data["join"]
    need(set(j) == {"across", "same"} and j["across"]["holes"] == 2 and abs(j["across"]["energy"]/rest["0.2/2"]["energy"]-1) < .003 and j["same"]["energy"] > 1.98*one[GRID], "two knots that pull should make a ring")
    f = data["four"]
    need(set(f) == {str(k) for k in FOUR} and all(v["holes"] == 6 and v["energy"] < v["start"] and abs(v["energy"]/rest["0.2/4"]["energy"]-1) < .004 for v in f.values()), "four knots should make a cube")
    c = data["cubes"]
    need(set(c) == {str(k) for k in CUBES} and all(v["energy"] < v["start"] and 0 < v["energy"]/rest["0.2/8"]["energy"]-1 < .005 and v["spread"][0] > 1.8*v["spread"][1] for v in c.values()), "two cubes should stay two, and cost a little more than a cage of eight")
    t = SHAKEN
    need(set(data["shaken"]) == {"%s/%s/%s" % (a, b, c) for a in t["kinds"] for b in t["much"] for c in t["seeds"]}, "a shaken knot is missing")
    for k, v in data["shaken"].items():
        q = int(k.split("/")[0])
        need(v["start"] > 1.05*v["energy"] and abs(v["energy"]/rest["0.2/%s" % q]["energy"]-1) < .004 and (q == 1 or v["holes"] == 2*q-2), "a shaken knot should come back")
    need(set(data["spun"]) == {"%s/%s" % tuple(v) for v in SPUN["runs"]}, "a knot that turns is missing")
    left = {}
    for h, r in SPUN["runs"]:
        v = data["spun"]["%s/%s" % (h, r)]
        need(rows(v, SPUN["time"]+1, "spin", "all", "energy", "count") and max(v["energy"])/min(v["energy"]) < 1.002, "energy should be kept while a knot turns")
        need(v["spin"][0] > 0, "a knot that we set turning should have some spin")
        left[h, r] = v["spin"][-1]/v["spin"][0]
    need(left[.7, .3] > .95 and left[.7, 1.2] < .95 and left[0., .3] < .9, "only a knot that turns slowly should keep its spin")
    need(set(data["hit"]) == {"%s/%s/%s" % tuple(v) for v in HIT["runs"]}, "two knots that run at each other are missing")
    for (name, speed, aside), v in ((r, data["hit"]["%s/%s/%s" % tuple(r)]) for r in HIT["runs"]):
        need(rows(v, HIT["time"]+1, "spread", "energy", "count") and max(v["energy"])/min(v["energy"]) < 1.005 and min(v["count"]) > 1.5, "knots and energy should be kept when two run at each other")
        x, y, _ = v["spread"][-1]
        need(aside or (y > 1.5*x if name == "across" else x > 1.5*y), "they should come out sideways if one is turned half round, and else go back")
    w = data["wipe"]
    need(rows(w, WIPE["time"]+1, "both", "energy", "count") and max(w["energy"])/min(w["energy"]) < 1.005 and w["both"][0] > 1.6 and max(w["both"][5:]) < .4, "a knot and its mirror image should wipe each other out")
    b = data["bare"]
    need(len(b) > 8 and all(len(v) == 3 and all(number(x) for x in v) for v in b) and b[0][1] > .9 and b[-1][1] < .15 and b[-1][0] < 2, "a knot should slip away if a field costs nothing")


def main():
    data = json.loads(json.dumps(build()))
    data["set"] = json.loads(json.dumps(tidy(world())))
    OUT.with_suffix(".tmp").write_text(json.dumps(data), encoding="utf-8")
    check(data)
    OUT.with_suffix(".tmp").unlink()
    fr.save(OUT, data)


if __name__ == "__main__":
    main()
