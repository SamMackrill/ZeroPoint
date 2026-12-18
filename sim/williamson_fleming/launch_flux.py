"""Resolve the sub-period launch pulse before averaging it for the lab's coarser clocks."""
import json
import math

import numpy as np
import torch

from sim.williamson_fleming.transport import NORMALS, cases, interpolate
from sim.williamson_fleming.trapped_states import TrapSim, match_initial_energy
from sim.williamson_fleming.vortex_lab import OUT, TARGET


def launch(cfg):
    sim = TrapSim(cfg)
    release = match_initial_energy(sim, TARGET)
    extent = math.ceil(cfg.core/sim.h) + 2
    region = slice(cfg.n//2 - extent, cfg.n//2 + extent)
    area = 4 * math.pi * cfg.core**2 / release
    data = []
    # Include both sides of the final half-bin centred at 1 T0.
    while sim.t < 1.26:
        S = sim.centred(region)["S"]
        radial = (interpolate(S, cfg.core*NORMALS, sim.h)*NORMALS).sum(-1)
        data.append([sim.t, area*radial.clip(min=0).mean(), area*(-radial).clip(min=0).mean()])
        sim.step()
    return np.array(data).round(10).tolist()


def resolve_launch(rows, dense):
    """Replace radial rates at 0..1 T0 with means over centred output bins, clipped at release."""
    times = np.array([row[0] for row in rows])
    t, out, inward = np.array(dense).T
    for i in np.flatnonzero(times < 1.01):
        left = (times[i-1] + times[i])/2 if i else 0.
        right = (times[i] + times[i+1])/2
        if right > t[-1]:
            raise ValueError("insufficient launch samples")
        knots = np.r_[left, t[(t>left) & (t<right)], right]
        for col, points in ((5, out), (6, inward)):
            values = np.interp(knots, t, points)
            integral = ((values[1:]+values[:-1]) * np.diff(knots)).sum()/2
            rows[i][col] = round(float(integral / (right-left)), 9)


if __name__ == "__main__":
    torch.set_num_threads(1)
    data = {name: launch(cfg) for name, cfg in cases().items()}
    (OUT/"launch_flux.json").write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8")
