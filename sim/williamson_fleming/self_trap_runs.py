"""Record the trapped-ball experiments in full 3D and pack them for the lab.

    python -m sim.williamson_fleming.self_trap_runs            # everything
    python -m sim.williamson_fleming.self_trap_runs --reuse    # resume finished runs
    python -m sim.williamson_fleming.self_trap_runs --only hold kick

Medium of the collision study (s = 0.5, w0 = 10 pi, zeta = 0.85), one dipole group, no
renewal, drive or friction. Only the launch differs.
"""
from __future__ import annotations

import argparse
import base64
from dataclasses import dataclass, replace
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import self_trap as st
from sim.williamson_fleming.solver_3d import (Sim3DConfig, _edge_p2_components, _edges_to_centres,
                                              _faces_to_centres, _potential_V_1d, run_3d_simulation)

ROOT = Path(__file__).resolve().parent
CACHE = ROOT/"__pycache__"/"self_trap"
OUT = ROOT/"output"/"self_trap.json"
CORE = .35            # radius of the sphere that follows the brightest lump
TILES = 48
COLUMNS = ("t", "total", "core", "x", "y", "z", "spin", "turning", "misfit", "upper", "lower",
           "spin_upper", "spin_lower", "fields")


@dataclass(frozen=True)
class Run:
    kind: str = "ball"       # ball | lump | packets
    x: float = 1.8           # (w/w0)^2 of the launch
    n: int = 64
    length: float = 1.6
    periods: float = 100.
    every: float = 1.
    noise: float = 0.
    seed: int = 1
    pivot: bool = True
    zeta: float = st.ZETA
    step: float = 1.
    amplitude: float = 3.
    packet: str = "both"
    spins: tuple = (1, 1)
    energy: float = .15      # lump only
    film: str = ""           # "" | xy | xz
    absorber: float = .3


def cases():
    for n in (60, 80, 120, 160):
        yield f"hold/{n}", Run(n=n, length=2., film="xy" if n == 120 else "")
    yield "hold/half", Run(n=80, length=2., step=.5)
    yield "hold/wide", Run(n=104, length=2.6)
    yield "hold/nopivot", Run(n=120, length=2., pivot=False, film="xy")
    yield "hold/linear", Run(n=120, length=2., zeta=0., film="xy")
    for x in (1.3, 1.4, 1.5, 1.6, 1.7, 1.75, 1.8, 1.85, 1.9, 1.95):
        yield f"kick/{x}", Run(x=x, n=80, length=2., noise=.1, film="xy" if x in (1.6, 1.9) else "")
    for x in (1.6, 1.7, 1.75, 1.8, 1.9):
        yield f"kick/{x}fine", Run(x=x, n=112, length=2., noise=.1, every=2.)
        yield f"kick/{x}seed2", Run(x=x, n=80, length=2., noise=.1, seed=2, every=2.)
    for x in (1.8, 1.85, 1.9, 1.95):
        yield f"kick/{x}long", Run(x=x, n=80, length=2., noise=.1, periods=400., every=4.)
    yield "kick/1.9longfine", Run(x=1.9, n=112, length=2., noise=.1, periods=400., every=4.)
    for q in (.2, .4, .6, .8, .95, 1.05, 1.1, 1.15, 1.2, 1.25, 1.3, 1.35, 1.4, 1.5, 1.6, 1.8):
        yield f"scan/{q}", Run(kind="lump", x=q*q, n=72, length=2.4, periods=20.)
    base = Run(kind="packets", x=2.1, length=3.2, periods=24., every=.25)
    launches = dict(add=dict(), cancel=dict(spins=(1, -1)), solo=dict(packet="forward"),
                    weak=dict(packet="forward", amplitude=1.))
    for name, change in launches.items():
        for n in (96, 128, 160):
            yield f"meet/{name}{n}", replace(base, n=n, film="xz" if n == 160 else "", **change)


def noisy(state, ball, amount, seed):
    """Add a smooth random dipole displacement and velocity with no symmetry."""
    rng = np.random.default_rng(seed)
    K, phase = rng.normal(size=(12, 3))*12, rng.uniform(0, math.tau, (12, 3, 2))
    def wave(j):
        def at(X, Y, Z):
            envelope = np.exp(-(X*X+Y*Y+Z*Z)/(2*.15**2))/math.sqrt(6)
            return [envelope*sum(np.cos(k[0]*X+k[1]*Y+k[2]*Z+q[a, j]) for k, q in zip(K, phase))
                    for a in range(3)]
        return at
    def launch(edges, faces, vertices):
        out = state(edges, faces, vertices)
        P0 = float(ball.P[0])
        dp = [amount*P0*a for a in edges(wave(0))]
        dv = [amount*P0*ball.w*a for a in edges(wave(1))]
        # Hold E fixed by moving D with the dipoles.
        return {**out, "p": [a+b for a, b in zip(out["p"], dp)], "D": [a+b for a, b in zip(out["D"], dp)],
                "v": [a+b for a, b in zip(out["v"], dv)]}
    return launch


