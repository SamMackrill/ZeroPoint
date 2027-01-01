"""Why do two electrons keep apart?

John Williamson's electron fits together after two rounds, not after one. After one round its wave is upside down.
Ray Fleming asks what force stands behind the rule that two electrons can't share a place. Here we ask if it takes a force at all.

`Row` is a row of pairs that links two balls. Each pair holds on to how its neighbours are turned (see `belt`). We let the balls change places, or turn one of them right round, and see what is left in the row.
`helium` works out two electrons round a nucleus, with nothing adjusted. If their wave is upside down when they change places, they can't both be at the bottom. READ says where helium was found.
`stairs` asks what it would take to pull one electron out of each atom if they could all share one place.
Lengths are in radii of a hydrogen atom and energies in eV, unless it says otherwise.

    python -m sim.williamson_fleming.swap         all of it (about a minute), then packed for the lab
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy

OUT = Path(__file__).with_name("output")/"swap.json"
HARTREE = 27.211386
READ = dict(
    round=[716.8, 3.8],                                           # how far a neutron has to be turned until its wave is as it was, in degrees (Rauch and others 1978)
    # The energy (eV) of the lowest helium with both spins alike, of the next one with opposite spins, and what it takes to pull one electron out. The same for lithium and beryllium with two electrons (NIST)
    levels={"2": [19.819614525, 20.615774823, 24.587389011], "3": [59.020708, 60.922576, 75.6400970], "4": [118.593204, 121.65187, 153.896205]},
    stays=[7870, 510],                                            # how long helium with spins alike lasts, in seconds (Hodgman and others 2009)
    shared=3.4e-29,                                               # at most this often did an electron in copper break the rule (VIP-2 2018)
    # What it takes to pull the first electron out of hydrogen, helium and so on up to argon, in eV (NIST)
    out=[13.598434, 24.587389, 5.391715, 9.322699, 8.298019, 11.260288, 14.53413, 13.618055, 17.42282, 21.564541, 5.139077, 7.646236, 5.985769, 8.15168, 10.486686, 10.36001, 12.967633, 15.759612])
HEAVY = {"2": 7294.29954, "3": 12786.39, "4": 16424.2}            # how heavy the nucleus is, in electrons (helium-4, lithium-7, beryllium-9)
MOVES = ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (2, 0), (0, 2), (2, 1), (3, 0))    # how often they change places, and how often the left one is turned right round
FAR = tuple(.1*i for i in range(121))                             # how far apart two electrons are


# --- A row of pairs between two balls ----------------------------------------------------------------------
def mul(p, q):
    """One turn after another, as quaternions. After a whole turn one of these is minus itself, and after two it is as it was."""
    a, b, c, d = np.moveaxis(np.asarray(p, float), -1, 0)
    e, f, g, h = np.moveaxis(np.asarray(q, float), -1, 0)
    return np.stack([a*e-b*f-c*g-d*h, a*f+b*e+c*h-d*g, a*g-b*h+c*e+d*f, a*h+b*g-c*f+d*e], -1)


def turn(axis, angle):
    v = np.array(axis, float)
    return np.r_[math.cos(angle/2), math.sin(angle/2)*v/np.linalg.norm(v)]


UP = (0, 0, 1)
ALONG = np.array([0, 0, 0, 1.])


def way(q):
    """Which way the row runs at each pair"""
    w, x, y, z = q.T
    return np.stack([2*(x*z+w*y), 2*(y*z-w*x), w*w-x*x-y*y+z*z], -1)


class Row:
    """It hangs down from one ball and comes up to the other. The balls move and turn, and the pairs follow."""
    MANY, SPAN = 40, .45                                          # how many pairs, and how far apart the balls are, next to the length of the row

    def __init__(self):
        self.round = self.left = self.right = 0.                  # how far the balls have gone round each other, and how far each is turned
        self.q = self.plain()
        self.first, self.last = self.q[0].copy(), self.q[-1].copy()
        self.pull = np.zeros(3)

    def plain(self):
        return np.array([turn((0, 1, 0), math.pi-math.pi*i/self.MANY) for i in range(self.MANY+1)])

    def step(self, times=1, h=.24):
        q, n = self.q, self.MANY
        q[0], q[-1] = mul(turn(UP, self.left), self.first), mul(turn(UP, self.right), self.last)
        goal = self.SPAN*np.array([math.cos(self.round), math.sin(self.round), 0.])
        for _ in range(times):
            t = way(q)
            gap = goal-(t[:-1]+t[1:]).sum(0)/2/n
            self.pull += .6*gap
            g = np.zeros_like(q)
            g[1:-1] = q[2:]+q[:-2]-2*q[1:-1]-.5/n*mul(mul(np.r_[0, self.pull+14*gap], q[1:-1]), ALONG)
            g -= (g*q).sum(1)[:, None]*q
            q += h*g
            q /= np.linalg.norm(q, axis=1)[:, None]
        self.gap = float(np.linalg.norm(gap))
        return self

    def move(self, places=0., left=0., parts=60, each=30):
        """Let the balls change places so often, and turn the left one right round so often"""
        parts = max(1, round(parts*max(abs(places), abs(left), .02)))
        for _ in range(parts):
            self.round += places*math.pi/parts
            self.left += left*2*math.pi/parts
            self.step(each)
        return self

    def settle(self, seed=0, much=.1, kicks=8, steps=8000):
        """Shake the row a little, as the aether's random light would, and let it come to rest"""
        r, n = np.random.default_rng(seed), self.MANY
        for _ in range(kicks):
            for m in (1, 2, 3):
                self.q += much/m*np.multiply.outer(np.sin(np.pi*m*np.arange(n+1)/n), r.normal(size=4))
            self.q /= np.linalg.norm(self.q, axis=1)[:, None]
            self.step(300)
        return self.step(steps)

    def held(self):
        """What is held in the row, next to what one whole turn takes in a straight one"""
        c = np.clip((self.q[1:]*self.q[:-1]).sum(1), -1, 1)
        return float(self.MANY*((np.arccos(c)/math.pi)**2).sum())

    def wave(self):
        """How a wave that goes along the row comes out, next to one along a row that just hangs there: 1, or -1 if it is upside down. It means something only when the balls are in each other's places or in their own."""
        q = self.plain()
        if round(self.round/math.pi) % 2:                         # seen from behind, front and back of the row change sides as well
            q = mul(mul(turn(UP, math.pi), q), turn(UP, math.pi))
        return float(np.sign((q[0]*self.q[0]).sum()*(q[-1]*self.q[-1]).sum()))


