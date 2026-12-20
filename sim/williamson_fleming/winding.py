"""Measure actual one-cycle marker winding on fresh samples of the late vortex.

This is a necessary test for a double loop. A hit would still require crossing
times, position and full field return tests from the experiment plan.
"""
from __future__ import annotations

import math

import numpy as np

from sim.williamson_fleming.power_balance import adjacent_faces, face_flux
from sim.williamson_fleming.trace_energy import NUM_MARKERS, Tracers, seed_positions

PHASES = 8
STEPS = 128
START = 560.
TOLERANCE = .1
TARGET_TURNS = 2.
REQUIRED_WEIGHT = .8


class CycleTracers(Tracers):
    """Track both the greatest excursion and the signed turns at one period."""

    def __init__(self, pos, h, radius, floor):
        super().__init__(pos, h, radius, floor)
        self.peak = np.zeros(len(pos))
        self.positions = [self.pos.copy()]

    def step(self, before, after, dt):
        start = self.pos[:, :2].copy()
        super().step(before, after, dt)
        # Endpoints alone can miss a segment that passes through the axis.
        delta = self.pos[:, :2]-start
        length2 = (delta*delta).sum(-1)
        t = np.clip(-(delta*start).sum(-1)/np.maximum(length2, 1.e-30), 0, 1)
        distance = np.linalg.norm(start+t[:, None]*delta, axis=1)
        self.resolved &= distance > self.h/2
        self.peak = np.maximum(self.peak, abs(self.turns))
        self.positions.append(self.pos.copy())

    def peak_path(self, times):
        """Keep the entire path of the largest resolved excursion, including reversals."""
        valid = np.flatnonzero(self.alive & self.resolved)
        if not len(valid):
            return None
        marker = int(valid[np.argmax(self.peak[valid])])
        points = np.column_stack((times, [pos[marker] for pos in self.positions]))
        return dict(marker=marker, points=points.tolist())

    def result(self):
        valid = self.alive & self.resolved
        turns, peak = self.turns[valid], self.peak[valid]
        near = (abs(turns) >= TARGET_TURNS-TOLERANCE) & (abs(turns) <= TARGET_TURNS+TOLERANCE)
        return dict(resolved=int(valid.sum()), forward=int(np.sum(near & (turns > 0))),
                    backward=int(np.sum(near & (turns < 0))),
                    reached=int(np.sum(peak >= TARGET_TURNS-TOLERANCE)),
                    median_abs=float(np.median(abs(turns))) if len(turns) else None,
                    max_abs=float(np.max(abs(turns))) if len(turns) else None,
                    max_excursion=float(np.max(peak)) if len(turns) else None)


def velocity_fields(sim, region):
    """Form currents on the same centres and divide by u only after interpolation."""
    f = sim.transport_fields(region)
    u = f["em"]+f["osc"]+f["spring"]
    plus, minus = adjacent_faces(face_flux(sim, region))
    currents = {"centred": f["S_em"]+f["S_pair"], "faces": .5*(plus+minus)}
    return {key: np.concatenate((current, u[..., None]), axis=-1) for key, current in currents.items()}


def measure(sim, release, frequency, start=START):
    """Replay once. Use two time resolutions and both currents on the same seeds."""
    period = 1/frequency
    if period/STEPS < sim.dt or start+(1+(PHASES-1)*(2+1/PHASES))*period > sim.cfg.periods:
        raise ValueError("The solver clock or duration cannot resolve these cohorts")
    extent = math.ceil(sim.cfg.core/sim.h)+2
    sl = slice(sim.cfg.n//2-extent, sim.cfg.n//2+extent)
    inside = sim.core[sl, sl, sl]
    step, cohorts = 0, []
    best, path = -1., None
    for phase in range(PHASES):
        # Advance two extra periods between starts to spread samples in time.
        origin = start+phase*(2+1/PHASES)*period
        times = []
        for i in range(STEPS+1):
            goal = round((origin+i*period/STEPS)/sim.dt)
            sim.advance(goal-step)
            step = goal
            times.append(sim.t)
            fields = velocity_fields(sim, sl)
            if i == 0:
                u = fields["centred"][..., 3]
                pos = seed_positions(u, sim.h, sim.cfg.core)
                tracks = {name: [CycleTracers(pos, sim.h, sim.cfg.core, 1.e-6*u.max()) for _ in range(2)]
                          for name in fields}
                cohort = dict(start=sim.t, core=float(u[inside].sum(dtype=np.float64)*sim.h**3/release))
            else:
                for name, field in fields.items():
                    fine, coarse = tracks[name]
                    fine.step(previous[name], field, sim.t-prev_time)
                    if i % 2 == 0:
                        coarse.step(older[name], field, sim.t-older_time)
            previous, prev_time = fields, sim.t
            if i % 2 == 0:
                older, older_time = fields, sim.t
        cohort["end"] = sim.t
        for name, pair in tracks.items():
            cohort[name] = [group.result() for group in pair]
            for stride, (group, stats) in enumerate(zip(pair, cohort[name]), start=1):
                peak = stats["max_excursion"]
                if peak is not None and peak > best:
                    best = peak
                    path = dict(cohort=phase, current=name, steps=STEPS//stride,
                                **group.peak_path(times[::stride]))
        cohorts.append(cohort)
    return dict(frequency=frequency, steps=[STEPS, STEPS//2], target=TARGET_TURNS, tolerance=TOLERANCE,
                markers=NUM_MARKERS, required_weight=REQUIRED_WEIGHT, cohorts=cohorts, peak_path=path)
