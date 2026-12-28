"""Why does light go slower in glass? Light goes past a block of atoms in the flat world, where nothing changes along z.

The light tips the pairs along z, by u, as in flat_light.py, but so little that light goes through light without a trace. An atom is a nucleus held still and an electron with no
mass, on a spring of stiffness `hold` that lets it move along z, by w. (In a flat world both are long threads, seen end on.) They are soft blurs. Every `wait` the electron jumps, just
far enough that the energy stays what it was, as in `atom.py`:

    between jumps:  du/dt = v    dv/dt = -(swing)² u          for each wave, with `swing` how fast pairs let that wave swing
    at a jump:      w goes up by d and u down by d × blur      with the pull of the pairs, half way along the jump, equal to that of the spring

That is all. No atom keeps light, and between the atoms the pairs are what they are everywhere else. How fast light should then go through a regular grid of atoms can be worked out (`slower`).

    python -m sim.williamson_fleming.glass       what is missing is run, then packed for the lab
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
from sim.williamson_fleming.atom import A as PAIR, W0, num, tidy

OUT = Path(__file__).with_name("output")/"glass.json"
SOLVER = 1
LEAD, RIM = 3., 2.             # how much empty space there is before and after the glass, and how much of the ends soaks up light


@dataclass(frozen=True)
class Case:
    colour: float = 1.          # length of the light's waves in empty space
    hold: float = 26.
    spacing: float = .16
    blur: float = .06
    rows: int = 40              # how many atoms deep the glass is
    wait: float = .02
    cells: int = 8              # to one spacing
    sudden: bool = False        # switch the light on at once, and note what comes through
    wide: int = 1               # how many atoms across, before it is the same again
    tilt: bool = False          # the light comes in at a slant, just enough to fit one wave across
    seed: int = 0               # with this, the atoms are put down at random


def swing(k2):
    """How fast a wave swings among pairs, for (2π over its length)²"""
    return np.sqrt(k2/(1+k2*(1+PAIR**2*k2)/W0**2))


def tilt(c):
    """How fast the light turns sideways"""
    return 2*math.pi/(c.wide*c.spacing) if c.tilt else 0.


class Strip:
    """A strip `wide` spacings wide, over and over again to the sides"""
    def __init__(self, c, atoms=True):
        self.c, self.h = c, c.spacing/c.cells
        before = math.ceil((LEAD+RIM)/c.spacing)
        n = ((2*before+c.rows)*c.cells, c.wide*c.cells)
        self.x = np.arange(n[0])*self.h
        self.face, self.side = before*c.spacing, n[1]*self.h
        self.swing = swing((2*math.pi*np.fft.fftfreq(n[0], self.h)[:, None])**2+(2*math.pi*np.fft.fftfreq(n[1], self.h)[None])**2)
        w = self.swing[:, :n[1]//2+1]
        self.turn = np.cos(w*c.wait), np.where(w > 0, np.sin(w*c.wait)/np.where(w > 0, w, 1), c.wait), -w*np.sin(w*c.wait)
        end = np.minimum(np.minimum(self.x, self.x[-1]-self.x)/RIM, 1)
        self.rim = np.exp(-5*c.wait*(1-end)**2)[:, None]
        self.u, self.v = np.zeros((2, *n))
        self.across = np.cos(tilt(c)*np.arange(n[1])*self.h)      # light at a slant is two waves, one slanting each way
        many = c.rows*c.wide if atoms else 0
        i, j = np.divmod(np.arange(many), c.wide)
        at = np.stack([self.face+(i+.5)*c.spacing, (j+.5)*c.spacing], 1)
        if c.seed and atoms:
            at = np.random.default_rng(c.seed).random((many, 2))*[c.rows*c.spacing, self.side]+[self.face, 0]
        self.places, self.w = at, np.zeros(many)
        # Each atom's blur, as the cells it covers and how much of it is in each
        reach = np.arange(-math.ceil(5*c.blur/self.h), math.ceil(5*c.blur/self.h)+1)
        self.cells = np.zeros((many, len(reach)**2), int)
        self.blur = np.zeros(self.cells.shape)
        for a, (X, Y) in enumerate(at):
            i, j = round(X/self.h)+reach, round(Y/self.h)+reach
            g = np.exp(-((i*self.h-X)**2)/(2*c.blur**2))[:, None]*np.exp(-((j*self.h-Y)**2)/(2*c.blur**2))
            self.cells[a], self.blur[a] = (i[:, None]*n[1]+j % n[1]).ravel(), (g/(g.sum()*self.h**2)).ravel()
        # They all jump at once, and each feels half of what the others' jumps do. Taking them in turn, one way and then the other, sets them jumping to and fro.
        overlap = np.zeros((many, many))
        whole = np.zeros(self.u.size)
        for a in range(many):
            np.add.at(whole, self.cells[a], self.blur[a])
            overlap[a] = (whole[self.cells]*self.blur).sum(1)*self.h**2
            whole[self.cells[a]] = 0
        self.solve = np.linalg.inv((overlap+c.hold*np.eye(many))/2)

    def step(self):
        C, S, D = self.turn
        U, V = np.fft.rfft2(self.u), np.fft.rfft2(self.v)
        self.u, self.v = (np.fft.irfft2(q, self.u.shape)*self.rim for q in (C*U+S*V, C*V+D*U))
        if len(self.w):
            d = self.solve@((self.u.ravel()[self.cells]*self.blur).sum(1)*self.h**2-self.c.hold*self.w)
            self.w += d
            self.u -= np.bincount(self.cells.ravel(), (d[:, None]*self.blur).ravel(), self.u.size).reshape(self.u.shape)

    def energy(self):
        V = abs(np.fft.fft2(self.v))**2
        return .5*self.h**2*((self.u**2).sum()+(V/np.where(self.swing > 0, self.swing, np.inf)**2).sum()/V.size)+.5*self.c.hold*(self.w**2).sum()


def fit(x, y, k):
    """How strong the waves going each way are, and how badly that misses"""
    M = np.exp(1j*k*np.outer(x, [1, -1]))
    a, *_ = np.linalg.lstsq(M, y, rcond=None)
    return a, float(np.linalg.norm(M@a-y)/np.linalg.norm(y))


def follow(c, atoms=True):
    s = Strip(c, atoms)
    k = 2*math.pi/c.colour
    w = float(swing(k*k))
    middle, wide = RIM+.6, .15
    lamp = np.exp(-((s.x-middle)**2)/(2*wide**2))[:, None]*s.across*c.wait/(wide*math.sqrt(2*math.pi))
    even = s.across/(s.across**2).sum()
    deep = c.rows*c.spacing
    time = LEAD+deep+LEAD+6 if c.sudden else 3*(LEAD+LEAD+3*deep)+60 if not c.tilt else 260
    steps, period = round(time/c.wait), 2*math.pi/w
    first = steps-round(round(16/period)*period/c.wait)
    seen, sway, count, trace, detector = 0, 0, 0, [], round((s.face+deep+1)/s.h)
    for i in range(steps):
        t = (i+.5)*c.wait
        s.step()
        s.u += lamp*math.sin(w*t)*(1 if c.sudden else math.sin(math.pi/2*min(1, t/12))**2)
        if c.sudden:
            trace.append(float(s.u[detector]@even))
        elif i >= first:
            # Fades in and out, so that it doesn't matter where in a swing the count begins
            q = math.sin(math.pi*(i-first+.5)/(steps-first))**2*np.exp(1j*w*t)
            seen, sway, count = seen+q*(s.u@even), sway+q*s.w, count+abs(q)
    return s, k, w, trace if c.sudden else (seen/count, sway/count)


def run(c):
    s, k, w, got = follow(c)
    if c.sudden:
        clear = follow(c, False)[3]
        every = max(1, round(.05/c.wait))
        most = max(map(abs, clear))
        return dict(times=[round((i+1)*c.wait, 4) for i in range(0, len(got), every)], glass=[v/most for v in got[::every]], clear=[v/most for v in clear[::every]])
    seen, sway = got
    k = math.sqrt(k*k-tilt(c)**2)
    deep = c.rows*c.spacing
    before, after = (s.x > RIM+1.4) & (s.x < s.face-.3), (s.x > s.face+deep+.3) & (s.x < s.x[-1]-RIM-.3)
    (come, back), rough = fit(s.x[before], seen[before], k)
    through = fit(s.x[after], seen[after], k)[0][0]
    out = dict(through=float(abs(through/come)**2), back=float(abs(back/come)**2), rough=rough)
    start = round(s.face/s.h)
    if c.seed:
        return out                     # atoms put down at random scatter the light, so there is no one speed to read off
    # Inside, look at the same spot in each cell of the grid. There the light is just two waves, one each way.
    x, spots = np.arange(2, c.rows-2)*c.spacing, start+np.arange(2, c.rows-2)*c.cells
    miss = lambda K: fit(x, seen[spots], K)[1]
    best, step = min(np.linspace(.02, math.pi/c.spacing, 1500), key=miss), math.pi/c.spacing/1500
    for _ in range(12):
        best, step = min((best-step, best, best+step), key=miss), step/2
    # How far the pairs are still tipped, next to how far they would be if the electrons took nothing up
    pairs = np.mean([fit(x+j*s.h, seen[spots+j], best)[0][0] for j in range(c.cells)])
    turned, side = math.hypot(best, tilt(c)), s.across[c.cells//2::c.cells]
    electrons = fit(x+c.spacing/2, (sway.reshape(c.rows, c.wide)*side/(side**2).sum()).sum(1)[2:-2], best)[0][0]*math.exp(-(turned*c.blur)**2/2)/c.spacing**2
    return out | dict(slower=float(turned/(2*math.pi/c.colour)), miss=miss(best), left=float(abs(pairs/(pairs+electrons))))


# --- What it should be ----------------------------------------------------------------------------
def slack(K, across, w, c, many=24):
    """Nothing, if a wave that turns K along and `across` sideways in each unit of length can go through the grid while swinging at the rate w: the pull of all the
    atoms' light on one electron, less that of its spring. With a jump every `wait`, each rate counts as the sine of how far it turns in half of that."""
    turn = lambda rate: np.sin(rate*c.wait/2)**2 if c.wait else rate**2
    G = 2*math.pi/c.spacing*np.arange(-many, many+1)
    k2 = (K+G)[:, None]**2+(across+G)[None]**2
    return float((np.exp(-k2*c.blur**2)*turn(w)/(turn(swing(k2))-turn(w))).sum()/c.spacing**2-c.hold)


