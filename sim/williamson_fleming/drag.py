"""Would the aether slow us down? Atoms that rush through random light.

Each atom has something in it that swings, like the charge in a real one. Light pushes on the swing, and the swinging charge is pushed along by the light. We use a flat world and light with
no direction to its push, just as strong or weak (a scalar field φ). By the atom's own clock τ,

    q̈ + Γ q̇ + Ω² q = φ           the swing q, which loses energy as it goes
    dη/dτ = q ∂φ/∂x′             how much faster the atom gets: its speed is tanh η, and x′ is measured along with it

The light is random: waves from every side with random phases. The energy of a wave grows as the `power` of its pitch:

    0    every wave has as much. That is warm light, as long as its waves are long enough
    1    a wave half as long has twice as much, as in Planck's zero-point light. This is the light that Fleming's aether is full of
    2    a wave half as long has four times as much

All of them are as strong at the pitch at which the atom swings. Each of our waves stands for all the waves of about its pitch and its way. Pitch, clocks and pushes change with speed
as relativity says: we put that in. The atom loses energy through its swing alone, and not when it is sped up. Albert Einstein and Ludwig Hopf worked out in 1910 that such light brakes an atom on the move. `rate` is the same sum in our flat world.
Lengths are in λ₀, times in T₀, and light speed is 1. An atom at rest swings once every T₀.

    python -m sim.williamson_fleming.drag       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"drag.json"
SOLVER = 2
OWN, LOSS = 2*math.pi, 1.5                                   # how fast the atom swings, and how fast the swing loses energy
BRAKE = .0125                                                # how strong the light is: warm light takes about this share of a slow atom's speed every T₀
LOW, HIGH = .12, 5.                                          # the lowest and the highest pitch of the light, next to the atom's own
STEP, MANY, WAVES, SETS, MORE = .04, 250, 600, 32, 96        # atoms in a swarm, waves of light, and how many swarms, each with light of its own, for a race and to measure the brake
POWERS, SPEEDS, CUT = (0., 1., 2.), (.15, .3, .45, .6, .75), 2.
WIDE = {3.: (.04, 600), 5.: (.04, 600), 10.: (.02, 800), 20.: (.01, 1000)}  # the aether's light up to these pitches, with the steps and the waves that it takes
RACE, LONG, SHORT, WARM_UP = .6, 160., 12., 3.               # a race begins at 60% of light speed. The brake is measured in short runs, once the swing has got going
EVERY = 2.                                                   # we look at a race this often, which is a whole number of steps


def strength():
    """How strong the light is at the atom's own pitch. Warm light then brakes a slow atom by BRAKE, or 7% less, as the atom also takes in light of other pitches."""
    return 4*BRAKE/math.pi**2


def light(power, many, high, r):
    """Waves spread evenly over the octaves and all round. How fast they go up and down, which way they go, how strong they are, and where in their swing they begin."""
    i, octaves = np.arange(many), math.log(high/LOW)
    w = OWN*LOW*np.exp(octaves*(i+r.random(many))/many)
    way = 2*math.pi*((i*(math.sqrt(5)-1)/2+r.random()) % 1)
    a = np.sqrt(2*math.pi*octaves/many*strength()*w*(w/OWN)**(power-1))
    return w, w*np.cos(way), w*np.sin(way), a, 2*math.pi*r.random(many)


