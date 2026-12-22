"""Record free rings of trapped light, and light round a charge, in full 3D.

    python -m sim.williamson_fleming.ring_runs            # everything
    python -m sim.williamson_fleming.ring_runs --reuse    # resume finished runs
    python -m sim.williamson_fleming.ring_runs --only charge/push
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import ring_trap as rt, self_trap as st, shell_runs
from sim.williamson_fleming.self_trap_runs import TILES, _code, _vertices_to_centres, noisy, tiles
from sim.williamson_fleming.solver_3d import (Sim3DConfig, _edge_p2_components, _edges_to_centres,
                                              _faces_to_centres, _potential_V_1d, run_3d_simulation)

CACHE = Path(__file__).resolve().parent/"__pycache__"/"ring_trap"
OUT = Path(__file__).resolve().parent/"output"/"ring_trap.json"
RING_COLUMNS = ("t", "total", "spin", "twist", "lumps1", "lumps2", "lumps3", "lumps4", "peak")


@dataclass(frozen=True)
class RingRun:
    x: float = 1.8
    m: int = 1
    handed: int = 1
    n: int = 80
    length: float = 2.
    periods: float = 40.
    every: float = 1.
    noise: float = .1
    seed: int = 1
    pivot: bool = True
    film: bool = False


def cases():
    yield "free/clean", RingRun(noise=0., periods=60., film=True)
    yield "free/cleanfine", RingRun(noise=0., periods=60., n=112)
    for x in (1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.95):
        yield f"free/{x}", RingRun(x=x, film=x == 1.6)
    for x in (1.6, 1.9):
        yield f"free/{x}fine", RingRun(x=x, n=112)
        yield f"free/{x}two", RingRun(x=x, m=2)
    yield "free/1.6other", RingRun(x=1.6, handed=-1)
    for name, run in shell_runs.cases():
        yield f"charge/{name}", run


def simulate_ring(run: RingRun):
    cfg = Sim3DConfig(experiment="supplied", n=run.n, box_length=run.length, absorber_width=.3, share=st.SHARE,
                      omega0=st.W0, zeta=st.ZETA, groups=1, periods=run.periods, n_snapshots=6)
    r = rt.ring(run.x, run.m)
    state = rt.launch(r, handed=run.handed)
    if run.noise:
        class Peak:
            w, P = r.w, [r.P.max()]
        state = noisy(state, Peak, run.noise, run.seed)
    h = run.length/run.n
    c = -run.length/2+(np.arange(run.n)+.5)*h
    X, Y, _ = np.meshgrid(c, c, c, indexing="ij", sparse=True)
    phi = np.arctan2(Y, X)
    waves = [np.exp(1j*k*phi) for k in range(1, 5)]
    twist = np.exp(-1j*run.handed*run.m*phi)
    rho = np.hypot(X, Y)[..., 0]
    bins = np.minimum((rho/h).astype(int), run.n//2)
    count = np.maximum(np.bincount(bins.ravel()), 1)
    rows, films = [], []
    def read(t, y):
        p = _edges_to_centres(*(a[0] for a in y.p)).numpy()
        v = _edges_to_centres(*(a[0] for a in y.v)).numpy()
        q = _edge_p2_components(*(a[0] for a in y.p))
        u = (_edges_to_centres(*(st.SHARE/2*e*e+a[0]**2/(2*st.G)+_potential_V_1d(s, st.W0, st.G, st.ZETA, st.PS)/3
                                 for e, a, s in zip(y.E, y.v, q))).sum(-1)
             + .5*_faces_to_centres(*(a*a for a in y.B)).sum(-1)).numpy()
        if y.Pi is not None:
            u = u+.5*_vertices_to_centres(y.Pi.numpy()**2)
        spin = (p[..., 0]*v[..., 1]-p[..., 1]*v[..., 0])/st.G
        # Share of the in-plane dipoles that still carries the launched twist at each radius and height.
        z = (p[..., 0]+1j*p[..., 1])*twist
        amp = np.stack([np.bincount(bins.ravel(), weights=part.ravel())/count for k in range(run.n)
                        for part in (z[:, :, k].real, z[:, :, k].imag)])
        kept = float(((amp**2)*count).sum()/max((abs(z)**2).sum(), 1e-30))
        total = u.sum()
        rows.append([t, total*h**3, spin.sum()*h**3, kept, *(float(abs((u*w).sum())/total) for w in waves), float(u.max())])
        if run.film:
            films.append(tiles(u.sum(2)*h**3, run.n))
    out = run_3d_simulation(cfg, on_yee=read, sample_times=np.arange(round(run.periods/run.every)+1)*run.every,
                            native_only=True, material_pivot=run.pivot, initial_state=state)
    if not out["delta_U"] < .002:
        raise ValueError(f"Energy audit failed: {out['delta_U']}")
    result = dict(config=run.__dict__, U0=out["U0"], error=out["delta_U"], seconds=out["elapsed_s"],
                  rows=np.round(rows, 8).tolist())
    if films:
        energy = np.array(films)
        result["film"] = dict(tiles=TILES, top=float(energy.max()), energy=_code(np.sqrt(energy/energy.max())*255))
    return result


def pack():
    runs = {name: json.loads((CACHE/f"{name.replace('/', '_')}.json").read_text(encoding="utf-8")) for name, _ in cases()}
    rings = [rt.ring(x, m).summary() for m in (1, 2) for x in (1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.95)]
    shells = []
    for l in (1, 2):
        a = rt.shell(.3, l)
        keep = slice(0, 1200, 10)    # to 0.6
        shells.append(dict(a.summary(), **rt.circulation(a, l, 140), r=np.round(a.r[keep], 5).tolist(),
                           f_r=np.round(a.f[keep], 5).tolist(), p0=np.round(a.p0[keep], 5).tolist()))
    OUT.write_text(json.dumps(dict(shells=shells, ring_columns=RING_COLUMNS, shell_columns=shell_runs.SHELL_COLUMNS, rings=rings,
                                   limit=rt.smallest_charges(), runs=runs), separators=(",", ":"), allow_nan=False)+"\n",
                   encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true", help="keep finished runs with the same settings")
    parser.add_argument("--only", nargs="+", help="run names or prefixes; does not pack")
    parser.add_argument("--pack", action="store_true", help="only rebuild the archive")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    for name, run in cases():
        if args.pack or (args.only and not any(name.startswith(q) for q in args.only)):
            continue
        path = CACHE/f"{name.replace('/', '_')}.json"
        if args.reuse and path.exists():
            if json.loads(path.read_text(encoding="utf-8"))["config"] == json.loads(json.dumps(run.__dict__)):
                continue
        r = simulate_ring(run) if isinstance(run, RingRun) else shell_runs.simulate_shell(run)
        path.write_text(json.dumps(r, separators=(",", ":"), allow_nan=False), encoding="utf-8")
        a, z = r["rows"][0], r["rows"][-1]
        tail = (f"twist {z[3]:.3f} lumps {z[4]:.2f} {z[5]:.2f} {z[6]:.2f}" if isinstance(run, RingRun)
                else f"wave {z[2]:.4f} onward {z[3]:.4f} rest {z[4]:.3f}")
        print(f"{name:22s} energy {z[1]/a[1]:.5f} {tail} {r['seconds']:.0f}s", flush=True)
    if not args.only:
        pack()


if __name__ == "__main__":
    main()
