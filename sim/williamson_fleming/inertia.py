"""What keeps a charge going? The flat world of flat_light.py, where a charge has no mass of its own and nobody moves it.

A charge is handed on from place to place, as in handover.py. Until now we chose where it went. Here the pairs do. Handing a charge on
by a small jump d changes the energy of the pairs by

    -d . f + (stiffness) d^2/2,    f = integral of (charge density) x (how hard each pair pulls back) + (outside pull)

so it can go 2f/(stiffness) the way it is pulled and leave the energy just what it was. That is the rule, `keep`: the charge sits still,
and every so often it makes that jump. If there are two, they jump together. There is no mass in it, and no memory of how fast the charge went. Two rules to compare it with:

    settle   it goes half as far, to where the energy is least and nothing pulls it, and what that frees is lost
    steady   no jumps: it is always just where nothing pulls it. Both of the others come to this as the jumps come closer together

Fleming: "Particles do not have to move continuously but can move through a series of jumps mediated by successive annihilation-production
events", in which "the vacuum does not contribute any energy" (Quantum jumps, section 4). In ch. 10 of The Zero-Point Universe a moving body
makes zeptons turn, and "rotating zeptons also induce matter to move" (p. 88 of the PDF). That a charge jumps the way it is pulled, that
this fixes how far, and that the jumps come evenly are this lab's own way of putting it.

    python -m sim.williamson_fleming.inertia            what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import flat_light as fl, full_aether_runs as fr, letting_go as lg

OUT = Path(__file__).with_name("output")/"inertia.json"
SOLVER = 3
MEET = .05                      # two unlike charges this near cancel


class Drawn(fl.Flat):
    """`charges` are {at, align, speed, gone: how far the view has moved}. `outside` is a pull on every charge, the same everywhere."""

    def __init__(self, width=.12, **k):
        super().__init__(**k)
        self.width, self.charges, self.outside, self.held, self.t, self.lost, self.gone = width, [], np.zeros(2), 0, 0., 0., np.zeros(2)

    def size(self, align):
        return align/lg.ONE*lg.charge_of_one(width=self.width)

    def lump(self, at, align):
        return self.charge(*at, align, self.width)

    def put(self, x, y, align):
        self.p = self.p+self.settled(self.lump((x, y), align))
        self.charges.append(dict(at=np.array([x, y], float), align=align, speed=np.zeros(2)))

    def pull_back(self):
        """How hard each pair pulls back: the change of energy with p. Leaves F, how stiff they are, in `self.F`."""
        q, self.F, G, v, B = self.speeds(self.p, self.u, self.S, self.s)
        return (self.F-self.beta*G*fl.growth(q)*sum(self.turning(v, B))/self.g)*self.p

    def pulls(self):
        """What pulls each charge"""
        W = self.pull_back()
        return np.array([(self.lump(c["at"], c["align"])*W).sum((1, 2))*self.h**2+self.outside*self.size(c["align"]) for c in self.charges])+self.held

    def hand(self, c, d):
        """Takes a charge a jump d further on, through a line of pairs along it."""
        self.p = self.p-self.lump(c["at"]+d/2, c["align"])*d[:, None, None]
        c["at"] = c["at"]+d

    def jump(self, share=1.):
        """All charges jump at once, each the way it is pulled and further the harder it is, just so far that the energy is what it was. A
        `share` of 1/2 takes them to where the energy is least. Adds what that frees to `lost`."""
        if not self.charges:
            return
        f, p, at, first = self.pulls(), self.p, [c["at"] for c in self.charges], self.total()
        way = f/np.array([[(self.lump(c["at"], c["align"])**2*self.F).sum()*self.h**2] for c in self.charges])
        pull = float((f*way).sum())
        if pull < 1e-26:
            return
        outside = float(((np.array([self.outside*self.size(c["align"]) for c in self.charges])+self.held)*way).sum())

        def go(far):
            self.p = p
            for c, x, d in zip(self.charges, at, way):
                c["at"] = x
                self.hand(c, far*d)
            return self.total()-outside*far-first
        far = 1.
        for _ in range(8):
            off = go(far)/far           # energy taken for each bit of the way, which rises evenly from -pull
            if abs(off) < 1e-6*pull:
                break
            far *= pull/(pull+off)
        if share != 1:
            self.lost -= go(far*share)

    def advance(self, dt):
        """One Runge-Kutta step, with each charge handed on evenly through it at the rate it last went."""
        y = self.p, self.u, self.S, self.s

        def rate(y, later):
            p, *rest = self.rates(*y)
            for c in self.charges:
                if c["speed"].any():
                    p = p-self.lump(c["at"]+later*c["speed"], c["align"])*c["speed"][:, None, None]
            return p, *rest
        add = lambda k, h: tuple(a+h*b for a, b in zip(y, k))
        k1 = rate(y, 0)
        k2 = rate(add(k1, dt/2), dt/2)
        k3 = rate(add(k2, dt/2), dt/2)
        k4 = rate(add(k3, dt), dt)
        self.p, self.u, self.S, self.s = (a+dt/6*(b+2*c+2*d+e) for a, b, c, d, e in zip(y, k1, k2, k3, k4))
        for c in self.charges:
            c["at"] = c["at"]+dt*c["speed"]

    def step(self, dt, how="keep", jump=True):
        """One step, and then a jump if it's time for one"""
        was = [c["at"] for c in self.charges]
        self.advance(dt)
        self.t += dt
        if jump:
            self.jump(1 if how == "keep" else .5)
        for c, x in zip(self.charges, was):
            c["speed"] = (c["at"]-x)/dt if how == "steady" else np.zeros(2)

    def follow(self):
        """Moves the view on by whole cells once the charges' middle is 3 cells off, so they never reach the edges."""
        for k in (0, 1):
            by = round(float(np.mean([c["at"][k] for c in self.charges]))/self.h)
            if abs(by) < 3:
                continue
            for name in ("u", "S", "s", "B", "v", "p"):
                a = getattr(self, name)
                setattr(self, name, np.roll(a, -by, k+a.ndim-2))
            self.gone[k] += by*self.h
            for c in self.charges:
                c["at"][k] -= by*self.h

    def cancel(self):
        """Two unlike charges that have met cancel. Says whether they did."""
        if len(self.charges) != 2 or self.charges[0]["align"] != -self.charges[1]["align"] or math.dist(*(c["at"] for c in self.charges)) >= MEET:
            return False
        self.p = self.p-self.settled(sum(self.lump(c["at"], c["align"]) for c in self.charges))
        self.charges = []
        return True

    def total(self):
        return float(sum(e.sum() for e in self.energy()))*self.h**2