def along(c, last=None):
    """How fast light turns along x inside the grid, or None if it can't get through. With several answers it takes the one nearest `last`."""
    k, across = 2*math.pi/c.colour, tilt(c)
    w, clear = float(swing(k*k)), math.sqrt(k*k-across**2)
    ks = np.linspace(clear*1.0001, math.pi/c.spacing, 1200)
    got, roots = [slack(K, across, w, c) for K in ks], []
    for a, b, p, q in zip(ks, ks[1:], got, got[1:]):
        if p > 0 >= q:
            for _ in range(40):
                m = (a+b)/2
                a, b = (m, b) if slack(m, across, w, c) > 0 else (a, m)
            if abs(slack(a, across, w, c)) < 1:                    # not where it leaps from one end of the scale to the other
                roots.append(a)
    best = min(roots, key=lambda q: abs(q-(last or q))) if roots else None
    return None if best and last and abs(best-last) > .3*last else best


def slower(c):
    """How many times slower the light goes. Comes down to this colour from longer waves, so as to stay with the wave that carries light"""
    k, last = 2*math.pi/c.colour, None
    for colour in [v for v in (4., 3., 2.5, 2., 1.8, 1.6, 1.4, 1.3, 1.2, 1.1, 1., .95, .9, .85, .8, .75, .7, .65, .6) if v > c.colour*1.02]+[c.colour]:
        at = replace(c, colour=colour)
        if tilt(at) < 2*math.pi/colour:
            last = along(at, last and last*was/colour)
            if last is None:
                return None
        was = colour
    return math.hypot(last, tilt(c))/k


