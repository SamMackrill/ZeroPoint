"""Why does an electron have weight?

Ray Fleming writes that the zero-point fluctuations have no mass, "but stable or meta-stable objects that displace quantum fluctuations do have mass", and that the Higgs field isn't needed: "the quantum field serves the same purpose". Here we ask what the pairs have to do for that.

A wave without weight always runs at the speed of light, and turns one way. `flight` shows what weight does to it: the wave keeps turning over, from right to left and back. How often electrons and pions are found to have turned over is in READ.
So the question is what turns the waves over. `weight` lets all pairs pull on each other a little (Yoichiro Nambu's idea of 1960, taken from cold metals). Each pair is a stick. If it is upright, its wave turns only one way, and if it is tipped, the wave turns over. Below a certain pull nothing happens. Above it all of them tip together, and each holds the others tipped. An electron takes the place of one pair, so that pair can't lean any more, and what it gave to the others is missing. That is the electron's weight. `exact` checks this for a few sticks, with nothing left out.
`far` does the same for a pull like that of a charge, which reaches further the weaker it is, and `needed` finds how strong it has to be for an electron. `metal` is the same sum for a cold metal, where it can be read off. `shell` is Fleming's own estimate.
hbar and the speed of light are 1, and so is the finest energy that the pairs have.

    python -m sim.williamson_fleming.weight        all of it (about ten seconds), then packed for the lab
"""
from __future__ import annotations

import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"weight.json"
PLANCK = 1.220890e28                                              # the energy of a wave as short as Planck's length, in eV
WEIGHTS = dict(electron=510998.95, muon=105658375.5, proton=938272088.)  # eV
PION, FERMI = 139570390., 92.28e6                                 # the weight of a charged pion, and what tells how fast it falls apart (eV)
HC = 197.3269804                                                  # hbar times c, in MeV fm
BOLTZMANN = .08617333                                             # meV for each kelvin
ALPHA = 1/137.035999
EDGE = math.pi/3                                                  # how strong a pull like a charge's has to be before the pairs tip
READ = dict(
    # Electrons from beta decay: how fast (keV, v/c), and how much more often the spin points against the flight than along it, next to v/c. Koks and van Klinken 1976 (tritium), Greenberg and others 1960 (cobalt-60)
    spin=[["tritium", 15.2, 1.005, .026], ["cobalt-60", 194, .994, .057]],
    # How often a pion gives an electron, for each time it gives a muon: PIENU 2015. Light takes part, and changes that by so much (Marciano and Sirlin 1993, Cirigliano and Rosell 2007).
    pion=[1.2344e-4, .0030e-4], light=-.0374,
    # Cold metals: where they stop leading without loss (K), and what it takes to part a pair of electrons at 1 K (meV), Giaever and Megerle 1961
    metals=[["indium", 3.408, 1.05, .03], ["tin", 3.722, 1.11, .03], ["lead", 7.193, 2.68, .06]],
    # The proton: how strongly it pushes on spins in beta decay, and how hard a pion holds on to it, from two teams (see weight.md)
    axial=1.27641, hold=[[13.25, .05], [13.11, .10]],
    # The radius of the proton's charge (fm): what Fleming used, and what is known now
    radius=[.8775, .84075],
    # How often the particle of 125 GeV turns into a pair of these (Particle Data Group 2025, from ATLAS and CMS), with the errors down and up. For the electron there is only a limit.
    higgs=[["electron", 510998.95, 3.0e-4], ["muon", 105658375.5, 2.6e-4, 1.3e-4, 1.3e-4], ["tau", 1776.93e6, .060, .007, .008]])
SPEEDS = (0., .24, .5, .69, .9)
PULLS = tuple(float(q) for q in np.round(np.r_[np.linspace(.5, 1, 11), 1.001, 1.003, 1.01, 1.02, 1.03, 1.05, 1.075, np.linspace(1.1, 3, 39)], 4))
BEYOND = tuple(float(q) for q in np.geomspace(.001, 2, 46))       # how far above the edge a pull like a charge's is


