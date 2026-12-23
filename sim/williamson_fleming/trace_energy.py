"""Advect energy tracers in the live 3D vortex and record transport for the lab."""
import base64
import gzip
import json
from dataclasses import replace

import numpy as np
import torch

from sim.williamson_fleming.transport import COLUMNS, diagnostics, interpolate
from sim.williamson_fleming.trapped_states import TrapSim, match_initial_energy
from sim.williamson_fleming.vortex_lab import OUT, TARGET, runs

NUM_MARKERS = 256
SAMPLES = 32
DISPLAY = 8


def seed_positions(volume, h, radius, count=NUM_MARKERS):
    """One deterministic, stratified sample from the core energy distribution."""
    rng = np.random.default_rng(7)
    axis = (np.arange(len(volume)) - (len(volume)-1)/2) * h
    xyz = np.stack(np.meshgrid(axis, axis, axis, indexing="ij"), axis=-1)
    inside = (xyz**2).sum(-1) < radius**2
    cdf = np.cumsum(volume[inside])
    indices = np.searchsorted(cdf, (np.arange(count)+rng.random(count)) * cdf[-1]/count)
    centres = xyz[inside][indices]
    points = centres + rng.uniform(-h/2, h/2, centres.shape)
    outside = np.linalg.norm(points, axis=1) >= radius
    points[outside] = centres[outside]
    return points


class Tracers:
    """Equal-weight markers with absorbing exits. Stop rather than extrapolating weak flow."""
    def __init__(self, pos, h, radius, floor):
        self.pos = pos.copy()
        self.h, self.radius, self.floor = h, radius, floor
        self.alive = np.ones(len(pos), dtype=bool)
        self.turns = np.zeros(len(pos))
        self.resolved = np.linalg.norm(pos[:, :2], axis=1) > h/2
        self.exited = 0

    def step(self, before, after, dt):
        # Midpoint rule on trilinear S and u. Interpolate the two fields before division.
        ids = np.flatnonzero(self.alive)
        if not len(ids):
            return
        p = self.pos[ids]
        start = interpolate(before, p, self.h)
        mid = p + 0.5*dt*start[:, :3] / np.maximum(start[:, 3:], self.floor)
        good = (start[:, 3] > self.floor) & (np.linalg.norm(mid, axis=1) < self.radius)
        self.exited += int(np.sum(~good & (start[:, 3] > self.floor)))
        self.alive[ids[~good]] = False
        if not good.any():
            return
        ids, p, mid = ids[good], p[good], mid[good]
        sample = 0.5*(interpolate(before, mid, self.h) + interpolate(after, mid, self.h))
        end = p + dt*sample[:, :3] / np.maximum(sample[:, 3:], self.floor)
        good = (sample[:, 3] > self.floor) & (np.linalg.norm(end, axis=1) < self.radius)
        self.exited += int(np.sum(~good & (sample[:, 3] > self.floor)))
        self.alive[ids[~good]] = False
        ids, p, end = ids[good], p[good], end[good]
        self.pos[ids] = end
        # Endpoints alone can miss a segment that passes through the axis, so test its closest point.
        a, d = p[:, :2], end[:, :2]-p[:, :2]
        t = np.clip(-(d*a).sum(-1)/np.maximum((d*d).sum(-1), 1.e-30), 0, 1)
        self.resolved[ids] &= np.linalg.norm(a+t[:, None]*d, axis=1) > self.h/2
        self.turns[ids] += np.arctan2(p[:, 0]*end[:, 1]-p[:, 1]*end[:, 0],
                                     (p[:, :2]*end[:, :2]).sum(-1)) / (2*np.pi)

    def summary(self):
        valid = self.alive & self.resolved
        winding = np.abs(self.turns[valid])
        return dict(alive=int(self.alive.sum()), exited=self.exited, resolved=int(valid.sum()),
                    median_signed_turns=float(np.median(self.turns[valid])) if len(winding) else None,
                    median_abs_turns=float(np.median(winding)) if len(winding) else None,
                    max_abs_turns=float(winding.max()) if len(winding) else None)

    def packed(self):
        # Byte 255 marks a terminated path. Quantization happens after integration.
        data = np.rint((self.pos/self.radius+1)*127).astype(np.uint8)
        data[~self.alive] = 255
        return data.tobytes()


def trace(cfg, start=0, audit=None):
    sim = TrapSim(cfg)
    release = match_initial_energy(sim, TARGET)
    extent = max(11, int(np.ceil(cfg.core/sim.h))+2)
    region = slice(cfg.n//2-extent, cfg.n//2+extent)
    series, frames, checks = [], [], {}
    step = 0
    for k in range(int(cfg.periods*SAMPLES)+1):
        target = round((start + k/SAMPLES)/sim.dt)
        sim.advance(target-step)
        step = target
        row, u, S = diagnostics(sim, release, region)
        if audit is not None:
            audit(sim, release, region, row)
        field = np.concatenate((S, u[..., None]), axis=-1)
        if not k:
            pos = seed_positions(u, sim.h, cfg.core)
            fine, coarse = [Tracers(pos, sim.h, cfg.core, 1e-6*u.max()) for _ in range(2)]
        else:
            fine.step(prev, field, sim.t-prev_t)
            if not k % 2:
                coarse.step(older, field, sim.t-older_t)
        prev, prev_t = field, sim.t
        if not k % 2:
            older, older_t = field, sim.t
        if not k % (SAMPLES//DISPLAY):
            frames.append(fine.packed())
            series.append([round(float(x), 9) for x in row])
        if k/SAMPLES in (4, 20, 40, 80):
            checks[str(k//SAMPLES)] = [fine.summary(), coarse.summary()]
            print(cfg.match_maxwell, k//SAMPLES, checks[str(k//SAMPLES)], flush=True)
    return dict(columns=COLUMNS, rows=series, checks=checks, n=NUM_MARKERS, release=release,
                start=start, samples=SAMPLES, display=DISPLAY,
                paths=base64.b64encode(gzip.compress(b"".join(frames), mtime=0)).decode("ascii"))


if __name__ == "__main__":
    torch.set_num_threads(1)
    for start in (0, 560):
        for name, match in (("matched", True), ("plain", False)):
            result = trace(replace(next(runs()), match_maxwell=match), start)
            suffix = "_late" if start else ""
            path = OUT / f"tracers_{name}{suffix}.json"
            path.write_text(json.dumps(result, allow_nan=False, separators=(",", ":"))+"\n", encoding="utf-8")
