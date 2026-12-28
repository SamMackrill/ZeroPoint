"""What keeps the pairs turning? Pairs that random light sets going.

A pair is a stick with a plus end and a minus end. It stays where it is, but it can point any way, and it is hard to get turning. Light pushes its two ends opposite ways, so it twists
the pair. A pair that turns gives off light of its own, and that slows it down. With n the way that the stick points and J its spin,

    dn/dt = J × n / I
    dJ/dt = n × E − drag(w) J/|J|,     w = |J|/I

E is the push of random light, times the charge and the length of the stick. The light is far longer than the stick, so it is the same all along it. What a turning pair gives off slows
it by drag(w) = a w³, and light that gives and takes in step with that has a spectrum of

    ℏ drag(w)          Planck's zero-point light, for each of the three ways that E can point
    2kT drag(w)/w      warm light, as long as its waves are long enough

ℏ comes in here and nowhere else. A pair has some size, so it can't follow light that is too quick for it: both its drag and its push fade beyond `CUT`.
Near matter there is more drag, as matter takes in light. We let it grow with w, as it would next to something that conducts. Once it has settled down with the light around it, such matter also
gives off random light, and in step.

What should come of it, if the light is weak and only nudges a pair in each turn? A stick that can point any way has a state for each J and each share of it along a line, from −J to J. That makes
2J dJ. If f is how full those states are, random light spreads them out over J, and the drag pulls them back:

    drag f + ½ (ℏ drag) df/dJ = 0,     so f goes as e^(−2J/ℏ) and pairs have a spin of J as often as 4J e^(−2J) dJ, with J in ℏ

Drag cancels out, and with it all that a pair is like. In warm light the same sum gives f as e^(−J²/2IkT), Boltzmann's law.
Spin is in units of ℏ and times in T₀. A usual pair with a spin of ℏ turns once every T₀.

    python -m sim.williamson_fleming.spin       what is missing is run, then packed for the lab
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
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"spin.json"
SOLVER = 2
TURN = 2*math.pi                                             # how fast a usual pair turns when its spin is ℏ
SHARE = .005                                                 # and what share of its spin it then loses for each radian that it turns
CUT = 4.                                                     # pairs can't follow light much quicker than this many turns in a T₀
WARM = 2/math.pi*TURN                                        # how warm the warm light is. A usual pair then has a spin of ℏ on average as well
BINS, SAMPLES = 40, 160                                      # how often each spin comes up, from 0 to 4 ℏ, and how many times we look


@dataclass(frozen=True)
class Case:
    weight: float = 1.         # how hard it is to turn, next to a usual pair
    charge: float = 1.         # how strong its ends are, or how far apart
    start: float = 0.          # the spin that it begins with
    light: str = "aether"      # or "warm" or "dark"
    near: float = 0.           # how much drag matter close by adds, next to the usual drag at one turn in a T₀
    back: bool = True          # whether that matter gives off random light as well
    flat: bool = False         # it can only turn in one plane
    time: float = 1600.
    step: float = .0125
    cut: float = CUT
    share: float = SHARE       # how strong the drag and the light are
    many: int = 1024
    seed: int = 1


def slowing(c, w, near=True):
    """How hard a pair that turns at w is slowed, for each unit of w"""
    return c.share*c.charge**2/TURN**2*(w**2+(c.near*TURN**2 if near else 0))*np.exp(-(w/TURN/c.cut)**2)


def drag(c, w, near=True):
    """How hard a pair that turns at w is slowed"""
    return w*slowing(c, w, near)


def light(c, r, many, n):
    """The push of random light on many pairs, along x, y and z, at every step"""
    w = np.fft.rfftfreq(n, c.step)*2*math.pi
    s = drag(c, w, c.back)*(0 if c.light == "dark" else 1 if c.light == "aether" else 2*WARM/np.maximum(w, 1e-9))
    s[0] = 0
    size = np.sqrt(s*n/c.step/2)
    out = np.zeros((n, many, 3), np.float32)
    for k in range(2 if c.flat else 3):
        for m in range(0, many, 16):
            z = r.normal(size=(min(16, many-m), len(w), 2)).view(complex)[..., 0]
            out[:, m:m+16, k] = np.fft.irfft(z*size, n, axis=1).T
    return out


def batch(c, seed, many):
    """Many pairs, each in random light of its own. How much they spin and which way, at evenly spaced times."""
    r = np.random.default_rng([c.seed, seed])
    steps = round(c.time/c.step)
    n = 2**math.ceil(math.log2(steps+1))
    push, inertia = light(c, r, many, n), c.weight/TURN
    unit = lambda x: x/np.linalg.norm(x, axis=1)[:, None]
    x = r.normal(size=(many, 3))*[1, 1, 0 if c.flat else 1]
    x = unit(x)
    spin = c.start*unit(np.array([[0, 0, 1.]])*np.ones((many, 1)) if c.flat else np.cross(x, r.normal(size=(many, 3))))
    out, every = [], steps//SAMPLES

    def twist(x, spin, k):
        return np.cross(x, push[k])-slowing(c, np.linalg.norm(spin, axis=1)[:, None]/inertia)*spin/inertia

    for k in range(steps):
        spin = spin+c.step/2*twist(x, spin, k)
        angle = c.step/inertia*np.linalg.norm(spin, axis=1)[:, None]
        x = x*np.cos(angle)+np.cross(spin, x)*np.sinc(angle/math.pi)*c.step/inertia
        spin = spin+c.step/2*twist(x, spin, k+1)
        if k % 100 == 99:                                    # rounding: the stick stays as long, and a thin stick can't spin about itself
            x = unit(x)
            spin = spin-x*(spin*x).sum(1)[:, None]
        if (k+1) % every == 0:
            out.append(spin.copy())
    return np.array(out[:SAMPLES])


def run(c):
    """How the average spin goes up or down, and over the last three quarters: the average spin and how sure we are of it, its square, how much of it is along one line, how often each
    spin comes up, and how long it takes until the spin that a pair has now tells us little about the one that it had: the two, multiplied and averaged, have then gone down to 1/e.
    That last one is None if they never got so far down in the part of the run that we looked at."""
    each = 128 if c.time/c.step < 3e5 else 32
    spin = np.concatenate([batch(c, k, each) for k in range(c.many//each)], 1)
    size = np.linalg.norm(spin, axis=2)
    late, size_late = spin[SAMPLES//4:], size[SAMPLES//4:]
    own = size_late.mean(0)
    again = [float((late[:len(late)-k]*late[k:]).sum(2).mean()/(late**2).sum(2).mean()) for k in range(len(late)//2)]
    lost = next((k for k, q in enumerate(again) if q < math.exp(-1)), None)
    keeps = None if lost is None else float((lost-1+(again[lost-1]-math.exp(-1))/(again[lost-1]-again[lost]))*c.time/SAMPLES)
    share = np.histogram(size_late, BINS, (0, 4))[0]/size_late.size
    return dict(course=[float(q) for q in size.mean(1)], spin=float(own.mean()), sure=float(own.std(ddof=1)/math.sqrt(len(own))), square=float((size_late**2).mean()),
                line=float(np.abs(late[..., 2]).mean()), share=[float(q) for q in share], keeps=keeps)


def often(low, high, flat=False):
    """How often a spin between these should come up, by our sum: 4J exp(−2J) for pairs that can point any way, and 2 exp(−2J) for pairs that turn in one plane"""
    past = (lambda j: math.exp(-2*j)) if flat else lambda j: (1+2*j)*math.exp(-2*j)
    return past(low)-past(high)


def should(c):
    """The average spin that the sum gives, or None if the light doesn't give as much as is taken away"""
    if c.light == "dark" or c.near and not c.back:
        return None
    if c.light == "warm":
        return math.sqrt((2 if c.flat else math.pi)/(math.pi if c.flat else 2)*c.weight/TURN*WARM)
    return .5 if c.flat else 1.


