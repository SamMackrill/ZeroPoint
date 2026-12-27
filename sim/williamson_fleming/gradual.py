"""Can a charge be handed on in long steps if the old one fades while the new one forms?

    python -m sim.williamson_fleming.gradual [--reuse] [--only ...]

In handover.py each pair's dipole appears all at once, and any but the shortest step breaks the pairs. Here the dipole
grows from nothing over a set time, so the charge drains from one place as it builds up at the next. The pairs still
never move. This is this lab's variation. Fleming has the electron jump "almost instantaneously", by about the
wavelength of the pair that forms (Quantum jumps, p. 2).
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math

import numpy as np

from sim.williamson_fleming import charge_torque as ct, free_light_runs as fr, full_aether as fa, gpu_spectrum, handover as ho
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, sample_steps
from sim.williamson_fleming.torque_check import SOLVER, Heavy, finished, recorded

OUT = fr.ROOT/"output"/"gradual.json"
FINEST = .003       # no instalment is worth more than a sudden step this long, in wavelengths, unless it is over in one solver step


@dataclass(frozen=True)
class Relay:
    jump: float                 # length of one step
    fade: float                 # time the charge takes to drain from one place and build up at the next
    hops: int = 1
    after: float = 30.          # time followed once the last step is done
    beta: float = 1.
    axis: int = 0
    law: str = "share"
    amplitude: float = .02
    align: float = .9
    width: float = .12
    every: float = 1.
    n: int = 64
    length: float = 2.
    step: float = .01
    part: str = "both"
    flip: bool = False

    @property
    def periods(self):
        return self.hops*self.fade+self.after

    def place(self, hop):
        """Where the charge is after this many steps."""
        return hop*self.jump


@dataclass(frozen=True)
class Uneven(Relay):
    """Steps that take from half to one and a half times `fade`, at random, but the same time in all."""
    seed: int = 1


def lasts(c):
    """How many solver steps each step takes."""
    whole = round(c.fade/c.step)
    if whole < 1 or not math.isclose(whole*c.step, c.fade):
        raise ValueError("A step must take a whole number of solver steps")
    if not isinstance(c, Uneven):
        return [whole]*c.hops
    ends = np.cumsum(np.random.default_rng(c.seed).uniform(.5, 1.5, c.hops))
    steps = np.diff(np.rint(ends/ends[-1]*whole*c.hops).astype(int), prepend=0).tolist()
    if min(steps) < 1:
        raise ValueError("Steps this quick are too short to vary: one of them would take no time at all")
    return steps


def moves(c):
    """{solver step: (from, to, share, place)}: each step in instalments, slow at both ends.

    Instalments also have to come more than twice as fast as anything here swings, or they pump it up. That is 3.4 turns
    per T0 at most under the default law and 6.3 under the stiffest, where ten a T0 fed the light until it had five times
    its energy. Twenty and fifty a T0 agree."""
    out, begun = {}, 0
    for hop, whole in enumerate(lasts(c)):
        tick = min(5 if c.law == "barrier" else 10, max(1, int(FINEST*whole/(1.5*c.jump))))
        ends = [*range(0, whole, tick), whole]
        grown = lambda i: (i/whole)**2*(3-2*i/whole)
        a, b = c.place(hop), c.place(hop+1)
        for i, j in zip(ends, ends[1:]):
            out[begun+(i+j)//2] = a, b, grown(j)-grown(i), b if i+j >= whole else a
        begun += whole
    return out


def lanczos(sim, p0, B, rounds):
    """The steps of spectrum(): <B, M B>, and the two diagonals of K in the basis they build up."""
    G = fa.stiffness(sim.q(p0), sim.law)**sim.beta
    dot = lambda x, y: sum(float((a*b).sum()) for a, b in zip(x, y))
    less = lambda x, k, y: [a-k*b for a, b in zip(x, y)]

    def pull(B):
        v = _yee_curl_B(*B, 1/sim.h)
        e = 1e-5/max(float(x.abs().max()) for x in v)
        ends = []
        for s in (e, -e):
            p = less(p0, -s, v)
            ends.append([x*y for x, y in zip(sim.edges(fa.stiffness(sim.q(p), sim.law)), p)])
        return _yee_curl_E(*((x-y)/(2*e) for x, y in zip(*ends)), 1/sim.h)

    MB = sim.momentum(B, G)
    size = dot(B, MB)
    V, MV, main, side = [[x/math.sqrt(size) for x in B]], [[x/math.sqrt(size) for x in MB]], [], []
    for _ in range(rounds):
        sim.B = None
        W = sim.field(pull(V[-1]), G, tolerance=1e-9)
        main.append(dot(W, MV[-1]))
        for _ in range(2):
            for k, v in zip([dot(W, m) for m in MV], V):
                W = less(W, k, v)
        MW = sim.momentum(W, G)
        n = math.sqrt(dot(W, MW))
        side.append(n)
        V.append([x/n for x in W])
        MV.append([x/n for x in MW])
    sim.B = None
    return size, main, side


def spectrum(sim, p0, B, rounds=120):
    """Weak light round the settled field p0, sorted by how fast it turns, by Lanczos steps.

    With curl B the rate at which the pairs line up, light obeys K B = w^2 M B. Returns <B, M B>, then (turns per T0,
    share of it) after all the rounds, and the same after half of them."""
    size, main, side = (gpu_spectrum.lanczos if gpu_available("float64") else lanczos)(sim, p0, B, rounds)
    lines = []
    for m in (rounds, rounds//2):
        x, U = np.linalg.eigh(np.diag(main[:m])+np.diag(side[:m-1], 1)+np.diag(side[:m-1], -1))
        lines.append((np.sqrt(np.maximum(x, 0))/math.tau, U[0]**2))
    return size, *lines


def held(sim, p0, light, moving):
    """Energy of the light that turns faster than any wave in open space can, so that it can't leave.

    `rough` is the same answer from half the rounds. Where the two differ, much of the light is too near the ceiling
    to call."""
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    trapped = [0., 0.]
    for x, power in ((light, 2), (moving, 0)):      # energy of lining up, then of turning
        B = list(sim.base._inverse(list(_yee_curl_E(*x, 1/sim.h)), k2))
        size, *lines = spectrum(sim, p0, B)
        for i, (f, share) in enumerate(lines):
            e = size*share*(math.tau*f)**power*sim.h**3/2
            trapped[i] += float(e[f > 1.001*fa.band_top(sim.a)].sum())
    return dict(held=trapped[0], rough=trapped[1])


def main_rate(f, share):
    """The rate with the largest share of a swing. If others have nearly as much, rounding would pick between them. Then it is the slowest,
    which is the nearest to the ceiling."""
    return float(f[share > .9*share.max()].min())


def halfway(jump, law="share", n=64, length=2., align=.9):
    """How fast light turns when half the charge is at one place and half is `jump` further on, all settled.

    Turns per T0 for each of the light's two swings, first when it is alike at both places, then when it is opposite.
    Where the two agree, light at one place does nothing at the other. Then it takes 1/(2 x the difference) to cross."""
    sim = Heavy(n, length, 1., law=law)
    p0, _, P, _, _, _ = ct.start(sim, ct.Held(1., n=n, law=law, align=align, length=length))
    split = lambda p, other: [(ho.shifted(x, -jump/2, sim.h, 0)+other*ho.shifted(x, jump/2, sim.h, 0))/2 for x in p]
    p, _ = ct.relax(sim, split(p0, 1), align)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1

    def rate(swing, other):
        B = list(sim.base._inverse(list(_yee_curl_E(*split(swing, other), 1/sim.h)), k2))
        _, (f, share), _ = spectrum(sim, p, B)
        return main_rate(f, share)

    return [rate(q, other) for other in (1, -1) for q in P]


def ringing(apart=0., law="share", n=96, length=3., align=.9, small=.02):
    """How the charge's own field swings once a handover has disturbed it, with its two halves `apart`, all settled.

    [apart, then turns per T0 and energy left by one quick step / step^2 for each swing] that is faster than any wave in
    open space, so that it can't leave. The light's pattern is a different one: it has no part in these."""
    sim = Heavy(n, length, 1., law=law)
    p0, *_ = ct.start(sim, ct.Held(1., n=n, law=law, align=align, length=length))
    # A small step, seen from where the charge ends up, less the field that settles there.
    jolt = [ho.shifted(x, -small, sim.h, 0)-y for x, y in zip(ho.Charge(p0, sim.h, 0).step(p0, 0., small), p0)]
    p = p0
    if apart:
        p, _ = ct.relax(sim, [(ho.shifted(x, -apart/2, sim.h, 0)+ho.shifted(x, apart/2, sim.h, 0))/2 for x in p0], align)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    size, (f, share), _ = spectrum(sim, p, list(sim.base._inverse(list(_yee_curl_E(*jolt, 1/sim.h)), k2)))
    e = size*share*(math.tau*f)**2*sim.h**3/2/small**2
    swings = []
    for a, b in ((float(a), float(b)) for a, b, x in zip(f, e, share) if a > 1.001*fa.band_top(sim.a) and x > .001):
        if swings and a-swings[-1][0] < .002:       # one swing, found twice
            a, b = a*b+swings[-1][0]*swings[-1][1], b+swings[-1][1]
            swings[-1] = [a/b, b]
        else:
            swings.append([a, b])
    return [apart, *(x for q in swings if q[1] > .01*float(e.sum()) for x in q)]


def builds_up(c, ringing):
    """Most energy a run of steps should leave ringing in the charge's own field, if every step's push simply adds up.

    `ringing` has a row for each distance in APART. The swings slow down while the charge is split, so a step takes them
    through fewer turns."""
    u = np.linspace(0, 1, 1001)
    split = 4*(3*u**2-2*u**3)*(1-3*u**2+2*u**3)
    total = 0
    whole, near, far = ringing
    for i in range(1, len(whole), 2):
        f, e, a, b = whole[i], whole[i+1], near[i], far[i]
        slowed = (f-a)*(c.jump/APART[1])**math.log2((f-b)/(f-a))
        rate = f-slowed*split
        turns = np.concatenate([[0], np.cumsum((rate[1:]+rate[:-1])/2*np.diff(u))])
        swing, most = 0, []
        for steps in lasts(c):
            t = math.tau*steps*c.step
            swing = swing*np.exp(-1j*turns[-1]*t)+np.trapezoid(6*u*(1-u)*np.exp(-1j*(turns[-1]-turns)*t), u)
            most.append(abs(swing)**2)
        total = total+e*c.jump**2*np.array(most)
    return float(total.max())


def cases():
    # Midway through a long step the light is held loosely and spreads out, so long steps need a wider box.
    room = {.2: dict(n=80, length=2.5), .3: dict(n=96, length=3.)}
    # A charge going at 2% of c or more sheds light that still goes along with it. The edge of a narrow box soaks that up.
    wide, wider = dict(n=96, length=3.), dict(n=120, length=3.75)
    for d, fades in ((.05, (1., 5., 10., 20., 40.)), (.1, (1., 5., 10., 20., 40.)), (.2, (1., 5., 10., 20., 40., 80.)),
                     (.3, (1., 2., 5., 10., 20., 40., 80.))):
        for fade in fades:
            yield f"one/{d:g}/{fade:g}", Relay(d, fade, **room.get(d, {}))
    # One step straight after another, at an average of 0.5%, 1% and 2% of c.
    for d, fade, hops in ((.1, 20., 10), (.2, 40., 5), (.05, 5., 20), (.1, 10., 10), (.2, 20., 5), (.05, 2.5, 40), (.1, 5., 20)):
        yield f"walk/{d:g}/{fade:g}", Relay(d, fade, hops, **(wide if d/fade > .015 else room.get(d, {})))
    # The same speeds, and 3%, in a thousand or more tiny steps.
    for d, hops, box in ((.0005, 2000, {}), (.001, 1000, {}), (.002, 1000, wide), (.003, 1000, wider)):
        yield f"glide/{d:g}", Relay(d, .1, hops, **box)
    # The same two walks at 2% of c with steps of uneven length in time.
    for d, fade, hops, seed in ((.05, 2.5, 40, 1), (.05, 2.5, 40, 2), (.1, 5., 20, 1)):
        yield f"uneven/{d:g}/{fade:g}/{seed}", Uneven(d, fade, hops, seed=seed, **wide)
    # And with even steps that take other times, on and off the beat of the charge's own ringing.
    for d, fade, hops in ((.046, 2.3, 43), (.0492, 2.46, 41), (.054, 2.7, 37), (.0574, 2.87, 35), (.058, 2.9, 34)):
        yield f"timed/{fade:g}", Relay(d, fade, hops, **wide)
    # The stiffest law holds light much more firmly.
    for d, fade in ((.2, 1.), (.2, 2.), (.2, 5.), (.2, 10.), (.3, 5.), (.3, 10.)):
        yield f"stiff/{d:g}/{fade:g}", Relay(d, fade, law="barrier")
    # Repeated steps under it, at 2% of c and at 4%, which is faster than the default law allows at all.
    for d, fade, hops in ((.1, 5., 20), (.2, 10., 10), (.0008, .02, 2500), (.1, 2.5, 20), (.2, 5., 10)):
        yield f"firm/{d:g}/{fade:g}", Relay(d, fade, hops, law="barrier", **wide)
    # Up to a whole wavelength.
    for d in (.5, 1.):
        for fade in (2., 20., 80.):
            yield f"far/{d:g}/{fade:g}", Relay(d, fade, n=96, length=3.)
    # Is the light held for good, or only slow to leave?
    yield "check/stay", Relay(.2, 10., after=120., **room[.2])
    yield "check/narrow", Relay(.2, 20.)
    yield "check/fine", Relay(.2, 20., n=96)
    yield "check/step", Relay(.2, 20., step=.005)
    yield "check/along", Relay(.2, 20., axis=2)
    yield "check/wide2", Relay(.2, 40., n=96, length=3.)
    yield "check/narrow3", Relay(.3, 40., n=80, length=2.5)
    yield "check/far", Relay(.5, 20., n=128, length=4.)
    yield "check/stiff", Relay(.3, 10., law="barrier", n=96, length=3.)
    yield "check/walk1", Relay(.1, 10., 10, n=80, length=2.5)
    yield "check/walk2", Relay(.2, 20., 5, n=96, length=3.)
    yield "check/walk3", Relay(.05, 5., 20, **wide)
    # The faster walks again, in boxes that turned out too narrow and in wider ones.
    for d, fade, hops in ((.05, 2.5, 40), (.1, 5., 20)):
        yield f"tight/{d:g}/{fade:g}", Relay(d, fade, hops)
    yield "tight/firm", Relay(.1, 5., 20, law="barrier")
    yield "check/grow", Relay(.05, 2.5, 40, n=128, length=4.)
    yield "check/growstep", Relay(.05, 2.5, 40, step=.005, **wide)
    yield "check/walk4", Relay(.1, 5., 20, **wider)
    yield "check/firm", Relay(.1, 5., 20, law="barrier", **wider)


# law, step, grid and box for halfway()
SPLITS = (("share", .05, 64, 2.), ("share", .1, 64, 2.), ("share", .2, 80, 2.5), ("share", .3, 96, 3.), ("share", .5, 96, 3.),
          ("share", 1., 80, 4.), ("barrier", .2, 64, 2.), ("barrier", .3, 64, 2.))


APART = 0., .05, .1     # how far apart the charge's halves are for ringing()
RINGS = dict(ringing=("share", 2), ringing_stiffest=("barrier", 3))     # law, and how many swings it has


def splits(file, reuse=True):
    """[[law, step, grid, box, two rates alike, two rates opposite]], worked out once."""
    done = json.loads(file.read_text(encoding="utf-8")) if reuse and file.exists() else []
    for law, d, n, length in SPLITS:
        if not any(row[:4] == [law, d, n, length] for row in done):
            done.append([law, d, n, length, *(round(f, 6) for f in halfway(d, law, n, length))])
            fr.save(file, done)
            print(done[-1], flush=True)
    return [next(row for row in done if row[:4] == list(q)) for q in SPLITS]


def sound(r, c):
    """Made with these settings by the present solver, and sampled right up to the end, or to when the pairs broke."""
    if r.get("config") != asdict(c) or r.get("solver") != SOLVER or "failed" not in r or not number(r.get("rest")):
        return False
    times = sample_steps(c.periods, c.every, c.step)*c.step
    if r["failed"] is not None:
        times = times[times < r["failed"]-c.step/2]
    elif not (number(r.get("held")) and number(r.get("rough"))):
        return False
    rows = r.get("rows") or []
    return len(rows) == len(times) and all(
        len(row) == len(ho.COLUMNS) and all(map(number, row)) and math.isclose(row[0], t, abs_tol=1e-6) for row, t in zip(rows, times))


def number(x):
    return isinstance(x, (int, float)) and math.isfinite(x)


def check_runs(data, cases):
    runs, wanted = data.get("runs") or {}, dict(cases)
    if list(data.get("columns") or []) != list(ho.COLUMNS):
        raise ValueError("The results have the wrong columns")
    if set(runs) != set(wanted) or not all(sound(runs[k], c) for k, c in wanted.items()):
        raise ValueError("The results lack a finished run, or hold one made with other settings or an older solver")


def check(data):
    """Stop if packed results lack anything the lab shows, or were made with other settings."""
    check_runs(data, cases())
    half = data.get("halfway") or []
    if [tuple(row[:4]) for row in half] != list(SPLITS) or not all(len(row) == 8 and all(map(number, row[4:])) for row in half) or not number(data.get("ceiling")):
        raise ValueError("The results lack a rate halfway through a step")
    for name, (_, swings) in RINGS.items():
        rings = data.get(name) or []
        if [row[0] for row in rings] != list(APART) or not all(len(row) == 1+2*swings and all(map(number, row)) for row in rings):
            raise ValueError("The results lack a rate at which the charge's own field rings")


def path(name):
    return fr.CACHE/f"gradual_{name.replace('/', '_')}.json"


def arguments(about):
    parser = argparse.ArgumentParser(description=about, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--only", nargs="+", help="run names or groups; does not pack")
    return parser.parse_args()


def record(cases, path, simulate, args):
    """Run every case asked for, save each and print how it went."""
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    for name, c in cases:
        if args.only and not any(name == x or name.startswith(x+"/") for x in args.only):
            continue
        if args.reuse and finished(path(name), c):
            continue
        r = simulate(c)
        fr.save(path(name), r)
        if not r["rows"]:
            print(f"{name:14s} broke at once", flush=True)
            continue
        a, z = r["rows"][0], r["rows"][-1]
        print(f"{name:14s} charge at {z[1]:.3f}  light at {z[2]:.3f}  pattern {z[3]/a[3]:.3f}  near {z[4]:.3f}  held {(r['held'] or 0)/(a[5]-a[7]):.3f}  shaking "
              f"{z[7]/(a[5]-a[7]):.3g}  top {r['top']:.3f}  broke {r['failed']}  {r['seconds']:.0f}s", flush=True)


def collect(cases, path):
    """Every case's recording, ready to pack."""
    runs = {name: recorded(path(name), c) for name, c in cases}
    if None in runs.values():
        raise SystemExit("Nothing was packed. No finished run with these settings: "+", ".join(k for k, r in runs.items() if r is None))
    return runs


def pack(file, data, check):
    """Save results only if they pass the lab's own check."""
    check(data)
    fr.save(file, data)


def main():
    args = arguments(__doc__)
    record(cases(), path, lambda c: ho.simulate(c, log=False, moves=moves(c), judge=held), args)
    if not args.only:
        half = splits(fr.CACHE/f"gradual{SOLVER}_halfway.json", args.reuse)
        pack(OUT, dict(columns=ho.COLUMNS, ceiling=fa.band_top(.06), halfway=half,
                       **{name: [ringing(x, law) for x in APART] for name, (law, _) in RINGS.items()},
                       runs=collect(cases(), path)), check)


if __name__ == "__main__":
    main()
