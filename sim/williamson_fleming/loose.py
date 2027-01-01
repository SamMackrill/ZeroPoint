"""Weakly bound radial solutions of the same equations as polarise.Still.

We choose the wave/pair coupling to match the electron's magnetic moment.
The size, binding, clock and two-wave energy then follow independently.
A radial time evolution checks how one of these solutions responds when
the pull changes. This cannot test non-spherical breakup. See loose.md.

    python -m sim.williamson_fleming.loose
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from . import beat, polarise
from .both import tidy

OUT = Path(__file__).with_name("output") / "loose.json"
TARGET = 2*(1+.00115965218046)    # magnitude, CODATA 2022 electron magnetic moment anomaly
EV = 1000*polarise.KEV
FIRMS = (.005, .01, .015, .02, .025, .03, .035, .04, .0425, .045, .0475, .05)
EXAMPLE = .01
KICK = .1                         # momentum in electron mass units
END = 12000
SAMPLE = 100
PREPARE = .98
SET = dict(target=TARGET, pm=polarise.PM, ev=EV, firms=list(FIRMS), example=EXAMPLE,
           kick=KICK, end=END, sample=SAMPLE, prepare=PREPARE)


def gaussian(s):
    """A normalised Gaussian trial wave and its screened potential, solely for starting Newton.

    Use the minimum of its nonrelativistic kinetic + Coulomb + Yukawa energy
    as the trial rms width. The profile is then free to change point by point.
    """
    f = s.many*s.pull**2/(4*math.pi)
    e, h = s.many*s.e, s.firm
    if f <= e:
        raise ValueError("the weak trial state needs more attraction than repulsion")
    scale = 1.5*math.sqrt(3*math.pi)/(f-e)

    def energy(width):
        a = h*width/math.sqrt(3)
        screen = h*math.exp(a*a)*math.erfc(a)
        return 9/(8*width**2) + ((e-f)*math.sqrt(3/math.pi)/width + f*screen)/2

    width = min(np.linspace(.9*scale, 2.3*scale, 71), key=energy)
    r, mid = s.r, s.mid
    u = r*np.exp(-.75*(r/width)**2)
    w = .75*(mid/width)**2*np.exp(-.75*(mid/width)**2)
    norm = math.sqrt((u@u+w@w)*s.dr)
    z, a = math.sqrt(1.5)/width, h*width/math.sqrt(6)
    rv = e*np.array([math.erf(z*x) for x in r])
    shape = np.array([math.exp(-h*x)*math.erfc(a-z*x)-math.exp(h*x)*math.erfc(a+z*x) for x in r])
    rp = r-f*math.exp(a*a)*shape/2
    return np.stack([u/norm, w/norm, rp, rv], 1), 1+2*energy(width)-9/(8*width**2)


def stationary(pull, firm, n, box, many=1):
    s = polarise.Still(pull, firm, n=n, reach=box, many=many, seed=gaussian)
    if s.u.min() < -1e-8 or abs(s.u[-1]) > 1e-5 or s.rate >= 1:
        raise ArithmeticError("lost the localised ground-state branch")
    return s


def radius_floor(g, lower=.5):
    """Cauchy-Schwarz bound on a stationary radial wave with lower-component norm squared 'lower'."""
    return 3*abs(g)*polarise.PM/(8*math.sqrt(lower*(1-lower)))


def report(s):
    a = s.report()
    shells = np.column_stack((s.r*a["energy"], s.u**2+s.at_steps()**2))
    return dict(g=a["g"], radius=a["pm"], binding=EV*(1/a["energy"]-1),
                clock=100*(a["energy"]/a["rate"]-1), lower=a["other"],
                trial=EV*(a["hole"]-2*a["field"]), echo=float(beat.looks(shells, KICK)),
                energy=a["energy"])


def extrapolate(pull, firm, n, box, many=1):
    """Remove the leading squared-step error on the staggered radial grid."""
    def on_grid(cells):
        s = stationary(pull, firm, cells, box, many)
        return report(s) if many == 1 else dict(energy=s.report()["energy"])
    a, b = on_grid(n), on_grid(2*n)
    return {k: (4*b[k]-a[k])/3 for k in b}


def fit(firm, spacing=.6, extent=1.):
    """Follow one branch. Only g enters the secant fit, never size or binding."""
    box = extent*max(420, 8/firm)
    cells = math.ceil(box/spacing)
    lo, hi = 1.2+13*firm, 1.25+13*firm
    error = extrapolate(lo, firm, cells, box)["g"]-TARGET
    for _ in range(9):
        one = extrapolate(hi, firm, cells, box)
        miss = one["g"]-TARGET
        if abs(miss) < 2e-10:
            two = extrapolate(hi, firm, cells, box, 2)
            return dict(firm=firm, pull=hi, **one, floor=radius_floor(one["g"], one["lower"]),
                        shared=EV*(2-two["energy"]/one["energy"]))
        lo, hi, error = hi, hi-miss*(hi-lo)/(miss-error), miss
    raise ArithmeticError(f"could not match the magnetic moment at h={firm}")


class Radial:
    """Evolve the staggered Dirac wave and scalar field, with the radial Gauss constraint.

    Use the same radial operators and source averaging as Still, in the frame
    rotating at the initial eigenfrequency. The outer layer damps scalar waves
    only. Track the outgoing energy separately from the conserved charge.
    """
    def __init__(self, s, pull):
        self.r, self.dr, self.rate = s.r, s.dr, s.rate
        self.up, self.down = s.up, s.down[:-1]
        self.coupling = pull**2/(4*math.pi)
        self.firm, self.e = s.firm, s.e
        self.invr = 1/s.r
        self.damp = .15*np.clip((s.r/s.r[-1]-.7)/.3, 0, 1)**2
        self.state = (s.u.astype(complex), s.w.astype(complex), s.r*(s.p-1), np.zeros(s.n), 0.)

    def fields(self, u, w, q):
        u2, w2 = np.abs(u)**2, np.abs(w)**2/2
        w2[:-1] += w2[1:]
        rho = u2+w2
        inner = np.cumsum(rho)*self.invr
        shell = rho*self.invr
        outer = np.cumsum(shell[::-1])[::-1]-shell
        return 1+q*self.invr, self.e*self.dr*(inner+outer), u2, w2

    def slope(self, u, w, q, speed, lost):
        p, v, u2, w2 = self.fields(u, w, q)
        du = (p+v-self.rate)*u+self.up*w
        du[:-1] += self.down*w[1:]
        vm = v-p
        vm[1:] = (vm[:-1]+vm[1:])/2
        dw = (vm-self.rate)*w+self.up*u
        dw[1:] += self.down*u[:-1]
        lap = -2*q
        lap[1:] += q[:-1]
        lap[:-1] += q[1:]
        drag = self.damp*speed
        force = lap/self.dr**2-self.firm**2/2*(p+1)*p*q-self.coupling*(u2-w2)*self.invr-drag
        return -1j*du, -1j*dw, speed, force, self.dr*(speed@drag)/self.coupling

    def step(self, dt):
        y = self.state
        a = self.slope(*y)
        b = self.slope(*(x+dt*p/2 for x, p in zip(y, a)))
        c = self.slope(*(x+dt*p/2 for x, p in zip(y, b)))
        d = self.slope(*(x+dt*p for x, p in zip(y, c)))
        self.state = tuple(x+dt*(p+2*q+2*r+s)/6 for x, p, q, r, s in zip(y, a, b, c, d))

    def read(self):
        u, w, q, speed, lost = self.state
        p, v, u2, w2 = self.fields(u, w, q)
        rho = u2+w2
        kinetic = self.up*w
        kinetic[:-1] += self.down*w[1:]
        wave = (p*(u2-w2)+.5*v*rho+2*(u.conj()*kinetic).real).sum()
        gradient = np.diff(np.r_[0., q, 0.])/self.dr
        field = .5*(speed@speed+gradient@gradient)+self.firm**2/8*np.sum(((p+1)*q)**2)
        energy = (wave+field/self.coupling)*self.dr
        norm = rho.sum()*self.dr
        rms = math.sqrt(np.sum(self.r**2*rho)*self.dr/norm)
        inside = np.interp(100., self.r, (np.cumsum(rho)-rho/2)*self.dr)
        return float(norm), float(energy+lost), float(rms), float(inside), float(lost)


def pulse(pull, unit, *, box=800, spacing=1., dt=.25, end=END, prepare=PREPARE):
    """Start at 98% of the fitted pull, switch to the fitted pull, then leave it alone."""
    if not (dt > 0 and end >= 0 and end % SAMPLE == 0 and math.isclose(round(SAMPLE/dt)*dt, SAMPLE)):
        raise ValueError("pulse steps must land on every saved time")
    cells = round(box/spacing)
    s = stationary(pull*prepare, EXAMPLE, cells, box)
    wave = Radial(s, pull)
    norm, energy, *_ = wave.read()
    rows, drift, leak = [], 0., 0.
    for t in range(0, end+1, SAMPLE):
        if t:
            for _ in range(round(SAMPLE/dt)):
                wave.step(dt)
        n, total, rms, inside, lost = wave.read()
        drift = max(drift, abs(total-energy))
        leak = max(leak, abs(n-norm))
        rows.append([t, rms*polarise.PM*unit, inside, lost*EV/unit])
    return dict(rows=rows, drift=drift, leak=leak)


def make():
    rows = [fit(h) for h in FIRMS]
    base = rows[FIRMS.index(EXAMPLE)]
    finer = fit(EXAMPLE, spacing=.3, extent=1.25)
    args = base["pull"], base["energy"]
    run = pulse(*args)
    checks = []
    for options in (dict(spacing=.5, dt=.125), dict(box=1600), dict(prepare=1.)):
        q = pulse(*args, **options)
        changes = np.abs(np.array(q["rows"])-run["rows"]).max(axis=0)
        checks.append(dict(**options, radius=float(changes[1]), inside=float(changes[2]),
                           drift=q["drift"], leak=q["leak"],
                           span=float(np.ptp(np.array(q["rows"])[:, 1]))))
    return tidy(dict(set=SET, fits=rows, finer=finer, pulse=run, checks=checks), 10)


def check(data):
    """Check the fit, its physical limits, and convergence before the lab uses a recording."""
    def require(ok, what):
        if not ok:
            raise ValueError("invalid weak-binding archive: "+what)

    def number(x):
        return type(x) in (float, int) and math.isfinite(x)

    require(isinstance(data, dict) and data.get("set") == tidy(SET, 10), "settings")
    fits, finer = data.get("fits"), data.get("finer")
    require(isinstance(fits, list) and len(fits) == len(FIRMS), "missing controls")
    for q, h in zip([*fits, finer], (*FIRMS, EXAMPLE)):
        require(isinstance(q, dict) and q.get("firm") == h and all(number(q.get(k)) for k in
                ("g", "pull", "energy", "binding", "clock", "radius", "trial", "shared", "lower", "floor", "echo")), "profile")
        require(abs(q["g"]-TARGET) < 1e-7 and 0 < q["lower"] < 1 and 0 < q["echo"] < 1, "fit")
        require(q["energy"] > 0 and abs(q["binding"]-EV*(1/q["energy"]-1)) < .001, "binding energy")
        require(math.isclose(q["floor"], radius_floor(q["g"], q["lower"]), rel_tol=1e-7)
                and q["radius"] >= q["floor"], "radius")
        require(0 < q["trial"] < q["shared"], "two-wave comparison")
    base = fits[FIRMS.index(EXAMPLE)]
    require(all(math.isclose(base[k], finer[k], rel_tol=1e-4) for k in ("pull", "binding", "radius", "echo")), "refinement")
    pulse_data, checks = data.get("pulse"), data.get("checks")
    require(isinstance(pulse_data, dict) and isinstance(checks, list) and len(checks) == 3, "runs")
    for run in [pulse_data, *checks]:
        require(isinstance(run, dict) and all(number(run.get(k)) and 0 <= run[k] < 1e-8
                for k in ("drift", "leak")), "energy or charge drift")
    rows = pulse_data.get("rows")
    require(isinstance(rows, list) and len(rows) == END//SAMPLE+1, "times")
    for i, row in enumerate(rows):
        require(isinstance(row, list) and len(row) == 4 and all(map(number, row)) and row[0] == i*SAMPLE
                and row[1] > 0 and 0 <= row[2] <= 1 and row[3] >= 0, "pulse data")
    require(all(number(q.get("radius")) and 0 <= q["radius"] < .01 for q in checks[:2])
            and number(checks[2].get("span")) and 0 <= checks[2]["span"] < 1e-7, "time evolution")


if __name__ == "__main__":
    archive = make()
    check(archive)
    print(archive["fits"][1], archive["finer"], archive["checks"], flush=True)
    OUT.write_text(json.dumps(archive, separators=(",", ":"), allow_nan=False)+"\n", encoding="utf-8")
