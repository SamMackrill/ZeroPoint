"""Is magnetism spinning pairs? Charges that go past Fleming's pairs, one by one and in a wire.

Fleming says that "the magnetic field is zeptons rotating in response to charge motion" (The Zero-Point Universe, p. 60). A pair lines up with a charge. If the charge goes by, the pair turns to stay in line (Figure 6-14), and beside
a row of charges it "keeps on spinning" (p. 56), one way above the row and the other way below. Pairs that spin then sweep a charge aside (Figure 7-5).

A pair is a stick with a plus end and a minus end that stays where it is, and can turn in the plane that holds the wire. θ is the way it points, from the minus end to the plus end, and E is the push of the charges:

    d²θ/dt² = κ² (E_y cos θ − E_x sin θ) − drag dθ/dt

A charge at a distance b pushes with 1/b², so a pair next to it swings at κ/b. The charge goes by in a time of about b/v. So whether the pair keeps up depends on κ/v alone, and not on how near it is.
For an electron and a positron 386 fm apart (ƛ, the length that goes with their mass), κ is √(2 r_e/ƛ) = 0.12 light speeds. In a wire charges drift far more slowly than that.

Lengths are in units of the mean gap between two charges in the row, and times in units of a gap over v.

    passing      One charge goes by a pair that is lined up with it.
    beside       A row of charges goes by. "wire" has resting charges of the other sign as well, spread evenly along it, so that it has no charge on the whole. "beam" hasn't. The gaps are all the same, or they go by chance.
    neighbours   The pairs twist each other as well. χ is how fast two of them, one spacing apart, swing in each other's push.
    sweep        A charge goes through pairs that already spin, all at the same pace, with their phases spread evenly.
    wheels       James Clerk Maxwell's picture of 1861, in our own terms: pairs that lean, with something between them that spins. The pairs' lean is E and the wheels' spin is B. A wheel is sped up by the leans round it, and a pair
                 leans more if the wheels on its two sides spin differently:  dB/dt = −curl E,  dE/dt = curl B − 4πJ.  These are Maxwell's equations, worked out on a cut through a round wire.

If all charges change sign, a pair that points the other way feels just the same twist. So it turns the same way as before. That holds for the electrical twist that pairs give each other as well.

    python -m sim.williamson_fleming.current       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"current.json"
PULLS = (.25, .5, 1., 2., 4., 8.)                            # κ/v for one charge that goes by
HEIGHTS = (.25, .5, 1., 2., 4., 8.)
PULL = 2.                                                    # κ/v beside a wire
WORLDS = (("even", "wire"), ("even", "beam"), ("random", "wire"), ("random", "beam"))
TWISTS = (0., .5, 1., 2., 4.)                                # χ, in units of v over a gap
DRAG = .02                                                   # the same for all pairs, in the runs that check whether drag or the number of charges matters
SPINS = (.25, .5, .75, 1., 1.5, 2., 2.5, 3.)                                # how fast the pairs spin that a charge goes through, in units of v over a spacing
LAMBDA, ELECTRON = 386.159, 2.81794                          # fm: ƛ of an electron, and its classical radius
REACH = math.sqrt(2*ELECTRON/LAMBDA)                         # κ of an electron–positron pair that long, in light speeds


def bessel(order, z):
    """K₀ or K₁"""
    t = np.linspace(0, 14, 1401)
    f = np.exp(-np.minimum(np.asarray(z, float)[..., None]*np.cosh(t), 700))*np.cosh(order*t)
    return (f.sum(-1)-.5*f[..., 0])*(t[1]-t[0])


def push_of_row(xs, length, b, points=2**13, beam=False):
    """(E_x, E_y) at a height b over a row of charges at xs that goes on for ever, repeating after `length`"""
    k = 2*np.pi*np.arange(1, points//2)/length
    rows = np.exp(-1j*np.outer(k, xs)).sum(1)/length
    x, y = np.zeros(points, complex), np.zeros(points, complex)
    x[1:points//2], y[1:points//2] = -2j*k*bessel(0, k*b)*rows, 2*k*bessel(1, k*b)*rows
    return 2*points*np.fft.ifft(x).real, 2*points*np.fft.ifft(y).real+(2*len(xs)/length/b if beam else 0)


def row(gaps, length, seed=0, crowd=1):
    many = crowd*length
    return (np.arange(many)+.5)/crowd if gaps == "even" else np.sort(np.random.default_rng([31, seed]).uniform(0, length, many))


def passing(pull, sign=1, far=200., step=.004):
    """The angle of a pair that a charge goes by at a distance of 1, at the speed 1, from far before to far after. The pair is lined up with it at first. Steps are long when the charge is far."""
    s = np.arange(-math.asinh(far), math.asinh(far)+step, step)      # x = sinh(s)
    angle = lambda x: math.atan2(sign, -sign*x)
    def twist(s, q):
        x = math.sinh(s)
        r3 = (1+x*x)**1.5
        return np.array([q[1], pull**2*sign*(math.cos(q[0])+x*math.sin(q[0]))/r3])*math.cosh(s)
    q, out = np.array([angle(math.sinh(s[0])), 0.]), []
    first = q[0]
    for a in s:
        out.append((math.sinh(a), q[0]-first))
        k1 = twist(a, q)
        k2 = twist(a+step/2, q+step/2*k1)
        k3 = twist(a+step/2, q+step/2*k2)
        k4 = twist(a+step, q+step*k3)
        q = q+step/6*(k1+2*k2+2*k3+k4)
    return np.array(out)


def beside(gaps, kind, b, pull=PULL, sign=1, seed=0, many=300, length=200, crowd=1, drag=None):
    """How fast pairs at a height b turn on average (in radians for each gap that the charges go), and which part of them keep turning.
    `crowd` charges come for each unit of length. Drag slows a pair in a time of 50 distances (at least 15), unless `drag` gives a rate that is the same for all."""
    push = push_of_row(row(gaps, length, seed, crowd), length, b, beam=kind == "beam")
    x, y = (sign*pull**2*q for q in push)
    r = np.random.default_rng([32, seed])
    at, angle, spin = r.uniform(0, length, many), r.uniform(0, 2*np.pi, many)+(np.pi if sign < 0 else 0), np.zeros(many)
    dt = min(.08/math.sqrt(np.max(np.hypot(x, y))), .04*min(b, 1))
    steps, keep, n = int(40*max(b, 1)/dt), math.exp(-dt*(.02/max(b, .3) if drag is None else drag)), len(x)
    def twist(t, angle):
        s = ((at-t) % length)/length*n
        i = s.astype(int) % n
        f, j = s-np.floor(s), (i+1) % n
        return (y[i]*(1-f)+y[j]*f)*np.cos(angle)-(x[i]*(1-f)+x[j]*f)*np.sin(angle)
    spin += twist(0, angle)*dt/2
    for k in range(steps):
        if k == steps//3:
            mark = angle.copy()
        angle = angle+spin*dt
        spin = (spin+twist((k+1)*dt, angle)*dt)*keep
    rate = (angle-mark)/((steps-steps//3)*dt)
    return float(rate.mean()), float(np.mean(rate > .25/max(b, .3)))


def neighbours(chi, gaps, sign=1, seed=0, pull=PULL, spacing=.5, first=.3, high=6, length=20, time=60., dt=.01, driven=6):
    """How fast each row of pairs turns, if they twist each other as well, and how fast its pairs spin either way (root mean square). The rows are `spacing` apart, and so are the pairs in a row.
    Only the `driven` rows nearest to the wire feel it. The others feel nothing but their neighbours."""
    n, across = 2048, round(length/spacing)
    push = [push_of_row(row(gaps, length, seed), length, first+spacing*k, n) for k in range(high)]
    x, y = (sign*pull**2*np.array([p[a]*(k < driven) for k, p in enumerate(push)]) for a in (0, 1))
    r = np.random.default_rng([33, seed])
    at, angle, spin = np.arange(across)*spacing, r.uniform(0, 2*np.pi, (high, across))+(np.pi if sign < 0 else 0), np.zeros((high, across))
    near = [(i, j) for i in range(-3, 4) for j in range(-3, 4) if 0 < i*i+j*j < 9.5]
    rows = np.arange(high)
    def twist(t, angle):
        s = ((at-t) % length)/length*n
        i = s.astype(int) % n
        f, j = s-np.floor(s), (i+1) % n
        ex, ey, c, d = x[:, i]*(1-f)+x[:, j]*f, y[:, i]*(1-f)+y[:, j]*f, np.cos(angle), np.sin(angle)
        for a, b in near if chi else ():
            far = math.hypot(a, b)
            u, v, ok = a/far, b/far, ((rows+b >= 0) & (rows+b < high))[:, None]
            p, q = (np.roll(np.roll(z, -a, 1), -b, 0)*ok for z in (c, d))
            ex, ey = ex+chi**2*(3*(p*u+q*v)*u-p)/far**3, ey+chi**2*(3*(p*u+q*v)*v-q)/far**3
        return ey*c-ex*d
    spin += twist(0, angle)*dt/2
    steps, keep, heat = round(time/dt), math.exp(-.05*dt), 0
    for k in range(steps):
        if k == steps//3:
            mark, heat = angle.copy(), 0
        angle = angle+spin*dt
        spin = (spin+twist((k+1)*dt, angle)*dt)*keep
        heat = heat+(spin*spin).mean(1)
    return ((angle-mark).mean(1)/((steps-steps//3)*dt)).tolist(), np.sqrt(heat/(steps-steps//3)).tolist()


def counted(b, share=2, reach=4000., step=.01):
    """On paper: each charge that goes by lines up a share of the pairs that falls off as 1/r^share, and those turn as its direction does, at b/r². The sum over a row with one charge for each unit of length. A compass has 2/b."""
    x = np.arange(-reach, reach, step*b)
    return float(np.sum(b*(x*x+b*b)**(-1-share/2))*step*b)


def sweep(spin, sign=1, pull=1.4, speed=1., phases=180, rows=4, reach=25., dt=.01, work=False):
    """The push that a charge gets, along its way and to its left, from each column of pairs that it goes through. The pairs stand in rows 1 apart, and the charge goes midway between two rows. They all spin at the same pace, and we take the mean over all phases.
    In units of a pair's moment of inertia times κ², over a spacing squared. `work` asks for the energy that the pairs gain for each column as well."""
    b = np.repeat(np.concatenate([np.arange(rows)+.5, -np.arange(rows)-.5]), phases)
    angle, w, got = np.tile(2*np.pi*(np.arange(phases)+.5)/phases, 2*rows), np.full(2*rows*phases, float(spin)), np.zeros(2)
    def both(t, angle):
        x = reach-speed*t                                    # from the charge to the pair
        r = np.sqrt(x*x+b*b)
        c, d = np.cos(angle), np.sin(angle)
        along = (c*x+d*b)/r**2
        return pull**2*sign*(b*c-x*d)/r**3, np.array([np.sum(sign*(3*along*x-c)/r**3), np.sum(sign*(3*along*b-d)/r**3)])/phases
    twist, force = both(0, angle)
    for k in range(int(2*reach/speed/dt)):
        w = w+twist*dt/2
        angle = angle+w*dt
        twist, force = both((k+1)*dt, angle)
        w, got = w+twist*dt/2, got+force*dt
    push = (got*speed).tolist()                              # a column goes by each 1/speed, so this is a steady push
    return (push, float(np.sum(w*w-spin*spin)/2/phases)) if work else push