# --- Two electrons round a nucleus -------------------------------------------------------------------------
def piece(x, y, z, p, q, s):
    """The sum over all places of r^(p-1) s^(q-1) d^(s-1) exp(-a r-b s-c d), where r and s are how far the two are from the nucleus and d from each other. x = a+b, y = a+c, z = b+c."""
    f = math.factorial
    return 16*math.pi**2*sum(math.comb(p, i)*math.comb(q, j)*math.comb(s, k)*f(i+j)*f(p-i+k)*f(q-j+s-k)/(x**(i+j+1)*y**(p-i+k+1)*z**(q-j+s-k+1)) for i in range(p+1) for j in range(q+1) for k in range(s+1))


def blocks(f, g, charge):
    """How much two sets of waves exp(-a r-b s-c d) overlap, and the energy between them (in hartree)"""
    a, b, c = (np.add.outer(f[:, i], g[:, i]) for i in range(3))
    part = lambda p, q, s: piece(a+b, a+c, b+c, p, q, s)
    m = lambda i, j: np.multiply.outer(f[:, i], g[:, j])
    same = part(1, 1, 1)
    one, two = (part(2, 1, 0)+part(0, 1, 2)-part(0, 3, 0))/2, (part(1, 2, 0)+part(1, 0, 2)-part(3, 0, 0))/2
    moving = ((m(0, 0)+m(1, 1)+2*m(2, 2))*same+(m(0, 2)+m(2, 0))*one+(m(1, 2)+m(2, 1))*two)/2
    return same, moving-charge*(part(0, 1, 1)+part(1, 0, 1))+part(1, 1, 0)


def levels(waves, sign, charge):
    """The energies that these waves allow if the whole is multiplied by `sign` when the two change places, and how much of each wave is in them"""
    back = waves[:, [1, 0, 2]]
    same, energy = (x+sign*y for x, y in zip(blocks(waves, waves, charge), blocks(waves, back, charge)))
    d = 1/np.sqrt(np.abs(np.diag(same)))
    same, energy = ((m+m.T)/2*d*d[:, None] for m in (same, energy))
    w, v = np.linalg.eigh(same)
    if w[0] < 1e-10:
        return None
    t = v/np.sqrt(w)
    e, c = np.linalg.eigh(t.T@energy@t)
    return e, (t@c)*d[:, None]


