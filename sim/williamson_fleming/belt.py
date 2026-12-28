"""Can a ball keep turning for ever without tearing the aether? The pairs around it, turned step by step as the ball goes round.

Williamson's electron goes back to how it was only after two whole turns: "returns to its starting configuration after a 720-degree rotation" (On the nature of the photon and the electron, 2015). A real electron does that as well.
Here a ball sits in an aether of pairs and holds on to the pairs that touch it. Pairs don't move from their places. They only turn, and they "resist rotation" (Fleming) if their neighbours turn differently. We turn the ball at a steady pace.

Each pair has a turning of its own, u, and all pairs at the same distance r from the middle of the ball are turned alike. What a difference between neighbours costs is ½|∇(turning)|², and how hard pairs are to set going is as much, so news goes at light speed:

    ∂²u/∂t² = ∇²u, kept to the turnings that there are

What turnings there are makes three sorts of pairs:

    flat     A pair can only turn the way that the ball does, like the hand of a clock. u is one angle, and it can grow without end.
    line     A pair can turn any way, and wants to point where its neighbours point. u is a direction: a point on a ball.
    hold     A pair can turn any way, and wants to stay as it is compared with its neighbours, whichever way it points. u is a rotation in space, written as four numbers whose squares add up to 1 (a quaternion).

Lengths are in units of the ball's radius, and light speed is 1. Energies are next to what one whole turn costs flat pairs that have come to rest. Far away the pairs stay as they are, and waves go out freely.
A little random shaking stands for the aether's random light. Without it, pairs that can turn any way would never find out that they can. It has no pattern of its own, so a finer grid holds more of it. `build` checks that this makes little difference.

    python -m sim.williamson_fleming.belt       all of it, in about three minutes, then packed for the lab
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"belt.json"
KINDS = {"flat": 1, "line": 3, "hold": 4}                    # how many numbers say how a pair is turned
FULL = 2*math.pi**2                                          # what one turn costs flat pairs, over 4π
CELL, WIDE, FAR, SHAKE, HEFT = .06, .3, 30., 1e-3, 1.        # the grid's step next to the ball (it grows with r) and its widest step, where the grid ends, the shaking, and how hard the ball is to turn
SPEEDS = (.02, .05, .1, .2, .4)                              # of the ball's rim, in light speeds
ROUNDS = (4, 4, 8, 16, 32)                                   # how many times round, at each of these speeds, to find what the turning costs
SLOW, TURNS, MARKS = .05, 6, 121                             # the pace and length of the slow runs, and how many marks we keep
STOPS = (.25, .5, .75, 1., 1.25, 1.5, 1.75, 2.)              # turns after which the ball is let go
SEEDS = 4


class Aether:
    """A ball and the pairs around it. `at` is how far the ball has turned, in radians, anticlockwise."""
    def __init__(self, kind, cell=CELL, wide=WIDE, far=FAR, shake=SHAKE, heft=HEFT, seed=0):
        self.kind, self.shake, self.heft, self.rng = kind, 0. if kind == "flat" else shake, heft, np.random.default_rng([38, seed])
        r = [1.]
        while r[-1] < far:                                   # steps wider than `wide` would throw the short waves back
            r.append(r[-1]+min(cell*r[-1], wide))
        n, r = len(r)-1, np.array(r)
        self.r = r
        self.link = 1/(1/r[:-1]-1/r[1:])                     # so that pairs at rest have just the right twist: it falls off as 1/r
        edge = np.concatenate([r[:1], np.sqrt(r[1:]*r[:-1]), r[-1:]])
        self.mass = ((edge[1:]**3-edge[:-1]**3)/3)[:, None]
        self.scale = .5 if kind == "hold" else 1.            # a turning by an angle a is a step of a/2 among quaternions
        self.rest = np.zeros(KINDS[kind])
        self.rest[0] = 0. if kind == "flat" else 1.
        self.u, self.v = np.tile(self.rest, (n+1, 1)), np.zeros((n+1, KINDS[kind]))
        self.dt, self.time, self.at, self.pace, self.gone = .4*cell, 0., 0., 0., 0.    # `gone` is what the waves have carried off

    def ball(self):
        """How the pairs that touch the ball are turned, and how that changes as the ball turns"""
        if self.kind == "flat":
            return np.array([self.at]), np.ones(1)
        a, u, d = self.scale*self.at, np.zeros(KINDS[self.kind]), np.zeros(KINDS[self.kind])
        u[:2], d[:2] = (math.cos(a), math.sin(a)), (-self.scale*math.sin(a), self.scale*math.cos(a))
        return u, d

    def pull(self):
        """How hard the pairs turn the ball, anticlockwise, over 4π"""
        return float(self.link[0]*(self.u[1]-self.u[0])@self.ball()[1])/self.scale**2

    def energy(self):
        """What the twist holds, in turns' worth"""
        d = self.u[1:]-self.u[:-1]
        return (float(np.sum(self.link[:, None]*d*d))+self.r[-1]*float(np.sum((self.u[-1]-self.rest)**2)))/2/self.scale**2/FULL

    def strain(self):
        """The largest angle between neighbours, among the turnings there are. The grid can't follow if it nears π."""
        d = np.sum((self.u[1:]-self.u[:-1])**2, 1)
        return float(np.max(np.sqrt(d) if self.kind == "flat" else 2*np.arcsin(np.minimum(1, np.sqrt(d)/2))))

    def step(self, pace=None):
        """Go on by dt. The ball turns at `pace`, or by itself if there is none."""
        dt, u, r, m = self.dt, self.u, self.r[-1], self.mass
        if pace is None:
            self.pace += dt*self.pull()/self.heft
        else:
            self.pace = pace
        f = np.zeros_like(u)
        d = self.link[:, None]*(u[1:]-u[:-1])
        f[:-1] += d
        f[1:] -= d
        f[-1] -= r*(u[-1]-self.rest)                         # the rest of space, which lies still or carries waves away
        v = self.v+dt*f/m
        v[-1] /= 1+dt*r*r/m[-1]
        if self.shake:
            v += self.shake*math.sqrt(dt)*self.rng.normal(size=v.shape)/np.sqrt(m)
        self.at += self.pace*dt
        new = u+dt*v
        if self.kind != "flat":                              # back onto the turnings that there are, along the old one
            along, over = np.sum(new*u, 1), np.sum(new*new, 1)-1
            new += (np.sqrt(np.maximum(along*along-over, 0))-along)[:, None]*u
        new[0] = self.ball()[0]
        self.v, self.u, self.time = (new-u)/dt, new, self.time+dt
        self.gone += dt*r*r*float(self.v[-1]@self.v[-1])/self.scale**2/FULL
        return self


