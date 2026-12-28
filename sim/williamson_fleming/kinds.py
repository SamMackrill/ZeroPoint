"""Can two kinds of pairs push further than one? Two bodies in a sea of jittering pairs of both of Fleming's kinds.

Fleming fills space with two kinds of pairs (The Zero-Point Universe, ch. 17). Each end of a pair has an electric charge and a matter charge.
In an electron-like pair the end that is matter is negative, and in a proton-like pair it is positive. Put one of each side by side. If their electric ends pull, their matter ends push, and he says that this push reaches as far as gravity.

Here a pair leans, and is pulled back as if by a spring. How far it leans is x, and

    energy = Σ ½|x|² + ½|∂x/∂t|² + ease·Σ (1 + matter·s·s') x·T·x'

T is how two dipoles act on each other. s is +1 for one kind and −1 for the other, so a pair's matter dipole is s times its electric one. `matter` is how strong matter forces are next to electric ones.
The pairs jitter with the least energy they can have, half a quantum in each way to swing. Two bodies take the place of some pairs, and we ask how that energy changes with how far apart they are.
Lengths are in units of the gap between pairs, and energies in quanta of one pair's own swing.

    python -m sim.williamson_fleming.kinds       works everything out and packs it for the lab (about 3 minutes)
"""
from __future__ import annotations

import argparse
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"kinds.json"
MANY = 64                                          # pairs along each side of the box, which goes on over and over
EASE, MATTER = .08, (0., .25, .5, .75, 1.)
APART = tuple(range(4, 17))
ONE, FLAT = np.eye(3), (0, 1, 2)


# --- Two pairs by themselves ---------------------------------------------------------------------------
def ends(turn, tilt, at=(0., 0., 0.), size=.6):
    """Where the matter end and the antimatter end of a pair are. `turn` goes round z, and `tilt` is up from flat."""
    n = np.array([math.cos(tilt)*math.cos(turn), math.cos(tilt)*math.sin(turn), math.sin(tilt)])*size/2
    return np.array(at)+n, np.array(at)-n


def charges(kind):
    """The electric and the matter charges of the two ends. Kind is −1 for electron-like, +1 for proton-like."""
    return (kind, -kind), (1, -1)


def forces(left, right, kinds):
    """The electric force and the matter force on the right pair, each as if as strong as the other, and the part of them that is ends pushing, along the line between the pairs. Charges are 1."""
    (e1, m1), (e2, m2) = (charges(k) for k in kinds)
    middle = (sum(right)-sum(left))/2
    way = middle/np.linalg.norm(middle)
    out, push = np.zeros((2, 3)), 0.
    for i in (0, 1):
        for j in (0, 1):
            r = right[j]-left[i]
            f = r/np.linalg.norm(r)**3
            for k, q in enumerate((e1[i]*e2[j], m1[i]*m2[j])):
                out[k] += q*f
                push += max(0, q)*float(f@way)
    return out[0], out[1], push


# --- How dipoles in a lattice act on each other --------------------------------------------------------
def ewald(k, far=4, eta=2.2):
    """Σ (1 − 3nn)/r³ · exp(ik·r) over all the other places in a cubic lattice, split in a near and a far part that both add up fast"""
    g = np.arange(-far, far+1)
    r = np.array(np.meshgrid(g, g, g, indexing="ij")).reshape(3, -1).T.astype(float)
    d = np.sqrt((r**2).sum(1))
    r, d = r[(d > 0) & (d <= far)], d[(d > 0) & (d <= far)]
    fade, bell = np.array([math.erfc(eta*x) for x in d]), 2*eta/math.sqrt(math.pi)*np.exp(-(eta*d)**2)
    near = (fade/d**3+bell/d**2)[:, None, None]*ONE-(3*fade/d**5+bell*(3/d**4+2*eta**2/d**2))[:, None, None]*r[:, :, None]*r[:, None, :]
    out = np.einsum("mr,rij->mij", np.cos(k@r.T), near)-4*eta**3/3/math.sqrt(math.pi)*ONE
    g = np.arange(-3, 4)
    for q in np.array(np.meshgrid(g, g, g, indexing="ij")).reshape(3, -1).T*2*math.pi:
        K = k+q
        size = (K**2).sum(1)
        out += np.where(size > 1e-12, 4*math.pi*np.exp(-size/4/eta**2)/np.maximum(size, 1e-12), 0)[:, None, None]*K[:, :, None]*K[:, None, :]
    return out