def wheels(sign=1, speed=.3, cell=.1, length=8, high=60, time=24.):
    """How fast Maxwell's wheels spin round a wire, by their distance from it, next to what a compass says: 2I/r. The charges start on top of resting ones of the other sign."""
    n, dt = round(length/cell), cell/2
    ex, er, b = np.zeros((high+1, n)), np.zeros((high, n)), np.zeros((high, n))      # ex at j, er and b at j+½
    r, mid = np.arange(high+1)*cell, (np.arange(high)+.5)*cell
    start, face = np.arange(length)+.5, (np.arange(n)+.5)*cell
    # How much charge has gone past each face, for a charge that is smeared over about a cell and a half
    def beyond(x):
        u = ((x[None]-face[:, None]+length/2) % length-length/2)/(1.5*cell)
        return np.sum(np.vectorize(math.erf)(np.clip(u, -5, 5))/2, 1)
    x, kept, steps = start.copy(), [], round(time/dt)
    was = beyond(x)
    for k in range(steps):
        now = speed*min(1., k*dt/4)                          # the charges set off gently
        x = x+now*dt
        got = beyond(x)
        flow = got-was
        flow -= np.round(flow)                               # a charge that comes round again hasn't gone back
        was = got
        b += dt/cell*((ex[1:]-ex[:-1])-(np.roll(er, -1, 1)-er))
        edge = ex[-2].copy()
        ex[1:-1] += dt/cell*(mid[1:, None]*b[1:]-mid[:-1, None]*b[:-1])/r[1:-1, None]
        ex[0] += 4*dt*b[0]/cell-16*sign*flow/cell**2
        er -= dt/cell*(b-np.roll(b, 1, 1))
        ex[-1] = edge+(dt-cell)/(dt+cell)*(ex[-2]-ex[-1])    # let light out at the top
        if k*dt > time-length/speed/4:
            kept.append(b.mean(1))
    return mid, np.mean(kept, 0), 2*sign*speed/mid


