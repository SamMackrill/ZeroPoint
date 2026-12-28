"""Could we feel the aether rush by? A flash of light in a room of mirrors that rushes through it.

The aether stays where it is, and light goes at light speed next to it. We go along with the room, so the aether blows through it. In our flat world the light obeys

    (∂/∂t − v ∂/∂x)² u = ∇²u − V u + lamp,

where v is the speed of the room, along x, and V is large in the mirrors. At rest the mirrors stand in a circle round the lamp. What the room looks like on the move depends on what it is made of:

    kept      it keeps its shape, and only its clocks slow down, as Fleming says (The Zero-Point Universe, ch. 21 and 22)
    passed    it is made as patches of light are among pairs that hand their swing on. It gets √(1−v²) times as long along the way it goes, and its clocks slow by as much (drop.py)
    alone     it is made as patches are among pairs that keep their swing to themselves. It gets longer, and wider too (drop.py)

Lengths are in λ₀, times in T₀, and light speed is 1.

    python -m sim.williamson_fleming.wind       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import drop, full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"wind.json"
SOLVER = 1
ROOM, WALL, SKIN = 3., 160., .04                             # how far the mirrors are from the lamp, how strong they are, and how soft their edge is
LAMP, BLINK, START = .08, .28, 1.1                           # how big the lamp is, how short its flash is, and when it flashes
EDGE, SOAK = 2.4, 5.                                         # where there is no mirror, light is soaked up: how far that goes on, and how strong it gets
ARC = .4                                                     # half of the angle that the mirror at the end of an arm takes up, in radians
SPEEDS = dict(kept=(.1, .2, .3, .4, .5, .6), passed=(.1, .2, .3, .4, .5, .6), alone=(.1, .2, .3))
TURNS = tuple(range(0, 105, 15))                             # degrees between an arm and the way the room goes
TURNED = .3                                                  # how fast the room goes when we turn the arms


def shape(kind, v):
    """How long, how wide and how fast its clocks are, next to at rest"""
    less = math.sqrt(1-v*v)
    if kind == "kept" or not v:
        return 1., 1., less
    if kind == "passed":
        return less, 1., less
    rows = [[0., 0., 1., 1., 1.]]+json.loads(drop.OUT.read_text(encoding="utf-8"))["runs"]["rush/alone"]
    return tuple(float(np.interp(v, [r[1] for r in rows], [r[k] for r in rows])) for k in (2, 3, 4))


class Room:
    """`arms` is None for mirrors all round, or how far each arm is turned from the way the room goes, in radians, as it is at rest"""
    def __init__(self, v=0., shape=(1., 1., 1.), arms=None, h=1/32):
        long, wide, self.pace = shape
        self.v, self.h, self.dt, self.time = v, h, .5*h, 0.
        n = 2*round((ROOM*max(long, wide)+(.4 if arms is None else EDGE))/h)
        x = (np.arange(n)+.5-n/2)*h
        X, Y = np.meshgrid(x, x, indexing="ij")
        A, B = X/long, Y/wide                                # where it is when the room is at rest
        far = np.hypot(A, B)
        self.wall = WALL/(1+np.exp(-(far-ROOM)/SKIN))
        self.soak = np.zeros_like(X)                         # what goes out where there is no mirror is soaked up
        if arms is not None:
            c = np.max([(A*math.cos(a)+B*math.sin(a))/np.maximum(far, 1e-9) for a in arms], axis=0)
            open_ = 1/(1+np.exp((c-math.cos(ARC))/.02))
            self.wall *= 1-open_
            self.soak = SOAK*np.clip((far-ROOM)/EDGE, 0, 1)**2*open_
        self.lamp = np.exp(-far**2/2/LAMP**2)/LAMP**2
        # If the pairs of the lamp hand their swing on, those at its front are out of step with those at its back
        self.late = v*A if long < 1 else 0*A
        self.u, self.p, self.seen = 0*X, 0*X, []

    def flash(self, time):
        q = (time*self.pace-self.late-START)/BLINK
        return self.lamp*(1-q*q)*np.exp(-q*q/2)

    def change(self, u, p, time):
        """How fast u and p change. p is ∂u/∂t − v ∂u/∂x: how u changes for someone who stays with the aether."""
        def near(a):
            a = np.pad(a, 2)
            along = (8*(a[3:-1, 2:-2]-a[1:-3, 2:-2])-a[4:, 2:-2]+a[:-4, 2:-2])/12/self.h
            return a, along
        U, du = near(u)
        _, dp = near(p)
        bend = (16*(U[3:-1, 2:-2]+U[1:-3, 2:-2]+U[2:-2, 3:-1]+U[2:-2, 1:-3])-U[4:, 2:-2]-U[:-4, 2:-2]-U[2:-2, 4:]-U[2:-2, :-4]-60*u)/12/self.h**2
        lit = self.flash(time) if time*self.pace < START+8*BLINK else 0.
        return self.v*du+p-self.soak*u, self.v*dp+bend-self.wall*u-self.soak*p+lit

    def advance(self, until):
        while self.time < until-1e-9:
            u, p, d, t = self.u, self.p, self.dt, self.time
            a, A = self.change(u, p, t)
            b, B = self.change(u+d/2*a, p+d/2*A, t+d/2)
            c, C = self.change(u+d/2*b, p+d/2*B, t+d/2)
            e, E = self.change(u+d*c, p+d*C, t+d)
            self.u, self.p, self.time = u+d/6*(a+2*b+2*c+e), p+d/6*(A+2*B+2*C+E), t+d
            n = len(u)//2
            self.seen.append([self.time, float(self.u[n-1:n+1, n-1:n+1].mean())])
        return self


def trip(kind, v, turn=0.):
    """How long light takes to a mirror and back, in a straight line. At rest the mirror is `turn` radians from the way the room goes."""
    long, wide, _ = shape(kind, v)
    a, b = ROOM*long*math.cos(turn), ROOM*wide*math.sin(turn)
    return 2*math.sqrt((a*a+b*b)*(1-v*v)+a*a*v*v)/(1-v*v)


def echo(kind, v, arms=None, h=1/32):
    """The light that comes back to the middle. `back` is when the middle of it gets there, and `high` is how strong it gets at most.
    With mirrors all round or on more than one arm, `seen` is what is seen in the middle from the flash on, by the room's own clock."""
    room = Room(v, shape(kind, v), arms, h)
    ways = arms or (0., math.pi/2)
    room.advance(max(trip(kind, v, a) for a in ways)+(START+6*BLINK)/room.pace)
    t, u = np.array(room.seen).T
    some = t > min(trip(kind, v, a) for a in ways)+(START-4*BLINK)/room.pace
    every = max(1, round(.04/room.dt/room.pace))
    out = dict(back=float((u[some]**2*t[some]).sum()/(u[some]**2).sum()), high=float(np.abs(u[some]).max()))
    return out | (dict(seen=[[float(a*room.pace), float(b)] for a, b in zip(t[::every], u[::every])]) if arms is None or len(arms) > 1 else {})