@lru_cache(maxsize=2)
def lattice(many=MANY):
    """`ewald` at every wave that fits in the box"""
    k = 2*math.pi*np.fft.fftfreq(many)
    k = np.array(np.meshgrid(k, k, k, indexing="ij")).reshape(3, -1).T
    return np.concatenate([ewald(q) for q in np.array_split(k, len(k)//8000+1)]).reshape(many, many, many, 3, 3)


def holds(ease, matter, many=MANY):
    """How hard each wave of leaning is pulled back. The two kinds take turns, so the matter part is that of the wave with every other place turned over."""
    T = lattice(many)
    return ONE+ease*(T+matter*np.roll(T, (many//2,)*3, FLAT))


def rates(count=14):
    """Rates to add up over, from 0 to ever faster ones, and how much each counts"""
    x, w = np.polynomial.legendre.leggauss(count)
    return zip((1+x)/(1-x), 2*w/(1-x)**2)


# --- Bodies --------------------------------------------------------------------------------------------
def ball(size=1.7):
    """The places of the pairs that a round body takes up. Its middle lies between places, so it takes up as many of one kind as of the other."""
    g = np.arange(-3, 3)
    p = np.array(np.meshgrid(g, g, g, indexing="ij")).reshape(3, -1).T
    return p[((p+.5)**2).sum(1) <= size**2]


SPOT = np.zeros((1, 3), int)                       # one missing pair


def energy(ease, matter, body, apart, many=MANY):
    """The energy of the jitter with two such bodies this far apart along x, less what it is with them far from each other. The pairs that were in them are held still."""
    D, total = holds(ease, matter, many), np.zeros(len(apart))
    between = lambda d: tuple(((body[:, None]-body[None]-(d, 0, 0)) % many).transpose(2, 0, 1))
    flat = lambda q: q.transpose(0, 2, 1, 3).reshape(3*len(body), 3*len(body))
    for rate, much in rates():
        near = np.fft.ifftn(np.linalg.inv(rate**2*ONE+D), axes=FLAT).real
        back = np.linalg.inv(flat(near[between(0)]))
        for i, d in enumerate(apart):
            over = flat(near[between(d)])
            total[i] += much/2/math.pi*np.linalg.slogdet(np.eye(len(back))-back@over@back@over.T)[1]
    return total


def mixed(ease, matter, apart, many=10, seed=1, take_turns=False):
    """The same for single missing pairs, with the two kinds put down at random. Averaged over pairs of places along each of the three ways, for two of a kind and for one of each."""
    n = many**3
    where = np.array(np.meshgrid(*[np.arange(many)]*3, indexing="ij")).reshape(3, -1).T
    kind = (-1)**where.sum(1) if take_turns else np.random.default_rng(seed).permutation(np.repeat((1, -1), n//2))
    T = np.fft.ifftn(lattice(many), axes=FLAT).real
    D = np.zeros((3*n, 3*n))
    for i in range(n):
        row = T[tuple(((where-where[i]) % many).T)]*(1+matter*kind*kind[i])[:, None, None]
        D[3*i:3*i+3] = ease*row.transpose(1, 0, 2).reshape(3, -1)
    D[np.diag_indices(3*n)] += 1
    spots = where@(many**2, many, 1)
    out = np.zeros((len(apart), 2))
    for rate, much in rates():
        G = np.linalg.inv(D+rate**2*np.eye(3*n)).reshape(n, 3, n, 3).transpose(0, 2, 1, 3)
        back = np.linalg.inv(G[spots, spots])
        for i, d in enumerate(apart):
            for way in np.eye(3, dtype=int):
                other = ((where+d*way) % many)@(many**2, many, 1)
                m = G[spots, other]
                e = np.linalg.slogdet(ONE-back@m@back[other]@m.transpose(0, 2, 1))[1]
                same = kind == kind[other]
                out[i] += much/2/math.pi/3*np.array([e[q].mean() if q.any() else 0 for q in (same, ~same)])
    return out


def alone(ease, d):
    """Two pairs with nothing else around, exactly. Give it `ease` times 2 for two of a kind with matter as strong as electric."""
    total = 0.
    for pull in (1, 1, -2):
        for sign in (1, -1):
            total += .5*(math.sqrt(1+sign*pull*ease/d**3)-1)
    return total


def power(d, e):
    """How fast this goes down with distance: 6 for 1/d⁶"""
    d, e = np.log(np.asarray(d, float)), np.log(np.abs(e))
    return -(e[1:]-e[:-1])/(d[1:]-d[:-1])


# --- Pack and check -------------------------------------------------------------------------------------
def pack():
    body = ball()
    balls = {str(m): energy(EASE, m, body, APART) for m in MATTER}
    spots = {str(m): energy(EASE, m, SPOT, range(1, 13)) for m in MATTER}
    other = {str(a): energy(a, 1., body, APART) for a in (.02, .15)}
    small = {str(n): energy(EASE, 1., body, APART[:7], n) for n in (32, 48)}
    rough = {str(s): mixed(EASE, 1., range(1, 5), seed=s) for s in (1, 2)}
    return tidy(dict(ours=dict(ease=EASE, matter=MATTER, apart=APART, many=MANY, takes=len(body)), balls={k: v.tolist() for k, v in balls.items()}, spots={k: v.tolist() for k, v in spots.items()},
                     ease={k: v.tolist() for k, v in other.items()}, box={k: v.tolist() for k, v in small.items()}, mixed={k: v.tolist() for k, v in rough.items()}))


def check(data):
    """Raise ValueError unless everything the lab draws on is here and bears out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for two kinds of pairs are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and set(data) == {"ours", "balls", "spots", "ease", "box", "mixed"}, "a part is missing")
    need(data["ours"] == dict(ease=EASE, matter=list(MATTER), apart=list(APART), many=MANY, takes=len(ball())), "they were made with other settings")
    for part, keys, many in (("balls", MATTER, len(APART)), ("spots", MATTER, 12), ("ease", (.02, .15), len(APART)), ("box", (32, 48), 7), ("mixed", (1, 2), 4)):
        need(set(data[part]) == {str(k) for k in keys}, f"a curve is missing from {part}")
        for k, e in data[part].items():
            need(isinstance(e, list) and len(e) == many and (part == "mixed" or all(map(number, e))), f"{part}/{k} is broken")
    for part in ("balls", "ease"):
        for k, e in data[part].items():
            need(all(a < b < 0 for a, b in zip(e, e[1:])), f"bodies should be drawn together, less and less with distance, in {part}/{k}")
            need(all(5.5 < p < 7.5 for p in power(APART[6:], e[6:])), f"the pull should go down about as 1/d⁶ in {part}/{k}")
    for n, d in (("32", 3), ("48", 6)):
        need(all(abs(a/b-1) < .05 for a, b in zip(data["box"][n][:d], data["balls"]["1.0"])), "the size of the box should not matter")
    e = data["spots"]
    need(all(abs(v) < 1e-9 for v in e["1.0"][::2]) and all(v < 0 for v in e["1.0"][1::2]), "one of each kind should not feel each other when both forces are as strong")
    for v in data["mixed"].values():
        need(all(isinstance(r, list) and len(r) == 2 and all(map(number, r)) and abs(r[1]) < .1*abs(r[0]) for r in v), "nor should they with the kinds put down at random")


def main():
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    data = pack()
    check(data)
    fr.save(OUT, data)
    for k, e in data["balls"].items():
        print("matter", k, *(f"{d}: {v:.2e}" for d, v in zip(APART, e)), "power", *(f"{p:.2f}" for p in power(APART, e)))


if __name__ == "__main__":
    main()