def lump(x, energy, width=.11):
    """A rotating Gaussian of dipoles at any frequency, with its matching fields."""
    w = st.W0*math.sqrt(x)
    r = np.linspace(0, 1.4, 1401)
    def make(P0):
        P = P0*np.exp(-r*r/(2*width**2))
        f = P*st.stiffness(P, w)
        slope = np.gradient(f, r)/np.maximum(r, 1e-9)
        slope[0] = slope[1]
        return st.Ball(x, w, r, f, slope, P)
    lo, hi = 0., 40.
    for _ in range(60):
        mid = .5*(lo+hi)
        b = make(mid)
        lo, hi = (mid, hi) if b.integral(sum(b.density())) < energy else (lo, mid)
    b = make(lo)
    class Lump:
        w, P = b.w, b.P
        @staticmethod
        def at(a):
            return tuple(np.interp(a, r, q, right=0.) for q in (b.f, b.slope, b.P))
    return Lump


def packets(run, width=.2, thick=.15, distance=.5):
    """Circular pulses on the travelling branch above the band. No ball and no pivot supplied."""
    w = st.W0*math.sqrt(run.x)
    a = (w*w-st.W0**2)/st.G
    k = w*math.sqrt(st.SHARE-1/a)
    beams = [(d, s) for d, s in zip((1, -1), run.spins) if run.packet == "both" or d == 1]
    def field(rotate, weight):
        def at(X, Y, Z):
            out = [0*X, 0*X, 0*X]
            for d, s in beams:
                q = run.amplitude*np.exp(-(X*X+Y*Y)/(2*width**2)-(Z+d*distance)**2/(2*thick**2))
                angle = -d*k*(Z+d*distance)
                c, n = q*np.cos(angle), s*q*np.sin(angle)
                g = weight(d)
                if rotate == 0:
                    out[0], out[1] = out[0]+g*c, out[1]+g*n
                elif rotate == 1:   # z cross E
                    out[0], out[1] = out[0]-g*n, out[1]+g*c
                else:               # minus the time derivative of E, divided by w
                    out[0], out[1] = out[0]+g*s*n, out[1]-g*s*c
            return out
        return at
    def launch(edges, faces, vertices):
        E = edges(field(0, lambda d: 1.))
        p = [-e/a for e in E]
        return dict(D=[st.SHARE*e+q for e, q in zip(E, p)], B=faces(field(1, lambda d: d*k/w)),
                    p=p, v=edges(field(2, lambda d: w/a)))
    return launch, math.tau/k


def tiles(cells, n):
    """Area-weighted projection from n cells to TILES tiles."""
    edge = np.linspace(0, n, TILES+1)
    W = np.maximum(0, np.minimum(edge[1:, None], np.arange(1, n+1))-np.maximum(edge[:-1, None], np.arange(n)))
    return W@cells@W.T


