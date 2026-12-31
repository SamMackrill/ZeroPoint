"""Are light and an electron the same stuff?

Ray Fleming writes, after Louis de Broglie, that a photon is "composed of a series of bare quantum electron-positron pairs", and that such pairs have no mass. John Williamson says that an electron is light, caught in a loop. Here we take the simplest aether in which both can be worked out exactly: Dirac's full sea on one line, for waves that all run one way at the speed of light, without weight.

Each pair has a dial that can be a little early or late. A turn of the dials that runs along moves the waves of the sea to other places. `places` tells how far it moves them, and with that `count` finds how many electrons and holes there are, and their energy. If the dials swing out and come back, that is a flash of light, and it holds as many electrons as holes. If they go right round, it is a charge.
`train` does the same for turns that follow each other, also for parts of a turn, and `warm` for a sea that isn't quite cold. That can be held against a real sea of electrons in a chip, where such turns are made with short pulses (READ).
`light` counts the ripples in what a turn leaves behind, from the dials alone, and `ripples` checks that on the sea itself. `ways` shows what the smallest ripple does to the sea. `two` is what two whole turns cost, and `chance` where their electrons are found.
hbar and the speed of light are 1.

    python -m sim.williamson_fleming.same          all of it (a few seconds), then packed for the lab
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"same.json"
PLANCK, BOLTZMANN = 4.135667696, 86.17333262                      # µeV for each GHz, and for each kelvin
READ = dict(
    # Bisognin and others 2019: turns of a sea of electrons in a chip, made with short pulses. How often in a second (GHz), half the width of a pulse at half its height (ns), how warm (K), and then how often the first, second and third electron was found, and a hole, each with its error
    turns=[dict(turns=1, often=4., wide=.042, warm=.05, electrons=[[.83, .01], [.18, .01]], hole=[.03, .01]),
           dict(turns=2, often=4., wide=.042, warm=.05, electrons=[[1., 0.], [.69, .02], [.24, .02]], hole=None)],
    # The same with a gentle swing to and fro: how often, how far (µV), how warm, and how often an electron and a hole were found
    swing=dict(often=9., far=31., warm=.06, electron=.26, hole=.25),
    # STAR 2021: how many pairs of an electron and a positron were seen where two flashes met, and nothing else
    pairs=6085)
SHAPES = ("soft", "round", "hard")
WIDE = .1                                                         # half the width of a turn at half its height, next to the way to the next one
TURNS = tuple(float(q) for q in np.round(np.linspace(0, 3, 61), 3))
SWINGS = (.05, .1, .2, .3, .5, .75, 1., 1.5, 2.)
APART = (0., .5, 1., 2., 3., 5., 8., 12., 20.)                    # in half-widths
TIGHT = (.3, .1, .03, .01, .003, .001)                            # how wide an electron is, next to the whole row


# --- What a turn does to the sea ---------------------------------------------------------------------------
def turn(shape, wide, points=1 << 14):
    """The dials along a ring of length 1 that they go round once, all told. How steep they go: `soft` is Lorentz's curve, `round` is Gauss's, `hard` is the same all along and nothing outside. All are as wide at half their height."""
    x = (np.arange(points)+.5)/points-.5
    if shape == "soft":
        return x, 2*np.arctan(np.tan(math.pi*x)/math.tanh(math.pi*wide))
    if shape == "round":
        y = x/wide*math.sqrt(math.log(2))
        return x, math.pi*np.array([math.erf(v) for v in y])/math.erf(y[-1])
    return x, math.pi*np.clip(x/wide, -1, 1)


def places(dials):
    """How often each wave of the sea ends up n places higher, for a ring full of dials"""
    size = len(dials)
    return np.fft.fftfreq(size, 1/size), abs(np.fft.fft(np.exp(1j*dials))/size)**2


def count(dials):
    """Electrons, holes and energy (next to 2 pi over the length of the ring) of what the dials leave in a full sea. From each place below zero a wave goes n places up, so n of them cross zero."""
    n, much = places(dials)
    return float((n*much)[n > 0].sum()), float((-n*much)[n < 0].sum()), float((n*n*much).sum()/2)


def train(turns, shape="soft", wide=WIDE):
    """Electrons and holes for each turn, if turns follow each other for ever. `turns` can also be a part."""
    x, dials = turn(shape, wide)
    n, much = places(turns*(dials-2*math.pi*x))
    n = n+turns
    return float((n*much)[n > 0].sum()), float((-n*much)[n < 0].sum())


def lone(turns, shape):
    """The same for whole turns that are all alone, so in a very long ring"""
    return count(turns*turn(shape, 1/2000, 1 << 18)[1])


def flash(swing, waves=0., wide=1/200, points=1 << 15):
    """Electrons, holes and energy (next to 1 over its half-width) of a flash: the dials swing out by so many turns, and come back. With `waves` they swing to and fro that often within a half-width."""
    x = ((np.arange(points)+.5)/points-.5)/wide
    a, b, e = count(2*math.pi*swing*np.exp(-x*x/2)*np.cos(2*math.pi*waves*x))
    return a, b, e*2*math.pi*wide


def warm(turns, often, wide, heat, swing=None, cells=60, high=22):
    """How often the first three electrons and the first hole are found for each pulse, in a sea that isn't cold. The pulses mix places that are whole steps apart, so for each part of a step there is a matrix, and it says how full they are."""
    points = 4096
    x = (np.arange(points)+.5)/points
    dials = swing*np.sin(2*math.pi*x) if swing else turns*turn("soft", wide, points)[1]
    p = np.fft.fft(np.exp(1j*dials))/points
    step, heat = PLANCK*often, BOLTZMANN*heat
    full = lambda e: 1/(1+np.exp(np.clip(e/heat, -500, 500)))
    n, k = np.arange(-high, high), np.arange(-3*high, 3*high)
    move = p[(n[:, None]-k[None, :]) % points]
    electrons, holes = [], []
    for w in (np.arange(cells)+.5)/cells*step:
        now = (move*full(w+k*step))@move.conj().T
        electrons.append(np.linalg.eigvalsh(now[high:, high:])[::-1][:3])
        holes.append(np.linalg.eigvalsh((np.eye(2*high)-now)[:high, :high])[-1])
    return [*(float(q) for q in np.mean(electrons, axis=0)), float(np.mean(holes))]


