"""Can light that holds itself be set moving, as a particle can?

    python -m sim.williamson_fleming.moving_light [--reuse] [--only ...]

First the resting patch of free_light_runs.py is given momentum in one of two ways, then followed. A particle of
energy U and momentum P moves at v = P c^2/U. The control is an ordinary pulse of long waves in the same aether.

Then travel() searches for light that keeps its shape at a chosen speed, and that is launched and followed too.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import free_light as fl, free_light_runs as fr, full_aether as fa
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, sample_steps
from sim.williamson_fleming.torque_check import SOLVER, Checkpoint, Heavy, finished

OUT = fr.ROOT/"output"/"moving_light.json"
COLUMNS = ("t", "energy", "x", "momentum", "half", "peak")


@dataclass(frozen=True)
class Move:
    kick: float = 0.        # q: the state times exp(i q x), which adds momentum q per unit of action
    speed: float = 0.       # launch the state as if already moving at this speed
    found: bool = False     # start from the state travel() finds for that speed, not from the resting patch
    above: float = .0015    # how far its frequency lies above that of any weak wave seen at that speed
    axis: int = 0           # 0 across the light's spin, 2 along it
    law: str = "barrier"
    scale: float = 1.
    beta: float = 0.        # growth of the resistance to turning over that to lining up
    room: int = 18
    patch: str = "coarse/hold"
    pulse: float = 0.       # control: a weak pulse of plane waves with this wavenumber instead of the patch
    periods: float = 60.
    every: float = 1.
    step: float = .015


def cases():
    for q in (0., .5, 1., 2., 4.):
        yield f"kick/{q:g}", Move(q)
    for q in (1., 2.):
        yield f"kick/{q:g}along", Move(q, axis=2)
    yield "kick/1fine", Move(1., patch="room/hold", room=24)
    yield "kick/1step", Move(1., step=.0075)
    yield "kick/1share", Move(1., law="share", scale=3**.5)
    yield "kick/1strong", Move(1., scale=1.1)
    yield "kick/1long", Move(1., periods=200., every=5.)
    for v in (.05, .1):
        yield f"speed/{v:g}", Move(speed=v)
    # Light made to move.
    long = dict(found=True, periods=200., every=2.)
    for v in (.01, .02, .03, .05):
        yield f"found/{v:g}", Move(speed=v, **long)
    yield "found/0.05fine", Move(speed=.05, patch="room/hold", room=24, **long)
    yield "found/0.05step", Move(speed=.05, step=.0075, **long)
    yield "found/0.05weak", Move(speed=.05, scale=.95, **long)
    yield "found/0.05tight", Move(speed=.05, above=.005, **long)
    # Turning gets harder as fast as lining up does. The light needs twice the strength, as in torque_check.py.
    yield "both/1", Move(1., beta=1., scale=2.)
    yield "both/0.05", Move(speed=.05, beta=1., scale=2., **long)
    for k in (3., 6., 12.):
        yield f"pulse/{k:g}", Move(pulse=k, periods=2., every=.1)


def symbols(sim, axis, speed):
    """k^2, the wavenumber along the motion, W^2 M/(w0^2 k^2) as a function of w, and the ceiling in w.

    In p = Re P(x - v t) exp(-i w t) each wave k turns at W = w + v k. It can't leak away if W lies above the
    frequency of the weak wave with that k."""
    n, h = sim.run.n, sim.h
    f = torch.fft.fftfreq(n, dtype=torch.float64)
    a = (2*torch.sin(math.pi*f)/h)**2
    k2 = a[:, None, None]+a[None, :, None]+a[None, None, :]
    k2[0, 0, 0] = 1e-9
    shape = [1, 1, 1]
    shape[axis] = n
    along = (math.tau*f/h).reshape(shape)      # a true shift: the grid's own slope would let the waves drift apart
    weight = (fa.W0**2+k2+(sim.reach*k2)**2)/(fa.W0**2*k2)
    ahead = weight**-.5-speed*along
    if k2.flatten()[ahead.argmax()] > 30**2:
        raise ValueError("Too fast for this grid: its shortest waves outrun the light")
    return k2, along, weight, float(ahead.max())


def travel(sim, P, speed, axis=0, above=.0015, rounds=400, tolerance=2e-6):
    """Light that keeps its shape at this speed, by Petviashvili's iteration from P. Returns (P, w, change).

    With G the first harmonic of F p, the state obeys (W^2 M/(w0^2 k^2) - 1) P = G - P."""
    _, along, weight, top = symbols(sim, axis, speed)
    w = top*(1+above)
    L = (w+speed*along)**2*weight-1
    one = sim.k2.clone()
    one[0, 0, 0] = 1
    dot = lambda a, b: sum(float((x.conj()*y).sum().real) for x, y in zip(a, b))
    change = math.inf
    for _ in range(rounds):
        G = fl.force(sim, P)[0]
        parts = []
        for part in (lambda x: x.real, lambda x: x.imag):       # keep the part with no divergence
            curl = _yee_curl_E(*(part(g-p).contiguous() for g, p in zip(G, P)), 1/sim.h)
            parts.append(_yee_curl_B(*sim._inverse(list(curl), one), 1/sim.h))
        N = [torch.complex(a, b) for a, b in zip(*parts)]
        size = dot(P, [torch.fft.ifftn(torch.fft.fftn(p)*L) for p in P])/dot(P, N)
        Q = [size**1.5*torch.fft.ifftn(torch.fft.fftn(x)/L) for x in N]
        change = fl.norm([a-b for a, b in zip(Q, P)])/fl.norm(Q)
        P = Q
        if change < tolerance:
            break
    return P, w, change


def found(c: Move):
    """The travelling state for this speed, reached from the resting patch through slower ones, and kept on disk."""
    q = dict(fr.cases())[c.patch]
    key = fr.CACHE/(f"travel{SOLVER}b{fr.SEARCH}_{q.law}_{q.peak}_{q.n}_{q.length:.3f}_{q.hold}_{q.rounds}"
                    f"_{c.law}_{c.axis}_{c.speed:g}_{c.above:g}.pt")
    if not key.exists():
        P = fr.state(q)[0]
        sim = fa.Aether(fa.Run(n=q.n, length=q.length, bare=True, law=c.law))
        for v in [v for v in (.002, .005, .01, .02, .03) if v < c.speed]+[c.speed]:
            P, w, change = travel(sim, P, v, c.axis)
        if c.above != .0015:
            P, w, change = travel(sim, P, c.speed, c.axis, c.above)
        if not change < 1e-5:
            raise ArithmeticError("The search did not settle")
        fr.CACHE.mkdir(parents=True, exist_ok=True)
        torch.save((P, w), key)
    return torch.load(key)


def launch(c: Move):
    q = dict(fr.cases())[c.patch]
    n, length = q.n+2*c.room, q.length*(1+2*c.room/q.n)
    sim = Heavy(n, length, c.beta, dt=c.step, law=c.law)
    edges = [np.meshgrid(*e, indexing="ij") for e in sim.base.edges()]
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    if c.pulse:         # circular waves along x, starting at x = -1
        P = [torch.from_numpy(.01*s*np.exp(-((e[0]+1)**2+e[1]**2+e[2]**2)/(2*.5**2)+1j*c.pulse*e[0])) for s, e in zip((0, 1, 1j), edges)]
        w = fa.W0*c.pulse/math.sqrt(fa.W0**2+c.pulse**2+(sim.a*c.pulse**2)**2)
    else:
        if c.found:
            P, w = found(c)
        else:
            P, history = fr.state(q)
            w = math.tau*history[-1][2]
        x = -q.length/2+np.arange(q.n)*q.length/q.n
        u = np.clip((q.length/2-abs(x))/.5, 0, 1)
        fade = torch.from_numpy(u*u*(3-2*u))
        P = [torch.nn.functional.pad(c.scale*y*fade[:, None, None]*fade[None, :, None]*fade[None, None, :], (c.room,)*6) for y in P]
        P = [y*torch.from_numpy(np.exp(1j*c.kick*e[c.axis])) for y, e in zip(P, edges)]
    inverse_curl = lambda v: list(sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))
    p = list(_yee_curl_B(*inverse_curl([y.real.contiguous() for y in P]), 1/sim.h))
    # p = Re P(x - v t) exp(-i w t)
    v = [w*y.imag.contiguous()-c.speed*slope(y.real, c.axis, sim.h) for y in P]
    return sim, p, inverse_curl(v), w, edges, k2


def slope(x, axis, h):
    """dx along an axis, exact for every wave the grid holds except the shortest, which has none."""
    n = x.shape[axis]
    k = math.tau*torch.fft.rfftfreq(n, h, dtype=torch.float64)
    if n % 2 == 0:
        k[-1] = 0
    shape = [1, 1, 1]
    shape[axis] = len(k)
    return torch.fft.irfft(1j*k.reshape(shape)*torch.fft.rfft(x, dim=axis), n, dim=axis)


def momentum(sim, p, Pi, k2, axis):
    """-sum(pi dp/dx), with pi the momentum conjugate to p: curl pi = Pi."""
    pi = sim.base._inverse(list(_yee_curl_B(*Pi, 1/sim.h)), k2)
    return -sum(float((a*slope(b, axis, sim.h)).sum()) for a, b in zip(pi, p))*sim.h**3


def simulate(c: Move, log=True, keep=None):
    began = time.perf_counter()
    sim, p, B, w, edges, k2 = launch(c)
    engine = HeavyGPU(sim) if gpu_available("float64") else sim
    Pi = sim.momentum(B, fa.stiffness(sim.q(p), sim.law)**sim.beta)
    along = [torch.from_numpy(e[c.axis]) for e in edges]
    rows, failed, done, gone = [], None, -1, 0      # gone: cells the grid has been shifted to follow the light
    checkpoint = Checkpoint(keep, c)
    saved = checkpoint.load()
    if saved:
        p, Pi, rows, done, spent = saved
        began -= spent
        sim.B, gone = None, round(rows[-1][2]/sim.h)
    engine.load(p, Pi)
    for target in sample_steps(c.periods, c.every, c.step):
        if target <= done:
            continue
        try:
            engine.go(int(target-max(done, 0)))
            p, Pi = engine.state()
        except FloatingPointError:
            failed = round(int(target)*c.step, 3)
            break
        done = target
        total, _, peak = sim.energy(p, Pi, engine.solved())
        d = [a*a+(b/w)**2 for a, b in zip(p, _yee_curl_B(*sim.B, 1/sim.h))]
        # Weigh position by the square of the density, so thin light thrown off counts for little.
        x = sum(float((y*y*z).sum()) for y, z in zip(d, along))/sum(float((y*y).sum()) for y in d)
        away = np.concatenate([np.sqrt(sum((z-x*(i == c.axis))**2 for i, z in enumerate(e))).ravel() for e in edges])
        order = np.argsort(away)
        s = np.cumsum(np.concatenate([y.numpy().ravel() for y in d])[order])
        rows.append([target*c.step, total, x+gone*sim.h, momentum(sim, p, Pi, k2, c.axis), float(away[order][np.searchsorted(s, s[-1]/2)]), peak])
        if log:
            print("   ", *(f"{float(y):.6g}" for y in rows[-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
        cells = round(rows[-1][2]/sim.h)-gone
        if cells:       # the box follows the light, so it never meets the absorbing edge
            engine.roll(cells, c.axis)
            p, Pi = engine.state()
            gone += cells
        checkpoint.save(p, Pi, rows, done, time.perf_counter()-began)
    checkpoint.clear()
    return dict(config=asdict(c), solver=SOLVER, failed=failed, seconds=time.perf_counter()-began,
                rows=[[float(f"{y:.9g}") for y in r] for r in rows])


def speeds(r, until=20.):
    """(speed a particle of this energy and momentum would have, speed measured), over the first part of a run."""
    a = np.array(r["rows"])
    a = a[a[:, 0] <= until]
    return a[0, 3]/a[0, 1], float(np.polyfit(a[:, 0], a[:, 2], 1)[0])


def path(name):
    return fr.CACHE/f"moving_{name.replace('/', '_')}.json"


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
        r = simulate(c, log=False, keep=path(name).with_suffix(".npz"))
        fr.save(path(name), r)
        a, z = r["rows"][0], r["rows"][-1]
        print(f"{name:14s} particle {speeds(r)[0]:.4f}  measured {speeds(r)[1]:+.4f}  x {a[2]:+.3f} -> {z[2]:+.3f}  half {a[4]:.2f} -> {z[4]:.2f}  "
              f"energy {z[1]/a[1]:.3f}  momentum {z[3]/a[3] if abs(a[3]) > 1e-8 else 0:.2f}  broke {r['failed']}  {r['seconds']:.0f}s", flush=True)
    if not args.only:
        runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name, _ in cases()}
        fr.save(OUT, dict(columns=COLUMNS, runs=runs))


if __name__ == "__main__":
    main()