def build():
    line = {}
    for p in PULLS:
        q = passing(p)
        line[f"{p:g}"] = dict(turned=float(np.interp(6, q[:, 0], q[:, 1])), left=float(np.interp(200, q[:, 0], np.gradient(q[:, 1], q[:, 0]))), trace=[float(np.interp(x, q[:, 0], q[:, 1])) for x in np.linspace(-6, 6, 49)])
    rates = {f"{g}/{k}": [[float(v) for v in np.mean([beside(g, k, b, seed=s) for s in range(4)], 0)] for b in HEIGHTS] for g, k in WORLDS}
    mid, got, want = wheels()
    pick = [int(round(r/.1-.5)) for r in (.55, .95, 1.45, 1.95, 2.95, 3.95)]
    return dict(passing=line, beside=rates, minus=[beside("random", "wire", b, sign=-1)[0]/beside("random", "wire", b)[0] for b in HEIGHTS],
                quick=[beside("random", "wire", 1., pull=p)[0] for p in PULLS],
                dragged={f"{n}": [float(np.mean([beside("random", "wire", b, seed=s, crowd=n, drag=DRAG)[0] for s in range(4)])) for b in HEIGHTS] for n in (1, 4)},
                neighbours={f"{c:g}": np.mean([neighbours(c, "random", seed=s)[0] for s in range(6)], 0).tolist() for c in TWISTS},
                even={f"{c:g}": np.mean([neighbours(c, "even", seed=s)[0] for s in range(6)], 0).tolist() for c in TWISTS},
                first={f"{c:g}": np.mean([neighbours(c, "random", seed=s, driven=1) for s in range(6)], 0).tolist() for c in TWISTS},
                sweep={f"{w:g}": dict(plus=sweep(w), minus=sweep(w, -1), back=sweep(-w)) for w in SPINS},
                wheels=dict(at=mid[pick].tolist(), spin=got[pick].tolist(), compass=want[pick].tolist()))