def simple(c):
    """The same, for long waves and atoms so close together that they blur into one: it takes only how many atoms there are and how stiff their springs are"""
    return math.sqrt(1+1/(c.hold*c.spacing**2))


def left(c, n):
    """How far the pairs are still tipped in the glass, next to how far they would be if the electrons took nothing up"""
    k = 2*math.pi/c.colour
    return float(swing(k*k)/swing((n*k)**2))**2


def face(n):
    """The share of light that one face of a plain block sends back"""
    return ((n-1)/(n+1))**2


# --- The runs -------------------------------------------------------------------------------------
COLOURS = (.7, .8, 1., 1.3, 1.6, 2.)
HOLDS = (18., 22., 26., 32., 40., 60., 120.)
WIDE = (12, 9, 7)              # light at a slant, with one wave across this many atoms
ROWS = tuple(range(36, 46))    # blocks of different depths, to see how much each face sends back
SEEDS = (1, 2, 3, 4)
LIVE_COLOURS = tuple(round(.7+.1*i, 1) for i in range(14))
LIVE_HOLDS = (18., 20., 22., 24., 26., 28., 30., 35., 40., 45., 50., 60., 80., 100., 120.)


def fine(rows):
    """About as deep, and light goes about as fast, but the atoms are closer together"""
    return Case(spacing=.1, cells=6, rows=round(1.6*rows), hold=26*1.6**2)


