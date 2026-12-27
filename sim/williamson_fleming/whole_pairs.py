"""Can strong light free a whole pair of charges? The flat world of letting_go.py, where charge may only come whole.

In letting_go.py pairs that are turned too far leave any amount of charge behind. Here no ends may be left over. The ends that
pairs would have handed on wait where they are, and pair up again after about `life` if nothing comes of them. Where a whole charge's
worth of each kind is waiting, a positive and a negative charge come free at once, each lining up `unit` of the pairs beside it.
Light moves whole charges as in letting_go.Whole, and two unlike ones that meet cancel.

Fleming says a zepton already holds an electron and a positron, and that light with enough energy sets them free: "a simple energy
transition from virtual to stable or meta-stable particles" (The Zero-Point Universe, pp. 46-47). The rule here is this lab's own.

    python -m sim.williamson_fleming.whole_pairs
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

from sim.williamson_fleming import full_aether_runs as fr, letting_go as lg

OUT = Path(__file__).with_name("output")/"whole_pairs.json"
SOLVER = 2
UNIT, LIFE, REACH, MEET = .15, 1., .25, .05     # how far one charge lines pairs up, how long ends wait, how far they gather from, and how near cancels


class Free(lg.Whole):
    """`charges` are those there now and `past` those that have gone. Each is {sign, at, owed, born, path of [t, x, y]}."""

    def __init__(self, limit=.8, unit=UNIT, life=LIFE, reach=REACH, meet=MEET, **k):
        super().__init__(limit, **k)
        if unit+lg.ROOM > limit:
            raise ValueError("Charges can only stay whole if the pairs beside them are well within the limit")
        self.unit, self.life, self.reach, self.meet, self.one = unit, life, reach, meet, unit/lg.ONE*lg.charge_of_one()
        self.charges, self.past, self.events, self.waiting, self.t = [], [], [], np.zeros((self.n, self.n)), 0.
        self.nearest, self.cost, self.gathering = 0., 0., np.exp(-self.k2*reach**2/2)*math.tau*reach**2

    def far(self, d):
        return (d+self.length/2) % self.length-self.length/2

    def beside(self, at, width):
        return np.exp(-(self.far(self.x-at[0])**2+self.far(self.y-at[1])**2)/(2*width**2))

    def step(self, dt, count=False):
        self.advance(dt)
        self.t += dt
        self.waiting *= math.exp(-dt/self.life)
        self.let_go(count)

    def let_go(self, count=False):
        lg.LetGo.let_go(self, count)
        if not ((self.p**2).sum(0)+self.u**2).max() < (1.05*self.limit)**2:
            raise FloatingPointError("Some pairs could not be brought back to the limit without leaving ends")
        if not self.given.any():
            return
        rest = self.given
        if self.charges:
            # What pairs beside a charge hand on moves it. Where two are near, they share it.
            say = np.array([self.beside(c["at"], self.heed) for c in self.charges])
            say = say/np.maximum(say.sum(0), 1)
            for c, w in zip(self.charges, say):
                c["owed"] = c["owed"]-(self.given*w).sum((1, 2))*self.h**2/(c["sign"]*self.one)
            rest = rest*(1-say.sum(0))
            for c in self.charges:
                self.move(c, count)
            self.cancel()
        self.waiting += self.d(rest[0], self.kx)+self.d(rest[1], self.ky)
        while self.make(count):
            self.cancel()

    def move(self, c, count):
        for _ in range(int(math.hypot(*c["owed"])/self.hop)):
            before, step = self.total() if count else 0, c["owed"]*self.hop/math.hypot(*c["owed"])
            self.p = self.p-self.charge(*(c["at"]+step/2), c["sign"]*self.unit)*step[:, None, None]
            c["at"], c["owed"] = c["at"]+step, c["owed"]-step
            if count:
                self.freed += before-self.total()
        if tuple(c["at"]) != tuple(c["path"][-1][1:]):
            c["path"].append([self.t, *c["at"]])

    def cancel(self):
        """Two unlike charges within `meet` of each other cancel, the closest first."""
        pairs = sorted((math.hypot(*self.far(a["at"]-b["at"])), i, j) for i, a in enumerate(self.charges) for j, b in enumerate(self.charges) if a["sign"] > 0 > b["sign"])
        gone = set()
        for apart, i, j in pairs:
            if apart < self.meet and not {i, j} & gone:
                gone |= {i, j}
                self.p = self.p-self.settled(sum(self.charge(*self.charges[k]["at"], self.charges[k]["sign"]*self.unit) for k in (i, j)))
                self.events.append([self.t, "cancel", *self.charges[i]["at"], *self.charges[j]["at"]])
        self.past += [self.charges[k] for k in sorted(gone)]
        self.charges = [c for k, c in enumerate(self.charges) if k not in gone]

    def make(self, count):
        """Frees one charge of each kind if there is enough waiting, each where the most is."""
        here = np.fft.ifft2(np.fft.fft2(self.waiting)*self.gathering).real/self.one
        spots = [np.unravel_index((sign*here).argmax(), here.shape) for sign in (1, -1)]
        self.nearest = max(self.nearest, enough := min(here[spots[0]], -here[spots[1]]))
        if enough < 1:
            return False
        before, new = self.total() if count else 0, []
        for sign, k in zip((1, -1), spots):
            at = np.array([self.x[k], self.y[k]])
            used = np.maximum(sign*self.waiting, 0)*self.beside(at, self.reach)
            used /= used.sum()
            at = self.far(at+np.array([(self.far(q-o)*used).sum() for q, o in zip((self.x, self.y), at)]))
            self.waiting -= sign*used*self.one/self.h**2
            new.append(dict(sign=sign, at=at, owed=np.zeros(2), born=self.t, path=[[self.t, *at]]))
        self.p = self.p+self.settled(sum(self.charge(*c["at"], c["sign"]*self.unit) for c in new))
        self.charges += new
        self.events.append([self.t, "free", *new[0]["at"], *new[1]["at"]])
        if count:
            self.cost += self.total()-before
        return True


@dataclass(frozen=True)
class Case:
    strength: float = .9            # how hard the light turns the pairs to start with, over the limit
    turn: float = 90.
    m: int = 1
    then: tuple = ()                # (turn, m) of each ring after the first, and its strength if that differs
    unit: float = UNIT
    life: float = LIFE
    reach: float = REACH
    meet: float = MEET
    limit: float = .8
    n: int = 96
    length: float = 4.
    step: float = .02
    hop: float = lg.HOP
    periods: float = 4.             # for each ring
    count: bool = False


STRENGTHS = tuple(round(.5+.05*k, 2) for k in range(11))
ROUND = ((90., 0),)*4


def cases():
    out = {"base": Case(), "back": Case(then=((270., 1),)), "again": Case(then=((90., 1),)*3), "round": Case(then=ROUND), "meet": Case(then=((270., 1, .8),)), "budget": Case(step=.005, count=True, periods=2.5)}
    out |= {f"strength/{s:g}": Case(strength=s) for s in STRENGTHS if s != .9}
    out |= {f"small/{s:g}": Case(strength=s, unit=.1) for s in STRENGTHS}
    out |= {f"turn/{t}": Case(turn=float(t)) for t in range(0, 360, 45) if t != 90}
    out |= {f"shape/{m}": Case(m=m) for m in (0, 2, 3)}
    out |= {f"unit/{q}": Case(unit=q) for q in (.2, .3, .4)}
    out |= {f"check/{k}": Case(**q) for k, q in dict(coarse=dict(n=64), fine=dict(n=144), step=dict(step=.01), box=dict(n=120, length=5.), hop=dict(hop=.005), brief=dict(life=.5), long=dict(life=2.),
            near=dict(reach=.2), wide=dict(reach=.3)).items()}
    # Do the steps in how many come free, and the meeting, hold up?
    back = dict(then=((270., 1, .8),))
    out |= {f"edge/{s:g}/{k}": Case(strength=s, **q) for s in (.6, .65) for k, q in dict(step=dict(step=.01), fine=dict(n=144)).items()}
    out |= {f"two/{s:g}/fine": Case(strength=s, unit=.1, n=144) for s in (.85, .9)} | {"two/0.9/step": Case(unit=.1, step=.01), "two/0.85/step": Case(strength=.85, unit=.1, step=.01)}
    out |= {"meet/close": Case(meet=.025, **back), "meet/fine": Case(n=144, **back), "meet/step": Case(step=.01, **back), "meet/hop": Case(hop=.005, meet=.025, **back)}
    return out


def run(c: Case):
    w = Free(c.limit, c.unit, c.life, c.reach, c.meet, hop=c.hop, n=c.n, length=c.length)
    sent, after = 0., []
    for turn, m, *strength in ((c.turn, c.m), *c.then):
        before = w.total()
        w.ring((strength or [c.strength])[0]*c.limit, turn, m)
        sent += w.total()-before
        for _ in range(round(c.periods/c.step)):
            w.step(c.step, c.count)
        after.append([[q["sign"], *q["at"]] for q in w.charges])
    tidy = lambda x: [tidy(q) for q in x] if isinstance(x, (list, tuple, np.ndarray)) else x if isinstance(x, (str, int)) else round(float(x), 5)
    return dict(
        after=tidy(after), events=tidy(w.events), charges=[dict(sign=q["sign"], path=tidy(q["path"]), there=k >= len(w.past)) for k, q in enumerate(w.past+w.charges)],
        nearest=round(w.nearest, 5), passed=round(w.passed, 5), sent=sent, spent=w.spent, cost=w.cost, freed=w.freed)


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = fr.CACHE/f"whole_{hashlib.sha1(json.dumps([SOLVER, asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"
    if not path.exists():
        path.write_text(json.dumps(run(c)), encoding="utf-8")
    return name, json.loads(path.read_text(encoding="utf-8"))


TRACKS = {"base": 1, "meet": 2, "again": 4, "round": 5}         # the runs whose paths the lab draws, and how many rings each has
CHECKS = [["base", "As above"], ["check/coarse", "Coarser grid, 64 × 64"], ["check/fine", "Finer grid, 144 × 144"], ["check/step", "Half the time step"], ["check/box", "Wider box, 5 λ₀"], ["check/hop", "Hops half as long"],
          ["check/brief", "Ends wait half as long"], ["check/long", "Ends wait twice as long"], ["check/near", "Ends gather from 0.2 λ₀"], ["check/wide", "Ends gather from 0.3 λ₀"]]


def pack(runs):
    """What the lab needs. For each run, how many pairs of charges it freed, how many are left, how far apart the first two ended and how
    near it came to another pair, as a share of a whole charge. 0 apart means they met and cancelled."""
    def at(q):
        a, b = q["charges"][:2] if q["charges"] else (None, None)
        return [sum(e[1] == "free" for e in q["events"]), len(q["after"][-1])//2, round(math.dist(a["path"][-1][1:], b["path"][-1][1:]), 4) if a and a["there"] else 0, round(min(1, q["nearest"]), 4)]
    runs = runs | {"strength/0.9": runs["base"], "turn/90": runs["base"], "shape/1": runs["base"], f"unit/{UNIT}": runs["base"]}
    b = runs["budget"]
    return dict(
        ours=dict(unit=UNIT, life=LIFE, reach=REACH, meet=MEET), shares=STRENGTHS, checks=CHECKS, runs={k: at(q) for k, q in sorted(runs.items())},
        tracks={k: [[q["sign"], q["there"], q["path"]] for q in runs[k]["charges"]] for k in TRACKS}, events={k: [[*e[:2], round((e[3]+e[5])/2, 4)] for e in runs[k]["events"]] for k in TRACKS}, ends={k: round(n*cases()[k].periods, 3) for k, n in TRACKS.items()},
        way={str(t): [round(q["charges"][0]["path"][-1][2], 4), q["charges"][0]["there"]] for t in range(0, 360, 45) if (q := runs[f"turn/{t}"])},
        budget=dict(birth=b["cost"]/b["sent"], spent=b["spent"]/b["sent"], hops=b["freed"]/b["sent"]))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that make sense."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The whole-pairs results are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and isinstance(data.get("runs"), dict), "a part is missing")
    runs = data["runs"]
    need(set(runs) == set(cases()) | {"strength/0.9", "turn/90", "shape/1", f"unit/{UNIT}"}, "a run is missing")
    for name, q in runs.items():
        need(isinstance(q, list) and len(q) == 4 and all(map(number, q)) and 0 <= q[1] <= q[0] and 0 <= q[2] < 2 and 0 <= q[3] <= 1, name)
        need((q[0] > 0) == (q[3] == 1), f"{name} should free charges exactly when enough ends wait")
    need(data.get("ours") == dict(unit=UNIT, life=LIFE, reach=REACH, meet=MEET) and list(data.get("shares", [])) == list(STRENGTHS) and [list(q) for q in data.get("checks", [])] == [list(q) for q in CHECKS], "they were made with other settings")
    for row in ("strength", "small"):
        got = [runs[f"{row}/{s:g}"] for s in STRENGTHS]
        need(got[0][0] == 0 and all(a[0] <= b[0] and a[3] <= b[3] for a, b in zip(got, got[1:])), "stronger light should free at least as many")
    need(all(runs[k][:2] == [1, 1] and abs(runs[k][2]-runs["base"][2]) < .07 for k, _ in CHECKS), "the main result depends on the grid or on how ends wait")
    need(all(runs[f"edge/{s:g}/{k}"][:2] == runs[f"strength/{s:g}"][:2] for s in (.6, .65) for k in ("step", "fine")) and all(runs[f"two/{s:g}/{k}"][:2] == runs[f"small/{s:g}"][:2] for s in (.85, .9) for k in ("step", "fine")),
         "how many come free depends on the grid or the step")
    need(all(runs[f"meet/{k}"][:2] == [1, 0] for k in ("close", "fine", "step", "hop")), "whether the two meet depends on the grid, the step or how near they must be")
    way = data.get("way")
    need(isinstance(way, dict) and all(isinstance(q := way.get(str(t)), list) and len(q) == 2 and number(q[0]) for t in range(0, 360, 45)), "the timings are missing")
    need(all(abs(way[str(t)][0]+way[str(t+180)][0]) < 1e-3 for t in range(0, 180, 45)), "turning the light upside down should swap the two charges")
    need(all(isinstance(data.get(k), dict) and set(data[k]) == set(TRACKS) for k in ("tracks", "events", "ends")), "the paths are missing")
    for name in TRACKS:
        tracks, events = data["tracks"][name], data["events"][name]
        need(isinstance(events, list) and all(len(e) == 3 and number(e[0]) and e[1] in ("free", "cancel") and number(e[2]) for e in events) and [e[0] for e in events] == sorted(e[0] for e in events), f"what happens in {name}")
        need(isinstance(tracks, list) and len(tracks) == 2*sum(e[1] == "free" for e in events) and sum(q[0] for q in tracks) == 0 and sum(q[1] for q in tracks) == 2*runs[name][1] == len(tracks)-2*sum(e[1] == "cancel" for e in events), f"{name} doesn't have as many charges of each kind")
        for sign, there, path in tracks:
            need(sign in (1, -1) and isinstance(there, bool) and path and all(len(p) == 3 and all(map(number, p)) for p in path) and all(p[0] < q[0] for p, q in zip(path, path[1:])) and path[-1][0] <= data["ends"][name], f"a path in {name}")
    need(runs["meet"][:2] == [1, 0] and runs["round"][:2] == [1, 0], "a pair that is brought back together should cancel")
    b = data.get("budget")
    need(isinstance(b, dict) and all(number(b.get(k)) and 0 < b[k] < 1 for k in ("birth", "spent")) and number(b.get("hops")) and b["birth"] < b["spent"] < 1, "the energies don't add up")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a = a.parse_args()
    with ProcessPoolExecutor(a.workers) as pool:
        runs = dict(pool.map(one, [(k, c) for k, c in cases().items() if k.startswith(a.only)]))
    for name, q in runs.items():
        print(name, [[s, round(x, 3), round(y, 3)] for s, x, y in q["after"][-1]], [e[:2] for e in q["events"]], "nearest", round(q["nearest"], 3))
    if not a.only:
        data = pack(runs)
        check(data)
        OUT.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
