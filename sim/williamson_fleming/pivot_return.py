"""Learn a local clock from signed fields and test it on independent later times.

Freeze the two boxes at 16 T0. Estimate one common temporal frequency in
each box from 16 <= t < 20. Neither frequencies, phases nor centres are
refitted to the test data (20 to 24). All times in the fit are solver times.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from functools import lru_cache
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import collision_paths as paths, collisions as c
from sim.williamson_fleming import pivot, pivot_paths as late
from sim.williamson_fleming.solver_3d import YeeSample

OUT = c.OUT.with_name("pivot_return.json")
CACHE = c.CACHE.parent/"pivot_return"
GRIDS = (64, 96, 128)
SAMPLING = 128
TIMES = np.arange(16*SAMPLING, 24*SAMPLING+1)/SAMPLING
SPLIT = 4*SAMPLING
FREQUENCIES = np.arange(8, 257)/16
MULTIPLES = (.5, 1., 2., 4.)
COLUMNS = ("t", "observed", "predicted", "field", "squared_error")
STARTS = (20., 21., 22., 23.)


@lru_cache(maxsize=64)
def weights(n, nodes):
    """Square roots of the boundary weights for native face, edge or vertex data."""
    shape = tuple(n+int(node) for node in nodes)
    out = np.ones(shape)
    for i, node in enumerate(nodes):
        if node:
            q = np.moveaxis(out, i, 0)
            q[[0, -1]] *= math.sqrt(.5)
    return out


def signed_state(cfg, y, n, matter=False):
    """F maps to the exact quadratic EM + pivot norm on this crop.

    A separate harmonic norm for (omega0*p, v) is a measure of state
    similarity only. It is not the nonlinear potential energy.
    """
    if matter:
        scale = 1/math.sqrt(cfg.g_coupling())
        parts = ((y.p, cfg.omega0*scale, "edge"), (y.v, scale, "edge"))
    else:
        parts = ((y.E, math.sqrt(cfg.share), "edge"), (y.B, 1., "face"))
        if y.Pi is not None:
            parts += (((y.Pi,), 1., "vertex"),)
    vectors = []
    for arrays, scale, kind in parts:
        for j, a in enumerate(arrays):
            nodes = tuple((i != j if kind == "edge" else i == j) or kind == "vertex" for i in range(3))
            w = weights(n, nodes)
            region = tuple(slice(3, 3+k) for k in w.shape)
            values = a[0] if matter else a
            vectors.append((values[region].numpy()*w*scale).ravel())
    return np.concatenate(vectors)


def gram(a):
    x = torch.from_numpy(a)
    return (x @ x.T).numpy()


def basis(t, frequencies):
    phase = math.tau*frequencies[:, None]*t
    return np.stack((np.cos(phase), np.sin(phase)), axis=1)


def fit(times, fields):
    """Least squares over all signed spatial samples, with a separate DC offset."""
    mean = fields.mean(axis=0)
    y = fields-mean
    g = gram(y)
    total = np.trace(g)
    if total <= 1.e-20*max(np.sum(fields*fields), 1.e-30):
        raise ValueError("No oscillatory field to measure")

    def power(grid):
        b = basis(times, grid)
        b -= b.mean(axis=2, keepdims=True)
        q = np.linalg.solve(b @ b.transpose(0, 2, 1), b)
        right = (torch.from_numpy(q) @ torch.from_numpy(g)).numpy()
        return np.sum(b*right, axis=(1, 2))/total

    coarse = power(FREQUENCIES)
    peak = FREQUENCIES[np.argmax(coarse)]
    # A finer local grid gives a reproducible frequency, not an uncertainty estimate.
    fine = np.clip(peak+np.arange(-32, 33)/512, FREQUENCIES[0], FREQUENCIES[-1])
    scores = power(fine)
    k = int(np.argmax(scores))
    f = fine[k]
    b = basis(times, np.array([f]))[0]
    avg = b.mean(axis=1)
    b -= avg[:, None]
    proj = np.linalg.solve(b @ b.T, b)
    coeff = torch.from_numpy(proj) @ torch.from_numpy(y)
    coeff = coeff.numpy()
    return dict(frequency=float(f), fraction=float(scores[k]), scan=coarse.round(8).tolist()), mean-avg@coeff, coeff, mean


def interpolation(times, lag):
    """Four nearest bracketing points for the shifted state, without extrapolation."""
    i = np.arange(len(times))
    j = np.searchsorted(times, times+lag)-1
    valid = (j >= 1) & (j+2 < len(times))
    i, j = i[valid], j[valid, None]+np.arange(-1, 3)
    if not len(i):
        return None
    t = times[j]
    x = times[i]+lag
    weights = np.ones_like(t)
    for a in range(4):
        for b in range(4):
            if a != b:
                weights[:, a] *= (x-t[:, b])/(t[:, a]-t[:, b])
    return i, j, weights


def distance(g, shift):
    """RMS relative mismatch, signed overlap and number of validation pairs."""
    if shift is None:
        return None
    i, j, w = shift
    a2 = g[i, i].sum()
    b2 = np.einsum("ij,ijk,ik->", w, g[j[:, :, None], j[:, None, :]], w)
    ab = np.sum(g[i[:, None], j]*w)
    return dict(error=math.sqrt(max(0., a2+b2-2*ab)/a2), cosine=float(ab/math.sqrt(a2*b2)), count=len(i))


def validate(times, fields, matter, split, stride):
    """No test sample enters the frequency search or waveform estimate."""
    if len(matter) != len(times)-split:
        raise ValueError("Expected only the held-out dipole samples")
    train = slice(0, split, stride)
    test = slice(split, None, stride)
    report, dc, coefficients, mean = fit(times[train], fields[train])
    f = report["frequency"]
    t = times[test]
    g = gram(fields[test])
    gm = gram(matter[::stride])
    returns = []
    for cycles in MULTIPLES:
        shift = interpolation(t, cycles/f)
        returns.append(dict(cycles=cycles, field=distance(g, shift), matter=distance(gm, shift)))

    # For the replay project onto the stronger of the fitted cosine and sine
    # vectors. All scores use the entire box, without this visual reduction.
    direction = coefficients[np.argmax(np.linalg.norm(coefficients, axis=1))]
    direction = direction/np.linalg.norm(direction)
    rows = []
    norm = score = 0.
    # Split before batching so a partial training block never hides test
    # samples. Restart the validation cadence at exactly the split index.
    for start, stop in ((0, split), (split, len(times))):
        if start == 0 and stride != 1:
            continue  # Only the full-cadence replay needs the training trace.
        for lo in range(start, stop, 64*stride):
            sl = slice(lo, min(stop, lo+64*stride), stride)
            pred = dc+basis(times[sl], np.array([f]))[0].T@coefficients
            actual = fields[sl]
            error = np.sum((actual-pred)**2, axis=1)
            if start == split:
                score += error.sum()
                norm += np.sum((actual-mean)**2)
            if stride == 1:
                rows.append(np.column_stack((times[sl], (actual-mean)@direction, (pred-mean)@direction,
                                             np.sum(actual**2, axis=1), error)))
    report.update(skill=float(1-score/norm), returns=returns)
    if stride == 1:
        table = np.concatenate(rows)
        rms = math.sqrt(table[:split, 3].mean())
        table[:, 1:3] /= rms
        table[:, 3:] /= rms*rms
        report.update(rows=table.round(9).tolist())
    else:
        report.pop("scan")
    return report


def local_crop(y, corner, width):
    """Native view with three neighbours to support the energy and motion stencils."""
    sl = tuple(slice(q-3, q+width+3) for q in corner)
    def components(arrays):
        return tuple(a[(..., *sl)] for a in arrays)
    return YeeSample(*(components(q) for q in (y.E, y.B, y.p, y.v)), None if y.Pi is None else y.Pi[sl])


def local_transport(cfg, y, width):
    """Cell energy, co-centred current and electric field, with one interpolation halo."""
    pad = slice(2, 4+width)
    em, dip = c.energy_maps(cfg, y, pad)
    E, B, _ = pivot.local_fields(y, pad)
    u, S = em+dip, np.cross(E, B)
    if y.Pi is not None:
        pi = pivot.vertex_cube(y, pad)
        u += .5*pivot.cells(pi*pi)
        S += pivot.cells(pi)[..., None]*E
    return u, S, E


def measure_cycle(cfg, y, width, h, group, i, times):
    u, S, _ = local_transport(cfg, y, width)
    if i == 0:
        group = paths.LocalTracks(np.ones(3, dtype=int), h, u)
    group.sample(i, times, u, S)
    return group


def journey(group, end):
    pos = np.asarray(group.positions)
    excursion = {}
    for plane, axes in late.PLANES.items():
        clearance, turns = late.winding(pos[..., axes], False)
        keep = group.alive & (clearance > group.h/2)
        excursion[plane] = dict(resolved=int(keep.sum()), in_band=int(late.near(turns[-1, keep]).sum()),
                                peak=float(abs(turns[:, keep]).max()) if keep.any() else None)
    return dict(**paths.travel_limit(group), planes=excursion, end=end)


class Probe:
    """One fixed box. Predict the clock before releasing any new energy markers."""
    def __init__(self, cfg, corner):
        self.cfg = cfg
        self.h = cfg.box_length/cfg.n
        self.width = round(c.WINDOW/self.h)
        self.corner = np.asarray(corner)+c.region(cfg).start
        self.cycles = []
        self.group = None

    def record(self, y, index, times):
        local = local_crop(y, self.corner, self.width)
        field = signed_state(self.cfg, local, self.width)
        if index == 0:
            self.fields = np.empty((len(TIMES), len(field)))
        self.fields[index] = field
        if index < SPLIT:
            return
        pv = signed_state(self.cfg, local, self.width, True)
        if index == SPLIT:
            self.matter = np.empty((len(TIMES)-SPLIT, len(pv)))
            self.clock = fit(times[:SPLIT], self.fields[:SPLIT])[0]["frequency"]
            self.steps = round(SAMPLING/self.clock)
        self.matter[index-SPLIT] = pv
        # A release at each eligible integer time is independent. Each
        # is also followed at half cadence, using the same start and end
        # (or one sample earlier for an odd number of steps).
        if TIMES[index] in STARTS and self.group is None and index+self.steps < len(TIMES):
            self.origin = index
            self.cycles.append(dict(start=times[index], steps=self.steps))
        if not self.cycles or (self.group is None and index != self.origin):
            return
        k = index-self.origin
        self.group = measure_cycle(self.cfg, local, self.width, self.h, self.group, k, times[self.origin:index+1])
        if k == self.steps:
            fine, coarse = self.group.groups
            self.cycles[-1].update(fine=journey(fine, times[index]), coarse=journey(coarse, times[index-k%2]))
            self.group = None

    def result(self, times):
        full = validate(times, self.fields, self.matter, SPLIT, 1)
        half = validate(times, self.fields, self.matter, SPLIT, 2)
        if self.clock != full["frequency"] or not self.cycles:
            raise ValueError("Inconsistent period selection")
        return dict(full=full, half=half, cycles=self.cycles)


def measure(trial, same, enabled):
    cfg = trial.config(same)
    h = cfg.box_length/cfg.n
    sl = c.region(cfg)
    times = np.zeros_like(TIMES)
    boxes, probes = {}, []
    count = 0

    def read(t, fields):
        nonlocal count
        if not probes:
            em, dip = c.energy_maps(cfg, fields, sl)
            u = em+dip
            if enabled:
                u += .5*pivot.cells(pivot.vertex_cube(fields, sl)**2)
            corners, chosen = paths.centres(u, h, c.WINDOW)
            boxes.update(chosen)
            probes.extend(Probe(cfg, corner) for corner in corners)
        times[count] = t
        for probe in probes:
            probe.record(fields, count, times)
        count += 1

    audit = pivot.evolve(cfg, TIMES, read, enabled=enabled)
    if count != len(TIMES) or abs(times-TIMES).max() > .501*audit["dt"]:
        raise ValueError("Incorrect clock in return measurement")
    boxes["weaker"] /= audit["U0"]
    return dict(config=asdict(cfg), enabled=enabled, audit=audit, boxes=boxes,
                probes=[probe.result(times) for probe in probes])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", type=int, choices=GRIDS)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    CACHE.mkdir(exist_ok=True, parents=True)
    runs = {}
    for n in GRIDS:
        if args.only and n not in args.only:
            continue
        for enabled in (True, False):
            for same in (True, False):
                key = str(n)+("_on" if enabled else "_off")+("_same" if same else "_opposite")
                path = CACHE/f"{key}.json"
                trial = late.Trial(n)
                if not args.pack and not (args.reuse and path.exists()):
                    print(f"Recording clock {key}", flush=True)
                    start = time.perf_counter()
                    result = measure(trial, same, enabled)
                    c.save(path, result)
                    for p in result["probes"]:
                        q = p["full"]
                        elapsed = time.perf_counter()-start
                        print(f"{key} {elapsed:.2f}s f={q['frequency']:.4f} fit={q['fraction']:.4f} "
                              f"skill={q['skill']:.4f} return error={q['returns'][1]['field']['error']:.4f}", flush=True)
                run = json.loads(path.read_text(encoding="utf8"))
                if (run["config"] != asdict(trial.config(same)) or run["enabled"] != enabled or
                        len(run["probes"]) != 2 or any(len(p["full"]["rows"]) != len(TIMES) for p in run["probes"])):
                    raise ValueError(f"Stale period measurement {key}")
                runs[key] = run
    if not args.only:
        OUT.parent.mkdir(exist_ok=True)
        c.save(OUT, dict(columns=COLUMNS, split=SPLIT, sampling=SAMPLING,
                         frequencies=FREQUENCIES.tolist(), grids=GRIDS, runs=runs))


if __name__ == "__main__":
    main()