def cases():
    usual = Case()
    out = {"usual": usual, "start": replace(usual, start=3.), "dark": replace(usual, start=2., light="dark", many=128)}
    out |= {"weight/0.5": replace(usual, weight=.5, time=800., step=.00625), "weight/2": replace(usual, weight=2., time=9600., step=.025, many=512)}
    out |= {"charge/0.5": replace(usual, charge=.5, time=4800., many=512), "charge/2": replace(usual, charge=2., time=800.)}
    out |= {"warm/0.5": replace(usual, light="warm", weight=.5, time=800., step=.00625), "warm/1": replace(usual, light="warm"), "warm/2": replace(usual, light="warm", weight=2., time=4800., step=.025)}
    out |= {"near": replace(usual, near=4.), "near/takes": replace(usual, near=4., back=False), "flat": replace(usual, flat=True)}
    return out | {"check/steps": replace(usual, step=.00625), "check/cut": replace(usual, cut=8., step=.00625), "check/seed": replace(usual, seed=2),
                  "weak/usual": replace(usual, share=SHARE/4, time=6400., step=.02, many=512), "weak/flat": replace(usual, share=SHARE/4, time=6400., step=.02, many=512, flat=True)}


def cached(c):
    return fr.CACHE/f"spin_{hashlib.sha1(json.dumps([SOLVER, asdict(c), WARM, BINS, SAMPLES], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(cases()[name])
    if not path.exists():
        fr.save(path, run(cases()[name]))
    return name, json.loads(path.read_text(encoding="utf-8"))


