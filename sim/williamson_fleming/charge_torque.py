"""Does a charge still hold light in 3D if the pairs also resist turning more as they line up?

    python -m sim.williamson_fleming.charge_torque [--reuse] [--only ...]

The model of torque_check.py, G = F^beta, round the charge of full_aether.py. The radial equation
(full_aether.heavier_shape) predicts, for weak light, a trap that weakens as beta grows and is gone by
about 1.75. Here that light is launched in 3D, held, pushed at random and made stronger.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import free_light_runs as fr, full_aether as fa
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU
from sim.williamson_fleming.ring_trap import tangential
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, sample_times
from sim.williamson_fleming.torque_check import Checkpoint, Heavy

OUT = fr.ROOT/"output"/"charge_torque.json"
COLUMNS = ("t", "energy", "core", "wave", "onward", "peak")
CORE = .45


@dataclass(frozen=True)
class Held:
    beta: float
    n: int = 64
    law: str = "share"
    align: float = .9
    width: float = .12
    amplitude: float = .02      # peak tilt of the light; 1 is full alignment
    push: float = 0.            # random push, share of the light's largest pair speed
    seed: int = 1
    shape: float | None = None  # launch the light trapped at this beta instead, where beta itself traps none
    bare: bool = False          # same light, charge removed
    periods: float = 100.
    every: float = 2.
    step: float = .01           # at .015 the time stepping alone loses 9% of the energy in 400 T0
    length: float = 2.


def cases():
    for beta in (0., .5, 1., 1.5):
        yield f"hold/{beta:g}", Held(beta)
    yield "hold/1.75", Held(1.75, shape=1.)
    yield "hold/2", Held(2., shape=1.)
    yield "hold/bare", Held(1., bare=True)
    yield "hold/fine", Held(1., n=96)
    yield "hold/step", Held(1., step=.006)
    yield "hold/wide", Held(1., n=80, length=2.5)
    yield "hold/barrier", Held(1., law="barrier")
    long = dict(periods=400., every=5.)
    yield "push/1", Held(1., push=.3, **long)
    yield "push/seed2", Held(1., push=.3, seed=2, periods=200., every=5.)
    yield "push/1.5", Held(1.5, push=.3, **long)
    yield "push/2", Held(2., push=.3, shape=1.)
    yield "push/fine", Held(1., push=.3, n=96, **long)
    long = dict(periods=200., every=5.)
    for a in (.05, .1, .2, .3):
        yield f"strong/{a:g}", Held(1., amplitude=a, **long)
    yield "strong/0.1fine", Held(1., amplitude=.1, n=96, **long)
    yield "strong/0.2fine", Held(1., amplitude=.2, n=96, **long)
    yield "strong/0.3fine", Held(1., amplitude=.3, n=96, **long)
    yield "strong/0.2push", Held(1., amplitude=.2, push=.3, **long)
    # The same strong light where turning does not get harder.
    for a in (.1, .2, .3):
        yield f"plain/{a:g}", Held(0., amplitude=a, **long)
    yield "plain/0.2fine", Held(0., amplitude=.2, n=96, **long)
    yield "plain/0.3fine", Held(0., amplitude=.3, n=96, **long)
    yield "plain/0.2push", Held(0., amplitude=.2, push=.3, **long)


def settle(sim, c):
    """The charge's own alignment: fixed div p, with curl(F p) relaxed to zero under this solver's own averaging."""
    run = fa.Run(law=c.law, align=c.align, width=c.width, n=c.n, length=c.length, bare=c.bare)
    p = fa.Aether(run).p0
    if c.bare:
        return p, 0.
    a = np.linspace(0, c.align, 2001)
    stiff = float(np.gradient(fa.stiffness(a*a, c.law)*a, a).max())
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    for _ in range(4000):
        F = sim.edges(fa.stiffness(sim.q(p), c.law))
        t = _yee_curl_B(*sim.base._inverse(list(_yee_curl_E(*(x*y for x, y in zip(F, p)), 1/sim.h)), k2), 1/sim.h)
        p = [x-1.2/stiff*y for x, y in zip(p, t)]
        left = max(float(y.abs().max()) for y in t)
        if left < 1e-13:
            break
    return p, left


def start(sim, c):
    """Settled state, the two quarter-turn patterns of the light, its angular rate, and the starting B."""
    p0, left = settle(sim, c)
    f, half, trapped, r, shape = fa.heavier_shape(c.beta if c.shape is None else c.shape, c.law, c.align, c.width)
    if not trapped:
        raise ValueError("This charge holds no such light")
    w, X = math.tau*f, tangential(1, 1)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    inverse_curl = lambda v: list(sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))
    P = [[], []]
    points = [np.meshgrid(*e, indexing="ij") for e in sim.base.edges()]
    for i, x in enumerate(points):
        size = c.amplitude*np.interp(np.sqrt(sum(y*y for y in x)), r, shape, left=0, right=0)
        field = X(*x)[i]*size
        P[0].append(torch.from_numpy(field.real.copy()))
        P[1].append(torch.from_numpy(field.imag.copy()))
    P = [list(_yee_curl_B(*inverse_curl(q), 1/sim.h)) for q in P]
    v = [w*x for x in P[1]]
    if c.push:
        rng = np.random.default_rng(c.seed)
        K, phase = rng.normal(size=(12, 3))*12, rng.uniform(0, math.tau, (12, 3))
        for i, x in enumerate(points):
            z = np.exp(-sum(y*y for y in x)/(2*.2**2))*sum(np.cos(a[0]*x[0]+a[1]*x[1]+a[2]*x[2]+b[i]) for a, b in zip(K, phase))
            v[i] = v[i]+torch.from_numpy(c.push*c.amplitude*w/math.sqrt(6)*z)
    return p0, left, P, f, half, inverse_curl(v)


def simulate(c: Held, log=True, keep=None):
    began = time.perf_counter()
    sim = Heavy(c.n, c.length, c.beta, dt=c.step, law=c.law)
    p0, left, P, f, half, B = start(sim, c)
    w = math.tau*f
    engine = HeavyGPU(sim) if gpu_available("float64") else sim
    still = [torch.zeros_like(x) for x in p0]
    sim.B = still
    rest, rest_density, _ = sim.energy(p0, still)
    # In the settled state curl(F p0) = 0, so the energy of the light has no part linear in it.
    p = [a+b for a, b in zip(p0, P[0])]
    sim.B = None
    Pi = sim.momentum(B, fa.stiffness(sim.q(p), c.law)**c.beta)
    pull = [x*y for x, y in zip(sim.edges(fa.stiffness(sim.q(p0), c.law)), p0)]
    inside = [torch.from_numpy(sum(y*y for y in np.meshgrid(*e, indexing="ij")) < CORE**2) for e in sim.base.edges()]
    norm = [sum(float((a*a).sum()) for a in q) for q in P]
    rows, failed, done = [], None, -1
    checkpoint = Checkpoint(keep, c)
    saved = checkpoint.load()
    if saved:
        p, Pi, rows, done, spent = saved
        began -= spent
        sim.B = None
    for target in np.rint(sample_times(c.periods, c.every)/c.step).astype(int):
        if target <= done:
            continue
        try:
            p, Pi = engine.advance(p, Pi, int(target-max(done, 0)))
        except FloatingPointError:
            failed = round(int(target)*c.step, 3)
            break
        done = target
        total, density, _ = sim.energy(p, Pi)
        off, vel = [a-b for a, b in zip(p, p0)], _yee_curl_B(*sim.B, 1/sim.h)
        # Pair energy of the light, with its linear part removed point by point, inside and out.
        light = [x-y-z*d for x, y, z, d in zip(density, rest_density, pull, off)]
        core = sum(float(x[k].sum()) for x, k in zip(light, inside))/sum(float(x.sum()) for x in light)
        dot = lambda a, q, k: sum(float((x*y).sum()) for x, y in zip(a, q))/k
        x = [dot(off, q, k) for q, k in zip(P, norm)]
        y = [dot(vel, q, k*w) for q, k in zip(P, norm)]
        rows.append([target*c.step, total-rest, core, math.sqrt((x[0]**2+x[1]**2+y[0]**2+y[1]**2)/2),
                     math.hypot(x[0]+y[1], x[1]-y[0])/2, float(torch.sqrt(sum(z*z for z in off)).max())])
        if log:
            print("   ", *(f"{float(z):.6g}" for z in rows[-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
        checkpoint.save(p, Pi, rows, done, time.perf_counter()-began)
    checkpoint.clear()
    return dict(config=asdict(c), f=f, half=half, settle=left, failed=failed, seconds=time.perf_counter()-began,
                rows=[[float(f"{z:.9g}") for z in r] for r in rows])


def path(name):
    return fr.CACHE/f"charge_{name.replace('/', '_')}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--only", nargs="+", help="run names or groups; does not pack")
    args = parser.parse_args()
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    for name, c in cases():
        if args.only and name not in args.only and name.split("/")[0] not in args.only:
            continue
        if args.reuse and path(name).exists() and json.loads(path(name).read_text())["config"] == asdict(c):
            continue
        print(name, flush=True)
        path(name).write_text(json.dumps(simulate(c, keep=path(name).with_suffix(".npz")), separators=(",", ":"), allow_nan=False), encoding="utf-8")
    if not args.only:
        runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name, _ in cases()}
        OUT.write_text(json.dumps(dict(columns=COLUMNS, top=fa.band_top(.06), runs=runs), separators=(",", ":"),
                                  allow_nan=False)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
