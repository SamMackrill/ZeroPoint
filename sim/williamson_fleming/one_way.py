"""Does a bare charge set the pairs round it turning one way, as Fleming says?

    python -m sim.williamson_fleming.one_way

His picture (*Particle Spin*, p. 3; *Electron Properties*, p. 3): pairs form pointing at random, swing towards the charge, vanish and
are replaced. Neighbours find it easier to turn the same way, so all of them should end up doing so. The formulas are ours. A pair at angle
a from the way the charge pulls it, in a plane through the charge, obeys

    a'' = -pull sin a - drag (a' - W) - push dV/da

W is how fast its neighbours turn: the van der Waals torque that resists turning at different rates. V is their electric push, like charges
repelling. The pair's inertia is 1. A pair lasts `life` on average. If the drag swamps the inertia the first term goes.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming.mixed_pairs import numbers

OUT = Path(__file__).with_name("output")/"one_way.json"
ANGLES = 128
SIZES = 64, 256, 1024, 4096
BIRTHS = "rest", "turning", "same"      # a new pair: random and still; random, with the old one's turning; just like the old one


def passed_on(x):
    """Turning of pairs dragged by neighbours turning at W, as a share of W, when drag swamps inertia.

    x = pull x life / (2 x drag), for a set life. With z the average of exp(i a), z' = i W z + k(1-z^2)/2 and z(0) = 0
    give an average turning of W sech^2(kt/2) at age t, for small W.
    """
    return math.tanh(x)/x if x else 1.


def dragged(pull, drag, lives, W=None, pairs=4001, moving=0.):
    """The same with inertia, for pairs that each last exactly as long as `lives` says. Slow turning unless W is given.

    They start at rest, or already turning at a share `moving` of their neighbours' rate.
    """
    W = W or .05*min(1, pull/drag or 1)
    a = (np.arange(pairs)+.5)/pairs*math.tau
    start, v, t, out = a.copy(), np.full(pairs, moving*W), 0., []

    def push(a, v):
        return -pull*np.sin(a)-drag*(v-W)
    for life in lives:
        steps = math.ceil((life-t)/min(.01, .05/drag))
        h, t = (life-t)/steps, life
        for _ in range(steps):
            k1, l1 = v, push(a, v)
            k2, l2 = v+h/2*l1, push(a+h/2*k1, v+h/2*l1)
            k3, l3 = v+h/2*l2, push(a+h/2*k2, v+h/2*l2)
            k4, l4 = v+h*l3, push(a+h*k3, v+h*l3)
            a, v = a+h/6*(k1+2*k2+2*k3+k4), v+h/6*(l1+2*l2+2*l3+l4)
        out.append(float((a-start).mean()/life/W))
    return out


def electric(length, near=.05):
    """Torque on a pair at each angle (rows) from a neighbour at each angle (columns), first one spacing ahead and then one behind.

    Each pair has a charge at either end, `length` spacings apart. The largest torque from two like neighbours is 1.
    """
    t = np.arange(ANGLES)/ANGLES*math.tau
    a, b = np.meshgrid(t, t, indexing="ij")
    out = np.zeros((2, ANGLES, ANGLES))
    for s in (1, -1):
        for r in (1, -1):
            for k, side in enumerate((1, -1)):
                x, y = side+r*length/2*np.sin(b)-s*length/2*np.sin(a), r*length/2*np.cos(b)-s*length/2*np.cos(a)
                out[k] -= s*r*(x*s*length/2*np.cos(a)-y*s*length/2*np.sin(a))/(x*x+y*y+near*near)**1.5
    return out/abs(out.sum(0)).max()


def settle(torque, pull, push, life, blur=.02, time=60., lean=.3):
    """Pairs feeling the average push of all the others, with drag swamping inertia: the steady state.

    Returns the average sine and cosine of the angle, and the average turning. Starts leaning to one side.
    """
    torque, n = torque.sum(0), np.fft.rfftfreq(ANGLES, 1/ANGLES)
    a = np.arange(ANGLES)/ANGLES*math.tau
    rho = (1+lean*np.sin(a))/ANGLES
    h = min(.25*math.tau/ANGLES/(pull+push), .02)
    fade = np.exp(-blur*n*n*h)
    for _ in range(round(time/h)):
        flow = np.fft.rfft(rho*(push*torque@rho-pull*np.sin(a)))
        flow[ANGLES//3:] = 0
        rho = np.fft.irfft((np.fft.rfft(rho)-h*1j*n*flow)*fade, n=ANGLES)
        rho = rho+(1/ANGLES-rho)*-math.expm1(-h/life)
    return float(rho@np.sin(a)), float(rho@np.cos(a)), float(rho@(push*torque@rho-pull*np.sin(a)))


def ring(pairs, pull=1., drag=1., push=0., life=2., birth="rest", start=0., time=200., step=.02, seed=1, rings=1, torque=None):
    """Pairs in a ring, each feeling only its two neighbours. Returns the ring's average turning at each unit of time, and the pull's share of alignment."""
    rng = np.random.default_rng(seed)
    a, v, out = rng.uniform(0, math.tau, (rings, pairs)), np.full((rings, pairs), float(start)), []
    for i in range(round(time/step)):
        if not i % round(1/step):
            out.append(v.mean(1))
        near = (np.roll(v, 1, 1)+np.roll(v, -1, 1))/2
        force = -pull*np.sin(a)-drag*(v-near)
        if push:
            spots = np.rint(a/math.tau*ANGLES).astype(int) % ANGLES
            force += push*(torque[0][spots, np.roll(spots, -1, 1)]+torque[1][spots, np.roll(spots, 1, 1)])
        v = v+step*force
        a = a+step*v
        if birth != "same":
            new = rng.random(a.shape) < step/life
            a = np.where(new, rng.uniform(0, math.tau, a.shape), a)
            if birth == "rest":
                v = np.where(new, 0, v)
    return np.array(out), float(np.cos(a).mean())


def study():
    lives = [.5, 1., 2., 3., 5., 10.]
    drags, joined = ([(g, dragged(1., g, lives, moving=m)) for g in (.1, 1., 5., 20.)] for m in (0., 1.))
    print("dragged", drags, "joined", joined, flush=True)
    leaning = []
    for length in (.1, .5, .8):
        T = electric(length)
        for pull, push, life in ((0., 1., 10.), (.3, 3., 2.), (1., 3., 2.), (1., 3., 10.), (1., .3, 2.)):
            leaning.append((length, pull, push, life, *settle(T, pull, push, life)))
            print("leaning", leaning[-1], flush=True)
    sizes = []
    for drag, push in ((0., 0.), (1., 0.), (5., 0.), (1., 3.)):
        row = []
        for n in SIZES:
            w, _ = ring(n, drag=drag, push=push, rings=16384//n, time=120., torque=electric(.5))
            row.append(float(np.sqrt((w[40:]**2).mean())))
        sizes.append((drag, push, row))
        print("sizes", sizes[-1], flush=True)
    fading = {}
    for birth in BIRTHS:
        w, lined = ring(65536, drag=1., life=.3, birth=birth, start=1., time=101.)
        fading[birth] = [float(x) for x in w[:, 0]]
        print("fading", birth, np.round(w[::10, 0], 3), lined, flush=True)
    return dict(lives=lives, dragged=drags, joined=joined, leaning=leaning, sizes=sizes, fading=fading)


def check(data):
    """Raise ValueError unless the lab can fill its tables, chart and CSV from this."""
    lives = data.get("lives") or ()
    if not lives or not numbers(lives, len(lives)):
        raise ValueError("one_way.json needs the pairs' lives")
    # Rows of a few settings and then a list, one number for each life or size of ring.
    for name, settings, count in (("dragged", 1, len(lives)), ("joined", 1, len(lives)), ("sizes", 2, len(SIZES))):
        if not data.get(name) or not all(len(r) == settings+1 and numbers(r[:-1], settings) and numbers(r[-1], count) for r in data[name]):
            raise ValueError(f"one_way.json needs {count} numbers in each row of {name}")
    if not data.get("leaning") or not all(numbers(r, 7) for r in data["leaning"]):
        raise ValueError("one_way.json needs 7 numbers in each row of leaning")
    if set(data.get("fading") or ()) != set(BIRTHS) or not all(numbers(r, 101) for r in data["fading"].values()):
        raise ValueError("one_way.json needs 101 times for each kind of new pair")


def main():
    data = study()
    check(data)
    OUT.write_text(json.dumps(data)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
