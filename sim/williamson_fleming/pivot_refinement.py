"""Retest both simultaneous y-z near-turns without choosing new markers.

The two examples were selected on the 128^3 launch, so this is a sensitivity
check, not an independent search. Freeze both box centres and initial physical
positions, then change the mesh, trajectory sampling and integration step.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import collisions as c, pivot, pivot_paths as late
from sim.williamson_fleming.pivot_return import local_crop, local_transport
from sim.williamson_fleming.transport import interpolate
from sim.williamson_fleming.winding import CycleTracers

OUT = c.OUT.with_name("pivot_refinement.json")
CACHE = c.CACHE.parent/"pivot_refinement"
REFERENCE = "128_on_same"
WINDOW = 1
VIEW = "yz"
RATES = (64, 128, 256)
COLUMNS = ("time_T0", "relative_x", "relative_y", "relative_z", "Sx_u", "Sy_u", "Sz_u",
           "scaled_Ex", "scaled_Ey", "scaled_Ez")
TRIALS = {"128": (128, 1.), "half": (128, .5), "96": (96, 1.), "112": (112, 1.),
          "160": (160, 1.), "192": (192, 1.)}


def reference(run):
    selected = run["cohorts"][WINDOW]
    markers = []
    for box in selected["tracks"]:
        view = box["views"][VIEW]
        if not view["fine"]["direction"][1]["in_band"]:
            raise ValueError("The reference no longer contains the two near-turns")
        marker = view["example"]["marker"]
        start = box["points"][str(marker)][0]
        markers.append(dict(marker=marker, relative=start[1:4]))
    return dict(key=REFERENCE, plane=VIEW, window=WINDOW, start=late.STARTS[WINDOW],
                centres=selected["boxes"]["centres"], markers=markers, dt=run["audit"]["dt"])


def load_reference():
    """A checkout of the published runs also suffices for a fresh replay."""
    path = late.CACHE/f"{REFERENCE}.json"
    if path.exists():
        return reference(json.loads(path.read_text(encoding="utf8")))
    return reference(json.loads(late.OUT.read_text(encoding="utf8"))["runs"][REFERENCE])


class Path:
    def __init__(self, start, h, floor):
        self.group = CycleTracers(np.array([start]), h, c.WINDOW/2, floor)
        self.previous = None
        self.times = []
        self.records = []

    def sample(self, t, flow, electric):
        g = self.group
        if self.previous is not None:
            g.step(self.previous, flow, t-self.times[-1])
        self.previous = flow
        self.times.append(t)
        point = interpolate(flow, g.pos, g.h)
        g.alive &= point[:, 3] > g.floor
        energy = np.maximum(point[:, 3:], g.floor)
        v = point[:, :3]/energy
        e = interpolate(electric, g.pos, g.h)/np.sqrt(energy)
        self.records.append(np.concatenate((v, e), axis=-1))

    def result(self):
        g = self.group
        axes = late.PLANES[VIEW]
        pos = np.asarray(g.positions)
        v, e = np.split(np.asarray(self.records), 2, axis=-1)
        clearance, phi = late.winding(pos[..., axes], False)
        xy = v[..., axes]
        speed = late.minimum_radius(xy[:-1], xy[1:])[0]
        turns = np.unwrap(np.arctan2(xy[:, 0, 1], xy[:, 0, 0]))
        step = np.degrees(abs(np.diff(turns))).max()
        ok = g.alive[0] and speed >= late.FLOORS[1] and step < 90.
        spin_ok, twist = late.electric_twist(v, e)
        direction = float(np.degrees(turns[-1]-turns[0])) if ok else None
        points = np.column_stack((self.times, pos[:, 0], v[:, 0], e[:, 0]))
        return dict(steps=len(pos)-1, local=bool(g.alive[0]), min_speed=float(speed), max_step=float(step),
                    points=points.round(10).tolist(), twist_resolved=bool(spin_ok[0]),
                    position=float(360*phi[-1, 0]) if g.alive[0] and clearance[0] > g.h/2 else None,
                    direction=direction, twist=float(360*twist[-1, 0]) if ok and spin_ok[0] else None)


def measure(n, step_scale, ref):
    cfg = replace(late.Trial(n).config(True), periods=3.)
    h = cfg.box_length/n
    width = round(c.WINDOW/h)
    corners = n/2+np.asarray(ref["centres"])/h-width/2
    if not np.allclose(corners, np.rint(corners), rtol=0, atol=1.e-7):
        raise ValueError("Both fixed boxes must lie on cell boundaries")
    corners = np.rint(corners).astype(int)
    # For these grids the dipole stability limit sets dt. Check it against
    # the solver and require every native step in the interval.
    dt, start = ref["dt"]*step_scale, ref["start"]
    steps = np.arange(round(start/dt), round((start+1)/dt)+1)
    decimate = {str(rate): {round((start+i/rate)/dt) for i in range(rate+1)} for rate in RATES}
    tracks = [{}, {}]
    count = 0

    def read(t, fields):
        nonlocal count
        step = steps[count]
        if abs(t-step*dt) > 1.e-9:
            raise ValueError("Unexpected integration step for the fixed-marker test")
        count += 1
        for j, corner in enumerate(corners):
            y = local_crop(fields, corner, width)
            u, S, E = local_transport(cfg, y, width)
            flow = np.concatenate((S, u[..., None]), axis=-1)
            electric = E*math.sqrt(cfg.share/2)
            for key in (*decimate, "native"):
                if key != "native" and step not in decimate[key]:
                    continue
                if key not in tracks[j]:
                    tracks[j][key] = Path(ref["markers"][j]["relative"], h, 1.e-6*u.max())
                tracks[j][key].sample(t, flow, electric)

    audit = pivot.evolve(cfg, steps*dt, read, step_scale=step_scale)
    if count != len(steps) or audit["dt"] != dt:
        raise ValueError("Incomplete native replay")
    return dict(config=asdict(cfg), step_scale=step_scale, audit=audit, reference=ref,
                tracks=[{key: path.result() for key, path in group.items()} for group in tracks])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=TRIALS)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--pack", action="store_true")
    args = parser.parse_args()
    torch.set_num_threads(1)
    CACHE.mkdir(exist_ok=True, parents=True)
    ref = load_reference()
    runs = {}
    for key, (n, scale) in TRIALS.items():
        if args.only and key not in args.only:
            continue
        out = CACHE/f"{key}.json"
        if not args.pack and not (args.reuse and out.exists()):
            print(f"Checking {key}", flush=True)
            start = time.perf_counter()
            data = measure(n, scale, ref)
            c.save(out, data)
            print(f"{key} {time.perf_counter()-start:.2f}s "
                  f"{[t['native']['direction'] for t in data['tracks']]}", flush=True)
        data = json.loads(out.read_text(encoding="utf8"))
        if (data.pop("reference") != ref or data["step_scale"] != scale or
                any("points" not in sample for track in data["tracks"] for sample in track.values()) or
                data["config"] != asdict(replace(late.Trial(n).config(True), periods=3.))):
            raise ValueError(f"Stale refinement {key}")
        runs[key] = data
    if not args.only:
        OUT.parent.mkdir(exist_ok=True)
        c.save(OUT, dict(reference=ref, rates=RATES, columns=COLUMNS, runs=runs))


if __name__ == "__main__":
    main()
