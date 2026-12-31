"""What is inside a flash of light?

On one row of pairs, a flash of light is an electron beside a positron (see `same`). Real light has two ways to swing, and in full space the two could fly apart. So what holds them together, and can anybody see them?

`pair` puts an electron and a positron into a flash of real light, with Dirac's waves and nothing else, and finds how often they are there, how they share its energy and how they go round each other. `share`, `sideways` and `wide` are the same in short formulas.
At CERN electrons were shot at light, and sometimes they hit one half of a pair. How often that happens, for each share of the energy, was read (READ). `hit` works out the whole encounter of two flashes that make a pair, with nothing left out at this order, and `held` turns that into what was read. Nothing is adjusted. `fits` then asks how heavy the pairs in light have to be.
hbar and the speed of light are 1, and energies are in GeV unless it says otherwise.

    python -m sim.williamson_fleming.flash         all of it (a few seconds), then packed for the lab
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"flash.json"
ALPHA = 1/137.035999
MUON, ELECTRON = .1056583755, .51099895e-3
HC = 197.3269804                                                  # hbar times c, in MeV fm
READ = dict(
    # OPAL 1999, tables 6 to 8: how much of muon pairs a hit finds in light. For each sharpness (GeV²): from which to which share of the energy, how much, and the two errors
    held=[[3.0, [[0, .1, .113, .006, .007], [.1, .2, .230, .009, .008], [.2, .3, .300, .011, .010], [.3, .4, .363, .013, .012], [.4, .5, .364, .014, .008], [.5, .6, .409, .017, .011], [.6, .7, .507, .021, .020], [.7, .8, .516, .025, .013], [.8, .9, .574, .029, .034], [.9, .97, .397, .029, .059]]],
          [13.4, [[0, .1, .095, .010, .007], [.1, .2, .264, .018, .014], [.2, .3, .319, .023, .014], [.3, .4, .428, .028, .020], [.4, .5, .446, .030, .018], [.5, .6, .558, .034, .023], [.6, .7, .698, .040, .030], [.7, .8, .770, .044, .026], [.8, .9, .871, .053, .033], [.9, .97, .795, .053, .044]]],
          [130., [[.1, .4, .343, .094, .034], [.4, .6, .578, .079, .052], [.6, .8, .936, .109, .063], [.8, .9, 1.125, .130, .057]]]],
    # The light in it wasn't quite free: it came from an electron near by, and this is how far it was from being so (GeV²)
    near=.05,
    # ATLAS 2021: how often two flashes bounce off each other (nb), with the three errors put together, and what was worked out for it
    bounce=[120., 22., 78., 8.])
SHARES = tuple(float(q) for q in np.round(np.r_[.005, .015, np.linspace(.03, .97, 48), .98], 4))
WEIGHTS = tuple(float(q) for q in np.round(np.linspace(0, .2, 21), 3))
SIZES = tuple(float(q) for q in np.geomspace(.01, 6, 41))         # how wide a pair opens, next to hbar/mc

I2, O2 = np.eye(2), np.zeros((2, 2))
PAULI = np.array([[[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]]])
GAMMA = np.array([np.block([[I2, O2], [O2, -I2]]).astype(complex)]+[np.block([[O2, s], [-s, O2]]) for s in PAULI])
SIGN = np.array([1., -1, -1, -1])
RIGHT, LEFT = np.array([0, -1, -1j, 0])/math.sqrt(2), np.array([0, 1, -1j, 0])/math.sqrt(2)


def slash(p):
    return np.einsum("...m,mij->...ij", p*SIGN, GAMMA)


# --- A pair in a flash -------------------------------------------------------------------------------------
def wave(p, spin, heavy, other=False):
    """Dirac's wave for an electron with the push p, or for a positron. `spin` is 1 along the flight and -1 against it."""
    size = math.sqrt(p@p)
    a, b = math.acos(max(-1., min(1., p[2]/size))), math.atan2(p[1], p[0])
    along = np.array([[math.cos(a/2), math.sin(a/2)*np.exp(1j*b)], [-math.sin(a/2)*np.exp(-1j*b), math.cos(a/2)]])
    e = math.sqrt(size**2+heavy**2)
    up, down = math.sqrt(e+heavy), math.sqrt(e-heavy)
    s = along[0 if (spin > 0) != other else 1]
    turn = spin if not other else -spin
    return np.r_[up*s, turn*down*s] if not other else np.r_[down*turn*s, up*s]


