"""Williamson's scalar pivot in a two-packet collision.

The first comparison uses D4(F+Pi)=0 in vacuum. The optional material
experiment keeps the existing dipoles and uses the same skew-adjoint pair
of spatial derivatives between D and Pi. No conversion or trapping term
is fitted to the collision. See pivot.md for equations and limitations.
"""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, dataclass, replace
import gzip
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import collisions as c
from sim.williamson_fleming.solver_3d import (
    Sim3DConfig, YeeSample, _edges_to_centres, _faces_to_centres, _yee_div_E, run_3d_simulation,
)

OUT = c.OUT.with_name("pivot.json")
CACHE = c.CACHE.parent / "pivot"
# One measurement cube, clock and launch for all mesh and wall comparisons.
TIMES = np.arange(97)/48
COLUMNS = ("t", "region", "em", "dipoles", "pivot", "positive", "negative",
           "solo", "difference", "pivot_box", "longitudinal", "alignment", "tilt_deg",
           "pi_x", "rho_x", "pi_z", "rho_z")
PLANES = ("xz", "xy")
LAYERS = ("energy", "pivot", "difference", "divergence", "solo")
ARROWS = ("exb_u", "exb_v", "pe_u", "pe_v")


@dataclass(frozen=True)
class Trial:
    medium: str
    n: int = 64
    length: float = 4.32
    damping: float = 0.
    supplied: bool = False
    step_scale: float = 1.
    movie: bool = False

    def config(self, same: bool, packet="both") -> Sim3DConfig:
        return replace(c.MEDIA[self.medium], n=self.n, box_length=self.length,
                       absorber_width=self.damping, b17_pivot=self.medium == "vacuum",
                       n_snapshots=6, periods=2., same_helicity=same, packet=packet, dtype="float64")


def cases():
    yield "vacuum", Trial("vacuum", movie=True)
    yield "seed", Trial("vacuum", supplied=True, movie=True)
    yield "absorber", Trial("vacuum", damping=.81, movie=True)
    for medium in ("linear", "weak", "soft"):
        yield medium, Trial(medium, movie=True)
    # Refine the grid and clock independently. Move the walls at fixed h.
    for n in (48, 80, 96, 128, 160, 192):
        yield f"soft{n}", Trial("soft", n=n)
    yield "half", Trial("soft", step_scale=.5)
    yield "wide", Trial("soft", n=96, length=6.48)
    yield "open", Trial("soft", damping=.81, movie=True)


