"""Can a knot in the way that the pairs point hold itself together? Pairs in three dimensions without charges and without wheels, that all point up far away.

In 1867 William Thomson, later Lord Kelvin, thought that atoms are knotted rings in the aether. In 1997 John Williamson and Martin van der Mark drew the electron as light that goes twice round a loop. Here we ask whether pairs can make such a ring that lasts.
Take all the pairs that point one way, say east. In the rings that we look at here they lie on a closed loop. Those that point west lie on another loop, and the two are linked like two links of a chain. They can't come apart unless pairs next to each other end up pointing opposite ways.
But a ring can still shrink until it is smaller than the gap between two pairs. If pairs only want to point as their neighbours do, it does. So we also let it cost energy when the four pairs round a small square take in much of the sky. In our study of charges in real space that is just the field that pairs make, if there are no wheels to make up for it. It is as strong as the square is small, so it keeps the ring from shrinking.
The mathematics is that of Ludvig Faddeev, who thought of it in 1975. With Antti Niemi he found in 1997 that such rings hold together. That these are Fleming's pairs is our own idea.

    energy = sum over neighbours |p - p'|² + sum over small squares (how much of the sky the four pairs take in)²

in units in which both parts weigh the same. That sets the unit of length. For energies we use the unit of others who have worked on this, 32π²√2.
To let a ring settle, we let the pairs swing, and stop them all whenever the energy begins to rise. What the pairs weigh when they turn doesn't matter for where they end up, so we choose it so that waves nowhere go faster than light, and can take long steps.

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
        p, h, m = self.p, self.h, np.zeros((6, *self.p.shape[1:]), np.float32)
        m[0] = m[3] = m[5] = 1
        for a in range(3):
            d = np.zeros_like(p)
            d[cut(a, slice(1, -1))] = (p[cut(a, slice(2, None))]-p[cut(a, slice(None, -2))])/2/h
            c = cross(d, p)
            for k, (i, j) in enumerate(((0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2))):
                m[k] += c[i]*c[j]
        a, b, c, d, e, f = m
        A, B, C, D, E, F = d*f-e*e, c*e-b*f, b*e-c*d, a*f-c*c, b*c-a*e, a*d-b*b
        return np.stack([A*g[0]+B*g[1]+C*g[2], B*g[0]+D*g[1]+E*g[2], C*g[0]+E*g[1]+F*g[2]])/(a*A+b*B+c*C)

    def step(self):
        """One step. It gives back the energy before. If that has begun to rise and the pairs are `settling`, stop them all first and take shorter steps for a while: where a knot comes undone, the pairs jump."""
        near, sky, g = self.push()
        if self.settling:
            if near+sky > self.last:
                self.v[:] = 0
                self.dt = max(self.dt/2, STEP*self.h/64)
            else:
                self.dt = min(1.1*self.dt, STEP*self.h)
            self.last = near+sky
        self.v += self.dt/2*self.weighed(g)
        self.v -= dot(self.v, self.p)*self.p
        self.v *= np.minimum(1, .3/self.dt/np.maximum(np.sqrt(dot(self.v, self.v)), 1e-9))
        self.p = self.p+self.dt*self.v
        self.p /= np.sqrt(dot(self.p, self.p))
        self.time += self.dt
        return near+sky

    def settle(self, steps=250):
        """Let it swing, and stop it whenever the energy rises. It gives back the energy at each step."""
        self.settling, self.last = True, math.inf
        out = [self.step() for _ in range(steps)]
        self.settling, self.dt = False, STEP*self.h
        return out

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
        """How many places there are that all pairs round them point away from, or towards. There can only be some if pairs next to each other have come to point in nearly opposite ways, and then nothing ties the loops any more."""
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
    x, out = np.array(start, float), []
    def slopes(x):
        return np.stack([sample(d[a], x[:, None])[:, 0] for a in range(3)])
    for i in range(most):
        for _ in range(3 if i else 40):                      # back to where they point just that way
            J = side@slopes(x).T
            miss = side@sample(p, x[:, None])[:, 0]
            move = np.linalg.pinv(J, rcond=1e-3)@miss
            x = x-move*min(1, 1/max(1e-9, np.linalg.norm(move)))
        if np.any(x < 1) or np.any(x > np.array(p.shape[1:])-2) or sample(p, x[:, None])[:, 0]@way < .5:
            return None
        if i > 8 and np.linalg.norm(x-out[0]) < step*.75:
            return np.array(out)
        out.append(x.copy())
        t = np.cross(*(side@slopes(x).T))
        x = x+step*t/np.linalg.norm(t)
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


def toward(lean, turn):
    """A direction: how far it leans over from straight up, and which way"""
    return np.array([math.sin(lean)*math.cos(turn), math.sin(lean)*math.sin(turn), math.cos(lean)])


# --- The runs --------------------------------------------------------------------------------------
LEANS = tuple(range(20, 180, 10))                            # in degrees. Nearer to upright the loops are long, and run through parts where all pairs point nearly the same way.
SHAKES, SEEDS = (.3, .4, .5), (1, 2, 3, 4, 5, 6)             # how hard we shake the double loop, and how often
FINE = dict(one=.15, two=.15, double=.15, three=.2, seven=.2)   # finer grids
LIVE = (.3, .36)                                             # the grids of the live picture
TURNS = (0, 90, 180)                                         # by how much we turn all pairs of the second ring first
ABOVE, BESIDE = 4., 6.                                       # how far apart two rings start


def rest(name, h=.25, wide=None):
    """Let one settle: its energy in two parts, and how often its loops are linked"""
    s = Pairs(wide or WIDE[name], h).ring(**KINDS[name])
    s.settle()
    near, sky, _ = s.push()
    return dict(energy=near+sky, sky=sky, linked=s.linked())


def shape(name):
    """For each lean, how many loops there are of pairs that point one such way, how often each goes round, and how long it is. How often two loops are linked, and how wide the ring is where pairs point straight down."""
    s = Pairs(WIDE[name]).ring(**KINDS[name])
    s.settle()
    middle, out = (np.array(s.p.shape[1:])-1)/2, []
    for lean in LEANS:
        out.append([lean, [[abs(rounds(q, middle)), len(q)*.4*s.h] for q in loops(s, toward(math.radians(lean), .7))]])
    a, b = (loops(s, toward(math.radians(100), t)) for t in (.7, 3.8))
    core = [q for q in loops(s, toward(math.radians(179), .7))]
    return dict(loops=out, link=abs(sum(link(i, j) for i in a for j in b)), core=float(np.mean([np.hypot(*(q-middle).T[:2]).mean() for q in core]))*s.h)


def shaken(much, seed):
    """The double loop, shaken and left to settle: its energy just after, how many plus and minus charges there are then, and at the end the energy, the charges, and how often its loops are linked"""
    s = Pairs(WIDE["double"]).ring(**KINDS["double"])
    s.settle()
    s.shake(much, seed)
    e, q = s.energy(), s.charges()
    s.settle(500)
    return [e, q, s.energy(), s.charges(), s.linked()]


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
    """Two single rings, one above the other (2) or side by side (0), let go: the energy at first and at the end, how often the loops are linked, how often each goes round, and how many charges there are"""
    apart, wide = ABOVE if way == 2 else BESIDE, [12., 12., 12.]
    wide[way] += apart
    s, d = Pairs(wide), np.eye(3)[way]*apart/2
    s.two_rings(d, -d, math.radians(turn))
    e = s.energy()
    s.settle(700)
    middle = (np.array(s.p.shape[1:])-1)/2
    return dict(start=e, end=s.energy(), linked=s.linked(), rounds=[abs(rounds(q, middle)) for q in loops(s, toward(math.radians(90), .7))], charges=s.charges())


def jobs():
    """Every run, with the name that it goes by"""
    out = [(f"{what.__name__}/{k}", what, (k,)) for k in KINDS for what in (rest, shape)]+[(f"fine/{k}", rest, (k, h)) for k, h in FINE.items()]
    out += [(f"live/{h}", rest, ("one", h)) for h in LIVE]+[("roomy", rest, ("one", .25, 16.))]+[(f"bare/{k}", bare, (k,)) for k in ("one", "double", "seven")]
    out += [(f"shaken/{m}/{n}", shaken, (m, n)) for m in SHAKES for n in SEEDS]
    return out+[(f"{k}/{t}", joined, (w, t)) for k, w in (("above", 2), ("beside", 0)) for t in TURNS]


def run(job):
    name, what, given = job
    return name, what(*given)


def build(workers=3):
    from concurrent.futures import ProcessPoolExecutor
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        for name, got in pool.map(run, jobs()):
            print(name, json.dumps(tidy(got))[:160], flush=True)
            at, *keys = name.split("/")
            if at in ("shaken", "above", "beside"):
                out.setdefault(at, []).append([*map(float, keys), got])
            elif keys:
                out.setdefault(at, {})[keys[0]] = got
            else:
                out[at] = got
    return tidy(out)


def world():
    return dict(fine=FINE, live=list(LIVE), shakes=list(SHAKES), seeds=list(SEEDS), turns=list(TURNS), above=ABOVE, beside=BESIDE, others=OTHERS)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for knots of pairs are damaged: {why}")
    def numbers(x, *shape):
        if not shape:
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        return isinstance(x, list) and len(x) == shape[0] and all(numbers(v, *shape[1:]) for v in x)
    def settled(x, times):
        return isinstance(x, dict) and set(x) == {"energy", "sky", "linked"} and all(map(numbers, x.values())) and abs(x["linked"]-times) < .03*times
    need(isinstance(data, dict) and set(data) == {"rest", "fine", "live", "roomy", "shape", "bare", "shaken", "above", "beside", "set"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(world()))), "they were made in another world")
    times, E = dict(one=1, two=2, double=2, three=3, seven=7), {k: v.get("energy") for k, v in data["rest"].items()}
    need(all(set(data[k]) == set(KINDS) and all(settled(v, times[n]) for n, v in data[k].items()) for k in ("rest", "fine")), "a knot is missing, or its loops aren't linked as they should be")
    need(all(0 < v["energy"]/OTHERS[n]-1 < .035 and abs(v["energy"]/E[n]-1) < .007 for n, v in data["fine"].items()), "a knot should have about the energy that others have worked out")
    need(set(data["live"]) == {str(h) for h in LIVE} and all(settled(v, 1) and abs(v["energy"]/E["one"]-1) < .01 for v in [*data["live"].values(), data["roomy"]]), "the grid and the room should make little difference")
    need(E["two"] < E["double"] < 2*E["one"], "the double loop should cost more than a ring with two twists, and less than two rings")
    shapes = data["shape"]
    need(set(shapes) == set(KINDS) and all(numbers(v["link"]) and numbers(v["core"]) and abs(v["link"]-times[n]) < .02 and [a for a, _ in v["loops"]] == list(LEANS) and all(q and numbers(q, len(q), 2) for _, q in v["loops"]) for n, v in shapes.items()), "the loops of a knot are missing")
    need(all([r for r, _ in q] == ([2] if a <= 140 else [1, 1]) for a, q in shapes["double"]["loops"]), "most loops of the double loop should go round twice")
    need(all([r for r, _ in q] == [1] for n in ("one", "two", "three") for _, q in shapes[n]["loops"]), "the loops of a ring should go round once")
    need(all([r for r, _ in q] == ([2] if a >= 60 else [1, 1]) for a, q in shapes["seven"]["loops"]), "most loops of the trefoil should be trefoils")
    need(set(data["bare"]) == {"one", "double", "seven"} and all(numbers(v["time"]) and v["time"] < 6 and numbers(v["track"], len(v["track"]), 3) and v["track"][-1][2] == 0 < v["track"][0][2] for v in data["bare"].values()), "without the cost of a field a knot should shrink until it is gone")
    rows = data["shaken"]
    need([r[:2] for r in rows] == [[m, n] for m in SHAKES for n in SEEDS] and all(numbers(r[2], 5) for r in rows), "a run with shaking is missing")
    need(all((abs(e/E["double"]-1) < .002 and not left and abs(tied-2) < .03) if not torn else (left > 0 and tied < 1.1) for *_, (_, torn, e, left, tied) in rows), "the double loop should come back just if no pairs are torn")
    need(any(not r[2][1] and r[2][0] > 2.5*E["double"] for r in rows), "the double loop should stand hard shaking")
    for way, ends in (("above", ("double",)*3), ("beside", (None, "two", "two"))):
        need([t for t, _ in data[way]] == list(TURNS), "a run with two rings is missing")
        for (_, v), end in zip(data[way], ends):
            need(set(v) == {"start", "end", "linked", "rounds", "charges"} and v["charges"] == 0 and abs(v["linked"]-2) < .03 and abs(v["end"]/(E[end] if end else 2*E["one"])-1) < .005 and v["rounds"] == {"double": [2], "two": [1], None: [0, 0]}[end], "two rings should end up as the study says")


def main():
    data = json.loads(json.dumps(build()))
    data["set"] = json.loads(json.dumps(tidy(world())))
    OUT.with_suffix(".tmp").write_text(json.dumps(data), encoding="utf-8")
    check(data)
    OUT.with_suffix(".tmp").unlink()
    fr.save(OUT, data)


if __name__ == "__main__":
    main()