def carried(w: Drawn):
    """The inertia of a slow charge, worked out from its field at rest: twice the energy of the pairs' turning at speed 1, as (magnetic, the pairs' own)."""
    c = w.charges[0]
    rho = w.lump(c["at"], c["align"])
    _, _, G = w.stiff(w.p, w.u)
    v = np.array([rho-w.d(q, w.kx) if i == 0 else -w.d(q, w.kx) for i, q in enumerate(w.p)])      # curl B when all goes along x at speed 1
    f = (np.fft.fft2(v[0])*w.ky-np.fft.fft2(v[1])*w.kx)/-w.up
    B = np.fft.ifft2(f).real
    return float((B*B).sum())*w.h**2, float((G*w.turning(0*B, B)[1]).sum())*w.h**2/w.g


@dataclass(frozen=True)
class Case:
    align: float = .4
    other: float = 0.           # a second charge, `gap` further along x
    gap: float = .8
    force: float = .002         # outside pull, per unit of charge
    push: float = 4.            # how long for
    ease: float = 0.            # two charges are held still at first, and the hold fades away over this long
    periods: float = 20.
    how: str = "keep"           # what a jump does: see the top
    wait: float = .02           # time from one jump to the next
    random: bool = False        # the jumps come at random, `wait` apart on average
    width: float = .12
    n: int = 64
    length: float = 4.
    step: float = .02
    every: float = .2           # between the rows kept
    damp: float = 20.