def cases():
    side = math.pi/2
    out = {"rest/all": (echo, dict(kind="kept", v=0.)), "rest/arm": (echo, dict(kind="kept", v=0., arms=[0.])), "rest/two": (echo, dict(kind="kept", v=0., arms=[0., side]))}
    for k, speeds in SPEEDS.items():
        for v in speeds:
            out |= {f"{k}/{v}/all": (echo, dict(kind=k, v=v)), f"{k}/{v}/along": (echo, dict(kind=k, v=v, arms=[0.])), f"{k}/{v}/across": (echo, dict(kind=k, v=v, arms=[side]))}
    out |= {f"turned/{k}/{t}": (echo, dict(kind=k, v=TURNED, arms=[math.radians(t)])) for k in ("kept", "passed") for t in TURNS if t % 90}
    for k in ("kept", "passed"):
        out |= {f"fine/{k}/{name}": (echo, dict(kind=k, v=.5, arms=a, h=1/48)) for name, a in (("all", None), ("along", [0.]), ("across", [side]))}
    return out | {"fine/rest/all": (echo, dict(kind="kept", v=0., h=1/48)), "fine/rest/arm": (echo, dict(kind="kept", v=0., arms=[0.], h=1/48))}


def cached(name):
    f, how = cases()[name]
    more = [shape(how["kind"], how["v"])] if how["kind"] == "alone" else []       # the shape comes from other runs
    return fr.CACHE/f"wind_{hashlib.sha1(json.dumps([SOLVER, f.__name__, how, *more], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(name)
    if not path.exists():
        f, how = cases()[name]
        fr.save(path, f(**how))
    return name, json.loads(path.read_text(encoding="utf-8"))


