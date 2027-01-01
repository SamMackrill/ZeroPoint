"""Does a longer-range pull give the right mass and the right scalar resonance?

All energies are in GeV. A trial fermion mass M fixes the unit of momentum.
The boundary condition then *determines* the contact term needed for that M.
The scalar estimate is a separate output, using Hashimoto's zero-momentum
formula (hep-th/9805035, eq. 17), not a time-like pole calculation.
See reach.md for the equations and limitations.

    python -m sim.williamson_fleming.reach
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import chime, strength, weight
from .both import tidy

OUT = Path(__file__).with_name("output") / "reach.json"
ELECTRON = weight.WEIGHTS["electron"] * 1e-9
HEAVY = chime.READ["kinds"][-1][1]
CUTOFFS = (1e3, 1e6, 1e9, 1e12, 1e15, chime.PLANCK)
# Constant fractions of the long-range critical coupling. 1 is a limiting
# comparison, not an estimate of the strength of electricity.
FRACTIONS = (0., .005, .01, .02, .03, .05, .075, .1, .15, .2, .25,
             .3, .35, .4, .45, .5, .55, .6, .65, .7, .75, .8, .85,
             .9, .925, .95, .97, .98, .99, .995, .999, 1.)
SET = dict(electron=ELECTRON, heavy=HEAVY, cuts=list(CUTOFFS), fractions=list(FRACTIONS),
           atlas=chime.READ["ring"], cms=[125.08, .12], edge=weight.EDGE)


def leading(fraction, log_span):
    """Hashimoto eq. 20, M_H/M for constant coupling, using the leading high-energy term."""
    if not 0 <= fraction <= 1 or not log_span > 0:
        raise ValueError("expected a subcritical fraction and a cutoff above the mass")
    power = fraction / (1 + math.sqrt(1 - fraction))
    return math.sqrt(2 * (1 + math.exp(-2 * power * log_span)))


@lru_cache(maxsize=4)
def electric_table(intervals=2048):
    """Existing pair-count model. At high energies this extrapolates the rates in strength.py."""
    log_q = np.linspace(math.log(ELECTRON) - 14, math.log(chime.PLANCK), intervals + 1)
    c = np.array([1 / (weight.EDGE * strength.closer(1000 * math.exp(t))) for t in log_q])
    if not (0 < c.min() <= c.max() < 1):
        raise ArithmeticError("the electric interaction left the subcritical branch")
    return log_q, c


@dataclass(frozen=True)
class Result:
    mass: float
    cutoff: float
    central: float       # Sigma(0)/M
    source: float        # sigma/M
    contact: float       # dimensionless short-range coupling G
    critical: float      # Gc with the same long-range law
    excess: float        # (G-Gc)/Gc, tracked separately to avoid cancellation
    scalar: float        # curvature estimate in GeV


def _slope(state, inv_x, c):
    # x = (p/M)^2, t = log(p/M). The self energy b is h + c a/4.
    # v and d are derivatives of h and a with respect to the central value.
    h, a, v, d, num, den, linear, gap = state
    b, db = h + c*a/4, v + c*d/4
    w = b*b*inv_x
    f = 1/(1+w)
    g, dg = b*f, db*f*(2*f-1)
    # Track r=a/h in the linearised (massless) limit and its separation
    # from the massive solution. Subtracting the final couplings loses
    # the entire signal for an electron at a Planck-scale cutoff.
    r = a/h
    dr = 2*(1+c*linear/4)**2 - 2*linear
    diff = (c-2+c*c*(linear+r)/8)*gap + 2*w*f*(1+c*r/4)**2
    # Eq. 17. Integrate the derivative in the denominator by parts.
    return (-c*g/2, 2*(g-a), -c*dg/2, 2*(dg-d),
            b**3*db*f*f, b*b*f*f*(1+w/4), dr, diff)


def _advance(state, start, stop, law, step):
    """RK4 on the logarithmic grid, including midpoint samples of the running coupling."""
    n = math.ceil((stop-start)/step)
    dt = (stop-start)/n
    times = np.linspace(start, stop, 2*n+1)
    c = law(times).tolist()
    inv_x = np.exp(-2*times).tolist()
    for k in range(0, 2*n, 2):
        a = _slope(state, inv_x[k], c[k])
        b = _slope([x+dt*p/2 for x, p in zip(state, a)], inv_x[k+1], c[k+1])
        d = _slope([x+dt*p/2 for x, p in zip(state, b)], inv_x[k+1], c[k+1])
        e = _slope([x+dt*p for x, p in zip(state, d)], inv_x[k+2], c[k+2])
        state = [x+dt*(p+2*q+2*r+s)/6 for x, p, q, r, s in zip(state, a, b, d, e)]
    return state


def _normalise(law, start, step):
    """Choose Sigma(0) so that Sigma(M^2)=M, not Sigma(0)=M."""
    c_low, c_at_mass = law(np.array([start, 0.])).tolist()
    linear = 4/(1+math.sqrt(1-c_low))**2
    central = 1.
    for _ in range(8):
        initial = (central, 0., 1., 0., 0., 0., linear, linear)
        state = _advance(initial, start, 0., law, step)
        h, a, v, d = state[:4]
        residual = h+c_at_mass*a/4-1
        if abs(residual) < 1e-12:
            return central, state
        central -= residual/(v+c_at_mass*d/4)
    raise ArithmeticError("could not normalise the mass function")


def solve(mass, fraction, cuts=CUTOFFS, *, step=.02, infrared=-10., intervals=2048):
    """Return one result per increasing cutoff. Use 'electric' for the lab's running strength."""
    if not (0 < mass < cuts[0] and all(a < b for a, b in zip(cuts, cuts[1:]))
            and math.isfinite(cuts[-1]) and 0 < step <= .1 and infrared < 0):
        raise ValueError("invalid mass, cutoffs or logarithmic grid")
    if fraction == "electric":
        if cuts[-1] > chime.PLANCK or mass < ELECTRON or infrared < -14:
            raise ValueError("outside the electric table")
        log_q, coupling = electric_table(intervals)
        start = infrared + math.log(ELECTRON/mass)

        def law(times):
            return np.interp(times+math.log(mass), log_q, coupling)
    else:
        if not 0 <= fraction <= 1:
            raise ValueError("only the branch up to the critical coupling is covered")
        start = infrared

        def law(times):
            return np.full(times.shape, float(fraction))

    central, state = _normalise(law, start, step)
    start = 0.
    results = []
    for cutoff in cuts:
        end = math.log(cutoff/mass)
        state = _advance(state, start, end, law, step)
        h, a, v, _, num, den, linear, gap = state
        b = h+float(law(np.array([end]))[0])*a/4
        den -= b*b/(1+b*b*math.exp(-2*end))/8
        if not (min(h, a, v, num, den, linear, gap) > 0 and
                math.isclose(linear-gap, a/h, rel_tol=2e-6)):
            raise ArithmeticError("mass or response outside the positive branch")
        scalar = 2*mass*math.sqrt((h/v)*num/den)
        results.append(Result(mass, cutoff, central, h, h/a, 1/linear, gap*h/a, scalar))
        start = end
    return results


