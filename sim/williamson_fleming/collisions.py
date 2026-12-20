"""Test A2: can two freely colliding circular packets leave two circulating cores?

For each medium integrate each incident packet on its own, then both together.
Subtract *fields* before squaring. Linear interference, including a large E.B,
must give zero response under this test. Nothing in this module creates charge
or supplies an outgoing torus. The separate lab kinematics uses physical MeV.
"""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, dataclass, replace
import gzip
import json
import math
from pathlib import Path
import time

import numpy as np
import torch

from sim.williamson_fleming.solver_3d import (
    Sim3DConfig, YeeSample, _edge_p2_components, _edges_to_centres, _faces_to_centres,
    _potential_V_1d, run_3d_simulation,
)

ROOT = Path(__file__).resolve().parent
CACHE = ROOT / "__pycache__" / "collisions"
OUT = ROOT / "output" / "collisions.json"
LIMIT = 1.08  # fixed half-width, within the undamped cube on every mesh
SIDE = 32
BASE = Sim3DConfig(experiment="test_a2_collision", n=64, box_length=4.32, absorber_width=.81,
                   packet_distance=.675, pulse_width=.36, amplitude=3., share=.5,
                   groups=1, omega0=10*math.pi, coupling=0., periods=8., n_snapshots=161,
                   dtype="float32")
MEDIA = {
    "vacuum": replace(BASE, share=1.),
    "linear": BASE,
    "weak": replace(BASE, zeta=.85, amplitude=1.),
    "soft": replace(BASE, zeta=.85),
    "renew": replace(BASE, zeta=.85, groups=4, rule="em_induced", seed=101),
}
for phase in (90, 180, -90):
    MEDIA[f"phase{phase}"] = replace(MEDIA["soft"], packet_phase_deg=float(phase))
COLUMNS = ("t", "box", "interior", "region", "em", "dipoles", "apart", "overlap",
           "dot", "abs_dot", "flux", "residual", "minus", "plus", "turn_minus", "turn_plus",
           "gross_minus", "gross_plus")
MAPS = ("energy", "dot", "residual", "through", "across", "spin_minus", "spin_plus")
WINDOW = .54  # one quarter of the measurement cube, in wavelengths
FOLLOW = {f"follow{n}": replace(MEDIA["soft"], n=n, periods=24., n_snapshots=961) for n in (64, 80)}
FOLLOW_COLUMNS = ("t", "region", "dipoles", "apart", "stronger", "weaker", "solo_weaker",
                  "net1", "net2", "gross1", "gross2", "box1", "box2", "x1", "y1", "z1", "x2", "y2", "z2")


