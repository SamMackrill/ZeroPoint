"""Several pairs per cell, each with its own life clock (Phase 2d).

Phase 2b kept one representative pair per cell, so every pair in a cell changed over at once. Here each
Yee edge holds K pairs. Pair k carries q_k and u_k scaled as if it were the whole cell, so that

    p = mean_k q_k        du_k/dt = g E - w0^2 F(q_k) q_k        mechanical energy = mean_k [u_k^2/2g + V(q_k)]

With all K pairs equal and no renewal this is exactly the one-pair medium.

Each pair lives for a fixed time `lifetime` (in T0) and starts at a random age, so the pairs in a cell
are at different stages of their lives. When its time is up, a pair ends by one of three rules:

    gate     it waits until a successor can take its energy exactly (successor born at q = 0,
             opening the way the surrounding field drives it). This is Phase 2b's energy pressure.
             With `death_window`, it must also be nearly closed: |sin| of its phase at most that.
    closure  it waits for its own ends to meet (q_k crossing zero), and the successor takes over there.
    vanish   it disappears on time, with its energy, and the successor starts at rest (the plan's R2 rule).

The new pair's clock starts at its birth, so a pair that waited carries no debt into the next life.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.solver_3d import (
    _edge_mix_avg, _edge_p2_components, _edges_to_centres, _faces_to_centres, _potential_V_1d,
    _softening_F_1d, _yee_curl_B,
)
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim, _edges_to_centres_np

DEATHS = ("gate", "closure", "vanish")


class EnsembleSim(TrapSim):
    _use_trap_gpu: bool = False

    @staticmethod
    def _base_energy_fn():
        return EnsembleSim.energy

    def __init__(self, cfg: TrapConfig):
        if cfg.charge or cfg.coupling or cfg.dressed or cfg.direction != "none":
            raise ValueError("several pairs per cell are not combined with a charge, coupling, dressed start or Phase 2b renewal")
        if cfg.lifetime > 0.0 and cfg.death not in DEATHS:
            raise ValueError(cfg.death)
        super().__init__(cfg)
        K = self.K = cfg.pairs
        self._q = [x.unsqueeze(0).repeat(K, 1, 1, 1) for x in self._p]
        self._u = [x.unsqueeze(0).repeat(K, 1, 1, 1) for x in self._v]
        self.damp_k = [d.unsqueeze(0) for d in self.damp_e]
        self.inside_k = [m.unsqueeze(0).expand(K, -1, -1, -1) for m in self.inside]
        self.tau = cfg.lifetime
        self._age = [torch.rand(q.shape, generator=self.gen, dtype=self.dt_type) * self.tau for q in self._q] if self.tau > 0 else None
        self.omega = math.pi / cfg.half_cycle  # the state's own angular frequency
        self.deaths = 0
        self.phase_sum = self.phase_weight = 0.0  # energy-weighted |sin| of the phase at death (0 = ends together)
        self.wait_sum = 0.0
        self.lost = 0.0
        self._host_valid = True
        self._gpu_valid = False
        if gpu_available(cfg.dtype):
            from sim.williamson_fleming.gpu_ensemble import EnsembleGPU
            self._gpu = EnsembleGPU(self)
            self._gpu_valid = True

    @property
    def q(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._q

    @q.setter
    def q(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._q = val
        self._p = [q.mean(0) for q in val]
        self._host_valid = True
        self._gpu_valid = False

    @property
    def u(self) -> list[torch.Tensor]:
        self._ensure_host()
        self._gpu_valid = False
        return self._u

    @u.setter
    def u(self, val: list[torch.Tensor]) -> None:
        self._ensure_host()
        self._u = val
        self._v = [u.mean(0) for u in val]
        self._host_valid = True
        self._gpu_valid = False

    @property
    def age(self) -> list[torch.Tensor] | None:
        if self._age is None:
            return None
        self._ensure_host()
        self._gpu_valid = False
        return self._age

    @age.setter
    def age(self, val: list[torch.Tensor] | None) -> None:
        self._ensure_host()
        self._age = val
        if val is not None and self._gpu is not None:
            self._gpu.ensure_age_buffers(self)
        self._host_valid = True
        self._gpu_valid = False

    def _sync(self) -> None:
        self._p = [q.mean(0) for q in self._q]
        self._v = [u.mean(0) for u in self._u]

    def _accelerate(self, dt: float) -> None:
        E = self.E()
        if self.cfg.zeta == 0.0:
            F = [1.0, 1.0, 1.0]
        else:
            F = [x / 3.0 for x in _edge_mix_avg(*[_softening_F_1d(q, self.cfg.zeta, 1.0) for q in _edge_p2_components(*self._q)])]
        self._u = [u + dt * (self.g * e - self.w0**2 * f * q) for u, e, f, q in zip(self._u, E, F, self._q)]
        self._v = [u.mean(0) for u in self._u]

    def step(self) -> None:
        if self._gpu is not None:
            self._ensure_gpu()
            self._gpu.step_physics(self)
            self._host_valid = False
            self.t += self.dt
            if self._age is not None:
                self._gpu.expire(self)
            return
        dt = self.dt
        self._curl_b_step(0.5 * dt)
        self._accelerate(0.5 * dt)
        before = [q.clone() for q in self._q]
        self._D = [d + dt * c for d, c in zip(self._D, _yee_curl_B(*self._B, self.ih))]
        self._q = [q + dt * u for q, u in zip(self._q, self._u)]
        self._sync()
        self._curl_b_step(0.5 * dt)
        self._accelerate(0.5 * dt)
        self._D = [a * k for a, k in zip(self._D, self.damp_e)]
        self._q = [a * k for a, k in zip(self._q, self.damp_k)]
        self._u = [a * k for a, k in zip(self._u, self.damp_k)]
        self._B = [a * k for a, k in zip(self._B, self.damp_b)]
        self._sync()
        self.t += dt
        if self._age is not None:
            self._expire(before)

    def _expire(self, before: list[torch.Tensor]) -> None:
        if self._gpu is not None:
            self._ensure_gpu()
            self._gpu.expire(self, before_tensors=before)
            self._host_valid = False
            return
        cfg, K = self.cfg, self.K
        for i in range(3):
            self.age[i] += self.dt
        due = [self.inside_k[i] & (self.age[i] >= self.tau) for i in range(3)]
        if not any(bool(d.any()) for d in due):
            return
        u_before, mech_before = self.energy(), self.mechanical()
        saved = ([q.clone() for q in self.q], [u.clone() for u in self.u],
                 [a.clone() for a in self.age], (self.deaths, self.phase_sum, self.phase_weight, self.wait_sum))
        curl = _yee_curl_B(*self.B, self.ih)
        born = []
        for k in range(K):  # one pair at a time, so each handover sees the field the last one left
            E = self.E()
            p2 = _edge_p2_components(*[q[k] for q in self.q])
            for i in range(3):
                q, u = self.q[i][k], self.u[i][k]
                fire = due[i][k]
                if cfg.death == "closure":
                    fire = fire & (before[i][k] * q <= 0.0)
                if not bool(fire.any()):
                    continue
                phase = q.abs() / torch.sqrt(q * q + (u / self.omega) ** 2).clamp(min=1e-30)
                if cfg.death == "gate" and cfg.death_window > 0.0:
                    fire = fire & (phase <= cfg.death_window)
                    if not bool(fire.any()):
                        continue
                if cfg.death == "vanish":
                    speed, way = torch.zeros_like(u), torch.ones_like(u)
                else:
                    freed = _potential_V_1d(p2[i], self.w0, self.g, cfg.zeta, 1.0) - _potential_V_1d(
                        torch.clamp(p2[i] - q * q, min=0.0), self.w0, self.g, cfg.zeta, 1.0)
                    e_new = E[i] + q / (K * self.s)
                    # (1/K) u_new^2 / 2g = (1/K) (u^2 / 2g + freed) + s (E^2 - E_new^2) / 2
                    u2 = u * u + 2.0 * self.g * freed + K * self.g * self.s * (E[i] ** 2 - e_new**2)
                    fire = fire & (u2 >= 0.0)
                    speed, way = torch.sqrt(torch.clamp(u2, min=0.0)), torch.sign(curl[i])
                    way = torch.where(way == 0.0, torch.ones_like(way), way)
                weight = (u * u)[fire]
                self.phase_sum += float((weight * phase[fire]).sum())
                self.phase_weight += float(weight.sum())
                self.wait_sum += float((self.age[i][k] - self.tau)[fire].sum())
                self.deaths += int(fire.sum())
                self.q[i][k] = torch.where(fire, torch.zeros_like(q), q)
                self.u[i][k] = torch.where(fire, way * speed, u)
                self.age[i][k] = torch.where(fire, torch.zeros_like(q), self.age[i][k])
                born.append((i, k, fire))
            self._sync()
        if cfg.death == "vanish":
            # The pairs' own energy, from the same isotropic potential as energy(), so it includes how removing
            # one component changes the |p|^2 that the neighbouring edges see. The field's change is separate:
            # it shows in renewal_work.
            self.lost += mech_before - self.mechanical()
        elif born:
            # The handover above prices each pair from its own potential, which leaves out how removing one
            # component shifts the |p|^2 seen by the neighbouring edges. The newborns pay that difference out
            # of their own kinetic energy, so the total is exactly unchanged. If they cannot pay it, the
            # whole step's handovers are undone and the pairs wait for the next step.
            kinetic = sum(float((self.u[i][k][m] ** 2).sum()) for i, k, m in born) / (2.0 * self.g * self.K) * self.h**3
            excess = self.energy() - u_before
            if excess > kinetic + 1e-12 * abs(u_before):  # (a rounding-level excess is not worth undoing)
                q0, u0, a0, counts = saved
                self.q, self.u, self.age = q0, u0, a0
                self.deaths, self.phase_sum, self.phase_weight, self.wait_sum = counts
                self._sync()
                self.rolled_back += 1
            elif kinetic > 0.0:
                r = math.sqrt(max(0.0, 1.0 - excess / kinetic))
                for i, k, m in born:
                    self.u[i][k] = torch.where(m, r * self.u[i][k], self.u[i][k])
                self._sync()
                self.correction += abs(excess)
        self.renewal_work += self.energy() - u_before

    def mechanical(self) -> float:
        """The pairs' own energy, kinetic plus the isotropic potential, as energy() counts it."""
        if self._gpu is not None:
            self._ensure_gpu()
            return self._gpu.mechanical(self)
        mech = sum(float((x * x).sum()) for x in self._u) / (2.0 * self.g)
        mech += sum(float(_potential_V_1d(q, self.w0, self.g, self.cfg.zeta, 1.0).sum()) for q in _edge_p2_components(*self._q)) / 3.0
        return mech / self.K * self.h**3

    def energy(self, raw: bool = False) -> float:
        if self._gpu is not None:
            self._ensure_gpu()
            return self._gpu.energy(self, raw=raw)
        E = self.E()
        u = 0.5 * self.s * sum(float((x * x).sum()) for x in E) + 0.5 * sum(float((x * x).sum()) for x in self._B)
        return u * self.h**3 + self.mechanical()

    def _mechanical_edges(self) -> list[torch.Tensor]:
        # Average energies over the K independent pairs, never their velocities.
        return [
            (u.square() / (2 * self.g) + _potential_V_1d(q2, self.w0, self.g, self.cfg.zeta, 1.0) / 3).mean(0)
            for u, q2 in zip(self._u, _edge_p2_components(*self._q))
        ]

    def centred(self, region: slice | None = None):
        f = super().centred(region=region)  # fields, and p and v as the cell means
        mech = 0.0
        for k in range(self.K):
            q = _edges_to_centres_np(*[x[k].numpy() for x in self._q], sl=region)
            u = _edges_to_centres_np(*[x[k].numpy() for x in self._u], sl=region)
            y2 = (q * q).sum(-1)
            if self.cfg.zeta == 0.0:
                pot = (self.w0**2 / (2.0 * self.g)) * y2
            else:
                pot = (self.w0**2 / (2.0 * self.g)) * ((1.0 - self.cfg.zeta) * y2 + self.cfg.zeta * np.log1p(y2))
            mech = mech + ((u * u).sum(-1) / (2.0 * self.g) + pot) / self.K
        f["u"] = f["u_em"] + mech
        return f

    def scale(self, r: float) -> None:
        if self._gpu is not None:
            self._ensure_gpu()
            self._gpu.scale(r)
            self._host_valid = False
            return
        self._D, self._B = [x * r for x in self._D], [x * r for x in self._B]
        self._q, self._u = [x * r for x in self._q], [x * r for x in self._u]
        self._sync()

    def stats(self) -> dict[str, object]:
        n = max(self.deaths, 1)
        return {
            "pair_deaths": self.deaths,
            "death_phase": self.phase_sum / self.phase_weight if self.phase_weight > 0 else None,
            "death_wait": self.wait_sum / n / self.cfg.half_cycle,
            "energy_vanished": self.lost,
        }
