"""Where is Williamson's loop in a real electron? In the beat of Dirac's wave.

In loop.py a wave ran round a closed line in the pairs. The line kept it in, but we found nothing that holds the line itself.
John Williamson and Martin van der Mark point to something else in their paper of 1997: the "Zitterbewegung", a trembling that Erwin Schrödinger found in Dirac's wave in 1930. It beats twice as fast as the wave turns, and whatever trembles does it at light speed, as their loop does. So here all pairs are in step, everywhere, and there is no line and no hole. We only look closely.

`tremble` lets a cloud of Dirac's wave go in full space, and follows its middle. `corkscrew` looks at one that travels.
`cloud`, `within` and `speed` say what is round a spot where some of an electron's charge is, if the places below zero are taken. Victor Weisskopf asked that in 1939 (Physical Review 56, 72), and found that the charge isn't in a point any more. `lattice` works the same out on a small grid straight from the rule that no two waves share a place.
Everything is in units in which hbar, the speed of light and the weight of the wave are 1.

    python -m sim.williamson_fleming.beat        all of it (a minute or two), then packed for the lab
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy
from .whole import KEV, PM

OUT = Path(__file__).with_name("output")/"beat.json"
ALPHA = 1/137.036
LAMB = 1.0578                                                  # GHz, how far the levels 2s and 2p1/2 of hydrogen are apart

SPIN = np.array([[[0, 1], [1, 0]], [[0, -1j], [1j, 0]], [[1, 0], [0, -1]]], complex)
NONE = np.zeros((2, 2))
RUN = np.array([np.block([[s, NONE], [NONE, -s]]) for s in SPIN])               # which way it runs: right-handed waves along their spin, left-handed ones against it
SWAP = np.block([[NONE, np.eye(2)], [np.eye(2), NONE]]).astype(complex)         # the pairs turn each into the other
TURN = np.array([np.block([[s, NONE], [NONE, s]]) for s in SPIN])


def rounder(push=0.):
    """The one wave that runs to the right with all its strength now, and forwards a quarter of a round later, while it goes up with the momentum `push`. At rest, half of it is above zero with its spin up, and the other half below zero with its spin down."""
    return np.linalg.eigh(RUN[0]+.5j*(SWAP+push*RUN[2])@RUN[1]/math.hypot(1, push))[1][:, -1]


def upright():
    """A wave at rest above zero, with its spin up"""
    return np.linalg.eigh(SWAP+.5*TURN[2])[1][:, -1]


def tremble(wide=3., above=False, push=0., long=6*math.pi, steps=96, n=64, dx=.5):
    """A round cloud, `wide` from its middle, in full space. With `above` it has only waves with an energy above zero. `push` is its momentum along its axis. Waves below zero go against their momentum, so a cloud that is half of each doesn't travel. Each row: time, where its middle is (x, y, z), and how well it fits onto itself at the start (1 if it is the same, -1 if it is upside down)."""
    x = (np.arange(n)-n/2+.5)*dx
    X = np.stack(np.meshgrid(x, x, x, indexing="ij"))
    k = 2*math.pi*np.fft.fftfreq(n, dx)
    K = np.stack(np.meshgrid(k, k, k, indexing="ij"))
    E = np.sqrt(1+(K**2).sum(0))
    u = upright() if above else rounder(push)
    F = np.fft.fftn(u[:, None, None, None]*np.exp(-(X**2).sum(0)/(4*wide**2)+1j*push*X[2]), axes=(1, 2, 3))

    def energy(q):
        return np.einsum("iab,bxyz,ixyz->axyz", RUN, q, K, optimize=True)+np.einsum("ab,bxyz->axyz", SWAP, q)
    if above:
        F = F+energy(F)/E
    F /= math.sqrt((abs(F)**2).sum())
    G, rows = energy(F)/E, []
    for t in np.linspace(0, long, steps+1):
        q = np.cos(E*t)*F-1j*np.sin(E*t)*G
        much = (abs(np.fft.ifftn(q, axes=(1, 2, 3)))**2).sum(0)
        rows.append([t, *((much*X).sum((1, 2, 3))/much.sum()), np.vdot(F, q).real])
    f = np.fft.ifftn(F, axes=(1, 2, 3))
    f /= math.sqrt((abs(f)**2).sum())
    j = np.einsum("axyz,iab,bxyz->ixyz", f.conj(), RUN[:2], f, optimize=True).real
    return dict(wide=wide, push=push, above=above, rows=rows, magnet=2*float((X[0]*j[1]-X[1]*j[0]).sum())/2)