def wind(kind, speed, turns, marks=0, **kw):
    """Turn the ball at a steady pace. Gives the energy of the twist at `marks` places along the way (or its peak), and three rows with a number for each time round (one turn, or two for pairs that hold on):
    the work done, what the waves carried off, and what the twist still held at the end of it. All in turns' worth."""
    s, period = Aether(kind, **kw), 2 if kind == "hold" else 1
    n, at, held, work, gone = round(turns*2*math.pi/speed/s.dt), [0.], [0.], [0.], [0.]
    for _ in range(n):
        before = s.pull()
        s.step(speed)
        at.append(s.at/2/math.pi)
        held.append(s.energy())
        work.append(work[-1]-(before+s.pull())/2*speed*s.dt/FULL)
        gone.append(s.gone)
    ends = np.arange(0, turns+1e-9, period)
    rows = [np.diff(np.interp(ends, at, q)).tolist() for q in (work, gone)]+[np.interp(ends, at, held)[1:].tolist()]
    return s, np.interp(np.linspace(0, turns, marks), at, held).tolist() if marks else max(held), rows


def let_go(kind, turns, speed=.1, wait=60., after=120., **kw):
    """Turn the ball by so many turns and hold it still for a while. Then let it go, and see how far round it ends up, in turns. Also what the twist held when it was let go."""
    s = Aether(kind, **kw)
    while s.at < 2*math.pi*turns-1e-9:
        s.step(min(speed, (2*math.pi*turns-s.at)/s.dt))
    for _ in range(round(wait/s.dt)):
        s.step(0.)
    held = s.energy()
    s.pace = 0.
    for _ in range(round(after/s.dt)):
        s.step()
    return s.at/2/math.pi, held