def make():
    def series(coupling):
        heavy = solve(HEAVY, coupling)
        light = solve(ELECTRON, coupling)
        return dict(scalar=[q.scalar for q in heavy], excess=[q.excess for q in light])

    fixed = [series(c) for c in FRACTIONS]
    electric = series("electric")
    at_mass = 1/(weight.EDGE*strength.closer(1000*HEAVY))
    return tidy(dict(set=SET, fixed=fixed, electric=electric,
                     frozen=solve(HEAVY, at_mass)[-1].scalar, atMass=at_mass,
                     atLimit=float(electric_table()[1][-1])), 10)


def check(data):
    """Reject stale grids and broken plot data when building either offline edition."""
    def require(ok):
        if not ok:
            raise ValueError("invalid long-range response archive")

    def positive(x):
        return type(x) in (float, int) and math.isfinite(x) and x > 0

    require(isinstance(data, dict) and data.get("set") == tidy(SET, 10))
    fixed = data.get("fixed")
    require(isinstance(fixed, list) and len(fixed) == len(FRACTIONS))
    for series in [*fixed, data.get("electric")]:
        require(isinstance(series, dict))
        for key in ("scalar", "excess"):
            values = series.get(key)
            require(isinstance(values, list) and len(values) == len(CUTOFFS) and all(map(positive, values)))
    require(all(positive(data.get(k)) for k in ("atMass", "atLimit", "frozen")))
    require(0 < data["atMass"] < data["atLimit"] < 1)
    require(all(math.isclose(v, 2*HEAVY, rel_tol=1e-7) for v in fixed[0]["scalar"]))
    require(319 < data["electric"]["scalar"][-1] < data["frozen"] < 325)
    require(203 < fixed[-1]["scalar"][-1] < 205)
    require(1e-44 < data["electric"]["excess"][-1] < 1e-40)


if __name__ == "__main__":
    archive = make()
    check(archive)
    for name, row in (("local", archive["fixed"][0]), ("electric", archive["electric"]),
                      ("critical", archive["fixed"][-1])):
        print(name, row)
    OUT.write_text(json.dumps(archive, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8")
