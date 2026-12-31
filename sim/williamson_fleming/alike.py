"""Why are all electrons alike? An aether that gives to a wave and takes from it.

Until now the wave kept its count for ever, and that it is one quantum was something we said (both.py). It could as well have been half of one, or three.
Here the aether gives to the wave where there is a fair amount of it, and takes from it where there is hardly any or a lot. So the wave can grow and shrink, and we look at what is left in the end if it begins with more or less.
And we look at two things next to that: whether random pushes from the aether make steps in the spin, and whether an aether that gives and takes slows down one that goes along.

    python -m sim.williamson_fleming.alike        all of it, then packed for the lab
"""
from __future__ import annotations

import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from . import topple
from .along import ACROSS, UP, Ride, slope
from .both import COMPTON, F, HBAR, HOLD, cut, square, tidy, times, turn
from .topple import AT, Loose, WHAT, lies, settled, shot, turns

OUT = Path(__file__).with_name("output")/"alike.json"
RATE, LEAST, ENOUGH = .006, .8, 2.31                           # how quickly the aether gives and takes, and between how much and how much of the wave it gives (in units of m²)


class Fed(Loose):
    """One in an aether that gives and takes. The rule only asks how much of the wave there is at a place, and which way it turns.
    What is given must come from somewhere, or the fields wouldn't fit to the wave any more. Here it seeps in from round about, as heat seeps through metal. It has a price: one that goes along is braked (`coast`). The aether that it seeps through is at rest, so that could be why. With `waves` it runs in at the speed of light instead, and nothing gets lost on the way. That only helps one that goes across its spin."""
    def __init__(self, *what, rate=RATE, least=LEAST, enough=ENOUGH, waves=False, **more):
        super().__init__(*what, **more)
        self.rate, self.least, self.enough, self.waves = rate, least, enough, waves
        if self.card and rate:
            self.card.feeds(self.m, rate, least, enough, waves)
        near = (self.n-1)/2-self.x.abs().amax(0)                         # how many places to the walls
        self.coming, self.keeps = torch.zeros_like(self.p), 1-.3*((16-near)/9).clamp(0, 1)**2

    def feed(self, dt):
        """The aether changes how fast the wave turns, along the way that it turns already"""
        much, on = square(self.s)/self.m**2, times(self.s, torch.tensor([0., 0., 0., 1.], dtype=F)[:, None, None, None].expand_as(self.s))
        way = torch.where((on*self.v).sum(0) < 0, -1., 1.)
        self.v = self.v+dt*self.m**2*self.rate*(much-self.least)*(self.enough-much)*way*on

    def fit(self, dt):
        """What is missing comes in: a step of the way that `mend` goes, or what doesn't fit sets off waves that bring it, and that get out at the walls"""
        if self.waves:
            less = self.coming = (self.keeps*self.coming+dt*dt*self.misfit())*(self.rim == 0)
        else:
            less = .6*self.misfit()/(.7*self.m**2*square(self.p)+.25*square(self.s)+6)
        self.e = [e-(cut(less, a, 3)-turn(self.u[a], cut(less, a, 3, 1))) for a, e in enumerate(self.e)]
        self.w, self.v = self.w-torch.linalg.cross(less, self.p, dim=0), self.v-.5*times(torch.cat([0*less[:1], less]), self.s)

    def steps(self, k, dt):
        for _ in range(k):
            if self.rate:
                self.feed(dt)
                self.fit(dt)
            super().steps(1, dt)

    def follow(self):
        before = list(self.slid)
        super().follow()
        for a, (new, old) in enumerate(zip(self.slid, before)):
            if new != old:
                self.coming = torch.roll(self.coming, old-new, a+1)
                self.coming.select(a+1, -1 if new > old else 0).zero_()


class Jostled(Loose):
    """One that random pushes jostle. They push the hole in the pairs to and fro, and `rub` takes out again what they bring in, as in any warm thing. `warm` is the energy that each way of moving would have in the end, in units of m, and `lag` for how long a push stays much the same, in 1/m."""
    def __init__(self, *what, warm=0., lag=0., seed=1, **more):
        super().__init__(*what, **more)
        self.warmth, self.stays, self.shove, self.luck = warm*self.m, lag/self.m, np.zeros(3), np.random.default_rng(seed)
        self.heavy = self.m**2*sum(float(square(d[None]).sum()) for d in self.slopes())/3         # how much it weighs when the hole moves
        if self.card:
            self.card.jostles(self.next)

    def slopes(self):
        """How the length of the pairs changes along x, y and z"""
        size, out = torch.sqrt(square(self.p)), []
        for a in range(3):
            d = torch.zeros_like(size)
            d.narrow(a, 1, self.n-2).copy_((size.narrow(a, 2, self.n-2)-size.narrow(a, 0, self.n-2))/2)
            out.append(d)
        return out

    def next(self, dt):
        """The next push"""
        new, keep = self.luck.normal(size=3)*math.sqrt(2*self.rub*self.warmth/self.heavy*dt), math.exp(-dt/self.stays) if self.stays else 0.
        self.shove = keep*self.shove+(1-keep)*new
        return self.shove.tolist()

    def steps(self, k, dt):
        for _ in range(k):
            more = sum(f*d for f, d in zip(self.next(dt), self.slopes()))
            self.w = self.w+more*self.p/torch.sqrt(square(self.p)).clamp(1e-9)
            super().steps(1, dt)


