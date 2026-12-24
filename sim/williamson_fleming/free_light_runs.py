"""Run light that traps itself with no charge: python -m sim.williamson_fleming.free_light_runs [--reuse] [--only ...]"""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, dataclass, replace
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import free_light as fl, full_aether as fa
from sim.williamson_fleming.full_aether_runs import CACHE, ROOT
from sim.williamson_fleming.solver_3d import _edge_p2_components, _yee_curl_B, _yee_curl_E, sample_times

OUT = ROOT/"output"/"free_light.json"
COLUMNS = ("t", "energy", "near", "half", "peak")


@dataclass(frozen=True)
class Free:
    peak: float             # |P| at which the search chooses a size
    law: str = "barrier"
    n: int = 80
    length: float = 10/3
    hold: int = 60
    rounds: int = 2500
    periods: float = 400.
    every: float = 10.
    push: float = 0.        # random push, share of the light's largest pair speed
    seed: int = 1
    run_law: str = ""       # law used after launch, if different
    step: float = 1.
    scale: float = 1.       # strength at launch relative to the resting state
    film: bool = False
    room: int = 0           # cells of empty aether added on each side after the search


def cases():
    yield "room/hold", Free(.2, room=24, periods=200.)
    yield "room/nolimit", Free(.2, room=24, periods=200., run_law="plain")
    yield "room/push", Free(.2, room=24, periods=200., push=.1)
    coarse = dict(n=60, room=18, periods=200.)
    yield "coarse/hold", Free(.2, every=5., film=True, **coarse)
    yield "coarse/nolimit", Free(.2, every=5., film=True, run_law="plain", **coarse)
    yield "coarse/push", Free(.2, push=.1, **coarse)
    yield "coarse/bright", Free(.2, scale=1.1, **coarse)
    yield "coarse/faint", Free(.2, scale=.9, **coarse)
    yield "coarse/bright1.3", Free(.2, scale=1.3, **coarse)
    yield "coarse/faint0.7", Free(.2, scale=.7, **coarse)
    yield "coarse/share", Free(.35, law="share", **coarse)    # F grows a third as fast, so 3^0.5 stronger

REACH = 24      # cells shown either side of the centre in the film


def frame(sim, w):
    """Strength |p|^2 + |v/w|^2 on the plane z = 0, steady over a turn of the field."""
    total = 0.
    for i, (p, v) in enumerate(zip(sim.p, sim.velocity())):
        d = p*p+(v/w)**2
        if i < 2:
            d = (d+torch.roll(d, 1, i))/2      # move the x and y edges onto the vertices
        else:
            d = (d+torch.roll(d, 1, 2))/2
        total = total+d
    m = sim.run.n//2
    return total[m-REACH:m+REACH, m-REACH:m+REACH, m].numpy()


def state(q: Free):
    """The searched state, shared by every run that starts from it."""
    key = CACHE/f"free_state_{q.law}_{q.peak}_{q.n}_{q.length:.3f}_{q.hold}_{q.rounds}.pt"
    if key.exists():
        return torch.load(key)
    sim = fa.Aether(fa.Run(n=q.n, length=q.length, bare=True, law=q.law))
    start = [x.to(torch.complex128) for x in fl.seed(sim)]
    P, history = fl.find(sim, start, q.peak, iterations=q.rounds, tolerance=2e-6, hold=q.hold, log=250)
    CACHE.mkdir(parents=True, exist_ok=True)
    torch.save((P, history), key)
    return P, history