def pair(u, k, heavy=1., angle=0., light=RIGHT, energy=3e4):
    """How strongly a pair is in a flash, for each way that its two spins can point: the electron has the part u of the energy and a push k to one side, and the positron has the rest. What it takes is over the energy that is missing, as always when something is there only for a while."""
    p = np.array([k*math.cos(angle), k*math.sin(angle), u*energy])
    q = np.array([0, 0, energy])-p
    # E1 + E2 - k, without losing digits
    missing = ((k*k+heavy**2)/(2*u*energy)+(k*k+heavy**2)/(2*(1-u)*energy))
    e1, e2 = math.sqrt(p@p+heavy**2), math.sqrt(q@q+heavy**2)
    out = {}
    for a in (1, -1):
        for b in (1, -1):
            much = wave(p, a, heavy).conj()@GAMMA[0]@slash(light)@wave(q, b, heavy, True)
            out[a, b] = much/missing*math.sqrt(4*math.pi*ALPHA*energy/(2*energy*4*e1*e2*(2*math.pi)**3))
    return out


def share(u, k, heavy=1.):
    """How many pairs there are in a flash for each bit of the share u and of the push k to the side (both ways across)"""
    return ALPHA/(2*math.pi**2)*((u*u+(1-u)**2)*k*k+heavy**2)/(k*k+heavy**2)**2


def bessel(n, x):
    t = np.linspace(0, 12, 6001)
    return float((np.exp(-x*(np.cosh(t)-1))*np.cosh(n*t)).sum()*(t[1]-t[0])*math.exp(-x)-.5*math.exp(-x)*(t[1]-t[0]))


def sideways(x):
    """How many pairs there are for each step in how wide they open, in powers of e. `x` is next to hbar/mc."""
    return ALPHA/math.pi*x*x*(2/3*bessel(1, x)**2+bessel(0, x)**2)


def pairs(fine, heavy=1.):
    """How much of a flash is pairs, if you can see pushes to the side up to `fine`"""
    r = (fine/heavy)**2
    return ALPHA/(2*math.pi)*(2/3*math.log(1+r)+1/3*r/(1+r))


# --- What a hit finds --------------------------------------------------------------------------------------
NODES, SHARE = np.polynomial.legendre.leggauss(48)


def hit(total, sharp, near, heavy):
    """How often two flashes make a pair, in 1/GeV². `total` is the square of the energy of the two together, `sharp` and `near` say how far each is from being free light. Returned for both swinging across, the sharp one along, the other along, and both along, then what brings the flow of the two to what `held` needs."""
    w = math.sqrt(total)
    a, b = (total-sharp+near)/(2*w), (total+sharp-near)/(2*w)
    k = math.sqrt(a*a+sharp)
    p, q = np.array([a, 0, 0, k]), np.array([b, 0, 0, -k])
    dot = a*b+k*k
    flow = dot**2-sharp*near
    beta = math.sqrt(1-4*heavy**2/total)
    # Most pairs come out nearly straight ahead, so the angles are taken closer there
    steep = (a*w+sharp)/(k*w*beta)
    top = math.atanh(1/steep)
    c = np.tanh(NODES*top)*steep
    each = (1-np.tanh(NODES*top)**2)*steep*top*SHARE
    s = np.sqrt(np.maximum(0, 1-c*c))
    one = np.stack([np.full_like(c, w/2), beta*w/2*s, 0*c, beta*w/2*c], -1)
    two = one*SIGN
    first, last = slash(one)+heavy*np.eye(4), slash(two)-heavy*np.eye(4)
    t, u = one-p, one-q
    below = [((v*v*SIGN).sum(-1)-heavy**2)[:, None, None] for v in (t, u)]
    middle = [(slash(v)+heavy*np.eye(4))/d for v, d in zip((t, u), below)]
    factor = (4*math.pi*ALPHA)**2*beta/(16*math.pi)/(4*math.sqrt(flow))

    def often(x, y):
        x, y = slash(x), slash(y)
        m = x@middle[0]@y+y@middle[1]@x
        bar = GAMMA[0]@m.conj().transpose(0, 2, 1)@GAMMA[0]
        return float((np.einsum("nij,nji->n", first@m@last, bar).real*each).sum()*factor)
    along = math.sqrt(sharp/flow)*(q+p*dot/sharp), math.sqrt(near/flow)*(p+q*dot/near)
    return (often(RIGHT, RIGHT)+often(RIGHT, LEFT))/2, often(along[0], RIGHT), often(RIGHT, along[1]), often(*along), dot/math.sqrt(flow)


def held(u, sharp, near, heavy):
    """What was read: how much of a flash a hit finds in pairs of this weight that have the share u of its energy, next to 1/137"""
    total = sharp/u-sharp-near
    if total <= 4*heavy**2:
        return 0.
    across, first, second, both, flow = hit(total, sharp, near, heavy)
    return sharp/(4*math.pi**2*ALPHA**2)*flow*(across+first-second/2-both/2)