# --- Turning over ------------------------------------------------------------------------------------------
def flight(speed, heavy=1., wide=12., cells=3000, h=.05, time=12.):
    """A wave with weight that flies along at `speed`. One part of it runs to the right and the other to the left, both at the speed of light, and each keeps turning into the other. Returns how fast the middle goes, and how much of the wave runs to the right."""
    push = heavy*speed/math.sqrt(1-speed**2)
    x = (np.arange(cells)-cells/2)*h
    p = 2*math.pi*np.fft.fftfreq(cells, h)
    e = np.hypot(p, heavy)
    much = np.exp(-((p-push)*wide)**2/2)*np.exp(-1j*p*x[0])
    right, left = (np.fft.ifft(much*np.sqrt((1+s*p/e)/2)) for s in (1, -1))
    size = math.sqrt((abs(right)**2+abs(left)**2).sum())
    right, left = right/size, left/size

    def middle():
        return ((abs(right)**2+abs(left)**2)*x).sum()
    start, shares = middle(), []
    c, s = math.cos(heavy*h), math.sin(heavy*h)
    for _ in range(round(time/h)):
        right, left = np.roll(right, 1), np.roll(left, -1)
        right, left = c*right-1j*s*left, c*left-1j*s*right
        shares.append((abs(right)**2).sum())
    return float((middle()-start)/time), float(np.mean(shares))


def pion(electron=WEIGHTS["electron"]):
    """How often a pion gives an electron, for each time it gives a muon. The pion doesn't spin, and the light partner always turns one way. So the electron has to be found turned over, and the lighter it is, the less often it is."""
    m, p = WEIGHTS["muon"], PION
    return (electron/m*(p*p-electron**2)/(p*p-m*m))**2


# --- Pairs that hold each other tipped ----------------------------------------------------------------------
def weight(pull):
    """How heavy a wave gets if each pair pulls on all others alike. `pull` is next to the least that does anything. The weight M has to keep itself up: M = 2 pull · (the sum of p²M/√(p²+M²) over all waves up to 1)."""
    if pull <= 1:
        return 0.
    lo, hi = 1e-30, 50.
    for _ in range(200):
        m = math.sqrt(lo*hi)
        if pull*(math.sqrt(1+m*m)-m*m*math.asinh(1/m)) > 1:
            lo = m
        else:
            hi = m
    return m


def lean(places, count, pull):
    """The same for `count` sticks in each of a few places: how much weight they give each other, and their energy"""
    p, n, m = np.array(places), np.array(count), 1.
    for _ in range(20000):
        new = 2*pull/sum(count)*(n*m/np.hypot(p, m)/2).sum()
        if abs(new-m) < 1e-14:
            break
        m = new
    return m, float(-(n*np.hypot(p, m)).sum()+sum(count)*m*m/(2*pull))


def exact(places, count, pull, total, steps=120):
    """The lowest energy of the sticks with nothing left out, when `total` more are up than down. The sticks in one place act as one big spin. (`total` here is the number of sticks to begin with, for how hard each one pulls.)"""
    spin = np.array(count)/2
    sizes = [np.arange(n+1)-n/2 for n in count]
    extra = 0. if sum(count) % 2 == 0 else .5
    states = np.array([(*q, extra-sum(q)) for q in itertools.product(*sizes[:-1]) if abs(extra-sum(q)) <= spin[-1]+1e-9])
    index = {tuple(q): k for k, q in enumerate(states)}
    each = 2*pull/total
    own = 2*states@np.array(places)-each*(spin*(spin+1)-states**2).sum(1)
    jumps = []
    for a, b in itertools.permutations(range(len(count)), 2):
        up, down = states[:, a], states[:, b]
        much = np.sqrt(np.maximum(spin[a]*(spin[a]+1)-up*(up+1), 0)*np.maximum(spin[b]*(spin[b]+1)-down*(down-1), 0))
        at = np.nonzero(much > 0)[0]
        to = states[at].copy()
        to[:, a] += 1
        to[:, b] -= 1
        jumps.append((np.array([index[tuple(q)] for q in to]), at, -each*much[at]))

    def act(x):
        y = own*x
        for to, at, much in jumps:
            y[to] += much*x[at]                                   # each state is met only once in a jump
        return y
    q = np.ones(len(states))/math.sqrt(len(states))
    basis, a, b = [q], [], []
    for _ in range(min(len(states), steps)):
        w = act(basis[-1])
        a.append(w@basis[-1])
        for v in basis:
            w = w-(w@v)*v
        size = np.linalg.norm(w)
        if size < 1e-12:
            break
        b.append(size)
        basis.append(w/size)
    n = len(a)
    return float(np.linalg.eigvalsh(np.diag(a)+np.diag(b[:n-1], 1)+np.diag(b[:n-1], -1))[0])