def fit(sign, level, charge, many=10, seed=1, rounds=6, tries=60, start=None):
    """Look for the waves that bring this level down furthest. It can't go below the true one, so the lowest found is the best."""
    r = np.random.default_rng(seed)
    low, high = np.array([.6*charge, .1*charge, -.3]), np.array([1.6*charge, 1.2*charge, 1.2])
    ok = lambda f: (f[:, 0]+f[:, 1] > .15*charge).all() and (f[:, 0]+f[:, 2] > .15*charge).all() and (f[:, 1]+f[:, 2] > .05*charge).all()

    def value(f):
        got = levels(f, sign, charge) if ok(f) else None
        return got[0][level] if got and len(got[0]) > level else math.inf
    waves = np.empty((0, 3)) if start is None else start
    while len(waves) < many:
        new = [np.vstack([waves, r.uniform(low, high)]) for _ in range(tries*4)]
        waves = min(new, key=value) if len(waves) >= level else new[0]
    best = value(waves)
    for n in range(rounds):
        for k in range(many):
            for _ in range(tries):
                new = waves.copy()
                new[k] += r.normal(size=3)*.25*.6**n*np.array([1, 1, .6])
                e = value(new)
                if e < best:
                    best, waves = e, new
    return waves


def helium(charge, start=None):
    """Two electrons round a nucleus with this charge: at the bottom, the lowest with both spins alike, and the next with opposite spins. Energies in eV above the bottom, and what it takes to pull one out."""
    waves = {name: fit(sign, level, charge, start=None if start is None else start[name]*charge/2) for name, sign, level in (("bottom", 1, 0), ("alike", -1, 0), ("opposite", 1, 1))}
    unit = HARTREE/(1+1/HEAVY[str(charge)])
    e = {name: levels(waves[name], -1 if name == "alike" else 1, charge)[0][int(name == "opposite")] for name in waves}
    return waves, [unit*(e["alike"]-e["bottom"]), unit*(e["opposite"]-e["bottom"]), unit*(-charge**2/2-e["bottom"])]


def share(waves, name, charge=2):
    """How much of each wave there is, so that the two are somewhere for certain"""
    sign = -1 if name == "alike" else 1
    _, c = levels(waves, sign, charge)
    c = c[:, int(name == "opposite")]
    same = blocks(waves, waves, charge)[0]+sign*blocks(waves, waves[:, [1, 0, 2]], charge)[0]
    c = c/math.sqrt(2*c@same@c)
    return c*(np.sign(c[np.argmax(np.abs(c))]) or 1)


def wave(waves, much, sign, r, s, d):
    """The wave of two electrons that are r and s from the nucleus and d from each other"""
    a, b, c = waves.T
    r, s, d = (np.asarray(x, float)[..., None] for x in (r, s, d))
    return (np.exp(-a*r-b*s-c*d)+sign*np.exp(-a*s-b*r-c*d))@much


def apart(waves, much, sign, d):
    """How often the two are this far apart (for each radius of a hydrogen atom)"""
    if d == 0:
        return 0.
    x, w = np.polynomial.legendre.leggauss(48)
    v, dv = d*x, d*w                                              # how much further out one is than the other
    t = (x+1)/2
    u, du = d+12*t/(1-t)*.5, 6*w/2/(1-t)**2                       # and how far out both are together
    u, v, m = u[:, None], v[None, :], du[:, None]*dv[None, :]
    r, s = (u+v)/2, (u-v)/2
    return float((math.pi**2*d*(u*u-v*v)*m*wave(waves, much, sign, r, s, np.full(r.shape, d))**2).sum())


# --- If all could share one place --------------------------------------------------------------------------
def crowd(charge, many):
    """The energy (eV) of so many electrons that all sit in one place round a nucleus, each held off a bit by the others"""
    pull = charge-(many-1)*5/16
    return -HARTREE*many*pull**2/2


def stairs(charge):
    """What it would take to pull one out"""
    return crowd(charge, charge-1)-crowd(charge, charge) if charge > 1 else HARTREE/2


