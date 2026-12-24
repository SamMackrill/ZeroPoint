"""Open-box retention and motion, with and without the experimental material pivot.

Two different angles are measured on the same 3D paths. One is the azimuth of
the marker about its frozen centre. The other is the azimuth of the local
current (E x B + Pi E) along the path. The latter is only a projection of
the proposed momentum, not a reconstruction of the six-dimensional picture.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, replace
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import collision_paths as paths, collisions as c, pivot, pivot_modes as modes
from sim.williamson_fleming.transport import interpolate

CACHE = c.CACHE.parent / "pivot_paths"
OUT = c.OUT.with_name("pivot_paths.json")
STARTS = (.5, 1.75, 7., 23.)
FLOORS = (.001, .01, .05)
TWIST_FLOOR = .01
PLANES = {"xy": (0, 1), "yz": (1, 2), "zx": (2, 0)}
STEPS = paths.STEPS
COLUMNS = ("t", "region", "em", "dipoles", "pivot", "weaker", "gap", "pi_x", "rho_x")
TIMES = np.r_[0:2:1/16, 2:8:.25, 8:24.5:.5]


@dataclass(frozen=True)
class Trial:
    n: int
    length: float = 4.32
    step_scale: float = 1.
    trace: bool = True

    def config(self, same, packet="both"):
        return replace(c.MEDIA["soft"], n=self.n, box_length=self.length,
                       periods=24., same_helicity=same, packet=packet, dtype="float64", n_snapshots=6)


def cases():
    for n in (48, 64, 80, 96, 112, 128):
        yield str(n), Trial(n)
    # Further refinement of the energy and spectrum tests only.
    for n in (160, 192):
        yield str(n), Trial(n, trace=False)
    yield "half", Trial(64, step_scale=.5, trace=False)
    yield "wide", Trial(96, length=6.48, trace=False)
    # Check the largest observed retention with the physical grid fixed.
    yield "half192", Trial(192, step_scale=.5, trace=False)


def norm(a):
    return np.linalg.norm(a, axis=-1)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def minimum_radius(a, b):
    """Minimum distance from the origin over every segment of each polyline."""
    delta = b-a
    f = np.clip(-dot(a, delta)/np.maximum(dot(delta, delta), 1.e-60), 0, 1)
    return norm(a+f[..., None]*delta).min(axis=0)


def winding(points, quick):
    """For each marker compute signed turns, rejecting ambiguous fast steps."""
    a, b = points[:-1], points[1:]
    scalar = dot(a, b)
    clearance = minimum_radius(a, b)
    if quick:
        clearance[scalar.min(axis=0) <= 0.] = 0.
    angle = np.arctan2(a[..., 0]*b[..., 1]-a[..., 1]*b[..., 0], scalar)
    turns = np.zeros(points.shape[:2])
    turns[1:] = np.cumsum(angle, axis=0)/math.tau
    return clearance, turns


def electric_twist(velocity, electric):
    """Spin of E transverse to the moving current, in a parallel-transported frame.

    E is scaled by sqrt(s / (2 u)). Transport from a to b by the shortest
    rotation taking unit vector a to unit vector b. Require resolved
    transverse E and < 90 degrees per step in both direction and twist.
    """
    axis = velocity/np.maximum(norm(velocity)[..., None], 1.e-30)
    e = electric-dot(electric, axis)[..., None]*axis
    a, b = axis[:-1], axis[1:]
    ab = dot(a, b)
    v = e[:-1]-(dot(e[:-1], b)/np.maximum(1+ab, 1.e-12))[..., None]*(a+b)
    w = e[1:]
    aligned = dot(v, w)
    valid = ((ab.min(axis=0) > 0) & (aligned.min(axis=0) > 0)
             & (minimum_radius(v, w) >= TWIST_FLOOR))
    angle = np.arctan2(dot(np.cross(v, w), b), aligned)
    turns = np.zeros(e.shape[:2])
    turns[1:] = np.cumsum(angle, axis=0)/math.tau
    return valid, turns


def near(turns, target=paths.TARGET_TURNS):
    return np.abs(abs(turns)-target) <= paths.TOLERANCE


def projection(positions, velocity, twist, group, axes):
    """Evaluate one right-handed projection. The same 3D flow drives all views."""
    distance, angle = winding(positions[..., axes], False)
    resolved = group.alive & (distance > group.h/2)
    peak = abs(angle).max(axis=0)
    limit = paths.TARGET_TURNS-paths.TOLERANCE
    result = dict(**paths.travel_limit(group), resolved=int(resolved.sum()),
                  in_band=int((resolved & near(angle[-1])).sum()),
                  max_excursion=float(peak[resolved].max()) if resolved.any() else None,
                  direction=[])

    clearance, turns = winding(velocity[..., axes], True)
    peak = abs(turns).max(axis=0)
    twist_ok, spin = twist
    matched = twist_ok & near(spin[-1], 1.)
    # Either handedness is allowed, but it must stay the same throughout.
    phase_error = np.minimum(abs(turns-2*spin).max(axis=0), abs(turns+2*spin).max(axis=0))
    for floor in FLOORS:
        valid = group.alive & (clearance >= floor)
        hit = valid & near(turns[-1])
        result["direction"].append(dict(
            resolved=int(valid.sum()), reached=int((valid & (peak >= limit)).sum()),
            in_band=int(hit.sum()), both=int((hit & resolved & near(angle[-1])).sum()),
            twist_resolved=int((valid & twist_ok).sum()), paired=int((hit & matched).sum()),
            locked=int((hit & matched & (phase_error <= paths.TOLERANCE)).sum()),
            peak=float(peak[valid].max()) if valid.any() else None))

    ids = np.flatnonzero(group.alive & (clearance >= FLOORS[1]))
    if not len(ids):
        return result, None
    k = ids[np.argmin(np.abs(abs(turns[-1, ids])-paths.TARGET_TURNS))]
    return result, dict(marker=int(k), position_resolved=bool(resolved[k]),
                        twist_resolved=bool(twist_ok[k]))


class Track(paths.LocalTracks):
    def __init__(self, corner, h, energy):
        super().__init__(corner, h, energy)
        self.vectors = [[], []]
        self.electric = [[], []]

    def sample(self, i, times, energy, flow, scaled_E):
        super().sample(i, times, energy, flow)
        for j, group in enumerate(self.groups):
            if i % (j+1) == 0:
                fields = interpolate(self.previous[j], group.pos, group.h)
                group.alive &= fields[:, 3] > group.floor
                u = np.maximum(fields[:, 3:], group.floor)
                self.vectors[j].append(fields[:, :3]/u)
                self.electric[j].append(interpolate(scaled_E[self.slice], group.pos, group.h)/np.sqrt(u))

    def result(self, times):
        """Store all counts and the closest direction example per projection."""
        summary = {plane: {} for plane in PLANES}
        points = {}
        for j, group in enumerate(self.groups):
            pos = np.asarray(group.positions)
            velocity = np.asarray(self.vectors[j])
            electric = np.asarray(self.electric[j])
            twist = electric_twist(velocity, electric)
            for plane, axes in PLANES.items():
                stats, example = projection(pos, velocity, twist, group, axes)
                summary[plane][("fine", "coarse")[j]] = stats
                if j:
                    continue
                summary[plane]["example"] = example
                if example is not None:
                    k = example["marker"]
                    # Store the original vectors once, even if selected in several planes.
                    if str(k) not in points:
                        data = np.column_stack((times, pos[:, k], velocity[:, k], electric[:, k]))
                        points[str(k)] = data.round(10).tolist()
        return dict(views=summary, points=points)


def schedule(trace):
    schedule = {float(t): None for t in np.r_[TIMES, modes.TIMES]}
    if trace:
        for start in STARTS:
            for i in range(STEPS+1):
                schedule[start+i/STEPS] = i
    return sorted(schedule.items())


def measure(trial, same, enabled, packet="both"):
    cfg = trial.config(same, packet)
    h = cfg.box_length/cfg.n
    sl = c.region(cfg)
    # The search may touch the edge of the measurement cube. Keep an extra
    # layer outside it for interpolation, never for the reported integral.
    pad = slice(sl.start-1, sl.stop+1)
    crop = (slice(1, -1),)*3
    events = schedule(trial.trace)
    nominal = set(TIMES)
    spectral = set(modes.TIMES)
    spectrum = []
    rows, cohorts, clock, groups = [], [], [], []
    count = 0

    def read(t, fields):
        nonlocal count
        target, i = events[count]
        count += 1
        if target in spectral:
            spectrum.append([t, *modes.kinetic(fields.v, sl, h, cfg.g_coupling())])
        if i is None and target not in nominal:
            return
        em, dip = c.energy_maps(cfg, fields, pad)
        if enabled:
            v = pivot.vertex_cube(fields, pad)
            up, pic = .5*pivot.cells(v*v), pivot.cells(v)
        else:
            up = pic = np.zeros_like(em)
        energy = em+dip+up
        E, B, div = pivot.local_fields(fields, pad)
        if target in nominal or i == 0:
            corners, boxes = paths.centres(energy[crop], h, c.WINDOW)
        if target in nominal:
            totals = [a[crop].sum()*h**3 for a in (energy, em, dip, up)]
            px, rho = [a[crop][len(energy[crop])//2:].sum()*h**3 for a in (pic, pivot.cells(div/h))]
            rows.append([t, *totals, boxes["weaker"], boxes["gap"], px, rho])
        if i is None:
            return
        if i == 0:
            clock.clear()
            groups.clear()
            cohorts.append(dict(start=t, boxes=boxes))
            groups.extend(Track(np.asarray(corner)+1, h, energy) for corner in corners)
        clock.append(t)
        flow = np.cross(E, B)+pic[..., None]*E
        scaled_E = E*math.sqrt(cfg.share/2)
        for group in groups:
            group.sample(i, clock, energy, flow, scaled_E)
        if i == STEPS:
            cohorts[-1].update(end=t, tracks=[group.result(clock) for group in groups])

    audit = pivot.evolve(cfg, [t for t, _ in events], read, enabled=enabled, step_scale=trial.step_scale)
    table = np.asarray(rows)
    if count != len(events) or table.shape != (len(TIMES), len(COLUMNS)) or not np.isfinite(table).all():
        raise ValueError("Invalid long record")
    table[:, 1:6] /= audit["U0"]
    table[:, 7:] /= math.sqrt(audit["U0"])
    power = np.array(spectrum)
    if power.shape != (len(modes.TIMES), len(modes.COLUMNS)) or not np.isfinite(power).all():
        raise ValueError("Invalid spatial spectrum")
    power[:, 1:] /= audit["U0"]
    for cohort in cohorts:
        cohort["boxes"]["weaker"] /= audit["U0"]
    return dict(trial=asdict(trial), config=asdict(cfg), enabled=enabled, audit=audit,
                rows=table.tolist(), cohorts=cohorts, spectrum=power.tolist())


def recording(key, trial, same, enabled, packet, args):
    path = CACHE/f"{key}.json"
    if not args.pack and not (args.reuse and path.exists()):
        start = time.perf_counter()
        print(f"Recording {key}", flush=True)
        data = measure(trial, same, enabled, packet)
        c.save(path, data)
        print(f"{key} region {data['rows'][-1][1]:.7g}, pivot {data['rows'][-1][4]:.7g}, "
              f"error {data['audit']['error']:.3g}, {time.perf_counter()-start:.2f}s", flush=True)
    data = json.loads(path.read_text(encoding="utf8"))
    if (data["trial"] != asdict(trial) or data["config"] != asdict(trial.config(same, packet))
            or len(data.get("spectrum", [])) != len(modes.TIMES)
            or data["enabled"] != enabled or len(data["rows"]) != len(TIMES)):
        raise ValueError(f"Stale path recording {key}")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=dict(cases()))
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    CACHE.mkdir(exist_ok=True, parents=True)
    runs, single = {}, {}
    for name, trial in cases():
        if args.only and name not in args.only:
            continue
        for enabled in (True, False):
            prefix = name+("_on" if enabled else "_off")
            for same in (True, False):
                key = prefix+("_same" if same else "_opposite")
                runs[key] = recording(key, trial, same, enabled, "both", args)
            # Removing the backward pulse leaves the identical forward
            # packet in both helicity comparisons. Normalise by its own U0.
            single[prefix] = recording(prefix+"_single", replace(trial, trace=False),
                                       True, enabled, "forward", args)
    if not args.only:
        OUT.parent.mkdir(exist_ok=True)
        c.save(OUT, dict(columns=COLUMNS, times=TIMES.tolist(), floors=FLOORS, starts=STARTS,
                         steps=STEPS, markers=paths.NUM_MARKERS, planes=PLANES, twist_floor=TWIST_FLOOR,
                         spectrum_columns=modes.COLUMNS, cutoff=modes.CUTOFF, runs=runs, single=single))


if __name__ == "__main__":
    main()