def taken(each, pull, places=(.2, .6, -.2, -.6)):
    """What it costs to take one stick out of the first place, with `each` sticks in each place: with nothing left out, and as √(p²+M²)"""
    full, less = [each]*4, [each-1, each, each, each]
    cost = exact(places, less, pull, 4*each)-exact(places, full, pull, 4*each)
    return [4*each, pull, cost, math.hypot(places[0], lean(places, full, pull)[0])]


# --- A pull like that of a charge --------------------------------------------------------------------------
def far(strength, h=.002, start=-9., most=400.):
    """How far the finest energy lies above the weight (as a logarithm) if the pairs pull on each other as charges of this strength do, by swapping one piece of light after another. We follow how much of the weight is left as we look closer and closer, until it has to end. None if the pull is too weak to give any weight."""
    c = 3*strength/math.pi

    def slope(t, b, d):
        return d, -2*d-c*b/(1+b*b*math.exp(-2*t))
    k = math.exp(2*start)
    b, d, t, own = 1-c/8*k, -c/4*k, start, None
    while t < most:
        p, q = slope(t, b, d)
        r, s = slope(t+h/2, b+h/2*p, d+h/2*q)
        u, v = slope(t+h/2, b+h/2*r, d+h/2*s)
        x, y = slope(t+h, b+h*u, d+h*v)
        nb, nd = b+h/6*(p+2*r+2*u+x), d+h/6*(q+2*s+2*v+y)
        if own is None and t+h > math.log(nb):                    # here the wave's own energy passes its weight
            now, then = t+h-math.log(nb), t-math.log(b)
            own = t-h*then/(now-then)
        if 2*nb+nd < 0:
            return t+h*(2*b+d)/((2*b+d)-(2*nb+nd))-(math.log(b) if own is None else own)
        b, d, t = nb, nd, t+h
    return None


def needed(energy):
    """How strong a pull like a charge's has to be, next to the edge, so that something weighs `energy` eV if Planck's length is the finest"""
    want, lo, hi = math.log(PLANCK/energy), 1.002, 1.02
    for _ in range(26):
        m = (lo+hi)/2
        got = far(m*EDGE, h=.005)
        lo, hi = (m, hi) if got is None or got > want else (lo, m)
    return (lo+hi)/2


# --- Where it has been read off -----------------------------------------------------------------------------
def metal():
    """In a cold metal electrons hold each other the same way. How much it takes to part two of them when it is very cold, next to the heat at which they let go. The pull drops out."""
    x, w = np.polynomial.legendre.leggauss(4000)
    top = 60.
    y, w = top*(x+1)/2, w*top/2

    def held(m, heat):                                            # with waves up to sinh(top/4) times the weight
        e = np.hypot(y, m)
        return (w*np.tanh(e/2/heat)/e).sum()
    lo, hi = .3, 1.
    for _ in range(60):
        m = (lo+hi)/2
        lo, hi = (m, hi) if held(0., m) > held(1., 1e-3) else (lo, m)
    return 2/lo


def shell(radius):
    """Fleming's estimate (MeV): the energy of all waves longer than the thing is wide, in as much space as it fills. He takes the thing as a ball, of `radius` fm."""
    return 2*math.pi**2*HC/(2*radius)**4*4/3*math.pi*radius**3


def shells():
    """That estimate next to the weight, for the proton with two radii, and for an electron as wide as its Compton wave"""
    electron = math.pi*HC/(WEIGHTS["electron"]/1e6)
    return [[name, r, shell(r), WEIGHTS[name]/1e6] for name, r in (*(("proton", r) for r in READ["radius"]), ("electron", electron))]


