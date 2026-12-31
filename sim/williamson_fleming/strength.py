"""How strong is a charge? As strong as it is easy to line up the pairs.

Ray Fleming calls a charge a "unit polariser": it always lines up the same amount of the aether, and how strong it is depends only on how easily the pairs let themselves be lined up. Here we ask that of Paul Dirac's full sea.
Each wave below zero and the empty place above it make one pair. In a field the two mix a little, and then the wave's middle isn't where it was. How far it can stray is the reach of its trembling, which is Williamson's loop (beat.py). How hard it is to move is the gap between the two.

`reach` works out how far a pair can stray, `switch` puts one in a field, `total` adds up all pairs down to some finest length, and `box` puts a charge in a small space full of waves and counts where they go.
`closer`, `seen` and `atoms` work out what an instrument should then read, and READ has what instruments did read. `own` asks what all this does to the electron itself.
Everything is in units in which hbar, the speed of light and the weight of the electron are 1.

    python -m sim.williamson_fleming.strength        all of it (a few seconds), then packed for the lab
"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from .beat import ALPHA, RUN, SWAP, bessel_k
from .both import tidy
from .whole import KEV, PM

OUT = Path(__file__).with_name("output")/"strength.json"
COUNTED = Path(__file__).with_name("counted.csv")
MEV = KEV/1e3
PLANCK = 1.616255e-35/(PM*1e-12)                                 # Planck's length
KINDS = (("electron", MEV, 1), ("muon", 105.658, 1), ("tau", 1776.93, 1))    # how heavy (MeV), and the square of the charge
SETS = dict(electrons=1, light=3, all=3, both=3)                 # how many of them, from the start of the list. `all` also has the heavier matter that has been counted.
PROTON = 1836.152673                                              # Fleming expects that protons make the same tight orbits as electrons, this many times as heavy (Goodbye Quarks, chapter 37). `both` has that second family too. Nobody has seen it yet.
# If an electron and a positron meet, heavier matter often comes out: pions, kaons, protons. counted.csv has how often, as many laboratories read it. Fleming holds that all of it is made of electrons, protons and their opposites in tight orbits ("onium"), and he rules out quarks. We only need the counts.
# A few notes are too sharp for that table. For these the width that belongs to electrons has been measured by itself (Particle Data Group 2022). Name, energy (GeV), width (keV).
NOTES = (("J/psi", 3.0969, 5.53), ("psi(2S)", 3.6861, 2.33), ("Upsilon", 9.4603, 1.34), ("Upsilon(2S)", 10.0233, .612), ("Upsilon(3S)", 10.3552, .443))
FIRST, LAST = .27914, 40.                                         # GeV. Two pions are the least that can come out. Above 40 GeV the counts also have what the Z does, so from there on we let the rate stay as it was.


# --- One pair ---------------------------------------------------------------------------------------------
def halves(p):
    """The two waves below zero with the momentum `p`, and the two places above"""
    _, v = np.linalg.eigh(np.einsum("iab,i->ab", RUN, np.asarray(p, float))+SWAP)
    return v[:, :2], v[:, 2:]


def reach(p):
    """How far a wave below zero can stray, squared, in each of the three directions, if a little of what is above is mixed in"""
    below, above = halves(p)
    gap = 2*math.sqrt(1+np.dot(p, p))
    return np.array([(abs(above.conj().T@r@below)**2).sum()/2 for r in RUN])/gap**2


def switch(field=.002, slow=0., long=8*math.pi, steps=4000, keep=200):
    """A wave below zero at rest, and a field that comes on, at once or over the time `slow`. Each row: time, field, and how far its middle has strayed along the field. The field also makes it run faster and faster, as it does with everything that has a charge. In a full sea all of that cancels, so we take it off."""
    u = halves([0, 0, 0])[0][:, 0]
    dt, push, x, rows = long/steps, 0., 0., [[0., 0. if slow else field, 0.]]

    def at(t):
        s = min(1, t/slow) if slow else 1
        return field*s*s*(3-2*s)
    for i in range(steps):
        push += at((i+.5)*dt)*dt/2
        w, v = np.linalg.eigh(push*RUN[0]+SWAP)
        x += np.vdot(u, RUN[0]@u).real*dt/2
        u = v@(np.exp(-1j*w*dt)*(v.conj().T@u))
        x += np.vdot(u, RUN[0]@u).real*dt/2+push/math.hypot(1, push)*dt
        push += at((i+.5)*dt)*dt/2
        if (i+1) % (steps//keep) == 0:
            rows.append([(i+1)*dt, at((i+1)*dt), x])
    return rows


# --- All of them ------------------------------------------------------------------------------------------
def total(finest, heavy=1.):
    """One over the strength of a charge, if only the pairs of one kind give the aether its springiness, and none is finer than `finest`. The strength is e²/4 pi eps0 hbar c, and that is 1/137 for a real one."""
    p = 1/(np.asarray(finest, float)*heavy)
    e = np.sqrt(1+p*p)
    return (2*np.arcsinh(p)-2*p/e+(p/e)**3/3)/(3*math.pi)


def added(finest, n=4000):
    """The same, added up from the waves themselves: how far each can stray, squared, over the gap, twice, for both spins and all directions of the field"""
    s = (np.arange(n)+.5)/n*math.asinh(1/finest)
    p, e = np.sinh(s), np.cosh(s)
    each = np.array([2*reach([0, 0, q]).sum()/3/(2*math.hypot(1, q)) for q in p])
    return float((2*each*p*p*e).sum()*math.asinh(1/finest)/n*2/math.pi)


def bunches(energies, wide=1e-3):
    """Where to cut a sorted list of energies, so that no bunch is wider than one part in a thousand. Measuring from the neighbour instead would join up a whole fine scan, and wash out the peak it was made for."""
    cuts, first = [], energies[0]
    for i, e in enumerate(energies):
        if e > first*(1+wide):
            cuts.append(i)
            first = e
    return cuts


@lru_cache
def counted():
    """The readings (energy in GeV, rate, error), what they add to one over the strength up to each of 300 energies, and the rate at the end. The sharp notes come on top."""
    rows = np.loadtxt(COUNTED, delimiter=",")
    low = rows[(rows[:, 0] <= LAST)]
    low = np.array([[np.average(q[:, k], weights=1/np.maximum(q[:, 2], .02*q[:, 1])**2) for k in (0, 1)] for q in np.split(low, bunches(low[:, 0]))])
    late = rows[(rows[:, 0] > 12) & (rows[:, 0] <= LAST)]
    level = float(np.average(late[:, 1], weights=1/np.maximum(late[:, 2], .02*late[:, 1])**2))
    x, y = np.log(np.r_[FIRST, low[:, 0], LAST]), np.r_[0, low[:, 1], level]
    grid = np.linspace(x[0], x[-1], 6001)
    rate = np.interp(grid, x, y)
    return rows, grid, rate, np.r_[0, np.cumsum((rate[1:]+rate[:-1])/2*np.diff(grid))]*2/(3*math.pi), level


def note(energy, width):
    """What a sharp note adds to one over the strength"""
    return 3*width*1e-6/(ALPHA**2*energy)


def heavier(finest):
    """What the heavier matter adds to one over the strength. How often a hit pulls a pair right out tells how far a weak field pulls it: `total` is the same sum for pairs of electrons."""
    top = 2*math.hypot(1, 1/finest)*MEV/1e3
    _, _, _, grown, level = counted()
    x = np.linspace(math.log(FIRST), math.log(LAST), 301)
    return float(np.interp(math.log(top), x, grown[::20]))+sum(note(e, w) for _, e, w in NOTES if e < top)+level*2/(3*math.pi)*max(0, math.log(top/LAST))


def kinds(finest, name):
    """All kinds in one of SETS together. A pair of protons by itself isn't in the second family of `both`, since it was counted already, and it seldom comes out."""
    if name == "both":
        return kinds(finest, "all")+kinds(finest*PROTON, "all")-float(total(finest*PROTON))
    return sum(q*float(total(finest, heavy/MEV)) for _, heavy, q in KINDS[:SETS[name]])+(heavier(finest) if name == "all" else 0)