def formula(u, sharp, heavy):
    """The same for free light (V. M. Budnev and others, 1975)"""
    b = math.sqrt(1-4*heavy**2*u/sharp/(1-u))
    v, o, ln = 1-u, 1-b*b, math.log((1+b)/(1-b))
    return u/math.pi*((u*u+v*v)*ln-b+8*b*u*v-b*o*v*v+o*v*(v*(1+b*b)/2-2*u)*ln)


def between(curve, rows):
    """The mean of a curve, given at SHARES, over each step that was read"""
    out = []
    for a, b, *_ in rows:
        x = np.linspace(a, b, 41)
        out.append(float(np.interp((x[1:]+x[:-1])/2, SHARES, curve).mean()))
    return out


def off(curves):
    """How far the curves are from what was read, in squares of the errors"""
    return sum((v-r[2])**2/(r[3]**2+r[4]**2) for curve, (_, rows) in zip(curves, READ["held"]) for v, r in zip(between(curve, rows), rows))


def fits(table):
    """Which weight the pairs in light need, with its error down and up, from the curves for WEIGHTS"""
    fine = np.linspace(WEIGHTS[1], WEIGHTS[-1], 1901)
    much = np.array([off(curves) for curves in table])
    # A smooth line through the points, each stretch from the four nearest ones
    at = np.array([sum(much[j]*math.prod((m-WEIGHTS[i])/(WEIGHTS[j]-WEIGHTS[i]) for i in near if i != j) for j in near) for m in fine for near in [range(max(0, min(len(WEIGHTS)-4, int(m/.01)-1)), max(0, min(len(WEIGHTS)-4, int(m/.01)-1))+4)]])
    best = int(at.argmin())
    inside = fine[at <= at[best]+1]
    return [float(fine[best]), float(fine[best]-inside[0]), float(inside[-1]-fine[best]), float(at[best])]


SET = dict(alpha=ALPHA, muon=MUON, electron=ELECTRON, hc=HC, read=READ, shares=SHARES, weights=WEIGHTS)


def make():
    say = lambda *a: print(*a, flush=True)
    counted = [[u, k, sum(abs(v)**2 for v in pair(u, k).values()), share(u, k)] for u in (.1, .3, .5, .8) for k in (.3, 1., 4.)]
    say("pairs in a flash, counted with Dirac's waves and from the formula", counted[0], counted[-1])
    free = [[u, q, held(u, q, 1e-9, MUON), formula(u, q, MUON)] for q in (3., 130.) for u in (.1, .5, .9)]
    say("free light: ours and as printed", free)
    table = [[[held(u, q, READ["near"], m) for u in SHARES] for q, _ in READ["held"]] for m in WEIGHTS]
    say("best weight, errors, and how far off", fits(table))
    real = [[held(u, q, READ["near"], MUON) for u in SHARES] for q, _ in READ["held"]]
    say("with the muon's own weight", off(real), "for", sum(len(r) for _, r in READ["held"]), "readings")
    size = [[x, sideways(x)] for x in SIZES]
    say("how wide they open", size[0], size[-1])
    return tidy(dict(set=SET, counted=counted, free=free, table=table, real=real, off=off(real), fit=fits(table), size=size), 6)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on the inside of light are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on the inside of light are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-3):
        return number(x) and abs(x-y) <= off*abs(y)
    need(isinstance(data, dict) and set(data) == {"set", "counted", "free", "table", "real", "off", "fit", "size"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 6))), "they were made in another world")
    need(len(data["counted"]) == 12 and all(len(q) == 4 and like(q[3], share(*q[:2]), 1e-4) and like(q[2], q[3], 2e-3) for q in data["counted"]), "Dirac's waves give other pairs than the formula")
    need(len(data["free"]) == 6 and all(len(q) == 4 and like(q[3], formula(*q[:2], MUON), 1e-4) and like(q[2], q[3], 1e-3) for q in data["free"]), "free light holds something else")
    whole = lambda t: len(t) == 3 and all(len(c) == len(SHARES) and all(number(v, 0, 3) for v in c) for c in t)
    need(len(data["table"]) == len(WEIGHTS) and all(whole(t) for t in data["table"]) and whole(data["real"]), "a curve is missing")
    need(all(sum(a[i]) > sum(b[i]) for a, b in itertools.pairwise(data["table"][8:]) for i in range(3)), "heavier pairs are there more often")
    need(like(data["off"], off(data["real"]), 1e-3) and data["off"] < 36, "the pairs aren't as read")
    need(len(data["fit"]) == 4 and all(like(a, b, .02) for a, b in zip(data["fit"], fits(data["table"]))) and abs(data["fit"][0]-MUON) < max(data["fit"][1:3]), "the pairs in light have another weight")
    need(off(data["table"][0]) > data["off"]+40, "pairs without weight fit as well")
    need(len(data["size"]) == len(SIZES) and all(like(x, y, 1e-4) and like(v, sideways(x), 1e-3) for (x, v), y in zip(data["size"], SIZES)), "pairs open to other widths")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