def cases():
    out = {f"colour/{num(v)}": Case(colour=v) for v in COLOURS} | {f"hold/{num(v)}": Case(hold=v) for v in HOLDS} | {"cut": Case(hold=0.)}
    out |= {f"slant/{v}": Case(wide=v, tilt=True) for v in WIDE} | {f"rows/{v}": Case(rows=v) for v in ROWS} | {f"fine/{v}": fine(v) for v in ROWS}
    out |= {f"random/{num(v)}/{i}": Case(wide=24, rows=20, colour=v, seed=i) for v in (1., 2.) for i in SEEDS}
    return out | {"wait/0.05": Case(wait=.05), "wait/0.01": Case(wait=.01), "cells/12": Case(cells=12), "blur/0.05": Case(blur=.05), "blur/0.07": Case(blur=.07),
                  "closer": Case(spacing=.12, rows=53, hold=26*(.16/.12)**2), "sudden": Case(sudden=True)}


def cached(c):
    return fr.CACHE/f"glass_{hashlib.sha1(json.dumps([SOLVER, asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(c)
    if not path.exists():
        fr.save(path, run(c))
    return name, json.loads(path.read_text(encoding="utf-8"))


def beat(colour, most=.05):
    """How long the browser waits between jumps: a whole number of them fits in one swing of the light"""
    whole = 2*math.pi/float(swing((2*math.pi/colour)**2))
    return whole/math.ceil(whole/most)


def faces(blocks):
    """What share of light each face sends back, from blocks of different depths. The light from the two faces adds up or cancels, as the depth goes up"""
    rows, seen = np.array([c.rows for c, _ in blocks]), np.array([q["back"] for _, q in blocks])
    turn = 2*math.pi*slower(blocks[0][0])*blocks[0][0].spacing
    guess = lambda r, late: 4*r*np.sin(turn*rows+late)**2/((1-r)**2+4*r*np.sin(turn*rows+late)**2)
    return float(min(((r, late) for r in np.linspace(.005, .1, 191) for late in np.linspace(0, math.pi, 181)), key=lambda q: ((guess(*q)-seen)**2).sum())[0])


