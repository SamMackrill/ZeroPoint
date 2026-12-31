"""Can the pairs turn right round in full space?

On one row of pairs, an electron is light with one whole turn of the pairs in it (see `same`). Here we ask what becomes of such a turn in full space, where light has two ways to swing.

Each pair has a dial: it says how far the pair turns waves over early or late (see `whole`). Take a wall in which the dials go round once, from one side to the other.
`cross` sends light through that wall. Maxwell's rules are changed only where dials differ, and the light comes out with its swing twisted. In crystals that has been read off (READ).
`charge` puts the wall into a magnet and counts Dirac's full sea. In a magnet the waves run along the lines of the field only, on rungs. The lowest rung is just our row, and on the others all waves come in twos that cancel.
`lined` says when light alone can turn the dials, and `pion` holds that against how fast a pion becomes two flashes.
`own` and `price` ask if an electron could be such a turn, closed to a ring: how much of a line its own magnet has, and what a whole line would weigh.
hbar, the speed of light and the weight of an electron are 1, unless it says otherwise.

    python -m sim.williamson_fleming.wall         all of it (a few seconds), then packed for the lab
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"wall.json"
ALPHA = 1/137.035999
PM = .3861593                                                     # hbar/mc of an electron in pm
READ = dict(
    # Wu and others 2016: the light's twist and what comes back, put together, give the strength of a charge: one over
    strength=137.9,
    # Mogi and others 2022: a film in which the dials turn half round, on a base that bends light this much. The twist in thousandths of a radian, as given in the text
    half=1.6, index=3.46,
    # How often a neutral pion becomes two flashes, as a width in eV with its two errors put together (PrimEx-II 2020), the weight of the pion (MeV), and the number that tells how fast a charged one falls apart (MeV)
    pion=[7.802, .117], heavy=134.9768, fall=92.28,
    # KTeV 2008: how much of it, at most, has the two flashes swinging the same way
    alike=.033)
TURNS = (.25, .5, 1., 1.5, 2.)
WIDTHS = (.01, .1, 1., 10.)                                       # how thick the wall is, next to a wave of the light over 2 pi
SHARP = (.1, .2, .3, .4, .48, .52, .6, .8, 1., 2., 3.)                 # how wide the wall is, next to hbar/mc
RINGS = tuple(float(q) for q in np.geomspace(1e-6, .3, 23))       # how thick the line of the ring is, next to its radius


# --- Light through the wall --------------------------------------------------------------------------------
def cross(turns, wide, steps=4000):
    """How far the swing of light is twisted (in radians) by a wall in which the dials go round `turns` times, and how much of the light comes through. For light that turns right or left, the wall is a push that goes with the slope of the dial."""
    reach = 12*wide
    x = np.linspace(reach, -reach, steps+1)
    h = x[1]-x[0]
    slope = lambda s: math.pi*turns/wide/math.cosh(s/wide)**2
    out = []
    for way in (1, -1):
        e, d = np.exp(1j*reach), 1j*np.exp(1j*reach)              # only light that goes on to the right, behind the wall

        def f(s, e, d):
            return d, -e-way*ALPHA/math.pi*slope(s)*e
        for s in x[:-1]:
            a, b = f(s, e, d)
            c, k = f(s+h/2, e+h/2*a, d+h/2*b)
            m, n = f(s+h/2, e+h/2*c, d+h/2*k)
            o, p = f(s+h, e+h*m, d+h*n)
            e, d = e+h/6*(a+2*c+2*m+o), d+h/6*(b+2*k+2*n+p)
        out.append(1/((e+d/1j)/2*np.exp(1j*reach)))
    return float(np.angle(out[0]/out[1])/2), float(np.mean(np.abs(out)**2))


def film(turns, index):
    """The same for a thin film on a base that bends light, in radians"""
    return math.atan(2*ALPHA*turns/(1+index))


# --- The sea in a magnet -----------------------------------------------------------------------------------
def sea(level, field, wide, length=30., top=40., turns=1):
    """All energies of the waves on one rung in a magnet, along a ring of this length on which the dials go round once within `wide`. On the lowest rung the spin points one way only. The dials turn as pairs do that hold on to their neighbours and would rather all agree (four times the arctangent of exp(x/wide))."""
    step = 2*math.pi/length
    k = step*np.arange(-int(top/step), int(top/step)+1)
    n = 4*len(k)
    x = (np.arange(n)-n/2)*length/n
    dial = 2*math.pi*turns*(.5+np.arctan(np.sinh(x/wide))/math.pi)
    dial += 2*math.pi*turns*(x/length)*(1-(dial[-1]-dial[0])/(2*math.pi*turns))  # so that it closes
    parts = np.fft.fft(np.exp(1j*dial))/n*np.exp(-2j*math.pi*np.fft.fftfreq(n)*(n*x[0]/length))
    mix = parts[(np.arange(len(k))[:, None]-np.arange(len(k))[None])%n]
    zero = 0*mix
    if level == 0:
        return np.linalg.eigvalsh(np.block([[np.diag(k), mix], [mix.conj().T, -np.diag(k)]]))
    side, k = math.sqrt(2*level*field)*np.eye(len(k)), np.diag(k)
    return np.linalg.eigvalsh(np.block([[k, side, mix, zero], [side, -k, zero, mix], [mix.conj().T, zero, -k, -side], [zero, mix.conj().T, -side, k]]))


def charge(energies, soft=4.):
    """How many more waves there are below zero than above, over two. Fast waves count less and less, so that it doesn't matter where we stop. What that costs goes with (a + b log s)/s², where s is `soft`, so three sums tell where it leads."""
    one, two, four = (float(-.5*(np.sign(energies)*np.exp(-(energies/(soft*k))**2)).sum()) for k in (1, 2, 4))
    return (one-8*two+16*four)/9


