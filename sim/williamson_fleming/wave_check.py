"""A smooth travelling wave with known phase speed and energy current.

Use one circularly polarised wavelength in the periodic 3D box. The amplitude
is constant so the nonlinear restoring coefficient is constant too. The
continuum solution has no grid or time-step parameters. See neighbours.md.
"""
from __future__ import annotations

from dataclasses import replace
import math

import numpy as np
import torch

from sim.williamson_fleming.power_balance import face_flux
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim

SIZES = (8, 16, 32, 64)
LAWS = ("active", "native")
AMPLITUDE = 1.


def continuum(cfg: TrapConfig, amplitude: float = AMPLITUDE):
    """Lower-frequency branch for the spring weighted by both openings."""
    if cfg.bond not in LAWS or amplitude <= 0:
        raise ValueError("The wave needs positive amplitude and an opening-weighted spring")
    q = amplitude**2
    k = math.tau/cfg.box
    w0_sq = (math.tau*cfg.f0)**2
    g = w0_sq*(1-cfg.share)
    w = q/(1+q)
    # d(q w²)/dq accounts for the dependence of both endpoints on q.
    gradient = (cfg.coupling*k)**2 * (w**2 + 2*q*w/(1+q)**2)
    restoring = w0_sq*(1-cfg.zeta+cfg.zeta/(1+q)) + gradient
    b = cfg.share*restoring + g + k*k
    omega_sq = 2*restoring*k*k/(b + math.sqrt(b*b-4*cfg.share*restoring*k*k))
    omega = math.sqrt(omega_sq)
    e = (restoring-omega_sq)/g  # E = e p
    em = .5*q*(cfg.share+k*k/omega_sq)*e*e
    potential = w0_sq*((1-cfg.zeta)*q + cfg.zeta*math.log1p(q))
    energy = em + (omega_sq*q+potential+(cfg.coupling*k*w)**2*q)/(2*g)
    current = q*k*e*e/omega + q*cfg.coupling**2*w*w*k*omega/g
    return dict(k=k, omega=omega, electric_ratio=e, energy_density=energy, current=current,
                phase_speed=omega/k, energy_speed=current/energy)


def measure(base, law, n):
    cfg = replace(base, n=n, box=1., absorber=0., core=.4, match_maxwell=False,
                  bond=law, coupling=.08, dtype="float64")
    ref = continuum(cfg)
    k, omega, e = ref["k"], ref["omega"], ref["electric_ratio"]
    sim = TrapSim(cfg)
    phase = torch.from_numpy(k*sim.xv)

    def transverse(angle):
        return [(AMPLITUDE*x).expand(n, n, n).contiguous() for x in (angle.cos(), angle.sin(), 0*angle)]

    # Ex and Ey lie on the z vertices, Bx and By half a step further along.
    px, py, pz = transverse(phase)
    sim.p = [px.clone(), py.clone(), pz]
    sim.v = [omega*py, -omega*px, pz.clone()]
    sim.D = [(1+cfg.share*e)*component for component in sim.p]
    bx, by, bz = transverse(phase+k*sim.h/2)
    sim.B = [-k*e/omega*by, k*e/omega*bx, bz]
    initial = sim.energy()

    # Observe the rotation as it happens so the final angle cannot alias
    # a whole cycle to zero. Compare at the actual time of the last step.
    angles = [0.]
    step = 0
    for i in range(1, 17):
        goal = round(i*math.tau/(16*omega*sim.dt))
        sim.advance(goal-step)
        step = goal
        sim._ensure_host()
        x, y, _ = sim._p
        angles.append(math.atan2(float((x*py-y*px).mean()), float((x*px+y*py).mean())))
    phase_speed = float(np.unwrap(angles)[-1])/(k*sim.t)
    final = sim.energy()
    density = final/cfg.box**3
    energy_speed = float(face_flux(sim)[..., 2].mean())/density
    fields = sim.transport_fields()
    centred_speed = float((fields["S_em"]+fields["S_pair"])[..., 2].mean())/density
    expected = transverse(phase-omega*sim.t)
    error = math.sqrt(sum(float((a-b).square().mean()) for a, b in zip(sim.p, expected)))/AMPLITUDE
    return dict(n=n, dt=sim.dt, t=sim.t, phase_speed=phase_speed, energy_speed=energy_speed,
                centred_speed=centred_speed, polarisation_error=error, energy_drift=final/initial-1)


def run(base):
    sample = replace(base, box=1., bond="active", coupling=.08)
    results = {law: [measure(base, law, n) for n in SIZES] for law in LAWS}
    return dict(reference=continuum(sample), amplitude=AMPLITUDE, coupling=sample.coupling,
                box=sample.box, dtype="float64", results=results)