FORCES = (.0005, .001, .002, .004, .006, .008, .012, .016, .024, .032, .048, .064, .08, .096)       # the last breaks the pairs
HARDEST = dict(force=FORCES[-2], periods=10.)       # later on tiny errors grow, and it swerves to one side or breaks the pairs
SIZES = (.1, .2, .4, .6, .8, .9)
KEEP = (.1, .2, .3, .4, .44, .5, .6, 1.)
SETTLE = (.00125, .0025, .005, .01, .02, .04, .1)
RANDOM = (.02, .04, .08, .16)


def cases():
    out = {"base": Case()}
    out |= {f"force/{f:g}": Case(**HARDEST) if f == HARDEST["force"] else Case(force=f) for f in FORCES if f != .002}
    out |= {f"size/{a:g}": Case(align=a, force=.002*a/.4) for a in SIZES if a != .4}
    out |= {f"width/{w:g}": Case(width=w, n=96 if w < .1 else 64) for w in (.08, .16, .24)}
    out |= {f"keep/{w:g}": Case(wait=w) for w in KEEP}
    out |= {f"settle/{w:g}": Case(how="settle", wait=w, step=min(w, .02)) for w in SETTLE}
    out |= {f"random/{w:g}": Case(random=True, wait=w, step=w/4 if w < .08 else .02) for w in RANDOM}
    free = dict(force=0, push=0, ease=.5, periods=4., step=.01, wait=.01, every=.02)
    out |= {"unlike": Case(other=-.4, **free), "alike": Case(other=.4, gap=.4, **free), "uneven": Case(other=.2, gap=.4, **free)}
    out |= {f"{k}/{j}": Case(**{**asdict(out[k]), **q}) for k in ("unlike", "alike", "uneven") for j, q in dict(fine=dict(n=96), box=dict(n=96, length=6.)).items()}
    out |= {f"uneven/{k}": Case(**{**asdict(out["uneven"]), **q}) for k, q in dict(often=dict(step=.005, wait=.005), steady=dict(how="steady"), slow=dict(ease=2.)).items()}
    checks = dict(coarse=dict(n=48), fine=dict(n=96), step=dict(step=.01), often=dict(step=.01, wait=.01), box=dict(n=96, length=6.), still=dict(damp=0.), steady=dict(how="steady"))
    out |= {f"check/{k}": Case(**q) for k, q in checks.items()} | {f"fast/{k}": Case(**HARDEST, **checks[k]) for k in ("fine", "step", "often", "steady")}
    return out


def run(c: Case):
    w = Drawn(c.width, n=c.n, length=c.length, damp=c.damp)
    w.put(-c.gap/2 if c.other else 0, 0, c.align)
    if c.other:
        w.put(c.gap/2, 0, c.other)
        w.p = lg.LetGo.at_rest(w, sum(w.lump(q["at"], q["align"]) for q in w.charges))
    first = w.total()
    inertia = carried(w) if not c.other else (0, 0)
    rows, met, every, wait, hold, dice = [], None, round(c.every/c.step), round(c.wait/c.step), w.pulls() if c.other else 0, np.random.default_rng(1)

    def note():
        rows.append([w.t, w.total()-first, w.lost, *(float(v) for q in w.charges for v in q["at"]+w.gone)])
    note()
    for k in range(1, round(c.periods/c.step)+1):
        w.outside = np.array([c.force if k*c.step <= c.push+1e-9 else 0., 0.])
        w.held = -hold*(1+math.cos(math.pi*w.t/c.ease))/2 if c.other and w.t < c.ease else 0
        w.step(c.step, c.how, dice.random() < 1/wait if c.random else k % wait == 0)
        if w.charges:
            w.follow()
            if w.cancel():
                met = w.t
        if k % every == 0:
            note()
    return dict(still=first, inertia=inertia, size=w.size(c.align), met=met, rows=rows)


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = fr.CACHE/f"inertia_{hashlib.sha1(json.dumps([SOLVER, asdict(c)] if not c.other else [SOLVER, "together", asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"
    if not path.exists():
        try:
            got = run(c)
        except FloatingPointError as e:
            got = dict(broke=str(e))
        path.write_text(json.dumps(got), encoding="utf-8")
    return name, json.loads(path.read_text(encoding="utf-8"))