def simulate(q: Free):
    start = time.perf_counter()
    P, history = state(q)
    P = [q.scale*x for x in P]
    f = history[-1][2]
    if q.room:
        # Fade the weak tail to zero over the outer 0.5, then pad.
        x = -q.length/2+np.arange(q.n)*q.length/q.n
        fade = torch.from_numpy(np.clip((q.length/2-abs(x))/.5, 0, 1)**2*(3-2*np.clip((q.length/2-abs(x))/.5, 0, 1)))
        P = [torch.nn.functional.pad(c*fade[:, None, None]*fade[None, :, None]*fade[None, None, :], (q.room,)*6) for c in P]
        q0, q = q, replace(q, n=q.n+2*q.room, length=q.length*(1+2*q.room/q.n))
    else:
        q0 = q
    sim = fa.Aether(fa.Run(n=q.n, length=q.length, bare=True, law=q.run_law or q.law, step=q.step))
    half0, edge = fl.describe(sim, P)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    parts = []
    for part in (lambda x: x.real, lambda x: x.imag):   # drop any divergence the fading made
        c = _yee_curl_E(*(part(x).contiguous() for x in P), 1/sim.h)
        parts.append(_yee_curl_B(*sim._inverse(list(c), k2), 1/sim.h))
    P = [torch.complex(a, b) for a, b in zip(*parts)]
    fl.launch(sim, P, math.tau*f)
    if q.push:
        rng = np.random.default_rng(q.seed)
        speed = max(float(x.abs().max()) for x in sim.velocity())
        z = [torch.from_numpy(rng.normal(size=(q.n,)*3)) for _ in range(3)]
        z = _yee_curl_E(*sim._inverse(z, torch.exp(sim.k2/(2*20**2))), 1/sim.h)
        # Confine the push to the middle, then keep B itself free of divergence.
        envelope = torch.from_numpy(np.exp(-sum(c*c for c in np.meshgrid(*(sim.xc,)*3, indexing="ij"))/(2*.4**2)))
        k2 = sim.k2.clone()
        k2[0, 0, 0] = 1
        v = _yee_curl_B(*(envelope*x for x in z), 1/sim.h)
        z = sim._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2)
        size = max(float(x.abs().max()) for x in v)
        sim.B = [b+q.push*speed/size*x for b, x in zip(sim.B, z)]
    radius = np.concatenate([np.sqrt(sum(c*c for c in np.meshgrid(*p, indexing="ij"))).ravel() for p in sim.edges()])
    order = np.argsort(radius)
    rows, done, failed, film = [], 0, None, []
    for target in np.rint(sample_times(q.periods, q.every)/sim.dt).astype(int):
        try:
            sim.advance(int(target-done))
        except FloatingPointError:
            failed = round(int(target)*sim.dt, 3)
            break
        done = target
        pair, face = sim.energy()
        total = sum(float(x.sum()) for x in pair+face)*sim.h**3
        c = np.cumsum(np.concatenate([x.numpy().ravel() for x in pair])[order])
        rows.append([sim.t, total, float(np.interp(.5, radius[order], c)/c[-1]),
                     float(radius[order][np.searchsorted(c, c[-1]/2)]),
                     math.sqrt(max(float(x.max()) for x in _edge_p2_components(*sim.p)))])
        if q0.film:
            film.append(frame(sim, math.tau*f))
        print("   ", *(round(x, 5) for x in rows[-1]), flush=True)
    extra = {}
    if film:
        a = np.sqrt(np.array(film)/film[0].max())       # square root, so the weak outskirts show
        extra["film"] = dict(tiles=2*REACH, width=2*REACH*sim.h, energy=base64.b64encode(
            np.rint(255*np.clip(a, 0, 1)).astype(np.uint8).tobytes()).decode("ascii"))
    return dict(**extra, config=asdict(q0), f=f, residual=history[-1][3], top=history[-1][4], half=half0, edge=edge,
                rounds=len(history), seconds=time.perf_counter()-start, failed=failed, rows=np.round(rows, 10).tolist())


def path(name):
    return CACHE/f"free_{name.replace('/', '_')}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--only", nargs="+", help="run names or prefixes; does not pack")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, q in cases():
        if args.only and not any(name.startswith(x) for x in args.only):
            continue
        if args.reuse and path(name).exists() and json.loads(path(name).read_text())["config"] == asdict(q):
            continue
        print(name, flush=True)
        r = simulate(q)
        path(name).write_text(json.dumps(r, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        a, z = r["rows"][0], r["rows"][-1]
        print(f"{name}: f {r['f']:.5f} res {r['residual']:.1e} energy {z[1]/a[1]:.4f} near {a[2]:.3f}->{z[2]:.3f} "
              f"half {a[3]:.3f}->{z[3]:.3f} peak {a[4]:.3f}->{z[4]:.3f} {r['seconds']:.0f}s failed {r['failed']}", flush=True)
    if not args.only:
        runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name, _ in cases()}
        OUT.write_text(json.dumps(dict(columns=COLUMNS, top=fa.band_top(.06), runs=runs), separators=(",", ":"),
                                  allow_nan=False)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