SET = dict(read=READ, span=Row.SPAN, many=Row.MANY)


def make():
    say = lambda *a: print(*a, flush=True)
    moves = []
    for places, left in MOVES:
        row = Row().move(places).move(0, left)
        just = row.held()
        row.settle()
        moves.append([places, left, just, row.held(), row.wave()])
        say("places changed, left one turned, held just after, held at rest, the wave", *moves[-1], "gap", row.gap)
    found, start = {}, None
    for charge in (2, 3, 4):
        waves, found[str(charge)] = helium(charge, start)
        start = start or waves
        say("two electrons round a charge of", charge, found[str(charge)], "read", READ["levels"][str(charge)])
    waves, gaps = {}, {}
    for name, w in start.items():
        much, sign = share(w, name), -1 if name == "alike" else 1
        waves[name] = np.column_stack([w, much]).tolist()
        gaps[name] = [apart(w, much, sign, d) for d in FAR]
        say(name, "are together somewhere", sum(gaps[name])*(FAR[1]-FAR[0]), "nearer than half a radius", sum(gaps[name][:5])*.1+gaps[name][5]*.05)
    out = [stairs(z) for z in range(1, 19)]
    say("if all could share a place, pulling one out would take", out)
    return dict(tidy(dict(set=SET, moves=moves, levels=found, gaps=gaps, out=out), 6), waves=tidy(waves, 9))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (ArithmeticError, AttributeError, IndexError, KeyError, TypeError, np.linalg.LinAlgError) as error:
        raise ValueError(f"The results on two electrons that change places are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on two electrons that change places are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-4):
        return number(x) and abs(x-y) <= off*max(abs(y), 1e-9)

    def table(rows, long, wide):
        return len(rows) == long and all(len(q) == wide and all(map(number, q)) for q in rows)
    need(isinstance(data, dict) and set(data) == {"set", "moves", "levels", "gaps", "out", "waves"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 6))), "they were made in another world")
    need(table(data["moves"], len(MOVES), 5) and [tuple(q[:2]) for q in data["moves"]] == list(MOVES), "a move is missing")
    free, wound = data["moves"][0][3], data["moves"][1][3]
    need(like(Row().settle().held(), free) and like(Row().move(1).settle().held(), wound) and wound > free+.9, "the row holds something else")
    need(all(q[4] == (-1)**((q[0]+q[1]) % 2) and like(q[3], free if q[4] > 0 else wound, 1e-3) and number(q[2], .3, 9) for q in data["moves"]), "to change places isn't the same as one turn")
    need(list(data["waves"]) == ["bottom", "alike", "opposite"] == list(data["gaps"]) and all(table(q, 10, 4) for q in data["waves"].values()), "a wave is missing")
    need(set(data["levels"]) == set(READ["levels"]) and all(len(q) == 3 and all(abs(x-y) < .012 for x, y in zip(q, READ["levels"][z])) for z, q in data["levels"].items()), "helium isn't where it was found")
    sums = {}
    for name, rows in data["waves"].items():
        w, sign = np.array(rows), -1 if name == "alike" else 1
        e, _ = levels(w[:, :3], sign, 2)
        sums[name] = HARTREE/(1+1/HEAVY["2"])*e[int(name == "opposite")]
        need(np.allclose(share(w[:, :3], name), w[:, 3], rtol=1e-3, atol=1e-6), "there is too much of a wave")
        need(len(data["gaps"][name]) == len(FAR) and all(map(number, data["gaps"][name])) and all(abs(data["gaps"][name][i]-apart(w[:, :3], w[:, 3], sign, FAR[i])) < 1e-4 for i in (0, 5, 20, 60)), "the two are somewhere else")
    need(like(sums["alike"]-sums["bottom"], data["levels"]["2"][0], 2e-5) and like(sums["opposite"]-sums["bottom"], data["levels"]["2"][1], 2e-5), "a wave has another energy")
    need(all(20*a < b for a, b in zip(data["gaps"]["alike"][1:6], data["gaps"]["opposite"][1:6])), "two with spins alike get close")
    need(len(data["out"]) == 18 and all(like(q, stairs(z)) for z, q in enumerate(data["out"], 1)) and data["out"][2] > 6*READ["out"][2], "another atom lets its electron go")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