def simulate(run: Run):
    cfg = Sim3DConfig(experiment="supplied", n=run.n, box_length=run.length, absorber_width=run.absorber,
                      share=st.SHARE, omega0=st.W0, zeta=run.zeta, groups=1, periods=run.periods, n_snapshots=6)
    h = run.length/run.n
    c = -run.length/2+(np.arange(run.n)+.5)*h
    X, Y, Z = np.meshgrid(c, c, c, indexing="ij", sparse=True)
    extra = {}
    if run.kind == "packets":
        state, extra["wavelength"] = packets(run)
    else:
        b = st.ball(run.x) if run.kind == "ball" else lump(run.x, run.energy)
        state = st.launch(b)
        if run.noise:
            state = noisy(state, b, run.noise, run.seed)
    rows, films = [], []
    def read(t, y):
        p = _edges_to_centres(*(a[0] for a in y.p)).numpy()
        v = _edges_to_centres(*(a[0] for a in y.v)).numpy()
        # Share the native squares among cells. Squaring averaged fields would lose energy.
        fields = (st.SHARE/2*_edges_to_centres(*(a*a for a in y.E)).sum(-1)
                  + .5*_faces_to_centres(*(a*a for a in y.B)).sum(-1)).numpy()
        if y.Pi is not None:
            fields = fields+.5*_vertices_to_centres(y.Pi.numpy()**2)
        q = _edge_p2_components(*(a[0] for a in y.p))
        u = fields+_edges_to_centres(*(a[0]**2/(2*st.G)+_potential_V_1d(s, st.W0, st.G, run.zeta, st.PS)/3
                                       for a, s in zip(y.v, q))).sum(-1).numpy()
        w = u*u
        W = w.sum()
        m = [float((w*a).sum()/W) for a in (X, Y, Z)]
        core = (X-m[0])**2+(Y-m[1])**2+(Z-m[2])**2 < CORE**2
        spin = (p[..., 0]*v[..., 1]-p[..., 1]*v[..., 0])/st.G
        # A pure rotation has v = Omega z x p. The rest is misfit.
        turn = np.stack([-p[..., 1], p[..., 0], 0*p[..., 0]], -1)[core]
        rate = float((v[core]*turn).sum()/max((turn*turn).sum(), 1e-30))
        misfit = float(np.sqrt(((v[core]-rate*turn)**2).sum()/max((v[core]**2).sum(), 1e-30)))
        up = Z[0, 0] > 0
        dV = h**3
        rows.append([t, u.sum()*dV, u[core].sum()*dV, *m, spin[core].sum()*dV, rate/math.tau, misfit,
                     u[:, :, up].sum()*dV, u[:, :, ~up].sum()*dV, spin[:, :, up].sum()*dV,
                     spin[:, :, ~up].sum()*dV, fields.sum()*dV])
        if run.film:
            axis = 2 if run.film == "xy" else 1
            films.append((tiles(u.sum(axis)*dV, run.n), tiles(spin.sum(axis)*dV, run.n)))
    times = np.arange(round(run.periods/run.every)+1)*run.every
    r = run_3d_simulation(cfg, on_yee=read, sample_times=times, native_only=True, material_pivot=run.pivot,
                          initial_state=state, step_scale=run.step)
    if not r["delta_U"] < .002:
        raise ValueError(f"Energy audit failed: {r['delta_U']}")
    out = dict(config=run.__dict__, U0=r["U0"], error=r["delta_U"], absorbed=r["U_absorbed_ratio"], dt=r["dt"],
               seconds=r["elapsed_s"], rows=np.round(rows, 8).tolist(), **extra)
    if films:
        energy, spin = (np.array(q) for q in zip(*films))
        top, tilt = energy.max(), abs(spin).max()
        out["film"] = dict(tiles=TILES, plane=run.film, top=float(top), tilt=float(tilt),
                           energy=_code(np.sqrt(energy/top)*255), spin=_code(np.sign(spin)*np.sqrt(abs(spin)/tilt)*127+128))
    return out


def _vertices_to_centres(a):
    for axis in range(3):
        a = .5*(a+np.roll(a, -1, axis))
    return a


def _code(a):
    return base64.b64encode(np.rint(a).astype(np.uint8).tobytes()).decode("ascii")


def family():
    """Exact profiles for the interactive view."""
    r = np.linspace(0, .6, 121)
    out = []
    for x in np.round(np.concatenate([np.arange(1.25, 1.96, .05), [1.96, 1.97, 1.975, 1.98]]), 3):
        b = st.ball(float(x))
        f, slope, P = b.at(r)
        out.append(dict(**{k: float(q) for k, q in b.summary().items()}, f_r=np.round(f, 6).tolist(),
                        slope_r=np.round(slope, 5).tolist(), P_r=np.round(P, 6).tolist()))
    return dict(r=r.tolist(), step=float(r[1]), balls=out)


def pack():
    runs = {name: json.loads((CACHE/f"{name.replace('/', '_')}.json").read_text(encoding="utf-8")) for name, _ in cases()}
    medium = dict(share=st.SHARE, w0=st.W0, zeta=st.ZETA, Ps=st.PS, g=st.G, floor=math.sqrt(st.FLOOR),
                  edges=st.EDGES, core=CORE)
    OUT.write_text(json.dumps(dict(medium=medium, columns=COLUMNS, family=family(), runs=runs),
                              separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true", help="keep finished runs with the same settings")
    parser.add_argument("--only", nargs="+", help="run names or prefixes; does not pack")
    parser.add_argument("--pack", action="store_true", help="only rebuild the archive")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    if not args.pack:
        for name, run in cases():
            if args.only and not any(name.startswith(q) for q in args.only):
                continue
            path = CACHE/f"{name.replace('/', '_')}.json"
            if args.reuse and path.exists():
                old = json.loads(path.read_text(encoding="utf-8"))
                if old["config"] == json.loads(json.dumps(run.__dict__)):
                    continue
            r = simulate(run)
            path.write_text(json.dumps(r, separators=(",", ":"), allow_nan=False), encoding="utf-8")
            a, z = r["rows"][0], r["rows"][-1]
            print(f"{name:18s} U0 {r['U0']:.5f} total {z[1]/r['U0']:.4f} core {z[2]/r['U0']:.4f} f {z[7]:.4f} "
                  f"misfit {z[8]:.3f} halves {z[9]:.4f} {z[10]:.4f} spins {z[11]:+.5f} {z[12]:+.5f} "
                  f"audit {r['error']:.0e} {r['seconds']:.0f}s", flush=True)
    if not args.only:
        pack()


if __name__ == "__main__":
    main()