def trembling(c):
    """About how much light that is too quick for a pair to go along with adds to the square of its spin, along each line. Our sum leaves this out."""
    return c.share*c.charge**2*c.cut**2/2/math.pi


def fading(c):
    """How the spin of a pair goes down in the dark, at the times that we look"""
    size, out, f = c.start, [], lambda j: -float(drag(c, j*TURN/c.weight))
    for _ in range(SAMPLES):
        for _ in range(20):
            d = c.time/SAMPLES/20
            size += d*f(size+d/2*f(size))
        out.append(size)
    return out


def pack(runs):
    return tidy(dict(runs=runs, sums={k: should(c) for k, c in cases().items()}))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for pairs in random light are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    row = lambda r, n: isinstance(r, list) and len(r) == n and all(map(number, r))
    parts = lambda q, names: isinstance(q, dict) and set(q) == set(names)
    near = lambda a, b, by: abs(a-b) <= by
    need(parts(data, {"runs", "sums"}) and parts(data["runs"], cases()) and parts(data["sums"], cases()), "a run is missing")
    for name, c in cases().items():
        q, sum_ = data["runs"][name], should(c)
        need(parts(q, {"course", "spin", "sure", "square", "line", "share", "keeps"}) and row(q["course"], SAMPLES) and row(q["share"], BINS) and all(number(q[k]) for k in ("spin", "sure", "square", "line")) and (q["keeps"] is None or number(q["keeps"])), f"{name} isn't whole")
        need(all(0 < x < 4 for x in q["course"]) and all(0 <= x <= 1 for x in q["share"]) and .97 < sum(q["share"]) < 1.002 and (q["keeps"] is None or 0 < q["keeps"] <= c.time*.375) and 0 <= q["sure"] < .02, f"{name} has numbers that can't be")
        need(q["course"][0] < .8 if c.start == 0 and name != "near" else c.start == 0 or q["course"][0] > .5*c.start or c.near and not c.back, f"{name} should begin as it was told to")
        # All of these come from the same pairs, so they have to fit each other
        need(near(q["spin"], sum(q["course"][SAMPLES//4:])/(SAMPLES-SAMPLES//4), 2e-3), f"the average spin of {name} isn't that of its course")
        middle = [4/BINS*(k+.5) for k in range(BINS)]
        need(near(sum(m*s for m, s in zip(middle, q["share"])), q["spin"], .05) and near(sum(m*m*s for m, s in zip(middle, q["share"])), q["square"], .12) and q["spin"]**2 <= q["square"], f"how often each spin comes up in {name} doesn't fit the average")
        need(near(q["line"], q["spin"]*(1 if c.flat else .5), .03), f"the spin along a line in {name} doesn't fit")
        if sum_ is None:
            need(data["sums"][name] is None, f"{name} shouldn't settle")
            continue
        need(number(data["sums"][name]) and near(data["sums"][name], sum_, 1e-3), f"the sum for {name} isn't right")
        need(0 < q["sure"] and -4*q["sure"]-.01 < q["spin"]-sum_ < 4*q["sure"]+.01+trembling(c), f"{name} should settle as the sum says")
        if c.light == "warm":                                # every pair has the same energy: J²/2I is kT
            need(near(q["square"]/(2*c.weight/TURN*WARM), 1, .06), f"the square of the spin in {name} should come out as the sum says")
        if c.light == "aether":
            need(near(q["square"], .5 if c.flat else 1.5, .12), f"the square of the spin in {name} should come out as the sum says")
            # Pairs tremble a little on top of their turning, so the smallest spins come up less often than the sum says
            need(all(near(s, often(4/BINS*k, 4/BINS*(k+1), c.flat), .045 if c.flat and k == 0 else .016) for k, s in enumerate(q["share"])), f"in {name} some spins come up too often")
    dark = data["runs"]["dark"]
    need(all(near(a, b, .01) for a, b in zip(dark["course"], fading(cases()["dark"]))), "in the dark the spin should fade as the sum says")
    need(data["runs"]["near/takes"]["spin"] < .3, "matter that only takes in light should leave the pairs hardly any spin")
    need(all((data["runs"][k]["keeps"] or 0) > 5 for k in ("usual", "weight/2", "charge/0.5")), "a pair should keep its spin for a while")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(f"{name:12} spin {q['spin']:.3f} ± {2*q['sure']:.3f} (sum {should(cases()[name]) or math.nan:.3f})  square {q['square']:.3f}  along a line {q['line']:.3f}  keeps {'longer than we could see' if q['keeps'] is None else f"{q['keeps']:.0f} T₀"}  course", *(f"{x:.2f}" for x in q["course"][::20]), flush=True)
    if not a.only:
        data = json.loads(json.dumps(pack(runs)))
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
