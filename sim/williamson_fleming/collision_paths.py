"""Do energy markers in either collision remnant wind twice in a launch period?

Use a fresh integration, including two meshes outside the replay pair. Select
centres using energy alone at the start of each window. Freeze both axes before
advecting markers. No part of the measurement drives the evolution.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import collisions as c
from sim.williamson_fleming.solver_3d import run_3d_simulation
from sim.williamson_fleming.trace_energy import NUM_MARKERS, seed_positions
from sim.williamson_fleming.winding import CycleTracers, STEPS, TARGET_TURNS, TOLERANCE

GRIDS = (48, 64, 80, 96)
STARTS = (7., 23.)
CACHE = c.CACHE.parent / "collision_paths"
OUT = c.OUT.with_name("collision_paths.json")


def centres(energy, h, length):
    """Order the two peak windows geometrically, independently of tiny energy differences."""
    width = round(length/h)
    if not math.isclose(width*h, length):
        raise ValueError("Search windows require whole cells")
    found = c.two_windows(energy, width)
    corners = sorted((corner for _, corner in found), key=lambda q: (q[2], q[0], q[1]))
    xyz = (np.asarray(corners)+width/2)*h-c.LIMIT
    gap = np.linalg.norm(np.maximum(abs(xyz[0]-xyz[1])-length, 0.))
    return corners, dict(side=length, weaker=found[1][0]*h**3, gap=round(float(gap), 10),
                         centres=xyz.round(10).tolist())


def travel_limit(group):
    """Necessary travel distance for winding around *any* fixed straight axis.

    Along the measured polyline, ds >= rho |d phi|. For an axis that stays
    at least h/2 away from every segment, total absolute turns <= L/(pi h).
    Use all surviving paths, even ones that crossed the original beam axis.
    Exceeding the distance threshold alone does not demonstrate rotation.
    """
    points = np.asarray(group.positions)[:, group.alive]
    lengths = np.linalg.norm(np.diff(points, axis=0), axis=-1).sum(axis=0)
    limit = math.pi*group.h*(TARGET_TURNS-TOLERANCE)
    return dict(local=int(len(lengths)), min_length=limit,
                longest=float(lengths.max()) if len(lengths) else None,
                long_enough=int(np.count_nonzero(lengths >= limit)))


class LocalTracks:
    """Full-step and half-cadence tracers in one fixed inscribed sphere."""
    def __init__(self, corner, h, energy):
        width = round(c.WINDOW/h)
        self.slice = tuple(slice(i-1, i+width+1) for i in corner)
        if any(sl.start < 0 or sl.stop > len(energy) for sl in self.slice):
            raise ValueError("Need a one-cell interpolation halo around each box")
        u = energy[self.slice]
        radius = c.WINDOW/2
        pos = seed_positions(u, h, radius)
        self.groups = [CycleTracers(pos, h, radius, u.max()*1.e-6) for _ in range(2)]
        self.previous = [None, None]

    def sample(self, i, times, energy, flow):
        field = np.concatenate((flow[self.slice], energy[self.slice][..., None]), axis=-1)
        for j, group in enumerate(self.groups):
            stride = j+1
            if i % stride == 0:
                if i:
                    group.step(self.previous[j], field, times[i]-times[i-stride])
                self.previous[j] = field

    def result(self, times):
        fine, coarse = self.groups
        return dict(fine={**fine.result(), **travel_limit(fine)},
                    coarse={**coarse.result(), **travel_limit(coarse)},
                    path=fine.peak_path(times))


def measure(cfg):
    sl, h = c.region(cfg), cfg.box_length/cfg.n
    requested = [start+i/STEPS for start in STARTS for i in range(STEPS+1)]
    cohorts, tracks, times = [], [], []
    count = 0

    def record(snap, fields):
        nonlocal count
        i = count % (STEPS+1)
        count += 1
        em, dip = c.energy_maps(cfg, fields, sl)
        energy = em+dip
        if not i:
            times.clear()
            tracks.clear()
            corners, start = centres(energy, h, c.WINDOW)
            cohorts.append(dict(start=snap.t, boxes=start))
            tracks.extend(LocalTracks(corner, h, energy) for corner in corners)
        times.append(snap.t)
        for track in tracks:
            track.sample(i, times, energy, snap.S[sl, sl, sl])
        if i == STEPS:
            # Check how much the apparent separation depends on the measurement size.
            windows = [centres(energy, h, side)[1] for side in (c.WINDOW/2, c.WINDOW, 1.5*c.WINDOW)]
            cohorts[-1].update(end=snap.t, region=float(energy.sum(dtype=np.float64)*h**3),
                               windows=windows, tracks=[track.result(times) for track in tracks])

    result = run_3d_simulation(cfg, on_sample=record, sample_times=requested)
    if count != len(requested) or result["delta_U"] > .001:
        raise ValueError("Incomplete or unbalanced trajectory recording")
    for cohort in cohorts:
        cohort["region"] /= result["U0"]
        for boxes in [cohort["boxes"], *cohort["windows"]]:
            boxes["weaker"] /= result["U0"]
    return dict(config=asdict(cfg), release=result["U0"], dt=result["dt"], error=result["delta_U"],
                cohorts=cohorts)


def cases():
    for n in GRIDS:
        for same in (True, False):
            cfg = replace(c.MEDIA["soft"], n=n, periods=24., n_snapshots=9, same_helicity=same)
            yield f'{n}_{"same" if same else "opposite"}', cfg


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse", action="store_true", help="Resume this version's cached measurements")
    parser.add_argument("--pack", action="store_true", help="Package previously recorded measurements")
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(1)
    runs = {}
    for key, cfg in cases():
        path = CACHE/f"{key}.json"
        if not args.pack and not (args.reuse and path.exists()):
            print(f"Recording {key}", flush=True)
            start = time.perf_counter()
            data = measure(cfg)
            c.save(path, data)
            for cohort in data["cohorts"]:
                peak = max(track["fine"]["max_excursion"] or 0. for track in cohort["tracks"])
                print(f"{key} t={cohort['end']:.3f}, region {cohort['region']:.6f}, "
                      f"max excursion {360*peak:.3f} degrees", flush=True)
            print(f"Elapsed {time.perf_counter()-start:.1f}s", flush=True)
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["config"] != asdict(cfg) or any(
                "long_enough" not in track[rate] for cohort in data["cohorts"]
                for track in cohort["tracks"] for rate in ("fine", "coarse")):
            raise ValueError(f"Stale {key} path recording")
        runs[key] = data
    c.save(OUT, dict(steps=STEPS, markers=NUM_MARKERS, target=TARGET_TURNS, tolerance=TOLERANCE, runs=runs))


if __name__ == "__main__":
    main()