def corkscrew(push, wide=6., n=64, dx=.75, steps=16):
    """A cloud that trembles and travels: one at rest, as somebody sees it who runs past. Then the half above zero has the momentum `push`, and the half below has -`push`, so both go the same way. The cloud is the same all along its axis, `wide` across. In each slice the middle of the charge goes round a circle. Give the energy, and the radius of that circle."""
    x = (np.arange(n)-n/2+.5)*dx
    X = np.stack(np.meshgrid(x, x, indexing="ij"))
    k = 2*math.pi*np.fft.fftfreq(n, dx)
    K = np.stack(np.meshgrid(k, k, indexing="ij"))
    turn, u = math.asinh(push)/2, rounder()
    past, energy = math.cosh(turn)*np.eye(4)+math.sinh(turn)*RUN[2], math.hypot(1, push)
    E, halves = np.sqrt(energy**2+(K**2).sum(0)), []
    for side in (1, -1):
        v = past@(u+side*SWAP@u)/2
        F = np.fft.fft2(v[:, None, None]*np.exp(-(X**2).sum(0)/(4*wide**2)))
        F = F+side*(np.einsum("iab,bxy,ixy->axy", RUN[:2], F, K, optimize=True)+np.einsum("ab,bxy->axy", SWAP+side*push*RUN[2], F))/E
        halves.append((side, F))
    round_ = 0
    for i in range(steps):
        t = math.pi/energy*i/steps
        much = (abs(np.fft.ifft2(sum(np.exp(-1j*side*E*t)*F for side, F in halves)))**2).sum(0)
        round_ += complex(*(much*X).sum((1, 2)))/much.sum()*np.exp(-2j*math.pi*i/steps)/steps
    return energy, float(abs(round_))


def flat(wide=3., above=False, long=12*math.pi, steps=48, n=128, dx=.25):
    """The same in the flat world, where the wave has two parts, as in the browser"""
    x = (np.arange(n)-n/2+.5)*dx
    X = np.stack(np.meshgrid(x, x, indexing="ij"))
    k = 2*math.pi*np.fft.fftfreq(n, dx)
    K = np.stack(np.meshgrid(k, k, indexing="ij"))
    E = np.sqrt(1+(K**2).sum(0))
    u = np.array([1, 0] if above else [1, 1])
    F = np.fft.fftn(u[:, None, None]*np.exp(-(X**2).sum(0)/(4*wide**2)), axes=(1, 2))

    def energy(q):
        return np.stack([q[0]+(K[0]-1j*K[1])*q[1], (K[0]+1j*K[1])*q[0]-q[1]])
    if above:
        F = F+energy(F)/E
    F /= math.sqrt((abs(F)**2).sum())
    G, rows = energy(F)/E, []
    for t in np.linspace(0, long, steps+1):
        q = np.cos(E*t)*F-1j*np.sin(E*t)*G
        much = (abs(np.fft.ifftn(q, axes=(1, 2)))**2).sum(0)
        rows.append([t, *((much*X).sum((1, 2))/much.sum()), np.vdot(F, q).real])
    return dict(wide=wide, above=above, rows=rows)