# --- Ripples -----------------------------------------------------------------------------------------------
def light(dials):
    """Read from the dials alone: how many ripples there are, and their energy (next to 2 pi over the length of the ring). A whole turn that goes on evenly all along the ring isn't a ripple, and is left out."""
    size = len(dials)
    turns = round((dials[-1]-dials[0])/(2*math.pi)*size/(size-1))
    much = abs(np.fft.fft(dials-2*math.pi*turns*np.arange(size)/size)/size)**2
    k = np.arange(1, size//2)
    return float((k*much[k]).sum()), float((k*k*much[k]).sum()), turns*turns/2


def ripples(dials, most=6, size=160):
    """The same counted on the sea itself: how many ripples there are of each length. A ripple k takes a wave from any place to the one k steps up."""
    points = len(dials)
    p = np.fft.fft(np.exp(1j*dials))/points
    n = np.arange(-size, size)
    move = p[(n[:, None]-n[None, :]) % points]
    full = move[:, :size]@move[:, :size].conj().T
    out = []
    for k in range(1, most+1):
        # Keep away from the ends of the list, where waves are missing
        low = np.arange(size//2, 3*size//2)
        first = full[low, low+k].sum()
        swap = (full[np.ix_(low+k, low+k)]*(np.eye(size)-full[np.ix_(low, low)]).T).sum()
        out.append(float((abs(first)**2+swap.real)/k))
    return out


def ways(k, deep=40):
    """What the smallest ripple of k steps does to a full sea: each way to lift one wave by k steps, and how often it is found"""
    found = {}
    for hole in range(-deep, 0):
        if hole+k >= 0:                                           # only an empty place can take a wave
            found[hole, hole+k] = 1.
    size = sum(found.values())
    return [[h, e, v/size] for (h, e), v in found.items()], size/k


def near(share):
    """How often an electron and its hole in the smallest ripple are nearer to each other than this part of a wavelength"""
    x = np.linspace(0, math.pi*share, 20001)[1:]
    return float(2/math.pi*(np.sin(x)**2/x**2).sum()*(x[1]-x[0]))


def held(wide):
    """An electron on a ring that is `wide` at half its height: how many ripples it holds, and which part of its energy is theirs"""
    r = math.exp(-4*math.pi*wide)
    some, theirs, own = -math.log(1-r), r/(1-r), .5
    return some, theirs/(theirs+own)


# --- Two of them -------------------------------------------------------------------------------------------
def two(apart):
    """What two whole turns cost, next to two that are far from each other. `apart` is in half-widths. How steep the dials are, squared."""
    return 1+1/(1+(apart/2)**2)


def counted(apart, wide=1/400, points=1 << 16):
    """The same, but counted in the sea: how far its waves have to go up"""
    x = (np.arange(points)+.5)/points-.5
    soft = lambda at: 2*np.arctan2(np.sin(math.pi*(x-at)), math.tanh(math.pi*wide)*np.cos(math.pi*(x-at)))
    whole = lambda *at: count(sum(map(soft, at)))
    return whole(-apart*wide/2, apart*wide/2)[2]/whole(-.25, .25)[2]


def chance(x, y, apart):
    """How likely it is to find one electron at x and the other at y, for two whole turns. All in half-widths."""
    a = apart/2
    each = lambda q: ((q-a)**2+1)*((q+a)**2+1)
    return (x-y)**2/each(x)/each(y)*2*(1+a*a)/math.pi**2


def readings():
    out = [warm(q["turns"], q["often"], q["wide"]*q["often"], q["warm"]) for q in READ["turns"]]
    s = READ["swing"]
    return out, warm(0, s["often"], 0, s["warm"], swing=s["far"]/PLANCK/s["often"])


SET = dict(read=READ, shapes=SHAPES, wide=WIDE)


def make():
    say = lambda *a: print(*a, flush=True)
    alone = {s: [lone(q, s) for q in (1, 2, 3)] for s in SHAPES}
    say("whole turns alone: electrons, holes, energy", alone)
    flashes = [[q, *flash(q)] for q in SWINGS]
    say("flashes: swing, electrons, holes, energy", flashes)
    trains = {s: [[q, *train(q, s)] for q in TURNS] for s in SHAPES}
    say("half a turn after another", {s: trains[s][10] for s in SHAPES})
    chip, swing = readings()
    say("a warm sea", chip, "read", READ["turns"], "and swinging", swing, READ["swing"])
    pair = [[d, two(d), counted(d)] for d in APART]
    say("two whole turns: apart, cost from the dials, cost in the sea", pair)
    x, dials = turn("soft", .06)
    check_light = [ripples(dials), [float(q) for q in (lambda k: np.exp(-4*math.pi*.06*k)/k)(np.arange(1, 7))]]
    say("ripples in an electron, counted in the sea and read from the dials", check_light)
    keep = [[w, *held(w)] for w in TIGHT]
    say("an electron: how wide, ripples, part of the energy that is theirs", keep)
    say("the smallest ripple", ways(5), "near", near(.5), near(1))
    return tidy(dict(set=SET, alone=alone, flashes=flashes, trains=trains, chip=chip, swing=swing, pair=pair, ripples=check_light, held=keep, near=[near(.5), near(1)]), 7)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on light and an electron are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on light and an electron are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-3):
        return number(x) and abs(x-y) <= off*max(1, abs(y))
    need(isinstance(data, dict) and set(data) == {"set", "alone", "flashes", "trains", "chip", "swing", "pair", "ripples", "held", "near"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 7))), "they were made in another world")
    need(list(data["alone"]) == list(SHAPES) and all(len(q) == 3 and all(len(r) == 3 and all(map(number, r)) for r in q) for q in data["alone"].values()), "a whole turn is missing")
    for shape, rows in data["alone"].items():
        need(all(like(a-b, k, 1e-4) for k, (a, b, _) in enumerate(rows, 1)), "a whole turn has another charge")
        need(all(b < 1e-6 if shape == "soft" else b > .02 for _, b, _ in rows), "a whole turn leaves other holes")
    need([q[0] for q in data["flashes"]] == list(SWINGS) and all(len(q) == 4 and all(map(number, q)) and like(q[1], q[2], 1e-6) and q[1] > 0 for q in data["flashes"]), "a flash has a charge")
    need(list(data["trains"]) == list(SHAPES) and all([q[0] for q in rows] == list(TURNS) and all(len(q) == 3 and all(map(number, q)) and like(q[1]-q[2], q[0], 1e-4) for q in rows) for rows in data["trains"].values()), "turns that follow each other are damaged")
    need(all(q[2] < 1e-6 if q[0] == round(q[0]) else q[2] > 1e-5 for q in data["trains"]["soft"]), "soft whole turns leave holes, or parts leave none")
    chip, swing = readings()
    need(len(data["chip"]) == len(chip) and all(len(a) == 4 and all(like(x, y) for x, y in zip(a, b)) for a, b in zip([*data["chip"], data["swing"]], [*chip, swing])), "the sea in the chip does something else")
    first = data["set"]["read"]["turns"][0]
    need(all(abs(a-b[0]) < 2*b[1] for a, b in zip(data["chip"][0], first["electrons"])) and abs(data["chip"][0][3]-first["hole"][0]) < first["hole"][1], "one turn isn't as read")
    need([q[0] for q in data["pair"]] == list(APART) and all(len(q) == 3 and like(q[1], two(q[0]), 1e-6) and like(q[2], q[1], 6e-3) for q in data["pair"]), "two whole turns cost something else")
    need(len(data["ripples"]) == 2 and all(len(q) == 6 for q in data["ripples"]) and all(like(a, b, 2e-3) for a, b in zip(*data["ripples"])), "the ripples in the sea aren't those of the dials")
    need([q[0] for q in data["held"]] == list(TIGHT) and all(len(q) == 3 and all(map(like, q[1:], held(q[0]))) for q in data["held"]) and all(a[2] < b[2] for a, b in itertools.pairwise(data["held"])), "an electron holds other ripples")
    need(like(data["near"][0], near(.5)) and like(data["near"][1], near(1)), "a pair in a flash is somewhere else")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