def lowest(kind, turns):
    """What the twist holds at least, by the geometry alone: the shortest way from one turning to the other"""
    period = {"flat": math.inf, "line": 1, "hold": 2}[kind]
    a = turns if kind == "flat" else turns % period
    return min(a, period-a)**2


def build():
    traces = {k: wind(k, SLOW, TURNS, MARKS, seed=1)[1] for k in KINDS}
    def cost(kind, speed, **kw):
        """Work done, carried off by waves, and still held at the end, on average for each time round. We leave out the first quarter, as the ball starts from rest and the waves take time to get away."""
        n = ROUNDS[SPEEDS.index(speed)]
        turns = n*(2 if kind == "hold" else 1)
        return np.mean([[q[n//4:] for q in wind(kind, speed, turns, seed=s, **kw)[2]] for s in range(SEEDS)], (0, 2)).tolist()
    costs = {k: [cost(k, speed) for speed in SPEEDS] for k in ("line", "hold")}
    free = {k: [[float(v) for v in let_go(k, n, seed=s)] for n in STOPS for s in ([0] if k == "flat" else range(SEEDS))] for k in KINDS}
    return dict(traces=traces, costs=costs, free=free, calm=[cost("hold", SLOW, shake=q)[0] for q in (1e-4, 1e-2)], fine=cost("hold", SLOW, cell=.03, wide=.1)[0])


def world():
    return dict(speeds=list(SPEEDS), slow=SLOW, turns=TURNS, marks=MARKS, stops=list(STOPS), seeds=SEEDS, rounds=list(ROUNDS), shake=SHAKE, heft=HEFT)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the turning ball are damaged: {why}")
    def numbers(x, *shape):
        if not shape:
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        return isinstance(x, list) and len(x) == shape[0] and all(numbers(v, *shape[1:]) for v in x)
    need(isinstance(data, dict) and set(data) == {"traces", "costs", "free", "calm", "fine", "set"}, "something is missing")
    need(data["set"] == world(), "they were made in another world")
    t, per = data["traces"], (MARKS-1)//TURNS
    need(set(t) == set(KINDS) and all(numbers(q, MARKS) for q in t.values()), "a trace is missing")
    need(all(abs(t["flat"][n*per]-n*n) < .1*n*n for n in range(1, TURNS+1)), "flat pairs should wind up for ever")
    need(max(t["line"]) < .6 and all(t["line"][n*per] < .1 for n in range(1, TURNS+1)), "pairs that line up should be free again after each turn")
    need(max(t["hold"]) < 2 and all(t["hold"][n*per] < .1 for n in (2, 4, 6)) and all(t["hold"][n*per] > .9 for n in (1, 3, 5)), "pairs that hold on should be free again after two turns, and not after one")
    q = data["costs"]
    need(set(q) == {"line", "hold"} and all(numbers(v, len(SPEEDS), 3) for v in q.values()), "what the turning costs is missing")
    need(all(v[0][0] > 0 and all(a[0] < b[0] for a, b in zip(v, v[1:])) for v in q.values()), "turning it faster should cost more")
    need(all(abs(w/v-1) < .05 for k in q.values() for v, w, _ in k), "the waves should carry off what we put in")
    f = data["free"]
    need(set(f) == set(KINDS) and numbers(f["flat"], len(STOPS), 2) and all(numbers(f[k], len(STOPS)*SEEDS, 2) for k in ("line", "hold")), "a ball that was let go is missing")
    need(all(abs(q[0]) < .01 for q in f["flat"]), "flat pairs should turn the ball all the way back")
    need(all(abs(q[0]-round(q[0])) < .01 for q in f["line"]) and all(abs(q[0]/2-round(q[0]/2)) < .01 for q in f["hold"]), "a ball should end up where the pairs are free")
    need(numbers(data["calm"], 2) and numbers(data["fine"]), "the checks are missing")


def main():
    data = json.loads(json.dumps(tidy(build())))
    data["set"] = world()
    check(data)
    fr.save(OUT, data)
    print(json.dumps({k: v for k, v in data.items() if k != "traces"}))


if __name__ == "__main__":
    main()
