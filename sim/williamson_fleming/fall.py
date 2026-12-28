"""Does slow light make things fall? Free light and trapped light near a heavy ball, where light goes slower.

Fleming says a heavy body makes the pairs near it resist more, so that light there goes at c·(1 − 2GM/rc²), in space that stays flat. We put that in, as light that goes K times slower, with

    K = exp(2·heavy/r)         heavy = GM/c², which is a length; inside the ball its pull fades to nothing at the middle

and look at what follows. Light trapped between two mirrors, one above and one below the flat world, no longer has to go anywhere. It can stay where it is, be pushed, and coast: it has mass.
With u for how strong it is in one place,

    K ∂²u/∂t² = ∇·(∇u/K) − trap²·u / K^(1−shrink)

where trap is π over the gap between the mirrors far from the ball. Near the ball that gap is K^(shrink/2) times smaller: with shrink = 0 it is the same everywhere, with shrink = 1 it goes down half as much
as light speed does. Free light is trap = 0. No pull is added anywhere. Light is slower because both its constants, ε and μ, are K times bigger, which is why K is there twice.

    python -m sim.williamson_fleming.fall       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import num, tidy

OUT = Path(__file__).with_name("output")/"fall.json"
SOLVER = 1
SECOND, FIRST = (-49/18, 3/2, -3/20, 1/90), (0, 3/4, -3/20, 1/60)      # how much of each neighbour goes into a slope and into its change
RIM = 1.2                      # how much of the edges soaks up light
SWARM = 4000


@dataclass(frozen=True)
class Case:
    trap: float = 40.           # π over the gap between the mirrors, or 0 for free light
    shrink: float = 1.
    at: tuple = (0., 0.)
    speed: tuple = (0., 0.)     # of trapped light, next to light speed there
    turns: float = 10.          # of free light, in each unit of length
    wide: float = .8
    pull: float = 0.            # a steady pull downwards, as near the ground, or
    heavy: float = 0.           # a heavy ball in the middle
    radius: float = 1.2
    time: float = 24.
    box: tuple = (12., 12.)
    middle: tuple = (0., 0.)    # of the box
    cell: float = .0625
    step: float = .0125
    looks: int = 24


# --- How much slower light goes, and the rays that follow ------------------------------------------
def slow(c, x, y):
    """The logarithm of K, and how that changes along x and y"""
    if not c.heavy:
        return -2*c.pull*y, np.zeros_like(x), np.full_like(x, -2*c.pull)
    r = np.hypot(x, y)
    inside, far = r < c.radius, np.maximum(r, c.radius)
    slope = -2*c.heavy/far**3
    return np.where(inside, c.heavy*(3*c.radius**2-r**2)/c.radius**3, 2*c.heavy/far), slope*x, slope*y


def rate(c, K, k2):
    """How fast light that turns √k2 in each unit of length swings, seen from far away"""
    return np.sqrt(k2/K**2+c.trap**2*K**(c.shrink-2))


def launch(c):
    """How fast the light turns along x and y at the start"""
    K = math.exp(slow(c, np.array(c.at[0]), np.array(c.at[1]))[0])
    if not c.trap:
        return c.turns, 0.
    b2 = c.speed[0]**2+c.speed[1]**2
    return tuple(v/math.sqrt(1-b2)*c.trap*K**(c.shrink/2) for v in c.speed)


def onward(c, q):
    x, y, p, s = q
    L, gx, gy = slow(c, x, y)
    K, k2 = np.exp(L), p*p+s*s
    w = rate(c, K, k2)
    push = (2*k2/K**2+(2-c.shrink)*c.trap**2*K**(c.shrink-2))/(2*w)
    return np.array([p/(K*K*w), s/(K*K*w), push*gx, push*gy])


def ray(c, start, time, step=.01, keep=None):
    """Where light that is tiny next to everything else goes. `start` holds x, y and how fast it turns along each, for one ray or many."""
    q, many = np.array(start, float), max(1, math.ceil(time/step-1e-9))
    h, out = time/many, [np.array(start, float)]
    for i in range(many):
        a = onward(c, q)
        b = onward(c, q+h/2*a)
        d = onward(c, q+h/2*b)
        q = q+h/6*(a+2*b+2*d+onward(c, q+h*d))
        if keep and (i+1) % keep == 0:
            out.append(q)
    return np.array(out) if keep else q


def swarm(c, many=SWARM, seed=1):
    """Many rays, spread over places and directions as the patch of light is"""
    r, k = np.random.default_rng(seed).standard_normal((2, 2, many//2)), launch(c)
    r, s = np.concatenate([r, -r], -1)*np.array([c.wide, .5/c.wide])[:, None, None]
    return np.array([c.at[0]+r[0], c.at[1]+r[1], k[0]+s[0], k[1]+s[1]])


# --- The waves themselves ---------------------------------------------------------------------------
class Sheet:
    def __init__(self, c):
        import torch
        self.torch, self.c, f = torch, c, torch.float64
        n = [2*round(v/c.cell/2) for v in c.box]
        x, y = ((np.arange(m)-m/2)*c.cell+o for m, o in zip(n, c.middle))
        X, Y = np.meshgrid(x, y, indexing="ij")
        L, gx, gy = slow(c, X, Y)
        self.x, self.y, self.K = (torch.tensor(q, dtype=f) for q in (X, Y, np.exp(L)))
        N2 = np.exp(-2*L)[3:-3, 3:-3]*c.step**2
        flat = N2/c.cell**2
        # What one step takes from each of the 13 places in the cross round a point
        self.own = torch.tensor(2+2*SECOND[0]*flat-c.step**2*c.trap**2*np.exp((c.shrink-2)*L[3:-3, 3:-3]), dtype=f)
        self.arms = [tuple(torch.tensor(SECOND[j]*flat-side*FIRST[j]*N2*g[3:-3, 3:-3]/c.cell, dtype=f) for side in (1, -1)) for g in (gx, gy) for j in (1, 2, 3)]
        end = [np.minimum(np.arange(m), m-1-np.arange(m))*c.cell for m in n]
        soak = [np.where(e < RIM, np.exp(-4*c.step*(1-e/RIM)**2), 1.) for e in end]
        self.rim = torch.tensor(soak[0][:, None]*soak[1][None], dtype=f)
        self.start()

    def start(self):
        """A soft patch of light, now and one step ago"""
        c, t = self.c, self.torch
        k = launch(c)
        K = math.exp(float(slow(c, np.array(c.at[0]), np.array(c.at[1]))[0]))
        w = float(rate(c, K, k[0]**2+k[1]**2))
        # Steps make everything swing a little fast, and so go a little fast along the same path. That is the same as a clock that is a little slow, so put the clock right.
        self.turn = 2*math.asin(w*c.step/2)
        self.tick = c.step/math.sqrt(1-(w*c.step/2)**2)
        x, y, go = self.x-c.at[0], self.y-c.at[1], [v/(K*K*w)*self.tick for v in k]
        patch = lambda a, b: t.exp(-(a*a+b*b)/(4*c.wide**2))/self.K**.5                # so that the light itself is an even patch
        self.now = patch(x, y)*t.cos(k[0]*x+k[1]*y)*self.rim
        self.last = patch(x+go[0], y+go[1])*t.cos(k[0]*x+k[1]*y+self.turn)*self.rim
        self.time = 0.

    def step(self, many):
        n = self.K.shape
        for _ in range(many):
            u = self.now
            new = self.own*u[3:-3, 3:-3]
            for a, (up, down) in enumerate(self.arms):
                j = a % 3+1
                if a < 3:
                    new += up*u[3+j:n[0]-3+j, 3:-3]+down*u[3-j:n[0]-3-j, 3:-3]
                else:
                    new += up*u[3:-3, 3+j:n[1]-3+j]+down*u[3:-3, 3-j:n[1]-3-j]
            new -= self.last[3:-3, 3:-3]
            self.last = u*self.rim
            self.now = self.torch.zeros_like(u)
            self.now[3:-3, 3:-3] = new*self.rim[3:-3, 3:-3]
        self.time += many*self.tick

    def halves(self):
        """The two halves of the swing, half a step ago"""
        return (self.now+self.last)/2/math.cos(self.turn/2), (self.last-self.now)/2/math.sin(self.turn/2)

    def look(self):
        """Where the light is on average, how much there is, and which way it turns"""
        a, b = self.halves()
        e = self.K*(a*a+b*b)
        s = e.sum()
        slope = lambda q, d: sum(FIRST[j]*(q.roll(-j, d)-q.roll(j, d)) for j in (1, 2, 3))/self.c.cell
        k = [float((b*slope(a, d)-a*slope(b, d)).sum()/(a*a+b*b).sum()) for d in (0, 1)]
        return [self.time-self.tick/2, float((e*self.x).sum()/s), float((e*self.y).sum()/s), *k, float(s)]


def run(c):
    s, seen = Sheet(c), []
    many = round(c.time/c.looks/c.step)
    s.step(1)
    for _ in range(c.looks):
        seen.append(s.look())
        s.step(many)
    seen.append(s.look())
    seen = np.array(seen)
    # The same with rays, looked at when the waves were
    q, rays, at = swarm(c), [], 0.
    for t in seen[:, 0]:
        q = ray(c, q, t-at) if t > at else q
        at = t
        rays.append([t, *(float(v.mean()) for v in q)])
    return dict(seen=seen[:, :5].tolist(), rays=rays, lost=float(1-seen[-1, 5]/seen[0, 5]))


# --- What to read off --------------------------------------------------------------------------------
def falls(shrink, speed=0.):
    """How many times faster than Newton says trapped light falls, at the start, when it goes across at `speed` (1 is light speed)"""
    return 2-shrink*(1-speed**2)


def clock(K, shrink):
    """How fast a clock made of trapped light goes, next to one far away"""
    return K**(shrink/2-1)


def newton(c, time, step=.002):
    """Where a stone would be that starts from rest at the same place, if Newton is right and nothing depends on light"""
    q, h = np.array([*c.at, 0., 0.]), time/max(1, math.ceil(time/step))

    def f(q):
        _, gx, gy = slow(c, q[0], q[1])
        return np.array([q[2], q[3], float(gx)/2, float(gy)/2])
    for _ in range(max(1, math.ceil(time/step))):
        a = f(q)
        q = q+h*f(q+h/2*a)
    return q[:2]


def bent(c, far=4000.):
    """How far light is turned that comes from far away and goes far away, in radians"""
    q, free = np.array([-far, c.at[1], 1., 0.]), replace(c, trap=0.)
    while q[0] < far and abs(q[1]) < far:
        r = math.hypot(q[0], q[1])
        q = ray(free, q, r/40, r/40)
    return -math.atan2(q[3], q[2])


def orbit(heavy, near, far, shrink, rounds=3):
    """How much further than once round a tiny patch of trapped light goes between one closest point and the next, in radians, on a path between `near` and `far`"""
    if rounds < 1 or not 0 < near < far or shrink >= 2:
        raise ValueError("The path has to go round, between a closest and a furthest point")
    c = Case(heavy=heavy, radius=near/4, shrink=shrink, trap=1.)
    # At both ends of the path it goes straight across. Its rate is the same at both, and so is how much it goes round (its turns along the path times how far out it is).
    K = np.exp(2*heavy/np.array([near, far]))
    a, b = 1/(K*np.array([near, far]))**2, K**(shrink-2)
    q = np.array([near, 0., 0., math.sqrt((b[1]-b[0])/(a[0]-a[1]))/near])
    h = 2*math.pi*math.sqrt(((near+far)/2)**3/(heavy*falls(shrink)))/4000
    was = turned = last = before = 0.
    passed = []
    while len(passed) < rounds:
        q = ray(c, q, h, h)
        now = math.atan2(q[1], q[0])
        turned += (now-was+math.pi) % (2*math.pi)-math.pi
        out = q[0]*q[2]+q[1]*q[3]
        if before < 0 <= out:
            passed.append(turned-(turned-last)*out/(out-before))
        was, before, last = now, out, turned
    return passed[-1]/rounds-2*math.pi


def ahead(shrink):
    """The same for weak pulls, times (half the width of the path, straight across from the ball) ÷ heavy"""
    return 2*math.pi*(2+shrink)


def width(near, far):
    """How far out the path is, a quarter of the way round from its closest point"""
    return 2*near*far/(near+far)


# GM/c² of the Sun, how far its edge is from its middle, and how far out Mercury is when it is a quarter of the way round from its closest point, in metres; and how often Mercury goes round in a century
SUN, EDGE, MERCURY, ROUNDS = 1476.625, 6.957e8, 5.79091e10*(1-.205630**2), 36525/87.9691


def mercury(shrink):
    """How much further its path turns in a century, in seconds of arc, if light slows by just enough for Mercury to go round as fast as it does"""
    return math.degrees(ahead(shrink)*SUN/falls(shrink)/MERCURY)*3600*ROUNDS


# --- The runs ---------------------------------------------------------------------------------------
SHRINKS = (0., .5, 1., 1.5, 2.)
SPEEDS = (.2, .4, .6)
PASSES = (2.5, 3., 4., 5.)
HEAVY = (.1, .2)
GENTLE = (.001, .01, .05)


def cases():
    steady = Case(pull=.002, time=40., looks=20, middle=(0., -2.))
    out = {f"drop/{num(v)}": replace(steady, shrink=v) for v in SHRINKS}
    sideways = lambda c, v, **more: replace(c, at=(-20*v, 0.), box=(40*v+9, 12.), **more)
    out |= {f"thrown/{num(s)}/{num(v)}": sideways(replace(steady, shrink=s, speed=(v, 0.)), v, **(dict(cell=.04, step=.008) if v > .3 else {})) for s in (0., 1.) for v in SPEEDS}
    out["free"] = replace(steady, trap=0., at=(-20., 0.), wide=1.2, box=(50., 18.))
    past = Case(trap=0., wide=.9, box=(24., 20.), middle=(0., 1.), time=16., looks=8)
    out |= {f"past/{num(m)}/{num(b)}": replace(past, heavy=m, at=(-8., b)) for m in HEAVY for b in PASSES}
    ball = Case(heavy=.2, trap=60., cell=.04, step=.0075, at=(5., 0.), wide=.6, box=(16., 12.))
    out |= {"ball/1": replace(ball, time=24., looks=24), "ball/0": replace(ball, shrink=0., time=16., looks=16), "round": replace(ball, at=(4., 0.), speed=(0., .23), box=(18., 18.), time=40., looks=20)}
    one = out["drop/1"]
    return out | {"cell": replace(one, cell=.04, step=.008), "step": replace(one, step=.00625), "trap": replace(one, trap=80., step=.00625), "wide": replace(one, wide=1.2, box=(16., 16.)), "pull": replace(one, pull=.004, time=28.)}


def cached(c):
    return fr.CACHE/f"fall_{hashlib.sha1(json.dumps([SOLVER, asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(c)
    if not path.exists():
        fr.save(path, run(c))
    return name, json.loads(path.read_text(encoding="utf-8"))


def angle(row):
    """Which way light goes, in degrees below straight on"""
    return -math.degrees(math.atan2(row[4], row[3]))


def pack(runs):
    """What the lab needs"""
    all_, out, near = cases(), {}, Case()
    for name, q in runs.items():
        c, seen, says = all_[name], q["seen"], q["rays"]
        if c.pull:
            t = seen[-1][0]
            out[name] = dict(time=t, fell=-seen[-1][2], says=-says[-1][2], stone=c.pull*t*t/2)
        elif not c.trap:
            t = seen[-1][0]
            out[name] = dict(turned=angle(seen[-1]), says=angle(says[-1]), late=c.at[0]+t-seen[-1][1], far=math.degrees(bent(c)), weak=math.degrees(4*c.heavy/c.at[1]))
        else:
            out[name] = dict(seen=[r[:3] for r in seen], says=[r[:3] for r in says]) | (dict(stone=[float(newton(c, r[0])[0]) for r in seen]) if name != "round" else {})
    turns = {num(s): [[m, math.degrees(orbit(m, 4., 6., s)), math.degrees(ahead(s)*m/width(4., 6.))] for m in GENTLE] for s in (0., 1.)}
    return tidy(dict(ours=dict(trap=near.trap, radius=near.radius, turns=near.turns), runs=out, turns=turns, mercury={num(s): mercury(s) for s in (0., 1.)}, edge=math.degrees(4*SUN/EDGE)*3600))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for falling light are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    near, all_ = Case(), cases()
    need(isinstance(data, dict) and all(isinstance(data.get(k), dict) for k in ("ours", "runs", "turns", "mercury")), "a part is missing")
    need([data["ours"].get(k) for k in ("trap", "radius", "turns")] == [near.trap, near.radius, near.turns], "they were made with other settings")
    runs = data["runs"]
    need(set(runs) == set(all_), "a run is missing")
    for name, q in runs.items():
        c = all_[name]
        if c.pull:
            need(set(q) == {"time", "fell", "says", "stone"} and all(map(number, q.values())), name)
            need(abs(q["fell"]-q["says"]) < .01*q["stone"], f"the waves in {name} should fall as the rays do")
            need(abs(q["says"]/q["stone"]-(falls(c.shrink, c.speed[0]) if c.trap else 2)) < .06, f"{name} should fall as fast as we say")
        elif not c.trap:
            need(set(q) == {"turned", "says", "late", "far", "weak"} and all(map(number, q.values())), name)
            need(abs(q["turned"]/q["says"]-1) < .03, f"the waves in {name} should bend as the rays do")
            need(q["far"] > q["weak"] > 0 and q["late"] > 0, f"light should bend, and come late, in {name}")
        else:
            need(all(isinstance(q.get(k), list) and len(q[k]) == c.looks+1 and all(len(r) == 3 and all(map(number, r)) for r in q[k]) for k in ("seen", "says")), name)
            need(max(math.dist(a[1:], b[1:]) for a, b in zip(q["seen"], q["says"])) < .12, f"the waves in {name} should go as the rays do")
            need(name == "round" or isinstance(q.get("stone"), list) and len(q["stone"]) == c.looks+1 and all(map(number, q["stone"])), f"there is no stone to go with {name}")
    need(set(data["turns"]) == {"0", "1"} and all(len(v) == len(GENTLE) and all(len(r) == 3 and all(map(number, r)) and abs(r[1]/r[2]-1) < .06 for r in v) for v in data["turns"].values()), "the paths should turn as we say")
    need(all(number(data["mercury"].get(k)) for k in ("0", "1")) and 42.9 < data["mercury"]["1"] < 43.1 and 14 < data["mercury"]["0"] < 15, "Mercury's path should turn as we say")
    need(number(data.get("edge")) and 1.74 < data["edge"] < 1.76, "the Sun should bend light as we say")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a.add_argument("--list", action="store_true", help="only say which runs are missing")
    a = a.parse_args()
    all_ = cases()
    if a.list:
        print("\n".join(k for k, c in all_.items() if not cached(c).exists()))
        return
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [(k, c) for k, c in all_.items() if k.startswith(a.only)]):
            runs[name] = q
            print(name, f"lost {q['lost']:.4f}", "at", [round(v, 3) for v in q["seen"][-1]], "rays", [round(v, 3) for v in q["rays"][-1]], flush=True)
    if not a.only:
        data = pack(runs)
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