# --- What is round a spot of charge? ---------------------------------------------------------------------
def bessel_k(n, x):
    """The functions K_n, from their integral, for a few thousand places at a time"""
    x, t = np.asarray(x, float), np.linspace(0, 12, 2401)
    rise, weight = np.cosh(t), np.cosh(n*t)*(t[1]-t[0])
    weight[0] /= 2
    return np.concatenate([np.exp(-np.multiply.outer(q, rise))@weight for q in np.array_split(x.ravel(), x.size//4000+1)]).reshape(x.shape)


def cloud(r):
    """If there is some of the electron's charge at one spot, how much of it is at a distance `r` from there, in each bit of space? In an empty aether there is none, as all of it is in that one spot. In a full one the electron takes a place that the sea can't use, and that spreads it out."""
    return bessel_k(1, r)/(2*math.pi**2*np.asarray(r))


def within(r, n=4000):
    """How much of it is no further away than `r`"""
    s = (np.arange(n)+.5)/n*r
    return float((2/math.pi*s*bessel_k(1, s)).sum()*r/n)


def speed(r):
    """How fast the charge seems to run round that spot, as far out as its middle: the current next to the charge"""
    return bessel_k(2, r)/bessel_k(1, r)


def filled(r, full, n=6000, top=6.):
    """`within`, if only the places with a momentum up to about `full` are taken"""
    p = (np.arange(n)+.5)/n*top*full
    take = np.exp(-(p/full)**2)*(1-1/np.sqrt(1+p*p))
    return 1-2/math.pi*float((take*(np.sin(p*r)-p*r*np.cos(p*r))/p).sum())*top*full/n


def lattice(n=5, long=6.):
    """A small box with `n` places each way. Every place below zero is taken by one wave, and there is one electron with its spin up. Work out how the charge at one place goes with the charge and the current at every other, straight from what the waves are. Then do so again with the formula, and give the greatest difference. `n` has to be odd, so that for each wave there is one that goes the other way."""
    if not n % 2:
        raise ValueError("The lattice needs an odd number of places")
    k, x = 2*math.pi*np.fft.fftfreq(n, long/n), np.arange(n)*long/n
    P, X = (np.stack(np.meshgrid(q, q, q, indexing="ij"), -1).reshape(-1, 3) for q in (k, x))
    N, E = n**3, np.sqrt(1+(P**2).sum(1))
    wave = np.exp(1j*X@P.T)/math.sqrt(N)
    below = (np.eye(4)-(np.einsum("pi,iab->pab", P, RUN)+SWAP)/E[:, None, None])/2
    sea = np.einsum("xp,pab,yp->xayb", wave, below, wave.conj(), optimize=True)
    u, one = upright(), np.einsum("xy,ab->xayb", np.eye(N), np.eye(4))
    more = sea+np.einsum("a,b->ab", u, u.conj())[None, :, None, :]/N

    def go_with(q, what):
        return np.einsum("ybc,cyd,db->y", q[:, :, 0, :], (one-q)[0], what, optimize=True).real*N
    f = np.exp(1j*X@P.T)/E
    formula = [f.sum(1).real/N-1/N, (f*1j*P[:, 1]).sum(1).real/N, -(f*1j*P[:, 0]).sum(1).real/N, np.zeros(N)]
    exact = [go_with(more, what)-go_with(sea, what) for what in (np.eye(4), *RUN)]
    return max(float(abs(a-b).max()) for a, b in zip(formula, exact)), float(max(abs(q).max() for q in exact))


def looks(rows, q):
    """How much of a hit a round lump gives back as one, if the kick is `q`: 1 for a point. `rows`: distance and how much charge there is in each shell."""
    r, much = np.array(rows).T
    x = np.maximum(np.multiply.outer(np.asarray(q, float), r), 1e-9)
    return ((np.sin(x)/x*much).sum(-1)/much.sum())**2


WIDE = 1., 1.5, 2., 3., 4.
PUSH = 0., 1., 2.
FAR = tuple(round(.05*k, 2) for k in range(1, 101))
FULL = 2., 5., 20.
KICKS = tuple(round(.05*k, 2) for k in range(81))
SET = dict(pm=PM, electron=KEV, alpha=ALPHA, lamb=LAMB)


def radius(rows):
    """Half the way across, from where the middle starts to where it is after half a round (the time in which it would get there if it went on as it began)"""
    k = min(range(len(rows)), key=lambda i: abs(rows[i][0]-math.pi/2))
    return math.dist(rows[0][1:3], rows[k][1:3])/2


def make():
    say = lambda *a: print(*a, flush=True)
    free = []
    for wide in WIDE:
        q = tremble(wide)
        q["radius"] = radius(q["rows"])
        free.append(q)
        say(wide, "radius", round(q["radius"], 4), "after one round", round(q["rows"][16][4], 4), "after two", round(q["rows"][32][4], 4))
    still = [tremble(wide, above=True) for wide in WIDE]
    say("above zero only: magnets", [round(q["magnet"], 4) for q in still], "it strays", max(abs(v) for q in still for p in q["rows"] for v in p[1:4]))
    fast = []
    for push in PUSH:
        energy = math.hypot(1, push)
        q = tremble(4., push=push, long=math.pi/energy, steps=32)
        side = max(math.dist(p[1:3], q["rows"][0][1:3]) for p in q["rows"])/2
        fast.append([push, energy, side])
    past = [[push, *corkscrew(push)] for push in PUSH]
    say("with momentum", fast, "and travelling", past)
    fine = [[name, radius(tremble(3., long=math.pi, steps=16, **how)["rows"])] for name, how in (("usual", {}), ("wide", dict(n=80)), ("fine", dict(n=80, dx=.4)))]
    say(fine)
    sea = dict(rows=[[r, within(r), float(speed(r))] for r in FAR], filled=[[full, [[r, filled(r, full)] for r in FAR[::2]]] for full in FULL], lattice=lattice())
    half = next(r for r in np.arange(.2, 3, .001) if within(r, 400) > .5)
    r = (np.arange(200000)+.5)*2e-4
    g = 4*math.pi*r*r*cloud(r)*2e-4
    sea.update(half=float(half), mean=float((g*r).sum()/g.sum()), root=math.sqrt(float((g*r*r).sum()/g.sum())), all=float(g.sum()))
    say({k: v for k, v in sea.items() if k not in ("rows", "filled")})
    from .polarise import OUT as before
    q = json.loads(before.read_text(encoding="utf-8"))["still"]
    far = q["energy"]*q["reach"]/q["n"]                       # in units of its own hbar/Mc
    lump = [[(k+1)*far, p[0]**2+p[1]**2] for k, p in enumerate(q["rows"])]
    lumps = dict(root=math.sqrt(sum(a*a*b for a, b in lump)/sum(b for _, b in lump)), rows=[[k, float(looks(lump, k))] for k in KICKS])
    say(lumps["root"], lumps["rows"][::10])
    hydrogen = dict(one=ALPHA**4/2*KEV*1e6, two=ALPHA**4/16*KEV*1e3/4.135667696e-6)          # in meV, and in GHz
    say(hydrogen)
    return tidy(dict(set=SET, free=free, still=still, fast=fast, past=past, fine=fine, sea=sea, lumps=lumps, hydrogen=hydrogen, flat=[flat(), flat(1.5), flat(above=True)]))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for the beat are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the beat are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def times(rows, long, steps, width):
        return len(rows) == steps+1 and all(len(q) == width and all(map(number, q)) and abs(q[0]-long*k/steps) < 2e-3*long for k, q in enumerate(rows))
    need(isinstance(data, dict) and set(data) == {"set", "free", "still", "fast", "past", "fine", "sea", "lumps", "hydrogen", "flat"}, "something is missing")
    need(data["set"] == tidy(SET), "they were made in another world")
    for name, above in (("free", False), ("still", True)):
        need([(q["wide"], q["push"], q["above"]) for q in data[name]] == [(wide, 0, above) for wide in WIDE] and all(times(q["rows"], 6*math.pi, 96, 5) for q in data[name]), "a cloud in full space is missing")
    size = [q["radius"] for q in data["free"]]
    need(all(map(number, size)) and size == sorted(size) and all(abs(q["radius"]-radius(q["rows"])) < 1e-3 for q in data["free"]) and .47 < size[-1] < .5, "the loop has another size")
    need(all(data["free"][k]["rows"][16][4] < -.98 and data["free"][k]["rows"][32][4] > .94 for k in (3, 4)), "it doesn't fit after two rounds")
    need(all(abs(q[k]) < 1e-9 for p in data["still"] for q in p["rows"] for k in (1, 2, 3)) and all(number(q["magnet"], .7, 1) for q in data["still"]) and data["still"][-1]["magnet"] > .96, "a wave above zero trembles, or is no magnet")
    need([q[0] for q in data["fast"]] == list(PUSH) and all(len(q) == 3 and all(map(number, q)) and abs(q[1]-math.hypot(1, q[0])) < 1e-3 and .94 < q[2]*2*q[1] < 1 for q in data["fast"]), "the loop doesn't shrink as it should")
    need([q[0] for q in data["past"]] == list(PUSH) and all(len(q) == 3 and all(map(number, q)) and abs(q[1]-math.hypot(1, q[0])) < 1e-3 and .97 < q[2]*2*q[1]**2 < 1.01 for q in data["past"]), "the corkscrew doesn't get narrower as it should")
    need([q[0] for q in data["fine"]] == ["usual", "wide", "fine"] and all(number(q[1], .4, .5) for q in data["fine"]) and max(q[1] for q in data["fine"])-min(q[1] for q in data["fine"]) < 1e-3, "it depends on the space that we gave it")
    sea = data["sea"]
    need([q[0] for q in sea["rows"]] == list(FAR) and all(abs(q[1]-within(q[0], 1000)) < 2e-3 and abs(q[2]/speed(q[0])-1) < 1e-3 for q in sea["rows"]), "the cloud is damaged")
    need([q[0] for q in sea["filled"]] == list(FULL) and all([p[0] for p in q[1]] == list(FAR[::2]) and all(number(p[1], 0, 1.01) for p in q[1]) for q in sea["filled"]), "a sea that is partly full is missing")
    need(len(sea["lattice"]) == 2 and number(sea["lattice"][0], 0, 1e-9) and number(sea["lattice"][1], .1, 1), "the small lattice doesn't agree")
    need(all(number(sea[k]) for k in ("half", "mean", "root", "all")) and abs(sea["half"]-.942) < .002 and abs(sea["mean"]-4/math.pi) < .002 and abs(sea["root"]-math.sqrt(3)) < .002 and abs(sea["all"]-1) < 1e-3, "the cloud has another size")
    need([q[0] for q in data["lumps"]["rows"]] == list(KICKS) and data["lumps"]["rows"][0][1] == 1 and all(number(q[1], 0, 1) for q in data["lumps"]["rows"]) and number(data["lumps"]["root"], 3, 3.3), "the older electron is missing")
    need(number(data["hydrogen"]["one"], .7, .75) and number(data["hydrogen"]["two"], 21, 23), "hydrogen is missing")
    need([(q["wide"], q["above"]) for q in data["flat"]] == [(3, False), (1.5, False), (3, True)] and all(times(q["rows"], 12*math.pi, 48, 4) for q in data["flat"]), "a cloud in the flat world is missing")


if __name__ == "__main__":
    data = make()
    check(data)
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