def speed(rows, start, end, i=3):
    """How fast it went on average between two times"""
    a, b = (next(r for r in rows if abs(r[0]-t) < 1e-6) for t in (start, end))
    return (b[i]-a[i])/(end-start)


CHECKS = [["base", "As above"], ["check/coarse", "Coarser grid, 48 × 48"], ["check/fine", "Finer grid, 96 × 96"], ["check/step", "Half the time step"], ["check/often", "Half the step, jumps twice as often"],
          ["check/steady", "No jumps: always where nothing pulls it"], ["check/still", "Nothing soaked up at the edges"], ["check/box", "Wider box, 6 λ₀"], ["width/0.08", "Narrower charge, 0.08 λ₀"], ["width/0.16", "Wider charge, 0.16 λ₀"], ["width/0.24", "Twice as wide, 0.24 λ₀"]]
JUMPS = dict(keep="base", slow="keep/0.4", stuck="keep/0.5", random="random/0.04", settle="settle/0.02")


def speeds(rows, i, over=1):
    """The speed over every so many rows, as [time in the middle, speed]"""
    return [[(a[0]+b[0])/2, abs(b[i]-a[i])/(b[0]-a[0])] for a, b in zip(rows, rows[over:]) if len(b) > i]


def fastest(rows, i, over=1):
    return max(v for _, v in speeds(rows, i, over))


def spells(rows, i, over=1):
    """How long each time it went faster than light"""
    out, last, gap = [], None, rows[1][0]-rows[0][0]
    for t, v in speeds(rows, i, over):
        if v > 1:
            out[-1:] = [out[-1]+gap] if last is not None and t-last < 1.5*gap else [*out[-1:], gap]
            last = t
    return out