class Swarm:
    """Atoms side by side, that all start at speed v along x. They don't notice each other, and we only let them move along x."""
    def __init__(self, power, v=RACE, many=MANY, waves=WAVES, high=HIGH, step=STEP, seed=0):
        r = np.random.default_rng([seed, round(100*power), round(100*high)])
        w, kx, ky, a, start = light(power, waves, high, r)
        f = np.float32
        self.phase = np.mod(np.outer(1000*r.random(many), ky)+start, 2*math.pi).astype(f)
        self.a, self.push, self.lift, self.kx, self.turn = a.astype(f), (a*kx).astype(f), (a*w).astype(f), kx.astype(f), (w*step).astype(f)
        self.step, self.time, self.count = step, 0., 0
        self.eta, self.x, self.own = np.full(many, math.atanh(v)), np.zeros(many), np.zeros(many)
        self.q, self.s = np.zeros(many), np.zeros(many)
        self.feel()

    def feel(self):
        """The light at each atom, and how it changes along x and with time"""
        sin = np.sin(self.phase)
        self.u, self.ahead, self.later = np.cos(self.phase)@self.a, -(sin@self.push), sin@self.lift

    def kick(self):
        """Half a step's push. ∂φ/∂x′ = cosh η (∂φ/∂x + v ∂φ/∂t), and cosh η dτ = dt."""
        half = lambda eta: self.q*(self.ahead+np.tanh(eta)*self.later)
        self.eta = self.eta+self.step/2*half(self.eta+self.step/4*half(self.eta))

    def advance(self, until):
        while self.time < until-1e-9:
            self.kick()
            d, dx = self.step/np.cosh(self.eta), self.step*np.tanh(self.eta)
            fade = np.exp(-LOSS*d/2)
            self.s = (self.s+d/2*(self.u-OWN**2*self.q))*fade
            self.q, self.x, self.own = self.q+d*self.s, self.x+dx, self.own+d
            self.phase += np.outer(dx.astype(np.float32), self.kx)
            self.phase -= self.turn
            self.count += 1
            if self.count % 64 == 0:
                self.phase %= 2*math.pi
            self.feel()
            self.s = self.s*fade+d/2*(self.u-OWN**2*self.q)
            self.kick()
            self.time = self.count*self.step
        return self


def meets(power, v, way, high=math.inf):
    """How strong the light at the atom's own pitch is from each side, next to at rest. `way` is where the light comes from, in radians from straight ahead, as the atom sees it."""
    pitch = (1-v*np.cos(way))/math.sqrt(1-v*v)               # how high that light is next to the aether
    return np.where((pitch < high), pitch**(power-1), 0.)


def rate(power, v, low=LOW, high=HIGH):
    """How fast the light pushes the atom on, dη/dτ. Less than nothing is a brake."""
    if high == math.inf and low == 0 and power == 1:
        return 0.                                            # as strong from every side
    end = high*math.sqrt((1+abs(v))/(1-abs(v))) if high < math.inf else 0
    w = np.exp(np.linspace(math.log(.01), math.log(max(end, 100)), 6000))*OWN  # the pitch at which the atom meets the light
    take = LOSS*w/((OWN**2-w**2)**2+(LOSS*w)**2)*w*w         # how much of it goes into the swing, times how hard that light pushes, for each bit of an octave
    c = np.cos((np.arange(180)+.5)*math.pi/180)              # which way the light goes, for the atom
    pitch = np.outer((1+v*c)/math.sqrt(1-v*v), w)/OWN
    some = (pitch > low)&(pitch < high)
    return float(.5*strength()*(c[:, None]*pitch**(power-1)*some*take).sum()*math.log(w[1]/w[0])*2*math.pi/180)


def course(power, v, times, high=HIGH):
    """How fast an atom goes, by that sum, if it isn't jostled"""
    speeds = np.linspace(0, .97, 98)
    r = np.array([rate(power, s, high=high) for s in speeds])
    eta, t, out = math.atanh(v), 0., []
    for end in times:
        while t < end-1e-9:
            d = min(.25, end-t)
            f = lambda e: float(np.interp(math.tanh(e), speeds, r))/math.cosh(e)
            eta += d*f(eta+d/2*f(eta))
            t += d
        out.append(math.tanh(eta))
    return out


