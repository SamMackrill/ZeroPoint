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

from sim.williamson_fleming import charge_torque as ct, free_light_runs as fr, full_aether as fa, handover as ho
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


def moves(c):
    """{solver step: (from, to, share, place)}: each step in instalments, slow at both ends.

    Instalments also have to come more than twice as fast as anything here swings, or they pump it up. That is 3.4 turns
    per T0 at most under the default law and 6.3 under the stiffest, where ten a T0 fed the light until it had five times
    its energy. Twenty and fifty a T0 agree."""
    whole = round(c.fade/c.step)
    if whole < 1 or not math.isclose(whole*c.step, c.fade):
        raise ValueError("A step must take a whole number of solver steps")
    tick = min(5 if c.law == "barrier" else 10, max(1, int(FINEST*whole/(1.5*c.jump))))
    ends = [*range(0, whole, tick), whole]
    grown = lambda i: (i/whole)**2*(3-2*i/whole)
    out = {}
    for hop in range(c.hops):
        a, b = hop*c.jump, (hop+1)*c.jump
        for i, j in zip(ends, ends[1:]):
            out[hop*whole+(i+j)//2] = a, b, grown(j)-grown(i), b if i+j >= whole else a
    return out


def spectrum(sim, p0, B, rounds=120):
    """Weak light round the settled field p0, sorted by how fast it turns, by Lanczos steps.

    With curl B the rate at which the pairs line up, light obeys K B = w^2 M B. Returns <B, M B>, then (turns per T0,
    share of it) after all the rounds, and the same after half of them."""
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
        return float(f[share.argmax()])

    return [rate(q, other) for other in (1, -1) for q in P]


def cases():
    # Midway through a long step the light is held loosely and spreads out, so long steps need a wider box.
    room = {.2: dict(n=80, length=2.5), .3: dict(n=96, length=3.)}
    for d, fades in ((.05, (1., 5., 10., 20., 40.)), (.1, (1., 5., 10., 20., 40.)), (.2, (1., 5., 10., 20., 40., 80.)),
                     (.3, (1., 2., 5., 10., 20., 40., 80.))):
        for fade in fades:
            yield f"one/{d:g}/{fade:g}", Relay(d, fade, **room.get(d, {}))
    # One step straight after another, at an average of 0.5%, 1% and 2% of c.
    for d, fade, hops in ((.1, 20., 10), (.2, 40., 5), (.05, 5., 20), (.1, 10., 10), (.2, 20., 5), (.05, 2.5, 40), (.1, 5., 20)):
        yield f"walk/{d:g}/{fade:g}", Relay(d, fade, hops, **room.get(d, {}))
    # The same speeds, and 3%, in a thousand or more tiny steps.
    for d, hops in ((.0005, 2000), (.001, 1000), (.002, 1000), (.003, 1000)):
        yield f"glide/{d:g}", Relay(d, .1, hops)
    # The stiffest law holds light much more firmly.
    for d, fade in ((.2, 1.), (.2, 2.), (.2, 5.), (.2, 10.), (.3, 5.), (.3, 10.)):
        yield f"stiff/{d:g}/{fade:g}", Relay(d, fade, law="barrier")
    # Repeated steps under it, at 2% of c and at 4%, which is faster than the default law allows at all.
    for d, fade, hops in ((.1, 5., 20), (.2, 10., 10), (.0008, .02, 2500), (.1, 2.5, 20), (.2, 5., 10)):
        yield f"firm/{d:g}/{fade:g}", Relay(d, fade, hops, law="barrier")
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


# law, step, grid and box for halfway()
SPLITS = (("share", .05, 64, 2.), ("share", .1, 64, 2.), ("share", .2, 80, 2.5), ("share", .3, 96, 3.), ("share", .5, 96, 3.),
          ("share", 1., 80, 4.), ("barrier", .2, 64, 2.), ("barrier", .3, 64, 2.))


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
        pack(OUT, dict(columns=ho.COLUMNS, ceiling=fa.band_top(.06), halfway=half, runs=collect(cases(), path)), check)


if __name__ == "__main__":
    main()