def supplied_scalar(cfg: Sim3DConfig):
    """A known nonzero control. Give each packet its own signed Gaussian."""
    x = (np.arange(cfg.n)-cfg.n//2)*cfg.box_length/cfg.n
    transverse = np.exp(-.5*(x[:, None]**2+x[None, :]**2)/cfg.pulse_width**2)
    def pulse(sign):
        return sign*np.exp(-.5*((x+sign*cfg.packet_distance)/(.55*cfg.pulse_width))**2)
    z = np.zeros_like(x)
    if cfg.packet != "backward":
        z += pulse(1)
    if cfg.packet != "forward":
        z += pulse(-1)
    return .5*cfg.amplitude*transverse[:, :, None]*z


def evolve(cfg, times, read, *, supplied=False, enabled=True, step_scale=1.):
    """Use the same initial packets and native field samples for all controls."""
    result = run_3d_simulation(cfg, on_yee=read, sample_times=times, step_scale=step_scale,
                               initial_pivot=supplied_scalar(cfg) if supplied else None,
                               material_pivot=enabled and not cfg.b17_pivot, native_only=True)
    if not np.isfinite(result["delta_U"]) or result["delta_U"] > .001:
        raise ValueError(f"Energy audit failed: {result['delta_U']}")
    return dict(U0=result["U0"], dt=result["dt"], error=result["delta_U"],
                end=result["U_end_ratio"], absorbed=result["U_absorbed_ratio"])


def vertex_cube(y: YeeSample, sl):
    v = slice(sl.start, sl.stop+1)
    return y.Pi[v, v, v].numpy()


def cells(a):
    """Average vertex data to adjacent cells without wrapping across the crop."""
    for axis in range(3):
        b = np.moveaxis(a, axis, 0)
        a = np.moveaxis(.5*(b[1:]+b[:-1]), 0, axis)
    return a


def local_fields(y: YeeSample, sl):
    """Co-centred fields and vertex divergence using the native Yee operators."""
    halo = slice(sl.start-1, sl.stop+2)
    E, B = [[a[halo, halo, halo] for a in component] for component in (y.E, y.B)]
    def centre(v):
        return v[1:-2, 1:-2, 1:-2].numpy()
    return (centre(_edges_to_centres(*E)), centre(_faces_to_centres(*B)),
            _yee_div_E(*E, 1.)[1:-1, 1:-1, 1:-1].numpy())


def longitudinal_energy(fields, h):
    """Energy of E_parallel in a periodic vacuum via the exact Yee symbol."""
    div = _yee_div_E(*fields.E, 1/h)
    n = len(div)
    k2 = (2*torch.sin(torch.pi*torch.fft.fftfreq(n, dtype=div.dtype))/h)**2
    lap = k2[:, None, None]+k2[None, :, None]+k2[None, None, :]
    lap[0, 0, 0] = torch.inf
    spectrum = torch.fft.fftn(div, norm="ortho")
    return .5*h**3*float((spectrum.abs().square()/lap).sum())


def solo(cfg, trial):
    sl = c.region(cfg)
    fields = []
    def read(t, y):
        fields.append((t, vertex_cube(y, sl).copy()))
    audit = evolve(cfg, TIMES, read, supplied=trial.supplied, step_scale=trial.step_scale)
    return fields, audit


def plane(a, name):
    """Horizontal z (side) or x (end), positive vertical x or y upwards."""
    mid = len(a)//2
    b = np.moveaxis(a, 1 if name == "xz" else 2, 0)
    q = b[mid] if len(a) % 2 else .5*(b[mid-1]+b[mid])
    if name == "xy":
        q = np.swapaxes(q, 0, 1)
    return q[::-1]


def frames(u, pi, difference, rho, pi_sum, cross, extra):
    """Signed slices, plus area-averaged currents on an 8 by 8 arrow grid."""
    layers, arrows = [], []
    maps = (u, cells(pi), cells(difference), cells(rho), cells(pi_sum))
    for name in PLANES:
        layers.append([plane(a, name) for a in maps])
        axes = [2, 0] if name == "xz" else [0, 1]
        pair = np.concatenate([plane(a, name)[..., axes] for a in (cross, extra)], axis=-1)
        arrows.append(pair.reshape(8, 4, 8, 4, 4).mean(axis=(1, 3)))
    return np.array(layers), np.array(arrows)


def pack_frames(images, vectors):
    """One scale per physical quantity for both projections and all times."""
    images = np.asarray(images)
    vectors = np.asarray(vectors)
    scale = np.maximum(np.abs(images).max(axis=(0, 1, 3, 4)), 1.e-10)
    # A linear residual and a zero pivot should stay black at roundoff.
    scale[2] = max(scale[1], scale[2])
    rate = max(1.e-12, abs(vectors).max())
    def encode(q):
        raw = np.rint(np.sign(q)*np.sqrt(abs(q))*127).astype(np.int8).tobytes()
        return base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode("ascii")
    return dict(scale=scale.tolist(), rate=rate, layers=encode(images/scale[None, None, :, None, None]),
                arrows=encode(vectors/rate))


def collision(trial, same, forward, backward):
    cfg = trial.config(same)
    h = cfg.box_length/cfg.n
    dv = h**3
    sl = c.region(cfg)
    (a, audit_a), (b, audit_b) = forward, backward
    images, vectors, rows = [], [], []
    vacuum = cfg.b17_pivot and not cfg.absorber_width

    def integrate(v):
        return v.sum(dtype=np.float64)*dv

    def read(t, fields):
        i = len(rows)
        if a[i][0] != t or b[i][0] != t:
            raise ValueError("The two solo clocks must match the joint run")
        pi = vertex_cube(fields, sl)
        pi_sum = a[i][1]+b[i][1]
        delta = pi-pi_sum
        em, dip = c.energy_maps(cfg, fields, sl)
        up = .5*cells(pi*pi)
        E, B, div = local_fields(fields, sl)
        rho = div/h
        pic, rhoc = cells(pi), cells(rho)
        cross, extra = np.cross(E, B), pic[..., None]*E
        # Angle of the full current relative to E x B at this same instant.
        # These contributions are orthogonal. A stationary point gets zero weight.
        normal, parallel = [np.linalg.norm(v, axis=3) for v in (cross, extra)]
        current = np.hypot(normal, parallel)
        tilt = math.degrees(integrate(current*np.arctan2(parallel, normal))/max(integrate(current), 1.e-30))
        energy = em+dip+up
        pos = .5*integrate(cells(np.maximum(pi, 0.)**2))
        row = [t, integrate(energy), integrate(em), integrate(dip), integrate(up), pos, integrate(up)-pos,
               .5*integrate(cells(pi_sum**2)), .5*integrate(cells(delta**2)),
               .5*dv*float(fields.Pi.square().sum()), longitudinal_energy(fields, h) if vacuum else 0.,
               math.sqrt(cfg.share)*integrate(E*B), tilt]
        for axis in (0, 2):
            for v in (pic, rhoc):
                row.append(integrate(np.moveaxis(v, axis, 0)[len(v)//2:]))
        rows.append(row)
        if trial.movie:
            layer, arrows = frames(energy, pi, delta, rho, pi_sum, cross, extra)
            images.append(layer)
            vectors.append(arrows)

    audit = evolve(cfg, TIMES, read, supplied=trial.supplied, step_scale=trial.step_scale)
    table = np.asarray(rows)
    if table.shape != (len(TIMES), len(COLUMNS)) or not np.isfinite(table).all():
        raise ValueError("Invalid pivot measurements")
    table[:, 1:12] /= audit["U0"]
    table[:, 13:] /= math.sqrt(audit["U0"])
    output = table.tolist()
    if not vacuum:
        for row in output:
            row[COLUMNS.index("longitudinal")] = None
    data = dict(config=asdict(cfg), trial=asdict(trial), audit=audit,
                solo=[audit_a, audit_b], rows=output)
    if trial.movie:
        data["movie"] = pack_frames(images, vectors)
    return data


def compatible(data, trial, same):
    return (data["trial"] == asdict(trial) and data["config"] == asdict(trial.config(same))
            and len(data["rows"]) == len(TIMES) and ("movie" in data) == trial.movie
            and (not trial.movie or len(data["movie"]["scale"]) == len(LAYERS)))


def record(only, reuse):
    CACHE.mkdir(exist_ok=True, parents=True)
    for name, trial in cases():
        if only and name not in only:
            continue
        forward = None
        for same in (True, False):
            key = name+("_same" if same else "_opposite")
            path = CACHE/f"{key}.json"
            if reuse and path.exists() and compatible(json.loads(path.read_text(encoding="utf8")), trial, same):
                continue
            start = time.perf_counter()
            print(f"Recording {key}", flush=True)
            if forward is None:
                forward = solo(trial.config(same, "forward"), trial)
            backward = solo(trial.config(same, "backward"), trial)
            result = collision(trial, same, forward, backward)
            del backward
            c.save(path, result)
            print(f"{key} peak Pi energy {max(r[4] for r in result['rows']):.7g}, "
                  f"difference {max(r[8] for r in result['rows']):.7g}, "
                  f"error {result['audit']['error']:.3g}, {time.perf_counter()-start:.2f}s", flush=True)


def pack():
    runs = {}
    for name, trial in cases():
        for same in (True, False):
            key = name+("_same" if same else "_opposite")
            data = json.loads((CACHE/f"{key}.json").read_text(encoding="utf8"))
            if not compatible(data, trial, same):
                raise ValueError(f"Stale recording {key}")
            runs[key] = data
    OUT.parent.mkdir(exist_ok=True)
    c.save(OUT, dict(columns=COLUMNS, planes=PLANES, layers=LAYERS, arrows=ARROWS,
                     limit=c.LIMIT, size=c.SIDE, runs=runs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=dict(cases()))
    parser.add_argument("--reuse", action="store_true", help="Resume this version's local recordings")
    parser.add_argument("--pack", action="store_true", help="Assemble the complete cached suite")
    args = parser.parse_args()
    torch.set_num_threads(1)
    if not args.pack:
        record(args.only, args.reuse)
    if not args.only:
        pack()


if __name__ == "__main__":
    main()