def pack(runs):
    """What the lab needs"""
    all_, near, out = cases(), Case(), {}
    for name, q in runs.items():
        c = all_[name]
        if not c.sudden:
            n = slower(c) if c.hold and not c.seed else None
            out[name] = {k: q[k] for k in ("through", "back")+(("slower", "left") if n else ())} | (dict(says=n, leaves=left(c, n)) if n else {}) | (dict(angle=math.degrees(math.asin(tilt(c)*c.colour/2/math.pi))) if c.tilt else {})
    still = replace(near, wait=0.)
    curves = dict(colour=[[v, slower(replace(still, colour=float(v)))] for v in np.linspace(.65, 2.1, 30)], hold=[[h, slower(replace(still, hold=float(h))), simple(replace(still, hold=float(h)))] for h in np.geomspace(16, 130, 30)])
    live = [[slower(replace(near, hold=h, colour=v, wait=beat(v))) for v in LIVE_COLOURS] for h in LIVE_HOLDS]
    n = out["colour/1"]["says"]
    return tidy(dict(ours=dict(hold=near.hold, spacing=near.spacing, blur=near.blur, wait=near.wait, simple=simple(near)), runs=out, curves=curves, live=dict(colours=LIVE_COLOURS, holds=LIVE_HOLDS, slower=live),
                     face=dict(seen=faces([(all_[f"rows/{r}"], out[f"rows/{r}"]) for r in ROWS]), fine=faces([(all_[f"fine/{r}"], out[f"fine/{r}"]) for r in ROWS]), plain=face(n)), sudden=runs["sudden"]))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for glass are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    near, all_ = Case(), cases()
    need(isinstance(data, dict) and all(isinstance(data.get(k), dict) for k in ("ours", "runs", "curves", "live", "face", "sudden")), "a part is missing")
    need([data["ours"].get(k) for k in ("hold", "spacing", "blur", "wait")] == [near.hold, near.spacing, near.blur, near.wait], "they were made with other settings")
    runs = data["runs"]
    need(set(runs) == {k for k, c in all_.items() if not c.sudden}, "a run is missing")
    for name, q in runs.items():
        c = all_[name]
        need(isinstance(q, dict) and {"through", "back"} <= set(q) and all(map(number, q.values())) and 0 <= q["through"] < 1.02 and 0 <= q["back"] < 1.02, name)
        if c.tilt:
            need(number(q.get("angle")), f"the slant of {name} is missing")
        if c.seed:
            need(set(q) == {"through", "back"} and q["through"]+q["back"] < .9, f"{name} should scatter some of the light")
        elif c.hold:
            need(abs(q["through"]+q["back"]-1) < .01, f"no light should be lost in {name}")
            need(abs(q["slower"]/q["says"]-1) < .003 and abs(q["left"]/q["leaves"]-1) < .03, f"light should go as fast in {name} as the sum says")
        else:
            need("slower" not in q and q["through"] < 1e-4 and q["back"] > .99, "with the springs cut all the light should come back")
    need(all(aside(runs, "1", i) > aside(runs, "2", i) for i in SEEDS), "atoms at random should scatter short waves more")
    slow = [runs[f"hold/{num(h)}"]["slower"] for h in HOLDS]
    need(all(a > b > 1 for a, b in zip(slow, slow[1:])), "light should go faster the stiffer the springs are")
    curves, live = data["curves"], data["live"]
    need(all(isinstance(curves.get(k), list) and len(curves[k]) == 30 and all(len(p) == wide and all(map(number, p)) and p[1] > 1 for p in curves[k]) for k, wide in (("colour", 2), ("hold", 3))), "a curve is missing")
    need(list(live.get("colours", [])) == list(LIVE_COLOURS) and list(live.get("holds", [])) == list(LIVE_HOLDS) and len(live.get("slower", [])) == len(LIVE_HOLDS) and all(len(r) == len(LIVE_COLOURS) and all(number(v) and 1 < v < 2 for v in r) for r in live["slower"]), "what the live lab should show is missing")
    need(all(number(data["face"].get(k)) for k in ("seen", "fine", "plain")) and data["face"]["seen"] > data["face"]["fine"] > data["face"]["plain"] > .03, "each face should send back more than a plain block's, and less so with the atoms closer")
    quick = data["sudden"]
    need(all(isinstance(quick.get(k), list) and len(quick[k]) == len(quick["times"]) > 100 and all(map(number, quick[k])) for k in ("times", "glass", "clear")), "the light that was switched on at once is missing")
    need(late(quick, "glass")-late(quick, "clear") > 2.5, "even the first trace of light should be held up")


def aside(runs, colour, seed):
    """How much of the light atoms at random send off to the sides"""
    return 1-runs[f"random/{colour}/{seed}"]["through"]-runs[f"random/{colour}/{seed}"]["back"]


def late(quick, which, trace=.01):
    """When the light first gets through, to within a trace"""
    return next(t for t, v in zip(quick["times"], quick[which]) if abs(v) > trace)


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
            print(name, {k: round(v, 4) for k, v in q.items() if not isinstance(v, list)}, flush=True)
    if not a.only:
        data = pack(runs)
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