def box(many=16, long=9., strength=1/137.036):
    """A small space with a plus charge in the middle, and Dirac's waves in it, up to `many` in the square of how many fit into its length `long`. Solve for all of them with the charge there, fill the lower half, and count how much of them has gathered round it. Then add up what `reach` says each pair does by itself. For some wave lengths: how long, the share of the charge that is hidden by what we counted, and by the pairs."""
    m = int(math.isqrt(many))
    N = np.array([(a, b, c) for a in range(-m, m+1) for b in range(-m, m+1) for c in range(-m, m+1) if a*a+b*b+c*c <= many])
    step, order = 2*math.pi/long, {tuple(q): i for i, q in enumerate(N)}
    E = np.sqrt(1+step**2*(N**2).sum(1))
    apart = ((N[:, None]-N[None])**2).sum(-1)*step**2
    pull = np.where(apart > 0, -4*math.pi*strength/np.maximum(apart, 1e-30), 0)/long**3          # on something with a minus charge
    H = np.einsum("pq,ab->paqb", pull, np.eye(4)).astype(complex)
    for i, q in enumerate(N):
        H[i, :, i] += np.einsum("i,iab->ab", q*step, RUN)+SWAP
    size = 4*len(N)
    v = np.linalg.eigh(H.reshape(size, size))[1][:, :size//2].reshape(len(N), 4, -1)
    both, rows = [halves(q*step) for q in N], []
    for way in ((1, 0, 0), (1, 1, 0), (2, 0, 0)):
        links = [(i, order[tuple(q+way)]) for i, q in enumerate(N) if tuple(q+way) in order]
        counted = sum(np.vdot(v[i], v[j]).real for i, j in links)
        push = -4*math.pi*strength/(step**2*np.dot(way, way))/long**3
        pairs = -sum(2*push*((abs(both[j][1].conj().T@both[i][0])**2).sum()+(abs(both[i][1].conj().T@both[j][0])**2).sum())/2/(E[i]+E[j]) for i, j in links)
        rows.append([2*math.pi/step/math.sqrt(np.dot(way, way)), counted, pairs])
    return rows


# --- What should an instrument read? ----------------------------------------------------------------------
def closer(kick, name="all", n=4000):
    """One over the strength that a hit with the momentum `kick` (MeV/c) finds, if from far away it is 137"""
    z = (np.arange(n)+.5)/n
    z = z*(1-z)
    found = 1/ALPHA-sum(q*2/math.pi*float((z*np.log1p((kick/heavy)**2*z)).sum())/n for _, heavy, q in KINDS[:SETS[name]])
    if name != "all":
        return found
    _, x, rate, _, level = counted()
    hit = (kick/1e3)**2
    seen = rate*hit/(np.exp(2*x)+hit)
    return found-2/(3*math.pi)*float(((seen[1:]+seen[:-1])/2*np.diff(x)).sum())-level/(3*math.pi)*math.log1p(hit/LAST**2)-sum(note(e, w)*hit/(e*e+hit) for _, e, w in NOTES)


def expected():
    """What the instruments in READ should read, with pairs of electrons only, with muons and taus as well, and with all kinds"""
    return [[float(closer(a, k)-closer(b, k)) for k in WAYS] for a, b, *_ in READ["falls"]], [[float(closer(a, k)) for k in WAYS] for a, *_ in READ["looks"]]


def strain(n=6000, top=60.):
    """Edwin Uehling's sum over all pairs of electrons that a charge can line up: the energy of each next to the least there is, and how much it adds"""
    s = (np.arange(n)+.5)/n*top
    return np.cosh(s), 2*ALPHA/(3*math.pi)*(1+.5/np.cosh(s)**2)*np.tanh(s)**2*top/n


def seen(r):
    """How much stronger than from far away a point charge looks from the distance `r`, with electron pairs only"""
    u, w = strain()
    return 1+float((w*np.exp(-2*u*r)).sum())


def atoms():
    """How far the pairs that line up round a proton pull the level 2s below 2p, in hydrogen (in MHz), and if a muon takes the electron's place (in meV)"""
    u, w = strain()
    out = []
    for heavy in (1., 206.768283):
        b = ALPHA*heavy/(1+heavy/PROTON)
        c = b+2*u
        s, p = b**3/2*(1/c**2-2*b/c**3+1.5*b*b/c**4), b**5/4/c**4
        out.append(ALPHA*float((w*(s-p)).sum())*KEV*1e6)
    return dict(hydrogen=out[0]*241798.924, muon=out[1])


# --- And the electron? ------------------------------------------------------------------------------------
def own(finest, full=True):
    """The energy in the electron's own electric field, next to its weight, from `finest` outwards. In an empty aether the electron is a point. In a full one its charge is the cloud from beat.py, and then the sum is a known function."""
    if not full:
        return ALPHA/2/finest
    return ALPHA/math.pi*(float(bessel_k(0, finest)) if finest > .01 else math.log(2/finest)-.5772156649)


LENGTHS = tuple(float(10**(-.25*k)) for k in range(91))
KICKS = tuple(float(10**(-1+.125*k)) for k in range(57))        # MeV/c
# What instruments read, and how sure it is (one standard error, all its parts together). Momenta in MeV/c.
# `falls` is by how much one over the strength falls between two of them: OPAL at small angles (hep-ex/0505072: 440 +- 58 +- 43 +- 30 parts in 100 000 of 137.036), then L3 at small and at large ones (hep-ex/0002035).
# `looks` is one over the strength itself: TOPAZ (Phys. Rev. Lett. 78, 424) and OPAL (hep-ex/0309053: +2.4 -2.3).
# In atoms: how far 2s lies above 2p in hydrogen (MHz), and how far below it if a muon takes the electron's place (meV, arXiv:1208.2637). `twice` is what two pairs in a row add to the second one, from the same paper.
READ = dict(falls=[[1345.4, 2463.7, .603, .107], [1449.1, 2500., .78, .26], [3500., 58600., 3.80, 1.29]], looks=[[57770., 128.5, 1.9], [193200., 126.7, 2.4]], hydrogen=1057.8, muon=202.3706, twice=1.508)
WAYS = ("electrons", "light", "all")
SET = dict(pm=PM, electron=KEV, alpha=ALPHA, planck=PLANCK, kinds=[[a, float(b), float(c)] for a, b, c in KINDS], proton=PROTON, notes=[list(q) for q in NOTES], first=FIRST, last=LAST, sets=SETS, read=READ)


def make():
    say = lambda *a: print(*a, flush=True)
    pairs = [[p, *(float(v) for v in reach([0, 0, p])[[0, 2]])] for p in (0., .5, 1., 2., 5., 10.)]
    say("reach", pairs)
    sudden, gentle = ([[t, f/.002, x/.002] for t, f, x in switch(slow=slow)] for slow in (0., 4*math.pi))
    say("sudden: at most", max(q[2] for q in sudden), "gentle: in the end", gentle[-1][2])
    adds = [[1/p, added(1/p), float(total(1/p))] for p in (1., 5., 100., 1e4)]
    say("added up", adds)
    waves = [[many, [[a, b/ALPHA, c/ALPHA] for a, b, c in q], max(abs(b/c-1) for _, b, c in q)] for many, q in ((k, box(k)) for k in (9, 16, 25))]
    say("box", waves)
    sums = {name: [kinds(d, name) for d in LENGTHS] for name in SETS}
    ends = {name: kinds(PLANCK, name) for name in SETS}
    say("at Planck's length", ends)
    near = [[k, *(closer(k, name) for name in WAYS)] for k in KICKS]
    falls, looks, levels = *expected(), atoms()
    say("should read", falls, looks, "in atoms", levels)
    field = [[d, own(d, False), own(d)] for d in LENGTHS]
    last = [own(PLANCK, False), own(PLANCK)]
    say("own field at Planck's length", last)
    rows, _, _, grown, level = counted()
    say("rate at the end", level, "seen by instruments so far", 1/ALPHA-looks[1][2])
    out = tidy(dict(set=SET, rates=rows.tolist(), heavy=grown[::20].tolist(), level=level, pairs=pairs, sudden=sudden, gentle=gentle, added=adds, box=waves, lengths=list(LENGTHS), sums=sums, ends=ends, near=near, falls=falls, looks=looks, atoms=levels, own=field, last=last))
    out["ends"] = tidy(ends, 6)                                   # the lab shows whole numbers, and 113.46 mustn't turn into 113.5 first
    return out


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on the strength of a charge are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on the strength of a charge are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=2e-3, least=1e-12):
        return number(x) and abs(x-y) <= off*abs(y)+least

    def same(x, y):
        """For lengths, which are never zero, but some are far shorter than `least`"""
        return like(x, y, least=0)
    need(isinstance(data, dict) and set(data) == {"set", "rates", "heavy", "level", "pairs", "sudden", "gentle", "added", "box", "lengths", "sums", "ends", "near", "falls", "looks", "atoms", "own", "last"}, "something is missing")
    need(data["set"] == tidy(SET), "they were made in another world")
    rows, _, _, grown, level = counted()
    need(len(data["rates"]) == len(rows) == 1400 and all(len(q) == 3 and all(map(like, q, r)) for q, r in zip(data["rates"], rows)), "what was counted is missing")
    need(len(data["heavy"]) == 301 and all(map(like, data["heavy"], grown[::20])) and like(data["level"], level), "the sum over what was counted is damaged")
    need([q[0] for q in data["pairs"]] == [0, .5, 1, 2, 5, 10] and all(like(q[1], 1/4/(1+q[0]**2)) and like(q[2], 1/4/(1+q[0]**2)**2) for q in data["pairs"]), "a pair strays too far")
    for name in ("sudden", "gentle"):
        need(len(data[name]) == 201 and all(len(q) == 3 and all(map(number, q)) and abs(q[0]-8*math.pi*k/200) < .02 for k, q in enumerate(data[name])), "a pair in a field is missing")
    need(.49 < max(q[2] for q in data["sudden"]) < .51 and min(q[2] for q in data["sudden"]) > -.01 and .24 < data["gentle"][-1][2] < .26, "a pair in a field does something else")
    need(len(data["added"]) == 4 and all(len(q) == 3 and all(map(number, q)) and like(q[1], q[2], 1e-3) and like(q[2], float(total(q[0]))) for q in data["added"]), "the pairs don't add up")
    need([q[0] for q in data["box"]] == [9, 16, 25] and all(len(q[1]) == 3 and all(len(p) == 3 and all(number(v, 0, 10) for v in p) and like(p[1], p[2], 5e-3) for p in q[1]) and number(q[2], 0, 1e-6) for q in data["box"]), "counting waves gives something else than adding up pairs")
    need(len(data["lengths"]) == len(LENGTHS) and all(map(same, data["lengths"], LENGTHS)) and set(data["sums"]) == set(data["ends"]) == set(SETS), "a sum is missing")
    for name in SETS:
        need(len(data["sums"][name]) == len(LENGTHS) and all(like(a, kinds(d, name)) for a, d in zip(data["sums"][name], LENGTHS)) and like(data["ends"][name], kinds(PLANCK, name)), "a sum is damaged")
    need([like(q[0], k) for q, k in zip(data["near"], KICKS)] == [True]*len(KICKS) and len(data["near"]) == len(KICKS) and all(len(q) == 4 and all(like(a, closer(q[0], name)) for a, name in zip(q[1:], WAYS)) for q in data["near"]), "how a charge looks from close by is missing")
    for name, right in zip(("falls", "looks"), expected()):
        need(len(data[name]) == len(right) and all(len(a) == 3 and all(map(like, a, b)) for a, b in zip(data[name], right)), "what an instrument should read is missing")
    off = [[abs(q[k]-r[-2])/r[-1] for name in ("falls", "looks") for q, r in zip(data[name], READ[name])] for k in range(3)]
    need(max(off[2]) < 2 < max(off[1]) < max(off[0]), "the pairs don't fit the readings as the lab says")
    need(number(data["atoms"]["hydrogen"], 26, 28) and like(data["atoms"]["muon"], 205.0074, 1e-4), "the atoms are missing")
    need(len(data["own"]) == len(LENGTHS) and all(len(q) == 3 and same(q[0], d) and like(q[1], own(d, False)) and like(q[2], own(d)) for q, d in zip(data["own"], LENGTHS)) and like(data["last"][0], own(PLANCK, False)) and like(data["last"][1], own(PLANCK)), "the electron's own field is missing")


if __name__ == "__main__":
    data = make()
    check(data)
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