def race(power, v, until=LONG, high=HIGH):
    """Many swarms, each with light of its own. Every 2 T₀: the speed of the middle atom, the speeds that a quarter are below and above, how far the middle of the swarm is behind where it
    would be at its first speed, how much the η of the atoms differ, and how fast half of them go at most, whichever way."""
    swarms = [Swarm(power, v, high=high, seed=k) for k in range(SETS)]
    out = []
    for t in np.arange(0, until+.1, EVERY):
        eta, x = (np.concatenate([getattr(s.advance(t), k) for s in swarms]) for k in ("eta", "x"))
        if abs(swarms[0].time-t) > 1e-9:
            raise ValueError(f"The swarms are at {swarms[0].time} and not at {t}")
        low, middle, top = np.tanh(np.percentile(eta, (25, 50, 75)))
        out.append([float(q) for q in (t, middle, low, top, v*t-np.median(x), eta.std(), np.median(np.abs(np.tanh(eta))))])
    return out


def brake(power, v, high=HIGH, step=STEP, waves=WAVES):
    """How fast the push changes η, by the atoms' own clocks, in a short run. That is how much faster an atom gets for someone who goes along with it for that moment. The speed that it holds for, what it is, how sure we are, and what the sum says."""
    each, speeds = [], []
    for k in range(MORE):
        s = Swarm(power, v, waves=waves, high=high, step=step, seed=100+k).advance(WARM_UP)
        eta, own = s.eta.mean(), s.own.mean()
        s.advance(SHORT)
        each.append((s.eta.mean()-eta)/(s.own.mean()-own))
        speeds.append(math.tanh((s.eta.mean()+eta)/2))
    go = float(np.mean(speeds))
    return [go, float(np.mean(each)), float(np.std(each, ddof=1)/math.sqrt(MORE)), rate(power, go, high=high)]


def cases():
    out = {f"race/{p:g}": (race, dict(power=p, v=RACE)) for p in POWERS}
    out |= {f"rest/{p:g}": (race, dict(power=p, v=0.)) for p in (0., 1.)}
    out |= {"race/cut": (race, dict(power=1., v=.75, high=CUT))}
    out |= {f"brake/{p:g}/{v}": (brake, dict(power=p, v=v)) for p in POWERS for v in SPEEDS}
    out |= {f"brake/cut/{v}": (brake, dict(power=1., v=v, high=CUT)) for v in SPEEDS}
    return out | {f"check/{k}/{p:g}": (brake, dict(power=p, v=RACE, **how)) for p in (0., 1.) for k, how in dict(steps=dict(step=STEP/2), waves=dict(waves=2*WAVES)).items()} | {f"wide/{h:g}": (brake, dict(power=1., v=RACE, high=h, step=step, waves=many)) for h, (step, many) in WIDE.items()}


def cached(name):
    f, how = cases()[name]
    # A run that measures the brake only takes its sum from `rate`, and that is worked out again in `one`
    return fr.CACHE/f"drag_{hashlib.sha1(json.dumps([SOLVER, f.__name__, how, MANY, WAVES, SETS if f is race else MORE, BRAKE]+[EVERY]*(f is race), sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(name)
    if not path.exists():
        f, how = cases()[name]
        fr.save(path, f(**how))
    q = json.loads(path.read_text(encoding="utf-8"))
    if cases()[name][0] is brake:
        q[3] = rate(cases()[name][1]["power"], q[0], high=cases()[name][1].get("high", HIGH))
    return name, q