DOWN = 0., 0., -1.


# --- The runs ------------------------------------------------------------------------------------
# All in units of 1/m and m, as in topple.py. `part` is how much of the wave there is at first: 1 for one quantum, as our electron has.
RAW, MADE = topple.RAW/"alike.json", 1
RUNS = {
    **{f"start/{q:g}": dict(part=q, film=True) for q in (.02, .2, .5, 1, 1.5, 2)},
    "knock/light": dict(knock=.25), "knock/hard": dict(knock=.6),
    **{f"rule/{rate:g}/{least:g}/{enough:g}": dict(rate=rate, least=least, enough=enough, knock=.25, long=long)
       for rate, least, enough, long in ((RATE, .7, 2.25, 9000), (RATE, .75, 2.28, 9000), (RATE, .8, 2.25, 9000), (RATE, .8, 2.29, 9000), (RATE, .8, 2.33, 9000), (RATE, .8, 2.4, 9000), (RATE, .9, 2.36, 9000), (.003, LEAST, ENOUGH, 18000), (.012, LEAST, ENOUGH, 6000))},
    **{f"pairs/{h:g}/{hold:g}": dict(h=h, hold=hold, m=m, rate=rate, least=least, enough=enough, knock=.25, long=12000)          # pairs that agree more firmly or hold the wave harder, so that it is thicker
       for h, hold, m, rate, least, enough in ((2.5, 3, .35, .0012, 1.78, 5.18), (1, 8, .25, .0053, .853, 2.468), (6, 8, .25, .00021, 4.28, 12.39))},
    "check/fine": dict(part=2, n=176, m=.25, long=9000),
    "jostle/slow": dict(how="jostle", warm=60, lag=10), "jostle/toppled": dict(how="jostle", warm=20, lag=10, knock=.6), "jostle/quick": dict(how="jostle", warm=20), "jostle/none": dict(how="jostle", warm=0),
    "waves/2": dict(part=2, waves=True),
    "coast/alone": dict(how="coast", rate=0, alone=1200), "coast/fed": dict(how="coast", alone=2400), "coast/fed_up": dict(how="coast", way=UP), "coast/fed_up_wide": dict(how="coast", way=UP, n=128, alone=1000), "coast/fed_down": dict(how="coast", way=DOWN), "coast/rest": dict(how="coast", way=UP, speed=0), "coast/waves": dict(how="coast", waves=True), "coast/waves_up": dict(how="coast", way=UP, waves=True),
}


