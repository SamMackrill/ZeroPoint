"""Can the aether ring?

In `weight` the pairs of a full aether hold each other tipped, and that gives every wave among them its weight. Here we let go of them a little more or a little less tipped than they like to be, and watch.
`let_go` follows each wave as an arrow that turns round the pull of all the others (Philip Anderson's picture of 1958). All of them together ring, at twice the weight that they give. In an aether that goes on for ever, in a cold metal it dies away.
`answer` says how far they swing if one pushes them at a given rate. `several` asks at which energy they ring if there are many kinds of pairs. The heaviest kind decides. `fuller` does a sum of 1993 again, in which W and Z are pairs as well.
READ says what was read: rings in cold metals and in helium-3, and the particle of 125 GeV that Ray Fleming calls one more resonance.
hbar and the speed of light are 1, and in `let_go` so is the finest energy that the pairs have.

    python -m sim.williamson_fleming.chime         all of it (about a minute), then packed for the lab
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"chime.json"
PLANCK = 1.220890e19                                              # the energy of a wave as short as Planck's length, in GeV
READ = dict(
    ring=[125.11, .11],                                           # the particle of 125 GeV (ATLAS 2023)
    # How hard it holds on to each thing, next to what goes with the weight, with the errors down and up: weight in GeV, ATLAS, CMS (Particle Data Group 2025, table 11.5)
    hold=[["muon", .1056584, [1.04, .30, .23], [1.09, .22, .20]], ["tau", 1.77693, [.94, .06, .06], [.91, .07, .07]],
          ["W", 80.369, [1.00, .05, .05], [1.03, .06, .06]], ["Z", 91.188, [.96, .05, .05], [1.07, .06, .06]]],
    # The heaviest things that were ever counted, by weight (GeV). The last one is from ATLAS and CMS together (2024)
    kinds=[["electron", .000510999], ["muon", .1056584], ["proton", .9382721], ["tau", 1.77693], ["heaviest", 172.52]],
    # Two rings of helium-3, next to the weight that its atoms have there: the sum, what was read, and how sure (the lower one from readings of 1980, after Sauls and Mizushima 2017, the higher one from Davis and others 2006)
    helium=[[math.sqrt(8/5), math.sqrt(8/5)-.19, None], [math.sqrt(12/5), .9998*math.sqrt(12/5), .0018*math.sqrt(12/5)]],
    metal=[.72, 1.1, 1.3],                                        # twice the weight in three cold films, in THz. The first one was seen to ring just as fast (Matsunaga and others 2013)
    along=[.239, .024, .239])                                     # how many W swing along their flight, how sure, and what is expected (OPAL 2003)
WEIGHT = .15                                                      # what the pairs give in `let_go`
STARTS = (.05, .5, .8, .9, 1.1, 1.25, 1.5, 2.)                    # how far they are tipped when we let go, next to how they like to be
WAVES, STEP = 1200, .05
RATES = tuple(float(q) for q in np.round(np.r_[np.linspace(.02, .98, 49), .99, .995, .999, 1.001, 1.005, 1.01, np.linspace(1.02, 2, 50)], 4))    # next to twice the weight
PARTS = tuple(float(q) for q in np.round(np.linspace(.02, 1, 50), 4))


# --- Letting go ---------------------------------------------------------------------------------------------
def sea(kind, waves=WAVES):
    """The energies of the waves up to the finest one, and how many there are of each. In the aether there are more and more of them, in a cold metal always as many."""
    k = (np.arange(waves)+.5)/waves
    return k, (3*k*k if kind == "aether" else np.ones(waves))/waves


def let_go(kind, start, heavy=WEIGHT, waves=WAVES, time=None, step=STEP):
    """Tip all pairs so that they give `start` times `heavy`, and let go. Each wave is an arrow that turns round (weight, 0, energy). Returns the weight that they give at each step."""
    k, w = sea(kind, waves)
    pull = 1/(w/np.hypot(k, heavy)).sum()
    m = start*heavy
    e = np.hypot(k, m)
    s = np.stack([-m/e, 0*k, -k/e])

    def turn(s):
        m = -pull*(w*s[0]).sum()
        return 2*np.stack([-k*s[1], k*s[0]-m*s[2], m*s[1]]), m
    out = []
    for _ in range(round((time or 60/heavy)/step)):
        a, m = turn(s)
        out.append(m)
        b, _ = turn(s+step/2*a)
        c, _ = turn(s+step/2*b)
        d, _ = turn(s+step*c)
        s = s+step/6*(a+2*b+2*c+d)
    return np.array(out), np.abs((s**2).sum(0)-1).max()


def ringing(m, heavy=WEIGHT, step=STEP):
    """The mean weight, how fast it rings next to twice that, and how far it swings early and late, all next to `heavy`"""
    late = m[len(m)//4:]
    mean = late.mean()
    z = late-mean
    up = np.flatnonzero((z[:-1] < 0) & (z[1:] >= 0))
    at = (up+z[up]/(z[up]-z[up+1]))*step
    rate = 2*math.pi/np.diff(at).mean()
    one = round(1.2*math.pi/heavy/step)
    swing = [np.ptp(m[i:i+one])/2/heavy for i in (one//4, len(m)//2, len(m)-one)]
    return mean/heavy, rate/2/mean if abs(mean) > .1*heavy else None, swing


# --- How it answers -----------------------------------------------------------------------------------------
def leak(ring, heavy, top):
    """How a kind of pair that weighs `heavy` takes part at the energy `ring`: what holds the ring back, and what is lost because the pair can be torn out"""
    a = heavy*heavy-ring*ring/4
    q = 2*math.sqrt(abs(a))/ring
    if a > 0:
        return (math.log(2*top/heavy)-q*math.atan2(1, q))/4, 0.
    return (math.log(2*top/heavy)-(q*math.atanh(q) if q else 0))/4, math.pi/8*q


def answer(kind, rate, top=1/WEIGHT):
    """How far the weight swings if one pushes the pairs a little, at `rate` times twice the weight, next to a very slow push"""
    if kind == "aether":
        a, b = leak(2*rate, 1., top)
    else:                                                         # as many waves of each energy
        q = math.sqrt(abs(1-rate*rate))
        a, b = (math.asin(rate)/rate/q, 0.) if rate < 1 else (-math.acosh(rate)/rate/q, math.pi/2/rate/q)
    slow = math.log(2*top)/4-.25 if kind == "aether" else 1.
    return slow/abs((1-rate*rate)*complex(a, b))


def several(kinds, top=PLANCK):
    """At which energy they ring if there are several kinds of pairs, [weight, how many kinds weigh that], and all are tipped by the same thing, each as far as it is heavy. Also how much of the ring is lost in the time of one swing."""
    def back(ring):
        parts = [(n*m*m*(4*m*m-ring*ring), leak(ring, m, top)) for m, n in kinds]
        return sum(p*q[0] for p, q in parts), sum(p*q[1] for p, q in parts)
    lo, hi = 2*min(m for m, _ in kinds), 2*max(m for m, _ in kinds)
    for _ in range(80):
        mid = (lo+hi)/2
        lo, hi = (mid, hi) if back(mid)[0] > 0 else (lo, mid)
    ring = (lo+hi)/2
    slope = (back(ring*1.0001)[0]-back(ring*.9999)[0])/(.0002*ring)
    return ring, 2*math.pi*abs(2*back(ring)[1]/slope)/ring if len(kinds) > 1 else 0.


def fuller(strong, weak, light, w=80., finest=7.5e12, parts=6000):
    """The sum that David and Sidney Kahana did in 1993. W and Z are pairs too, all of them held together near by. At the finest energy the ring is twice as heavy as the heaviest kind, and a W weighs √(3/8) of it. From there one follows how every pull changes, down to the energies where things are read. It counts everything as the books do. The pulls are the ones at the energy of a W. Returns the heaviest kind and the ring, each at its own energy (GeV)."""
    k = 16*math.pi**2
    v = 2*w/math.sqrt(4*math.pi*weak)

    def slope(s):
        c, b, a, y, l = s
        d = .6*a
        return np.array([-14*c*c/k, -19/3*b*b/k, 8.2*a*a/k, 2*y*(4.5*y-8*c-2.25*b-17/12*d)/k, (24*l*l+12*l*y-6*y*y-3*l*(3*b+d)+.375*(2*b*b+(b+d)**2))/k])

    def go(s, far):
        h = far/parts
        path = [s]
        for _ in range(parts):
            a = slope(s)
            b = slope(s+h/2*a)
            c = slope(s+h/2*b)
            s = s+h/6*(a+2*b+2*c+slope(s+h*c))
            path.append(s)
        return np.array(path)
    far = math.log(finest/w)
    up = go(np.array([4*math.pi*strong, 4*math.pi*weak, 4*math.pi*light, 0, 0]), far)[-1]
    up[3] = 4/3*up[1]
    up[4] = up[3]
    path = go(up, -far)[::-1]
    at = w*np.exp(np.linspace(0, far, parts+1))
    found = []
    for m in (v*np.sqrt(path[:, 3]/2), v*np.sqrt(2*path[:, 4])):
        i = int(np.flatnonzero(m <= at)[0])
        q = (m[i-1]-at[i-1])/((m[i-1]-at[i-1])-(m[i]-at[i]))
        found.append(at[i-1]+q*(at[i]-at[i-1]))
    return found


SET = dict(read=READ, weight=WEIGHT, planck=PLANCK, pulls=[[.107, .0344, .0169, 80.], [.1202, .0338, .01695, 80.369]], rates=RATES)


def make():
    say = lambda *a: print(*a, flush=True)
    lets = []
    for kind in ("aether", "metal"):
        for start in STARTS:
            m, off = let_go(kind, start)
            mean, rate, swing = ringing(m)
            lets.append([kind, start, mean, rate, *swing])
            say(kind, "let go at", start, "mean", mean, "rate next to twice the weight", rate, "swings", swing, "arrows off by", off)
    finer = [ringing(let_go("aether", .9, waves=n)[0])[1] for n in (600, 2400)]
    say("the same with half and with twice as many waves", finer)
    curves = {kind: [answer(kind, q) for q in RATES] for kind in ("aether", "metal")}
    mixed = {str(n): [several([[1., 1], [q, n]], 1e4)[0]/2 for q in PARTS] for n in (1, 5, 25)}
    kinds = [[m, 1] for _, m in READ["kinds"]]
    real = [several(kinds), several(kinds, 1e4), several(kinds[:-1])]
    say("all kinds that were counted", real)
    heavy = kinds[-1][0]
    partner = math.sqrt(4*heavy**2-READ["ring"][0]**2)
    say("its partner", partner, "helium-3, both squares next to four", sum(q[1]**2 for q in READ["helium"])/4)
    full = [fuller(*q) for q in SET["pulls"]]
    say("the fuller sum of 1993, with their readings and with ours", full)
    return tidy(dict(set=SET, lets=lets, finer=finer, curves=curves, mixed=mixed, real=real, partner=partner, fuller=full), 6)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on the ring are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on the ring are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-4):
        return number(x) and abs(x-y) <= off*abs(y)+1e-9
    need(isinstance(data, dict) and set(data) == {"set", "lets", "finer", "curves", "mixed", "real", "partner", "fuller"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 6))), "they were made in another world")
    need([q[:2] for q in data["lets"]] == [[k, s] for k in ("aether", "metal") for s in STARTS] and all(len(q) == 7 and all(map(number, q[4:])) and number(q[2]) for q in data["lets"]), "a run is missing")
    for kind, start, _, rate, first, half, last in data["lets"]:
        need(rate is None and start > 1.4 or number(rate, .97, 1.03), "the pairs don't ring at twice the weight that they give")
        if .7 < start < 1.3:
            need(last > .9*half and last > .6*first if kind == "aether" else last < .8*half and last < .4*first, "it dies away where it shouldn't, or the other way round")
    need(len(data["finer"]) == 2 and all(number(q, .995, 1.005) for q in data["finer"]), "it depends on how many waves there are")
    need(set(data["curves"]) == {"aether", "metal"} and all(len(q) == len(RATES) and all(like(x, answer(kind, r)) for x, r in zip(q, RATES)) for kind, q in data["curves"].items()), "they answer in another way")
    need(set(data["mixed"]) == {"1", "5", "25"} and all(len(q) == len(PARTS) and all(number(x, .3, 1.0001) for x in q) for q in data["mixed"].values()), "a mixture is missing")
    kinds = [[m, 1] for _, m in READ["kinds"]]
    need(len(data["real"]) == 3 and all(len(q) == 2 and all(like(x, y, 1e-3) for x, y in zip(q, several(k, t))) for q, (k, t) in zip(data["real"], ((kinds, PLANCK), (kinds, 1e4), (kinds[:-1], PLANCK)))), "all kinds together ring at another energy")
    need(like(data["partner"], math.sqrt(4*kinds[-1][0]**2-READ["ring"][0]**2)), "the partner is somewhere else")
    need(len(data["fuller"]) == 2 and all(len(q) == 2 and all(like(x, y) for x, y in zip(q, fuller(*p))) for q, p in zip(data["fuller"], SET["pulls"])), "the fuller sum gives something else")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