def pack(runs):
    times = [q[0] for q in runs["race/0"]]
    sums = {f"{p:g}": course(p, RACE, times) for p in POWERS} | {"cut": course(1., .75, times, CUT)}
    return tidy(dict(runs=runs, sums=sums))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for atoms in random light are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    row = lambda r, n: isinstance(r, list) and len(r) == n and all(map(number, r))
    parts = lambda q, names: isinstance(q, dict) and set(q) == set(names)
    near = lambda a, b, by: abs(a-b) <= by
    need(parts(data, {"runs", "sums"}) and parts(data["runs"], cases()) and parts(data["sums"], {"0", "1", "2", "cut"}), "a run is missing")
    runs, sums, times = data["runs"], data["sums"], [EVERY*k for k in range(round(LONG/EVERY)+1)]
    for name, (f, how) in cases().items():
        q = runs[name]
        if f is race:
            need(isinstance(q, list) and all(row(r, 7) for r in q) and [r[0] for r in q] == times, f"{name} isn't whole")
            need(all(near(x, how["v"], 1e-3) for x in q[0][1:4]+q[0][6:]) and q[0][4] == 0 and q[0][5] < 1e-6, f"{name} should start with all atoms alike")
            need(all(-1 < r[2] < r[1] < r[3] < 1 and 0 < r[6] < 1 for r in q[1:]), f"{name} has speeds that can't be")
            # Half of the atoms are within .674 standard deviations if η is spread like a bell, and that is nearly so
            need(all(.52 < (math.atanh(r[3])-math.atanh(r[2]))/2/r[5] < .72 for r in q[1:]), f"in {name} the middle half and the spread don't fit")
            # The middle of the swarm is about where an atom with the middle speed would be
            went = [EVERY*sum(how["v"]-(a[1]+b[1])/2 for a, b in zip(q[:k], q[1:k+1])) for k in range(len(q))]
            need(all(near(r[4], w, .15+.06*abs(w)+.003*r[0]) for r, w in zip(q, went)), f"in {name} the swarm isn't where its speed would take it")
            need(all(near(r[6], (r[3]-r[2])/2, .01) for r in q) if not how["v"] else all(r[6] >= abs(r[1])-1e-3 for r in q), f"in {name} the speeds don't fit")
        else:
            need(row(q, 4) and near(q[0], how["v"], .04) and 0 < q[2] < 2e-4, f"{name} isn't whole")
            need(near(q[3], rate(how["power"], q[0], high=how.get("high", HIGH)), 2e-5), f"the sum for {name} isn't right")
            need(near(q[1], q[3], 4*q[2]+.02*abs(q[3])), f"{name} should come out as the sum says")
    for k, q in sums.items():
        how = cases()[f"race/{k}"][1]
        need(row(q, len(times)) and all(near(a, b, 2e-3) for a, b in zip(q[::16], course(how["power"], how["v"], times[::16], how.get("high", HIGH)))), "the sum for a race isn't right")
        need(all(near(a, b[1], .02) for a, b in zip(q, runs[f"race/{k}"])), "the middle atom should go as fast as the sum says")
    warm, own, short, cut = ({v: runs[f"brake/{k}/{v}"][1] for v in SPEEDS} for k in ("0", "1", "2", "cut"))
    need(all(warm[v] < 0 < short[v] and abs(own[v]) < .08*abs(warm[v]) for v in SPEEDS), "warm light should brake, the aether's own light shouldn't, and light with even more in its short waves should push on")
    need(abs(runs["wide/20"][1]) < 2.5e-4 < abs(runs["wide/3"][1]), "the more short waves we let in, the less the aether's light should brake")
    need(cut[.75] < 10*cut[.15] < 0 and cut[.75] < 5*own[.75], "without its shortest waves, the aether's light should brake what goes fast")
    end = {k: runs[k][-1] for k in ("race/0", "race/1", "race/2", "rest/0", "rest/1")}
    need(end["race/0"][1] < .15 and end["race/1"][1] > .55 and end["race/2"][1] > .9, "the race should end otherwise")
    settled = math.sqrt(2*BRAKE/LOSS)
    need(all(near(r[5]/settled, 1, .06) for r in runs["rest/0"] if r[0] >= 120) and all(b[5] > a[5] for a, b in zip(runs["rest/1"][::10], runs["rest/1"][10::10])) and end["rest/1"][5] > 1.7*settled, "warm light should hold the jostling in check, and the aether's own light shouldn't")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(name, *(np.round(q, 5) if len(q) == 4 else [np.round(q[k], 3) for k in (0, 16, 32, 48, 64)]), flush=True)
    if not a.only:
        data = json.loads(json.dumps(pack(runs)))
        print({k: q[::16] for k, q in data["sums"].items()})
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