def ride(part=1., n=128, m=.35, knock=0., long=16000., tick=100., rate=RATE, least=LEAST, enough=ENOUGH, h=1., hold=HOLD, waves=False, film=False):
    """One in an aether that gives and takes, for a long time or until there is nothing left of its wave"""
    r, look = settled(HBAR/2*part, h, hold, n, m)
    s, begun = Fed(look, n, m, h*m, hold*m, magnet=r["magnet"]/m, off=r["off"]/m, rate=rate, least=least, enough=enough, waves=waves), time.time()
    s.mend()
    full, top, rows, shots = max(2.6*m*m, float(square(s.s).max())), float(s.thick().max()), [], []
    gone = []                                                    # where the middle of the charge has got to
    if knock:
        s.knock(knock)
    dt = topple.pause(h, hold, m, full*(1+knock)**2.7)
    tick = round(tick/m/dt/8)*8*dt
    while True:
        rows.append(s.row(0.))
        gone.append(((s.card if s.away else s).middle()+torch.tensor(s.slid, dtype=F)).mul(m).tolist())
        if film:
            shots.append(shot(s, full, top))
        if s.time*m >= long-1e-6 or rows[-1][AT["count"]] < .003:
            break
        s.go(tick, dt, back=False)
    print(f"{time.time()-begun:5.0f} s", dict(part=part, n=n, m=m, knock=knock, rate=rate, least=least, enough=enough, h=h, hold=hold), "count", *(round(q[AT["count"]], 3) for q in rows[::max(1, len(rows)//10)]), "spin", round(turns(rows[-1]), 3), flush=True)
    return dict(part=part, n=n, m=m, knock=knock, rate=rate, least=least, enough=enough, h=h, hold=hold, waves=waves, start={k: r[k] for k in ("energy", "rate", "size", "off")}, rows=rows, gone=gone, film=shots)


def jostle(warm, lag=0., knock=0., rub=.03, n=128, m=.35, long=5000., tick=20., calm=5):
    """One that is jostled at random. If it gets a knock, that comes after `calm` ticks."""
    r, look = settled(HBAR/2, 1., HOLD, n, m)
    s, begun = Jostled(look, n, m, m, HOLD*m, magnet=r["magnet"]/m, off=r["off"]/m, warm=warm, lag=lag), time.time()
    s.mend()
    dt, rows = topple.pause(1., HOLD, m, 2.6*m*m*(1+knock)**2.7), []
    tick = round(tick/m/dt/8)*8*dt
    while True:
        if len(rows) == calm:
            if knock:
                s.knock(knock)
            s.fetch().rub = rub                              # (the card only hears of it when it gets everything anew)
        rows.append(s.row(r["rate"]))
        if s.time*m >= long-1e-6:
            break
        s.go(tick, dt, back=False)
    print(f"{time.time()-begun:5.0f} s", dict(warm=warm, lag=lag, knock=knock), "spin", *(round(turns(q), 3) for q in rows[::max(1, len(rows)//10)]), flush=True)
    return dict(warm=warm, lag=lag, knock=knock, rub=rub, calm=calm, n=n, m=m, start={k: r[k] for k in ("energy", "rate", "size", "off")}, rows=rows)


def coast(rate=RATE, way=ACROSS, waves=False, speed=.3, alone=1600., n=100, m=.4):
    """One that is pushed up to some speed, across its spin or along it, and then goes on by itself in an aether that gives and takes"""
    t = Ride((HBAR/2, n, m, 1, HOLD, 6, .05, way, (), 0), time.time())
    if speed:
        t.up_to(speed)
    if rate:
        t.s.card.feeds(m, rate, LEAST, ENOUGH, waves)      # (without a card this one can't be made)
        t.s.move_more = lambda move, a, ahead: t.s.card.slide_flow(a, ahead)
    first = len(t.rows)
    t.alone(alone)
    rows = [[q[0], way[0]*q[2]+way[2]*q[4], 2*q[17]/HBAR] for q in t.rows[first-1:]]    # the time, how far it has got and its count
    print("coast", rate, way, waves, "speed", slope(*zip(*[q[:2] for q in rows[:len(rows)//4]])), slope(*zip(*[q[:2] for q in rows[-(len(rows)//4):]])), flush=True)
    return dict(rate=rate, way=way, waves=waves, n=n, m=m, rows=rows, gone=[q[2:5] for q in t.rows[first-1:]])


def make(how="ride", **job):
    torch.set_num_threads(int(os.environ.get("TOPPLE_THREADS", 3)))
    return dict(ride=ride, jostle=jostle, coast=coast)[how](**job)


# --- For the browser -------------------------------------------------------------------------------
SET = dict(hold=HOLD, compton=COMPTON, electron=HBAR/2, rows=WHAT, places=topple.PLACES, step=topple.STEP, fast=topple.FAST, rate=RATE, least=LEAST, enough=ENOUGH)


def ends(r, what="count", last=20):
    """How much of the wave there is at the end, or how much spin it has: the average over the last rows, next to an electron's"""
    rows = r["rows"][-last:]
    return sum(turns(q) if what == "spin" else q[AT["count"]] for q in rows)/len(rows)


def sways(r, last=40):
    """Between how little and how much of the wave it goes up and down over the last rows"""
    counts = [q[AT["count"]] for q in r["rows"][-last:]]
    return [min(counts), max(counts)]


def pace(rows, wide=41, every=8):
    """How fast one that coasts goes, over time: the slope over so many rows, since its charge goes round in small circles. And its count next to that."""
    parts = [rows[i:i+wide] for i in range(0, len(rows)-wide+1, every)]
    return [[p[wide//2][0]-rows[0][0], slope([q[0] for q in p], [q[1] for q in p]), sum(q[2] for q in p)/wide] for p in parts]


def pack(runs):
    """What the lab needs"""
    few = lambda r: [[q[AT["time"]], q[AT["count"]], turns(q)] for q in r["rows"]]
    about = lambda r: dict(n=r["n"], m=r["m"], ends=ends(r), spin=ends(r, "spin"))
    group = lambda name: {k.split("/", 1)[1]: r for k, r in runs.items() if k.startswith(name+"/")}
    films = {k: dict(**about(r), part=r["part"], start={q: r["start"][q] for q in ("energy", "size", "off")}, rows=r["rows"], sheets=topple.sheets(r["film"])) for k, r in group("start").items()}
    light = runs["knock/light"]
    return tidy(dict(set=SET, films=films, knocks={k: dict(**about(r), knock=r["knock"], lies=lies(r), rows=few(r)) for k, r in group("knock").items()},
                     rules=[dict(**about(r), sways=sways(r), **{q: r[q] for q in ("rate", "least", "enough")}) for r in (light, *group("rule").values())],
                     pairs=[dict(**about(r), **{q: r[q] for q in ("rate", "least", "enough", "h", "hold")}) for r in group("pairs").values()],
                     fine=dict(**about(runs["check/fine"]), part=runs["check/fine"]["part"]),
                     jostled={k: dict(**about(r), **{q: r[q] for q in ("warm", "lag", "knock", "calm")}, lies=lies(r), rows=few(r)) for k, r in group("jostle").items()},
                     waves=dict(**about(runs["waves/2"]), part=runs["waves/2"]["part"], rows=few(runs["waves/2"])),
                     coast={k: dict(n=r["n"], m=r["m"], rate=r["rate"], rows=pace(r["rows"])) for k, r in group("coast").items()}))


def check(data):
    """Raise ValueError unless every number and picture the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for ones that end alike are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for ones that end alike are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def about(r):
        need(number(r["n"], 8) and number(r["m"], .01, 1) and number(r["ends"], 0, 3) and number(r["spin"], 0, 3), "how one ends is missing")

    def over_time(rows, wide=3):
        need(len(rows) > 5 and all(len(q) == wide and all(map(number, q)) for q in rows) and all(q[0] > p[0] for p, q in zip(rows, rows[1:])), "part of a run is missing")
    named = lambda part: {k.split("/", 1)[1]: q for k, q in RUNS.items() if k.startswith(part+"/")}
    need(isinstance(data, dict) and set(data) == {"set", "films", "knocks", "rules", "pairs", "fine", "jostled", "waves", "coast"}, "something is missing")
    need(data["set"] == tidy(SET), "they were made in another world")
    for part, key in (("films", "start"), ("knocks", "knock"), ("jostled", "jostle"), ("coast", "coast")):
        need(set(data[part]) == set(named(key)), "a run is missing")
    for name, r in data["films"].items():
        about(r)
        over_time(r["rows"], len(WHAT))
        need(r["part"] == named("start")[name]["part"] and abs(r["rows"][0][AT["count"]]-r["part"]) < .02*r["part"], "one began with something else")
        need(all(.95 < q[AT["charge"]] < 1.05 for q in r["rows"]), "one has lost its charge")
        need(all(number(r["start"][k]) for k in ("energy", "size", "off")), "what one was like at first is missing")
        need(len(r["sheets"]) == 4 and all(topple.filed(text) == [topple.PLACES**2, topple.PLACES*len(r["rows"])] for text in r["sheets"]), "part of a film is missing, or can't be read")
    for r in (*data["knocks"].values(), *data["jostled"].values()):
        about(r)
        over_time(r["rows"])
        need(number(r["knock"], 0) and number(r["lies"], 0, 90), "how one lies at the end is missing")
    need(all(number(r[k], 0) for r in data["jostled"].values() for k in ("warm", "lag", "calm")), "how hard one was pushed is missing")
    need([[q[k] for k in ("rate", "least", "enough")] for q in data["rules"]] == tidy([[RATE, LEAST, ENOUGH], *([q[k] for k in ("rate", "least", "enough")] for q in named("rule").values())]), "a rule is missing")
    need([[q["h"], q["hold"]] for q in data["pairs"]] == [[q["h"], q["hold"]] for q in named("pairs").values()], "one with other pairs is missing")
    for r in (*data["rules"], *data["pairs"]):
        about(r)
    need(all(len(q["sways"]) == 2 and all(number(v, 0, 3) for v in q["sways"]) and q["sways"][0]-1e-3 <= q["ends"] <= q["sways"][1]+1e-3 for q in data["rules"]), "how much one still goes up and down is missing")
    about(data["fine"])
    about(data["waves"])
    over_time(data["waves"]["rows"])
    for r in data["coast"].values():
        over_time(r["rows"])


if __name__ == "__main__":
    kept = pack(topple.run(RAW, RUNS, make, MADE))
    check(kept)
    OUT.write_text(json.dumps(kept, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