def pack(runs):
    """What the lab needs. For each run with one charge: the energy of its field at rest, the inertia worked out from that field, the push it
    took for each unit of speed, the speed over the 2 T0 after the push and over the last 4, the most over any 0.2 T0, and how far it got.
    Jumps come long and short by turns after a sudden push, so all speeds are over several. Those of the pairs of charges are over 0.1 T0. They are kept for 1.6 T0:
    later on, two that fly apart near each other again round the back of the box."""
    def at(c, q):
        speeds = [speed(q["rows"], *t) for t in ((c.push, c.push+2), (c.periods-4, c.periods))]
        return dict(still=q["still"], foretold=sum(q["inertia"]), took=c.force*q["size"]*c.push/speeds[0] if speeds[0] > 1e-3 else 0, speed=speeds[0], late=speeds[1], top=fastest(q["rows"], 3), far=q["rows"][-1][3])
    tidy = lambda x: {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else [tidy(v) for v in x] if isinstance(x, (list, tuple)) else float(f"{x:.5g}") if isinstance(x, float) else x
    all_ = cases()
    still = runs["check/still"]
    return tidy(dict(
        ours=dict(align=Case().align, size=runs["base"]["size"], force=Case().force, push=Case().push, wait=Case().wait, meet=MEET), forces=[f for f in FORCES if "broke" not in runs[f"force/{f:g}" if f != .002 else "base"]], sizes=SIZES, checks=CHECKS,
        runs={k: at(all_[k], q) for k, q in runs.items() if not all_[k].other and "broke" not in q}, broke=[k for k, q in runs.items() if "broke" in q],
        jumps={k: [[r[0], r[3]] for r in runs[v]["rows"][::2]] for k, v in JUMPS.items()},
        two={k: [[r[0], *r[3::2]] for r in runs[k]["rows"][:81:2]] for k in ("unlike", "alike", "uneven")}, tops={k: [fastest(q["rows"][:121 if k == "uneven/slow" else 81], i, 5) for i in (3, 5)] for k, q in runs.items() if all_[k].other}, met=runs["unlike"]["met"], past=dict(push=spells(runs[f"force/{HARDEST['force']:g}"]["rows"], 3), uneven=spells(runs["uneven"]["rows"][:81], 5, 5)),
        meets=[runs[f"unlike/{k}"]["met"] for k in ("fine", "box")], ends={k: [q["rows"][50][3], q["rows"][50][5]] for k, q in runs.items() if k.split("/")[0] in ("alike", "uneven")},
        budget=dict(work=Case().force*still["size"]*next(r for r in still["rows"] if abs(r[0]-Case().push) < 1e-6)[3], kept=still["rows"][-1][1])))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The inertia results are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and isinstance(data.get("runs"), dict) and isinstance(data.get("ours"), dict), "a part is missing")
    runs, ours, base = data["runs"], data["ours"], Case()
    need(data.get("broke") == [f"force/{FORCES[-1]:g}"] and set(runs) == {k for k, c in cases().items() if not c.other}-set(data["broke"]), "a run is missing")
    need({k: ours.get(k) for k in ("align", "force", "push", "wait", "meet")} == dict(align=base.align, force=base.force, push=base.push, wait=base.wait, meet=MEET) and list(data.get("forces", [])) == list(FORCES[:-1])
         and list(data.get("sizes", [])) == list(SIZES) and [list(q) for q in data.get("checks", [])] == CHECKS and abs(ours.get("size", 0)-Drawn(n=8).size(base.align)) < 1e-4, "they were made with other settings")
    for name, q in runs.items():
        need(isinstance(q, dict) and set(q) == {"still", "foretold", "took", "speed", "late", "top", "far"} and all(map(number, q.values())) and q["still"] > 0 and q["foretold"] > 0, name)
    size = lambda a: runs["base" if a == base.align else f"size/{a:g}"]
    need(all(abs(size(a)["took"]/size(a)["foretold"]-1) < .04 for a in SIZES), "a charge should be as hard to get moving as its field at rest foretells")
    need(abs(runs["check/still"]["took"]/runs["base"]["foretold"]-1) < .03 and abs(runs["check/still"]["late"]/runs["check/still"]["speed"]-1) < .03, "with nothing soaked up at the edges it should keep its speed")
    b = data.get("budget")
    need(isinstance(b, dict) and number(b.get("work")) and number(b.get("kept")) and abs(b["kept"]/b["work"]-1) < .001, "the energies don't add up")
    fast = [runs["base" if f == base.force else f"force/{f:g}"]["speed"] for f in data["forces"]]
    for f, v in zip(data["forces"], fast):
        x = f*ours["size"]*base.push/runs["base"]["foretold"]
        need(abs(v*math.sqrt(1+x*x)/x-1) < .05, f"speed after a push of {f:g} should lie near the curve relativity gives")
    need(all(a < b < 1 for a, b in zip(fast, fast[1:])), "harder pushes should make it faster, but keep it under light speed on average")
    tops = [runs["base" if f == base.force else f"force/{f:g}"]["top"] for f in data["forces"]]
    need(all(a < b for a, b in zip(tops, tops[1:])) and tops[-3] < .96 and tops[-2] < 1.002 and 1.03 < tops[-1] < 1.045, "the hardest push should take it a little past light speed, the next to light speed, and the others less far")
    past = data.get("past")
    need(isinstance(past, dict) and [len(past.get(k, [])) for k in ("push", "uneven")] == [2, 1] and all(abs(x-1.2) < .11 for x in past["push"]) and abs(past["uneven"][0]-.1) < .06, "how long it goes faster than light")
    for k in ("coarse", "fine", "step", "often", "steady"):
        need(abs(runs[f"check/{k}"]["speed"]/runs["base"]["speed"]-1) < .02, f"the main result depends on the {k}")
    for k in ("fine", "step", "often", "steady"):
        need(abs(runs[f"fast/{k}"]["speed"]/fast[-1]-1) < .04 and abs(runs[f"fast/{k}"]["top"]/tops[-1]-1) < .02, f"the fastest run depends on the {k}")
    need(all(runs[f"keep/{w:g}"]["late"] > max(.85*runs[f"keep/{w:g}"]["speed"], .45*runs["base"]["late"]) for w in KEEP if w <= .4) and all(abs(runs[f"keep/{w:g}"]["late"]) < .01*runs["base"]["late"] for w in KEEP if w >= .5),
         "it should coast with jumps up to 0.4 T0 apart and stop from 0.5")
    for row, waits in (("settle", SETTLE), ("random", RANDOM)):
        far = [runs[f"{row}/{w:g}"]["far"] for w in waits]
        need(all(a > b for a, b in zip(far, far[1:])) and runs[f"{row}/{waits[-1]:g}"]["late"] < .05*runs["base"]["late"] and far[0] < runs["base"]["far"], f"{row}: it should go further the closer together the jumps are")
    jumps = data.get("jumps")
    need(isinstance(jumps, dict) and set(jumps) == set(JUMPS) and all(isinstance(q, list) and len(q) == 51 and all(len(p) == 2 and all(map(number, p)) for p in q) and all(p[0] < r[0] for p, r in zip(q, q[1:])) and abs(q[-1][1]-runs[JUMPS[k]]["far"]) < 1e-3 for k, q in jumps.items()), "the paths are missing")
    two, met = data.get("two"), data.get("met")
    need(isinstance(two, dict) and set(two) == {"unlike", "alike", "uneven"} and all(isinstance(q, list) and len(q) == 41 and all(len(p) in (1, 3) and all(map(number, p)) for p in q) for q in two.values()), "the pairs of charges are missing")
    need(number(met) and isinstance(data.get("meets"), list) and len(data["meets"]) == 2 and all(number(m) and abs(m-met) < .05 for m in data["meets"]) and all((len(p) == 3) == (p[0] < met-1e-9) for p in two["unlike"]) and all(len(p) == 3 for k in ("alike", "uneven") for p in two[k]), "two opposite charges should meet, and alike ones shouldn't")
    need(all(p[2]-p[1] <= q[2]-q[1]+.02 for p, q in zip(two["alike"], two["alike"][1:])) and all(abs(p[1]+p[2]) < 1e-3 for p in two["alike"]), "alike charges should fly apart evenly")
    top = data.get("tops")
    need(isinstance(top, dict) and all(isinstance(top.get(k+j), list) and len(top[k+j]) == 2 and all(map(number, top[k+j])) and all(abs(x/y-1) < .1 for x, y in zip(top[k+j], top[k])) for k in ("unlike", "alike", "uneven") for j in ("", "/fine", "/box"))
         and max(top["unlike"]+top["alike"]) < .8 and 1.03 < top["uneven"][1] < 1.06
         and all(isinstance(top.get(k), list) and all(map(number, top[k])) for k in ("uneven/often", "uneven/steady", "uneven/slow")) and all(abs(top[k][1]/top["uneven"][1]-1) < .01 for k in ("uneven/often", "uneven/steady")) and top["uneven/slow"][1] < .8, "how fast they go depends on the grid or the box")
    ends = data.get("ends")
    need(isinstance(ends, dict) and all(isinstance(ends.get(f"{k}{j}"), list) and len(ends[k+j]) == 2 and all(map(number, ends[k+j])) and all(abs(x-y) < .06 for x, y in zip(ends[k+j], ends[k])) for k in ("alike", "uneven") for j in ("", "/fine", "/box")), "how they fly apart depends on the grid or the box")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [(k, c) for k, c in cases().items() if k.startswith(a.only)]):
            c, runs[name] = cases()[name], q
            if "broke" in q:
                print(name, q["broke"], flush=True)
            elif c.other:
                print(name, "met", q["met"], [[round(x, 3) for x in r] for r in q["rows"][::16]], flush=True)
            else:
                v = speed(q["rows"], c.push, c.push+2)
                print(name, f"still {q['still']:.5f} inertia {q['inertia'][0]:.5f}+{q['inertia'][1]:.5f} | speed {v:.5f} .. {speed(q['rows'], c.periods-4, c.periods):.5f} push/speed {c.force*q['size']*c.push/v:.5f} | energy {q['rows'][-1][1]:.3e} work {c.force*q['size']*next(r for r in q['rows'] if abs(r[0]-c.push) < 1e-6)[3]:.3e} lost {q['rows'][-1][2]:.2e} y {q['rows'][-1][4]:.4f}", flush=True)
    if not a.only:
        data = pack(runs)
        check(data)                         # the last good results stay until the new ones pass
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