def region(cfg):
    h = cfg.box_length/cfg.n
    cells = round(LIMIT/h)
    if (cfg.n % 2 or not math.isclose(cells*h, LIMIT) or cells < 2 or
            LIMIT+2*h >= .5*cfg.box_length-cfg.absorber_width):
        raise ValueError("The measurement cube needs whole cells and a field halo clear of the absorber")
    return slice(cfg.n//2-cells, cfg.n//2+cells)


def energy_maps(cfg: Sim3DConfig, fields: YeeSample, sl: slice):
    """Share native energy among adjacent cells, without squaring averaged fields.

    Every sample is inside the undamped region. The extra halo covers both
    interpolations in the isotropic potential and the final cell average.
    """
    halo = slice(sl.start-2, sl.stop+2)
    keep = (slice(2, -2),)*3

    def crop(arr):
        return [x[..., halo, halo, halo] for x in arr]

    em = (.5*cfg.share*_edges_to_centres(*(x.square() for x in crop(fields.E))).sum(-1)
          + .5*_faces_to_centres(*(x.square() for x in crop(fields.B))).sum(-1))
    g = cfg.g_coupling()
    if not g:
        return em[keep].numpy().copy(), np.zeros_like(em[keep].numpy())
    # Match energy_breakdown()'s native linear and isotropic nonlinear branches.
    if cfg.zeta == 0:
        edges = [((v.square()+cfg.omega0**2*p.square())/(2*g)).mean(0)
                 for v, p in zip(crop(fields.v), crop(fields.p))]
    else:
        p2 = _edge_p2_components(*crop(fields.p))
        edges = [(v.square()/(2*g)+_potential_V_1d(q, cfg.omega0, g, cfg.zeta, cfg.Ps)/3).mean(0)
                 for v, q in zip(crop(fields.v), p2)]
    return em[keep].numpy().copy(), _edges_to_centres(*edges)[keep].sum(-1).numpy()


@dataclass
class Solo:
    """One packet evolved without the other. All arrays use the same sampling clock."""
    t: float
    E: np.ndarray
    B: np.ndarray
    energy: np.ndarray


def integrate(cfg, callback, history_stride=8):
    """Record more frequently than the whole-box single-core detector runs."""
    result = run_3d_simulation(cfg, on_sample=callback, history_stride=history_stride)
    if result["delta_U"] > .001:
        raise ValueError(f"Energy balance failed by {result['delta_U']:.3g}")
    return result


def single(cfg):
    if cfg.packet == "both":
        raise ValueError("Expected a solo packet")
    sl, records = region(cfg), []

    def record(snap, fields):
        em, dip = energy_maps(cfg, fields, sl)
        records.append(Solo(snap.t, snap.E[sl, sl, sl].copy(), snap.B[sl, sl, sl].copy(), em+dip))

    result = integrate(cfg, record)
    return records, {k:result[k] for k in ("U0", "delta_U")}


def angular_current(h, S):
    """Rate density in turns per T₀, weighted by energy. Both halves use +z."""
    n = len(S)
    x = (np.arange(n)+.5-n//2)*h
    X, Y = x[:, None, None], x[None, :, None]
    return (X*S[..., 1]-Y*S[..., 0])/(math.tau*(X*X+Y*Y))


def measure(h, s, E, B, em, dip, left, right, maps):
    """Return unnormalised integrals over the same cube. The collision axis is +z."""
    n = len(em)
    mid = n//2
    energy = em+dip
    S = np.cross(E, B)
    e_res, b_res = E-left.E-right.E, B-left.B-right.B
    residual = .5*(s*np.sum(e_res**2, axis=-1)+np.sum(b_res**2, axis=-1))
    dot = math.sqrt(s)*np.sum(E*B, axis=-1)
    overlap = 2*np.sqrt(left.energy*right.energy)
    rate = angular_current(h, S)

    def integral(field):
        return float(field.sum(dtype=np.float64)*h**3)

    areas = (slice(0, mid), slice(mid, n))
    row = [integral(field) for field in (energy, em, dip, left.energy+right.energy, overlap, dot, abs(dot),
                                        math.sqrt(s)*np.linalg.norm(S, axis=-1), residual)]
    row += [integral(field[..., k]) for field in (energy, rate, abs(rate)) for k in areas]
    if maps is not None:
        # The side view integrates through y, z runs left to right. End views
        # both look down +z towards the origin, with x to the right and y up.
        maps.append(np.stack([field.sum(axis=1)[::-1]*h for field in
                              (energy, dot, residual, S[..., 2], S[..., 0])]
                             + [rate[..., k].sum(axis=2).T[::-1]*h for k in areas]))
    return row


def pack_maps(frames, release):
    """One fixed scale per channel over the entire replay. Quantisation is for display only."""
    a = np.stack(frames).astype(np.float64)/release
    if a.shape[2:] != (SIDE, SIDE):
        raise ValueError("Only the standard grid has a movie")
    peak = np.max(np.abs(a), axis=(0, 2, 3))
    peak[3:5] = max(peak[3:5])
    peak[5:7] = max(peak[5:7])
    # Suppress roundoff from the linear controls on the difference map.
    peak[2] = max(peak[2], 1.e-8)
    q = a/np.maximum(peak[None, :, None, None], 1.e-20)
    pixels = np.rint(np.sign(q)*np.sqrt(np.abs(q))*127).astype(np.int8)
    raw = gzip.compress(pixels.tobytes(), compresslevel=6, mtime=0)
    return dict(scale=peak.tolist(), blob=base64.b64encode(raw).decode("ascii"))


def collision(cfg, forward, backward, movie=False):
    if cfg.packet != "both":
        raise ValueError("Expected a collision")
    (a, audit_a), (b, audit_b) = forward, backward
    sl, h = region(cfg), cfg.box_length/cfg.n
    rows, maps = [], [] if movie else None

    def record(snap, fields):
        i = len(rows)
        if a[i].t != snap.t or b[i].t != snap.t:
            raise ValueError("The three sample clocks disagree")
        em, dip = energy_maps(cfg, fields, sl)
        row = measure(h, cfg.share, snap.E[sl, sl, sl], snap.B[sl, sl, sl], em, dip, a[i], b[i], maps)
        rows.append([snap.t, 0., 0., *row])

    result = integrate(cfg, record)
    if len(rows) != len(a) or len(rows) != len(b) or len(rows) != len(result["time_series"]):
        raise ValueError("Missing samples")
    u0 = result["U0"]
    table = np.array(rows)
    table[:, 3:] /= u0
    table[:, 1:3] = [[d["U_total"], d["U_interior"]] for d in result["time_series"]]
    # EM norm in units of sqrt(U0), not an additive fraction of the budget.
    table[:, COLUMNS.index("residual")] **= .5
    if not np.isfinite(table).all():
        raise ArithmeticError("Non-finite collision data")
    data = dict(config=asdict(cfg), release=u0, dt=result["dt"], error=result["delta_U"],
                projection=result["seed_meta"], absorbed=result["U_absorbed_ratio"],
                work=result["W_renew_pos_ratio"]+result["W_renew_neg_ratio"],
                solo=[audit_a, audit_b], scan=result["detector_scan"]["classification"],
                rows=table.round(10).tolist())
    if maps is not None:
        data["movie"] = pack_maps(maps, u0)
    return data


def two_windows(energy: np.ndarray, width: int):
    """Globally maximise the weaker of two disjoint, grid-aligned cubic sums.

    Two such cubes are disjoint iff some axis separates their index ranges.
    Try every cut along all three axes. On each side only the maximum matters.
    No assumptions about a symmetry plane, direction of flight or peak count.
    """
    if energy.ndim != 3 or width < 1 or min(energy.shape) < 2*width:
        raise ValueError("Two windows must fit along each axis")
    sums = energy
    for axis in range(3):
        a = np.moveaxis(sums, axis, 0)
        cumulative = np.zeros((len(a)+1, *a.shape[1:]), dtype=np.float64)
        np.cumsum(a, axis=0, dtype=np.float64, out=cumulative[1:])
        sums = np.moveaxis(cumulative[width:]-cumulative[:-width], 0, axis)
    best = -math.inf
    for axis in range(3):
        peaks = sums.max(axis=tuple(i for i in range(3) if i != axis))
        low = np.maximum.accumulate(peaks)[:-width]
        high = np.maximum.accumulate(peaks[::-1])[::-1][width:]
        scores = np.minimum(low, high)
        cut = int(scores.argmax())
        if scores[cut] <= best:
            continue
        best = scores[cut]
        pair = []
        for start, end in ((0, cut+1), (cut+width, len(peaks))):
            view = [slice(None)]*3
            view[axis] = slice(start, end)
            values = sums[tuple(view)]
            corner = np.array(np.unravel_index(values.argmax(), values.shape))
            corner[axis] += start
            pair.append((float(sums[tuple(corner)]), tuple(corner)))
        pair.sort(reverse=True)
        result = pair
    return result


def solo_energy(cfg):
    """Only the native energy maps are needed for the 24-period control."""
    sl, records = region(cfg), []

    def record(snap, fields):
        em, dip = energy_maps(cfg, fields, sl)
        records.append((snap.t, em+dip))

    result = integrate(cfg, record, history_stride=48)
    return records, {k:result[k] for k in ("U0", "delta_U")}


def volume_bins(em, dip):
    """Average 2³ native cell energies per display voxel, preserving both reservoirs."""
    n = len(em)//2
    return np.stack([field.reshape(n, 2, n, 2, n, 2).mean(axis=(1, 3, 5)) for field in (em, dip)])


def pack_volume(frames, release):
    """One density scale shared across both components and all times."""
    values = np.stack(frames).astype(np.float64)/release
    peak = float(values.sum(axis=1).max())
    data = np.rint(255*np.sqrt(values/peak)).astype(np.uint8)
    return dict(size=data.shape[-1], scale=peak,
                blob=base64.b64encode(gzip.compress(data.tobytes(), compresslevel=6, mtime=0)).decode("ascii"))


def follow(cfg, forward, backward):
    """Check concentration without prescribing a pair of centres or a split plane."""
    (a, audit_a), (b, audit_b) = forward, backward
    h = cfg.box_length/cfg.n
    sl, width = region(cfg), round(WINDOW/h)
    if not math.isclose(h*width, WINDOW) or width % 2:
        raise ValueError("The angular probe needs a whole, even number of cells")
    rows, images, indices, volumes = [], [], [], []

    def record(snap, fields):
        i = len(rows)
        if a[i][0] != snap.t or b[i][0] != snap.t:
            raise ValueError("The three clocks disagree")
        em, dip = energy_maps(cfg, fields, sl)
        energy, separate = em+dip, a[i][1]+b[i][1]
        pair = two_windows(energy, width)
        solo_pair = two_windows(separate, width)
        S = snap.S[sl, sl, sl]
        origins, net, gross = [], [], []
        for total, corner in pair:
            local = tuple(slice(c, c+width) for c in corner)
            spin = angular_current(h, S[local])
            net.append(spin.sum()/max(total, 1.e-30))
            gross.append(abs(spin).sum()/max(total, 1.e-30))
            origins.extend((np.asarray(corner)+width/2)*h-LIMIT)
        sums = [m.sum(dtype=np.float64) for m in (energy, dip, separate)]
        rows.append([snap.t, *sums, pair[0][0], pair[1][0], solo_pair[1][0], *net, *gross, *origins])
        if i % 4 == 0 or i == len(a)-1:
            indices.append(i)
            images.append(np.stack((energy.sum(axis=1)[::-1], energy.sum(axis=2).T[::-1]))*h)
            volumes.append(volume_bins(em, dip))

    result = integrate(cfg, record, history_stride=48)
    if len(a) != len(b) or len(rows) != len(a):
        raise ValueError("Missing follow-up samples")
    table = np.asarray(rows)
    table[:, 1:7] *= h**3/result["U0"]
    maps = np.stack(images)/result["U0"]
    peak = float(maps.max())
    # Both viewing directions use the same fixed brightness scale.
    pixels = np.rint(np.sqrt(maps/peak)*255).astype(np.uint8)
    raw = gzip.compress(pixels.tobytes(), compresslevel=6, mtime=0)
    return dict(config=asdict(cfg), release=result["U0"], dt=result["dt"], error=result["delta_U"],
                solo=[audit_a, audit_b], rows=table.round(10).tolist(),
                volume=pack_volume(volumes, result["U0"]),
                movie=dict(scale=peak, indices=indices, blob=base64.b64encode(raw).decode("ascii")))


def cases():
    for name, cfg in MEDIA.items():
        yield name, cfg
    # Refine the strong, non-renewing medium in a fixed box. Move the walls
    # separately while keeping the original spacing and ramp thickness.
    for n in (48, 80, 96):
        yield f"soft{n}", replace(MEDIA["soft"], n=n)
    yield "wide", replace(MEDIA["soft"], n=80, box_length=5.4)
    yield from FOLLOW.items()


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8", newline="\n")
    tmp.replace(path)


def record(only, reuse):
    CACHE.mkdir(exist_ok=True, parents=True)
    for name, base in cases():
        if only and name not in only:
            continue
        forward = None
        for same in (True, False):
            key = name+("_same" if same else "_opposite")
            cfg = replace(base, same_helicity=same)
            dest = CACHE/f"{key}.json"
            if reuse and dest.exists():
                if json.loads(dest.read_text(encoding="utf-8"))["config"] != asdict(cfg):
                    raise ValueError(f"Stale {key} recording")
                continue
            start = time.perf_counter()
            print(f"Starting {key}", flush=True)
            capture = solo_energy if name in FOLLOW else single
            if forward is None:
                forward = capture(replace(cfg, packet="forward"))
            back = capture(replace(cfg, packet="backward"))
            if name in FOLLOW:
                result = follow(cfg, forward, back)
            else:
                result = collision(cfg, forward, back, movie=name in MEDIA)
            del back
            save(dest, result)
            row = np.asarray(result["rows"])
            measurement = (f"last region {row[-1,1]:.5g}, weaker window {row[-1,5]:.5g}" if name in FOLLOW else
                           f"peak signed magnitude {max(abs(row[:,8])):.5g}, residual {row[:,11].max():.5g}, "
                           f"last region {row[-1,3]:.5g}")
            print(key, f"{measurement}, error {result['error']:.4g}, {time.perf_counter()-start:.2f}s", flush=True)


def spatial_order(row):
    """Label the first box by lower z, then x and y to break ties.

    The search returns boxes in descending energy order. On symmetric inputs
    even roundoff swaps their ranks, producing spurious sign flips in traces.
    Keep both ranked energies and a consistent geometric convention for plots.
    """
    a, b = row[-6:-3], row[-3:]
    swap = (a[2], a[0], a[1]) > (b[2], b[0], b[1])
    if swap:
        return [*row[:7], row[8], row[7], row[10], row[9], row[5], row[4], *b, *a]
    return [*row[:11], row[4], row[5], *a, *b]


def pack():
    runs, followups = {}, {}
    for name, base in cases():
        for same in (True, False):
            key = name+("_same" if same else "_opposite")
            data = json.loads((CACHE/f"{key}.json").read_text(encoding="utf-8"))
            if (data["config"] != asdict(replace(base, same_helicity=same))
                    or ("movie" in data) != (name in MEDIA or name in FOLLOW)):
                raise ValueError(f"Stale {key} recording")
            if name in FOLLOW:
                if "volume" not in data:
                    raise ValueError(f"Missing energy volume for {key}")
                data["rows"] = [spatial_order(row) for row in data["rows"]]
                if followups:
                    reference = next(iter(followups.values()))
                    if [row[0] for row in reference["rows"]] != [row[0] for row in data["rows"]]:
                        raise ValueError("The extended tests need a shared clock for comparisons")
                followups[key] = data
            else:
                runs[key] = data
    OUT.parent.mkdir(exist_ok=True)
    save(OUT, dict(columns=COLUMNS, channels=MAPS, size=SIDE, limit=LIMIT, runs=runs,
                   window=WINDOW, followColumns=FOLLOW_COLUMNS, follow=followups))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=dict(cases()))
    parser.add_argument("--reuse", action="store_true", help="Resume previously completed recordings")
    parser.add_argument("--pack", action="store_true", help="Only package the local recordings")
    args = parser.parse_args()
    torch.set_num_threads(1)
    if not args.pack:
        record(args.only, args.reuse)
    if not args.only:
        pack()


if __name__ == "__main__":
    main()
