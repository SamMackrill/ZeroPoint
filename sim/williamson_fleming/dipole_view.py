"""A recorded plane of neighbouring dipoles on the tracer replay clock."""
from __future__ import annotations

import base64
from dataclasses import replace
import gzip
import json

import numpy as np
import torch

from sim.williamson_fleming.trace_energy import DISPLAY
from sim.williamson_fleming.trapped_states import TrapSim, _edges_to_centres_np, match_initial_energy
from sim.williamson_fleming.vortex_lab import TARGET

SIDE = 8
OFFSET = 2  # z = 2.5 h = 0.15 lambda0


def pack_plane(p, v):
    """Bound lengths for display. Record the sign of the true axial spin before quantizing."""
    magnitude = np.linalg.norm(p, axis=-1)
    size = magnitude*np.linalg.norm(v, axis=-1)
    direction = p / np.sqrt(1+magnitude[..., None]**2)
    axis = np.cross(p, v)[..., 2]
    spin = np.divide(axis, size, out=np.zeros_like(axis), where=size > 1e-8)
    channels = np.concatenate([direction, spin[..., None]], axis=-1)
    return np.rint(127*channels.clip(-1, 1)).astype(np.int8).tobytes()


def capture(cfg):
    sim = TrapSim(cfg)
    release = match_initial_energy(sim, TARGET)
    mid = cfg.n//2
    region = slice(mid-SIDE//2, mid+SIDE//2)
    z = SIDE//2+OFFSET

    def sample(q):
        return _edges_to_centres_np(*(x.numpy() for x in q), sl=region)[:, :, z, :]

    recordings = []
    step = 0
    for start in (0, 560):
        frames, checkpoints = [], []
        for i in range(80*DISPLAY+1):
            goal = round((start+i/DISPLAY)/sim.dt)
            sim.advance(goal-step)
            step = goal
            sim._ensure_host()
            frames.append(pack_plane(sample(sim._p), sample(sim._v)))
            if not i % (10*DISPLAY):
                core = sim.yee_energy_density()[sim.core].sum(dtype=np.float64)
                checkpoints.append(float(core*sim.h**3/release))
        payload = gzip.compress(b"".join(frames), compresslevel=6, mtime=0)
        recordings.append(dict(side=SIDE, start=start, z=(OFFSET+.5)*sim.h, display=DISPLAY,
                               core=checkpoints, blob=base64.b64encode(payload).decode("ascii")))
    return recordings


def record_planes(only=(), reuse=False):
    from sim.williamson_fleming.run_neighbours import TRACE_CASES, save
    from sim.williamson_fleming.transport import cases
    from sim.williamson_fleming.vortex_lab import OUT

    base = cases()["matched56"]
    settings = {"matched": base, "plain": cases()["plain56"]}
    for name, (law, speed) in TRACE_CASES.items():
        settings[name] = replace(base, bond=law, coupling=speed)
    if not set(only).issubset(settings):
        raise ValueError(f"Plane captures require one of {tuple(settings)}")
    path = OUT/"dipole_planes.json"
    result = json.loads(path.read_text(encoding="utf-8")) if (reuse or only) and path.exists() else {}
    for name in only or settings:
        cfg = settings[name]
        if reuse and all(result.get("tracers_"+name+suffix, {}).get("side") == SIDE and
                         result["tracers_"+name+suffix]["display"] == DISPLAY for suffix in ("", "_late")):
            continue
        for suffix, capture_data in zip(("", "_late"), capture(cfg)):
            result["tracers_"+name+suffix] = capture_data
            print(name, capture_data["start"], capture_data["core"][-1], flush=True)
        save(result, path)


if __name__ == "__main__":
    torch.set_num_threads(1)
    record_planes()