def went(runs, name, kind, v):
    """How long the light was under way, there and back. The flash has a length and the mirrors have a skin, so we go by the run at rest, where we know that it is 2 × ROOM."""
    fine = "fine/" if name.startswith("fine/") else ""
    pace = shape(kind, v)[2]
    return runs[name]["back"]-(runs[fine+("rest/all" if name.endswith("/all") else "rest/arm")]["back"]-2*ROOM)/pace


def pack(runs):
    out = dict(speeds={k: list(s) for k, s in SPEEDS.items()}, turns=TURNS, turned=TURNED, shapes={f"{k}/{v}": shape(k, v) for k, s in SPEEDS.items() for v in s}, seen={k: runs[k]["seen"] for k in ("rest/all", "rest/two")})
    out["rows"] = {k: [[v, went(runs, f"{k}/{v}/along", k, v), trip(k, v), went(runs, f"{k}/{v}/across", k, v), trip(k, v, math.pi/2), runs[f"{k}/{v}/all"]["high"]/runs["rest/all"]["high"]] for v in s] for k, s in SPEEDS.items()}
    arm = lambda k, t: f"{k}/{TURNED}/{'across' if t else 'along'}" if t % 90 == 0 else f"turned/{k}/{t}"
    out["arms"] = {k: [[t, went(runs, arm(k, t), k, TURNED), trip(k, TURNED, math.radians(t))] for t in TURNS] for k in ("kept", "passed")}
    out["fine"] = {k: [went(runs, f"fine/{k}/along", k, .5), went(runs, f"fine/{k}/across", k, .5), runs[f"fine/{k}/all"]["high"]/runs["fine/rest/all"]["high"]] for k in ("kept", "passed")}
    return tidy(out)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the room in the aether wind are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    table = lambda q, wide: isinstance(q, list) and len(q) > 1 and all(isinstance(r, list) and len(r) == wide and all(map(number, r)) for r in q)
    need(isinstance(data, dict) and set(data) == {"speeds", "turns", "turned", "shapes", "seen", "rows", "arms", "fine"}, "a part is missing")
    need((data["speeds"], data["turns"], data["turned"]) == ({k: list(s) for k, s in SPEEDS.items()}, list(TURNS), TURNED), "they were made with other settings")
    need(data["shapes"] == json.loads(json.dumps(tidy({f"{k}/{v}": shape(k, v) for k, s in SPEEDS.items() for v in s}))), "the rooms have other shapes")
    need(set(data["seen"]) == {"rest/all", "rest/two"} and all(table(q, 2) and len(q) > 150 for q in data["seen"].values()), "what is seen at rest is missing")
    need(set(data["rows"]) == set(SPEEDS) and all(table(q, 6) and [r[0] for r in q] == list(SPEEDS[k]) for k, q in data["rows"].items()), "a speed is missing")
    need(set(data["arms"]) == {"kept", "passed"} == set(data["fine"]) and all(table(q, 3) and [r[0] for r in q] == list(TURNS) for q in data["arms"].values()) and all(len(q) == 3 and all(map(number, q)) for q in data["fine"].values()), "an arm is missing")
    for k, q in data["rows"].items():
        need(all(abs(along/a-1) < .03 and abs(across/b-1) < .01 for _, along, a, across, b, _ in q), "light should take as long as it does in straight lines")
    for v, along, _, across, _, high in data["rows"]["passed"]:
        need(abs(along-across) < .02 and abs(across*math.sqrt(1-v*v)/2/ROOM-1) < .005 and abs(high-1) < .01, "in a room that gets shorter by itself, nothing should show")
    for k in ("kept", "alone"):
        late = [r[1]-r[3] for r in data["rows"][k]]
        need(all(b > a > 0 for a, b in zip(late, late[1:])) and data["rows"][k][-1][5] < .9, "in the other rooms light should come back late from the ends, and blurred")
    need(all(abs(t/a-1) < .01 for q in data["arms"].values() for _, t, a in q), "light should take as long as it does in straight lines, however the arms are turned")
    for k in ("kept", "passed"):
        r = data["rows"][k][SPEEDS[k].index(.5)]
        need(all(abs(a-b) < .03 for a, b in zip(data["fine"][k], (r[1], r[3], r[5]))), "the size of our cells shouldn't matter")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(name, round(q["back"], 3), round(q["high"], 3), flush=True)
    if not a.only:
        data = json.loads(json.dumps(pack(runs)))
        for k, q in data["rows"].items():
            print(k, *q, sep="\n   ")
        print(data["arms"], data["fine"])
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
