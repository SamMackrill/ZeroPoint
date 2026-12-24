"""What does an electron's own charge do inside one quantum of light that holds itself?

    python -m sim.williamson_fleming.quantum_charge [--reuse] [--only ...]

The light is the patch of free_light_runs.py. Taking it as one quantum, its energy over its angular rate is
hbar, and alpha then gives the charge of one electron in the model's own units: Q^2 = 4 pi alpha hbar.
Z such charges are put at the centre by hand, smeared over `width`.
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
from sim.williamson_fleming.charge_torque import Held, settle
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU
from sim.williamson_fleming.solver_3d import _yee_curl_B, sample_steps
from sim.williamson_fleming.torque_check import SOLVER, Checkpoint, finished, launch

OUT = fr.ROOT/"output"/"quantum_charge.json"
COLUMNS = ("t", "energy", "half", "peak")


@dataclass(frozen=True)
class One:
    beta: float                 # growth of the resistance to turning, G = F^beta
    scale: float = 1.           # strength relative to the resting patch
    charge: float = 1.          # Z, in electron charges per quantum of this light
    width: float = .15
    law: str = "barrier"
    room: int = 18
    patch: str = "coarse/hold"
    push: float = 0.
    periods: float = 200.
    every: float = 5.
    step: float = .015


def cases():
    for z in (0., 1., 30., 100., 300.):
        yield f"alone/{z:g}", One(0., charge=z)
    # Where turning gets harder as fast as lining up, light with no charge swells. It needs twice the strength.
    for z in (0., 1., 30., 60., 100., 300.):
        yield f"both/{z:g}", One(1., scale=2., charge=z)
    # Light this strong breaks up on its own at about 165.
    for z in (1., 100.):
        yield f"stronger/{z:g}", One(1., scale=2.2, charge=z)
    long = dict(periods=400., every=10., push=.1)
    yield "alone/push", One(0., charge=1., **long)
    yield "both/push", One(1., scale=2., charge=100., **long)
    fine = dict(room=24, patch="room/hold")
    yield "both/fine", One(1., scale=2., charge=100., **fine)
    yield "both/finebare", One(1., scale=2., charge=0., **fine)
    yield "both/step", One(1., scale=2., charge=100., step=.0075)
    # The default law stiffens a third as fast, so the light is stronger.
    for z in (0., 100.):
        yield f"share/{z:g}", One(1., scale=3.6, charge=z, law="share")


def electron_charge(energy, w):
    """The charge of one electron if light of this energy and angular rate is one quantum (eps0 = c = 1)."""
    return math.sqrt(4*math.pi*fa.ALPHA*energy/w)


def alignment(charge, width):
    """Largest share of the pairs that a charge smeared over `width` lines up."""
    r = np.linspace(0, 8*width, 20001)[1:]
    return charge/(4*math.pi)*float((fa.enclosed(r, width)/r**2).max())


def simulate(c: One, log=True, keep=None):
    began = time.perf_counter()
    sim, p, B, w = launch(c)
    engine = HeavyGPU(sim) if gpu_available("float64") else sim
    stiff = lambda p: fa.stiffness(sim.q(p), c.law)**c.beta
    light = sim.energy(p, sim.momentum(B, stiff(p)))[0]
    align = alignment(c.charge*electron_charge(light, w), c.width)
    still = [torch.zeros_like(x) for x in p]
    p0, rest, left = still, 0., 0.
    if c.charge:
        p0, left = settle(sim, Held(c.beta, n=sim.n, law=c.law, align=align, width=c.width, length=sim.n*sim.h))
        sim.B = still
        rest = sim.energy(p0, still)[0]
    sim.B = None
    p = [a+b for a, b in zip(p, p0)]
    Pi = sim.momentum(B, stiff(p))
    radius = np.concatenate([np.sqrt(sum(z*z for z in np.meshgrid(*e, indexing="ij"))).ravel() for e in sim.base.edges()])
    order = np.argsort(radius)
    rows, failed, done = [], None, -1
    checkpoint = Checkpoint(keep, c)
    saved = checkpoint.load()
    if saved:
        p, Pi, rows, done, spent = saved
        began -= spent
        sim.B = None
    for target in sample_steps(c.periods, c.every, c.step):
        if target <= done:
            continue
        try:
            p, Pi = engine.advance(p, Pi, int(target-max(done, 0)))
        except FloatingPointError:
            failed = round(int(target)*c.step, 3)
            break
        done = target
        total, _, peak = sim.energy(p, Pi)
        # Half radius of the light alone: |p - p0|^2 + |v/w|^2, steady over a turn of the field.
        vel = _yee_curl_B(*sim.B, 1/sim.h)
        s = np.cumsum(np.concatenate([((a-b)**2+(v/w)**2).numpy().ravel() for a, b, v in zip(p, p0, vel)])[order])
        rows.append([target*c.step, total-rest, float(radius[order][np.searchsorted(s, s[-1]/2)]), peak])
        if log:
            print("   ", *(round(float(y), 6) for y in rows[-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
        checkpoint.save(p, Pi, rows, done, time.perf_counter()-began)
    checkpoint.clear()
    return dict(config=asdict(c), solver=SOLVER, align=align, light=light, settle=left, failed=failed,
                seconds=time.perf_counter()-began, rows=[[float(f"{y:.9g}") for y in r] for r in rows])


def path(name):
    return fr.CACHE/f"quantum_{name.replace('/', '_')}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--only", nargs="+", help="run names or groups; does not pack")
    args = parser.parse_args()
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    for name, c in cases():
        if args.only and name not in args.only and name.split("/")[0] not in args.only:
            continue
        if args.reuse and finished(path(name), c):
            continue
        print(name, flush=True)
        r = simulate(c, log=False, keep=path(name).with_suffix(".npz"))
        path(name).write_text(json.dumps(r, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        a, z = r["rows"][0], r["rows"][-1]
        print(f"    aligns {r['align']:.4f}  half {a[2]:.3f} -> {z[2]:.3f}, widest {max(x[2] for x in r['rows']):.3f}  "
              f"energy {z[1]/a[1]:.3f}  peak {max(x[3] for x in r['rows']):.2f}  to {z[0]:g}  broke {r['failed']}  {r['seconds']:.0f}s", flush=True)
    if not args.only:
        runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name, _ in cases()}
        OUT.write_text(json.dumps(dict(columns=COLUMNS, runs=runs), separators=(",", ":"), allow_nan=False)+"\n",
                       encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