def grip():
    """How hard a pion holds on to a proton, if nearly all of the proton's weight comes from pairs that hold each other tipped"""
    return READ["axial"]*938.918754e6/FERMI


SET = dict(planck=PLANCK, weights=WEIGHTS, read=READ, edge=EDGE, alpha=ALPHA)


def make():
    say = lambda *a: print(*a, flush=True)
    flights = [[v, *flight(v)] for v in SPEEDS]
    say("speed, how fast the middle goes, how much runs to the right", flights)
    rare = pion()
    say("a pion gives an electron", rare, "times, with light", rare*(1+READ["light"]), "read", READ["pion"])
    edge = [[g, weight(g)] for g in PULLS]
    say("weight against pull", edge[-1], weight(1.1))
    few = [taken(n, g) for g in (.7, 1.) for n in (4, 8, 16, 32)]
    for q in few:
        say("sticks, pull, cost with nothing left out, and as a weight", *q)
    reach = [[x, far(EDGE*(1+x))] for x in BEYOND]
    say("a pull like a charge's", reach[0], reach[-1])
    need = {k: needed(v) for k, v in WEIGHTS.items()}
    say("needed next to the edge", need)
    cold = metal()
    say("metal", cold, [[n, cold*BOLTZMANN*t, r] for n, t, r, _ in READ["metals"]], "pion and proton", grip())
    say("Fleming's shell", shells())
    return tidy(dict(set=SET, flights=flights, pion=rare, edge=edge, few=few, far=reach, need=need, metal=cold, grip=grip(), shells=shells()), 7)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on weight are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on weight are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-3):
        return number(x) and abs(x-y) <= off*abs(y)
    need(isinstance(data, dict) and set(data) == {"set", "flights", "pion", "edge", "few", "far", "need", "metal", "grip", "shells"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 7))), "they were made in another world")
    need([q[0] for q in data["flights"]] == list(SPEEDS) and all(len(q) == 3 and number(q[1], q[0]-.005, q[0]+.005) and number(q[2], (1+q[0])/2-.003, (1+q[0])/2+.003) for q in data["flights"]), "a wave flies at another speed than its two parts make")
    value, off = READ["pion"]
    need(like(data["pion"], pion(), 1e-6) and abs(data["pion"]*(1+READ["light"])-value) < 2*off, "the pion does something else")
    need([q[0] for q in data["edge"]] == list(PULLS) and all(number(q[1]) and abs(q[1]-weight(q[0])) < 1e-6 for q in data["edge"]), "the pairs tip at another pull")
    need([q[:2] for q in data["few"]] == [[4*n, g] for g in (.7, 1.) for n in (4, 8, 16, 32)] and all(len(q) == 4 and all(map(number, q)) for q in data["few"]), "a check with few sticks is missing")
    for a, b in itertools.pairwise(data["few"]):
        need(a[1] != b[1] or abs(b[2]/b[3]-1) < .7*abs(a[2]/a[3]-1), "more sticks don't bring the cost closer to the weight")
    need(abs(data["few"][-1][2]/data["few"][-1][3]-1) < .01, "taking a stick out doesn't cost the weight")
    need(len(data["far"]) == len(BEYOND) and all(like(q[0], x) and number(q[1], 0) for q, x in zip(data["far"], BEYOND)) and all(a[1] > b[1] for a, b in itertools.pairwise(data["far"])), "a stronger pull doesn't give more weight")
    need(list(data["need"]) == list(WEIGHTS) and 1.003 < data["need"]["electron"] < data["need"]["muon"] < data["need"]["proton"] < 1.006 and all(map(number, data["need"].values())), "an electron needs another pull")
    need(like(data["metal"], 3.52775, 2e-3) and like(data["grip"], grip(), 1e-6), "a metal does something else")
    need(len(data["shells"]) == 3 and all(len(a) == len(b) and a[0] == b[0] and all(map(lambda x, y: like(x, y, 1e-5), a[1:], b[1:])) for a, b in zip(data["shells"], shells())), "Fleming's estimate is damaged")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