# --- What light can do alone --------------------------------------------------------------------------------
def flash(way, swing, much=1.):
    """The electric and the magnetic field of a flash that runs along `way` and swings along `swing`"""
    way, swing = (np.array(v, float)/np.linalg.norm(v) for v in (way, swing))
    e = much*(swing-way*(way@swing))
    return e, np.cross(way, e)


def lined(*flashes):
    """How far the electric field and the magnetic field of all of them together point the same way. Only that turns the dials."""
    e, b = (sum(f[k] for f in flashes) for k in (0, 1))
    return float(e@b)


def pion():
    """How often a neutral pion becomes two flashes (as a width in eV), if it is a ripple of the dials that turns them all a little, and a whole turn twists light by 1/137"""
    m, f = READ["heavy"]*1e6, READ["fall"]*1e6
    return ALPHA**2*m**3/(64*math.pi**3*f**2)


# --- A turn that closes to a ring --------------------------------------------------------------------------
def through(thin):
    """How much of its own field goes through a ring, for each bit of current and of radius. `thin` is how thick the line is, next to the radius (James Clerk Maxwell's sum for two rings)."""
    r = 1-thin
    k2 = 4*r/(1+r)**2
    a, b, s, p = 1., thin/(2-thin), k2/2, .5
    while abs(a-b) > 1e-15:
        a, b, c = (a+b)/2, math.sqrt(a*b), (a-b)/2
        p *= 2
        s += p*c*c
    k = math.pi/2/a
    e, root = k*(1-s), math.sqrt(k2)
    return math.sqrt(r)*((2/root-root)*k-2/root*e)


def own(radius, thin):
    """How many lines go through a ring if its magnet is as strong as that of an electron. A smaller ring needs more current for that, so it has more of them."""
    # The magnet is current x pi R² = e/2 (Dirac's), what goes through is R x through x current, one line is 2 pi/e, and e² = 4 pi/137
    return ALPHA/math.pi*through(thin)/radius


def full(thin):
    """How small the ring has to be so that this is one whole line"""
    return ALPHA/math.pi*through(thin)


def price(radius, thin):
    """What one whole line through a ring of this radius (next to hbar/mc) weighs, next to an electron"""
    return math.pi/ALPHA/(2*radius*through(thin))


SET = dict(alpha=ALPHA, pm=PM, read=READ)


def make():
    say = lambda *a: print(*a, flush=True)
    light = [[t, w, *cross(t, w)] for t in TURNS for w in WIDTHS]
    say("a whole turn twists light by", [q for q in light if q[0] == 1], "1/137 is", ALPHA)
    say("half a turn on the base", 1e3*film(.5, READ["index"]), "read", READ["half"])
    rungs = [[n, b, charge(sea(n, b, 2.))] for b in (.5, 3.) for n in (0, 1, 2, 3)]
    for q in rungs:
        say("rung, field, charge for each line", *q)
    walls = [[w, charge(e), float(e[np.argmin(abs(e))])] for w in SHARP for e in [sea(0, 1., w)]]
    for q in walls:
        say("how wide the wall, charge for each line, the wave nearest to zero", *q)
    say("a pion", pion(), READ["pion"])
    ring = [[t, through(t), own(.5, t), price(.5, t), full(t), price(full(t), t)] for t in RINGS]
    say("ring", ring[0], ring[-1])
    return tidy(dict(set=SET, light=light, rungs=rungs, walls=walls, pion=pion(), ring=ring), 7)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on turns in full space are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on turns in full space are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-4):
        return number(x) and abs(x-y) <= off*max(abs(y), 1e-9)

    def table(rows, long, wide):
        return len(rows) == long and all(len(q) == wide and all(map(number, q)) for q in rows)
    need(isinstance(data, dict) and set(data) == {"set", "light", "rungs", "walls", "pion", "ring"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 7))), "they were made in another world")
    need(table(data["light"], len(TURNS)*len(WIDTHS), 4) and [q[:2] for q in data["light"]] == [[t, w] for t in TURNS for w in WIDTHS], "a wall is missing")
    need(all(abs(q[2]-q[0]*ALPHA) < 1e-4*ALPHA*q[0]+2*(q[0]*ALPHA)**3 and .999 < q[3] < 1.0001 for q in data["light"]), "a turn twists light by something else than 1/137")
    need(table(data["rungs"], 8, 3) and [q[:2] for q in data["rungs"]] == [[n, b] for b in (.5, 3.) for n in range(4)] and all(abs(q[2]-(q[0] == 0)) < 1e-3 for q in data["rungs"]), "a line holds another charge")
    need(table(data["walls"], len(SHARP), 3) and [q[0] for q in data["walls"]] == list(SHARP) and all(abs(q[1]-(q[0] > .5)) < 5e-3 and (q[2] < 0) == (q[0] > .5) for q in data["walls"]), "another wall is too sharp")
    need(like(data["pion"], pion()) and abs(data["pion"]-READ["pion"][0]) < READ["pion"][1], "the pion isn't as read")
    need(table(data["ring"], len(RINGS), 6) and all(like(q[0], t) and like(q[1], through(t)) and like(q[2], own(.5, t)) and like(q[3], price(.5, t)) and like(q[4], full(t)) and like(q[5], price(full(t), t)) for q, t in zip(data["ring"], RINGS)), "a ring has another magnet")
    need(all(a[2] > b[2] and a[3] < b[3] for a, b in itertools.pairwise(data["ring"])) and data["ring"][0][2] < .07 and data["ring"][0][3] > 30 and data["ring"][0][5] > 400, "an electron could pay for a whole line")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