def world():
    return dict(pulls=list(PULLS), heights=list(HEIGHTS), pull=PULL, drag=DRAG, twists=list(TWISTS), spins=list(SPINS), reach=round(REACH, 4))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the current are damaged: {why}")
    def numbers(x, *shape):
        if not shape:
            return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
        return isinstance(x, list) and len(x) == shape[0] and all(numbers(v, *shape[1:]) for v in x)
    need(isinstance(data, dict) and set(data) == {"passing", "beside", "minus", "quick", "dragged", "neighbours", "even", "first", "sweep", "wheels", "set"}, "something is missing")
    need(data["set"] == world(), "they were made in another world")
    p, b, h = data["passing"], data["beside"], HEIGHTS
    need(set(p) == {f"{v:g}" for v in PULLS} and all(numbers([q.get("turned"), q.get("left")], 2) and numbers(q.get("trace"), 49) for q in p.values()), "a charge that goes by is missing")
    need(all(abs(p[k]["turned"]-math.pi) < .2 for k in ("2", "4", "8")) and p["0.25"]["turned"] < 1, "a pair should follow a slow charge, and not a quick one")
    need(set(b) == {f"{g}/{k}" for g, k in WORLDS} and all(numbers(q, len(h), 2) for q in b.values()), "a row is missing")
    need(all(.75 < q[0]*x < 1.05 for q, x in zip(b["random/wire"], h)), "beside a wire pairs should turn at about 0.9 over the distance")
    need(b["even/wire"][0][0] > 5 and all(abs(q[0]) < .05 for q in b["even/wire"][1:]) and all(abs(q[0]) < .02 for q in b["even/beam"][2:]+b["random/beam"][4:]), "pairs further off shouldn't turn if the gaps are even, or beside a beam")
    need(numbers(data["minus"], len(h)) and all(abs(v-1) < .03 for v in data["minus"]) and numbers(data["quick"], len(PULLS)), "the sign of the charges shouldn't matter")
    for k in ("neighbours", "even"):
        q = data[k]
        need(set(q) == {f"{c:g}" for c in TWISTS} and all(numbers(v, 6) for v in q.values()), "a row of neighbours is missing")
        need(all(q["4"][0] < q["0"][0]/2 and abs(v) < .1 for v in q["4"][1:]), "neighbours that twist hard should leave little steady turning")
    q = data["dragged"]
    need(set(q) == {"1", "4"} and all(numbers(v, len(h)) and all(.65 < a*x < 1.15 for a, x in zip(v, h)) for v in q.values()), "neither drag nor the number of charges should matter much")
    q = data["first"]
    need(set(q) == {f"{c:g}" for c in TWISTS} and all(numbers(v, 2, 6) for v in q.values()), "a row that only feels its neighbours is missing")
    need(all(abs(v) < .3 for net, _ in q.values() for v in net[1:]) and all(v > 2 for v in q["4"][1][1:]), "neighbours should pass on the shaking, and not the steady turning")
    s = data["sweep"]
    need(set(s) == {f"{w:g}" for w in SPINS} and all(set(q) == {"plus", "minus", "back"} and all(numbers(v, 2) for v in q.values()) for q in s.values()), "a sweep is missing")
    need(all(abs(q["plus"][1]-q["minus"][1]) < 1e-3 and abs(q["plus"][1]+q["back"][1]) < 1e-3 for q in s.values()) and all(s[f"{w:g}"]["plus"][1] > 0 for w in SPINS[1:]), "plus and minus charges should be swept to the same side")
    w = data["wheels"]
    need(set(w) == {"at", "spin", "compass"} and all(numbers(q, 6) for q in w.values()) and all(abs(x/y-1) < .02 for x, y in zip(w["spin"], w["compass"])), "the wheels should spin as a compass says")


def main():
    data = json.loads(json.dumps(tidy(build())))
    data["set"] = world()
    check(data)
    fr.save(OUT, data)
    print(json.dumps({k: v for k, v in data.items() if k != "passing"}, indent=1))
    print({k: (v["turned"], v["left"]) for k, v in data["passing"].items()})


if __name__ == "__main__":
    main()
