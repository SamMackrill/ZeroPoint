"""Transport diagnostics for uncharged Williamson–Fleming vortices."""
from dataclasses import asdict, replace
import json
import math

import numpy as np
import torch

from sim.williamson_fleming.trapped_states import TrapSim, match_initial_energy
from sim.williamson_fleming.vortex_lab import OUT, TARGET, runs

CHECKPOINTS = (80, 160, 320, 640)
COLUMNS = ("t", "core", "total", "em", "rms", "outward", "inward", "ccw", "cw")


def interpolate(field, xyz, h):
    """Trilinear interpolation of cell-centred samples inside a centred cubic volume."""
    pos = xyz / h + (len(field) - 1) / 2
    lo = np.floor(pos).astype(int)
    if lo.min() < 0 or lo.max() + 1 >= len(field):
        raise ValueError("sample outside interpolation volume")
    a = pos - lo
    result = np.zeros((len(xyz), field.shape[-1]))
    for offset in np.ndindex(2, 2, 2):
        weight = np.where(offset, a, 1-a).prod(axis=1)
        result += weight[:, None] * field[tuple((lo + offset).T)]
    return result


def sphere_normals(count=2048):
    i = np.arange(count)
    z = 1 - (2*i+1) / count
    phi = math.pi * (3 - math.sqrt(5)) * i
    r = np.sqrt(1 - z*z)
    return np.column_stack((r*np.cos(phi), r*np.sin(phi), z))


NORMALS = sphere_normals()


def flux_parts(S, h, radius, coords, mask, energy, release):
    """Split signs before summation. Both negative contributions are returned as magnitudes."""
    radial = (interpolate(S, radius * NORMALS, h) * NORMALS).sum(-1)
    area = 4 * math.pi * radius**2 / release
    x, y, _ = coords[mask].T
    sx, sy, _ = S[mask].T
    omega = (x * sy - y * sx) / np.maximum(x*x + y*y, (h/2)**2)
    scale = h**3 / (math.tau * max(energy, 1e-30))
    return (area * radial.clip(min=0).mean(), area * (-radial).clip(min=0).mean(),
            scale * omega.clip(min=0).sum(), scale * (-omega).clip(min=0).sum())


def diagnostics(sim, release, region):
    xyz = sim.R[region, region, region]
    mask = sim.core[region, region, region]
    if sim.c2:
        f = sim.transport_fields(region)
        em = f["em"]
        volume = em + f["osc"] + f["spring"]
        S = f["S_em"] + f["S_pair"]
        box = sim.energy()
    else:
        em, mech = sim.yee_energy_parts()
        total = em + mech
        box = total.sum()*sim.h**3
        volume = total[region, region, region]
        em = em[region, region, region]
        S = sim.centred(region)["S"]
    u = volume[mask]
    energy = u.sum() * sim.h**3
    rms = np.sqrt(np.sum((xyz[mask]**2).sum(1)*u)/u.sum())
    parts = flux_parts(S, sim.h, sim.cfg.core, xyz, mask, energy, release)
    row = (sim.t, energy/release, box/release, em[mask].sum()*sim.h**3/release, rms, *parts)
    if not np.isfinite(row).all():
        raise RuntimeError("Non-finite measurement")
    return row, volume, S


def long_run(cfg, interval=0.5):
    sim = TrapSim(cfg)
    release = match_initial_energy(sim, TARGET)
    extent = math.ceil(cfg.core / sim.h) + 2
    region = slice(cfg.n//2 - extent, cfg.n//2 + extent)
    rows = []
    step = 0
    for i in range(round(cfg.periods / interval)+1):
        # Round each requested time independently, so the checkpoint error never accumulates.
        target = round(i*interval/sim.dt)
        for _ in range(target-step):
            sim.step()
        step = target
        row, _, _ = diagnostics(sim, release, region)
        rows.append([round(float(x), 9) for x in row])
        if i*interval in CHECKPOINTS:
            if abs(sim.energy()/release - row[2]) > 1e-5:
                raise RuntimeError("Energy sum disagrees with solver")
            print(cfg.n, cfg.box, cfg.match_maxwell, i*interval, rows[-1], flush=True)
    return dict(config=asdict(cfg), release=release, dt=sim.dt, interval=interval, rows=rows)


def cases():
    base = replace(next(runs()), periods=640.)
    return {"matched56": base, "plain56": replace(base, match_maxwell=False),
            "matched72": replace(base, n=72), "expanded72": replace(base, n=72, box=4.32),
            "matched88": replace(base, n=88)}


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", nargs="*", help="Subset to run, default all")
    args = parser.parse_args()
    torch.set_num_threads(1)
    for key in args.names or cases():
        result = long_run(cases()[key])
        payload = json.dumps(dict(columns=COLUMNS, **result), allow_nan=False, separators=(",", ":"))
        (OUT / f"transport_{key}.json").write_text(payload+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
