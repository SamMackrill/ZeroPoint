"""Why doesn't the electron fall into the nucleus? A charge with no mass near one that is held still, with and without random light.

This is ordinary 3D space with no walls, and the pairs line up only a little, so they answer in proportion and light doesn't act on light. The electron's charge is 1,
the nucleus has `nucleus` of that, and both are round blurs `width` wide.

The electron has no mass. Every `wait` it jumps the way the pairs pull it, just far enough that the energy stays what it was. What pulls it is taken half way along the
jump, which makes each jump an equation to solve. With `stray` each jump goes in a direction that chance decides instead, as far as keeps the energy.

Three things pull on it: the nucleus, the light it gave off itself in earlier jumps, and random light. Its own light leaves for good, so what is left of a jump soon
fades. `echo` works that out from the waves of open space and writes it as a few fading swings, which makes it quick to follow many atoms. It takes that light to be
the same all over the atom, unless `own` is set.

Random light: waves from every side, each with half a quantum on average, hf/2, as in Planck's zero-point light. `quantum` is Planck's constant over 2π. Waves shorter than
`short` can be faded out, and with `even` the random light is the same all over the atom too, as if every wave were much longer than the atom is wide.

    python -m sim.williamson_fleming.atom            what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr

OUT = Path(__file__).with_name("output")/"atom.json"
SOLVER = 4
W0, A = 10*math.pi, .06
TOP = 45.                     # waves shorter than 2π over this are too fine to feel a blur this wide
BINS, BIN = 50, .1            # how far off the electron was is counted in bins, this wide in the electron's natural size
GENTLE = 3.                   # the pull, the push and the random light all come on smoothly over this long
NEAR = 3.                     # with `own`, how long ago it matters just where the electron was
MANY = 2000                   # waves of random light


@dataclass(frozen=True)
class Case:
    nucleus: float = .125
    quantum: float = 0.
    start: float = 0.
    throw: float = 0.         # the speed it is thrown sideways at
    spring: float = 0.        # hold it with a spring this stiff instead of a nucleus
    wait: float = .02
    stray: bool = False
    time: float = 300.
    rest: float = 40.         # when to start counting
    atoms: int = 96
    seed: int = 1
    width: float = .12
    out: float = 2.           # it has got away once it is this far off
    short: float = 0.
    even: bool = False
    own: bool = False


def waves(width, n=200000):
    """Every length of wave in open space: 2π over it, how fast it swings, and how much of a jump goes into it. The last is for a jump in any one direction."""
    k = (np.arange(n)+.5)*TOP/n
    return k, k/np.sqrt(1+k*k*(1+A*A*k*k)/W0**2), np.exp(-(k*width)**2)*k*k/(3*math.pi**2)*TOP/n


@lru_cache(None)
def echo(width=.12, step=.02, many=1500, close=1e-5):
    """What is left of a jump after a time t, as the pull on the electron per λ₀ jumped: the sum of the real parts of c·e^(-zt). Gives z and c.
    The pull is worked out at every step, and the matrix pencil method finds the swings."""
    k, w, g = waves(width, 20000)
    left = np.concatenate([(g[:, None]*np.cos(np.outer(w, t))).sum(0) for t in np.array_split(np.arange(many)*step, 30)])
    H = np.lib.stride_tricks.sliding_window_view(left, many//2)
    _, size, V = np.linalg.svd(H, full_matrices=False)
    V = V[:int((size > close*size[0]).sum())].T
    turn = np.linalg.eigvals(np.linalg.pinv(V[:-1])@V[1:])
    c = np.linalg.lstsq(turn[None]**np.arange(many)[:, None], left.astype(complex), rcond=None)[0]
    z = -np.log(turn)/step
    if not (z.real > 0).all() or abs((c*np.exp(-np.outer(np.arange(many)*step, z))).sum(1).real-left).max() > 1e-4*left[0]:
        raise RuntimeError("What is left of a jump was not found closely enough")
    return z, c


def inertia(width=.12):
    """Push over speed gained, for a slow push"""
    _, w, g = waves(width)
    return float((g/w**2).sum())


ERF = np.vectorize(math.erf, otypes=[float])


def hold(c, r):
    """The pull of the nucleus, or of the spring, on the electron, over how far off it is. Two round blurs of this width."""
    r = np.maximum(r, 1e-9)
    if c.spring:
        return np.full_like(r, c.spring)
    u = r/(2*c.width)
    near = 4/(3*math.sqrt(math.pi))*(1-.6*u*u)                                   # what the rest comes to when u is small
    return c.nucleus/(4*math.pi*(2*c.width)**3)*np.where(u < .02, near, (ERF(u)-2/math.sqrt(math.pi)*u*np.exp(-u*u))/np.maximum(u, .02)**3)


def round_speed(c, r):
    """The speed that would keep it going round at r, if it shed no light"""
    return r*math.sqrt(float(hold(c, np.array([r]))[0])/inertia(c.width))


def gently(t):
    """How far the pull, the push and the light have come on, and how fast they are coming on"""
    u = min(1., t/GENTLE)
    return u**3*(10-15*u+6*u*u), 30*u*u*(1-u)**2/GENTLE


class Light:
    """Random light for many atoms at once. All have the same waves, but meet them at different moments, so what each one feels is its own."""
    def __init__(self, c, rng):
        k, w, g = waves(c.width)
        # Few waves swing as slowly as the electron, and most of the light is in the short ones, so take half from each, spread evenly
        loud = g*w*np.exp(-(k*c.short/math.tau)**4)
        chance = .5*(w < 4)/(w < 4).sum()+.5*loud/loud.sum()
        pick = np.searchsorted(np.cumsum(chance), (np.arange(MANY)+rng.random(MANY))/MANY).clip(0, len(k)-1)
        way = rng.standard_normal((3, MANY))
        way /= np.sqrt((way**2).sum(0))
        e = np.cross(way, rng.standard_normal((3, MANY)), axis=0)               # which way each wave pulls, across the way it goes
        self.e = e/np.sqrt((e**2).sum(0))*np.sqrt(3*loud[pick]*c.quantum/chance[pick]/MANY)
        self.k, self.on = way*k[pick], np.exp(-1j*w[pick]*c.wait)[:, None]
        self.wave, self.slope = np.exp(2j*math.pi*rng.random((MANY, c.atoms))), -(self.e[:, None]*self.k).reshape(9, MANY)

    def next(self, d):
        """The pull after another wait, now that the electrons have moved by d, and how it changes from there. With d = None it is the same all over."""
        self.wave *= self.on
        if d is None:
            return self.e@self.wave.real, 0
        self.wave *= np.exp(1j*(self.k.T@d))
        return self.e@self.wave.real, (self.slope@self.wave.imag).reshape(3, 3, -1)


class Trail:
    """What has to be added to the pull of the electron's own light because it has moved since it gave it off"""
    def __init__(self, c):
        # what is left of a jump, over how far off it was made and how long ago, across that way and along it, less what is left where it was made
        self.far, self.old = np.linspace(0, 1.5, 151), np.arange(1, round(NEAR/c.wait)+1)*c.wait
        k, w, g = waves(c.width, 3000)
        x = np.maximum(np.outer(self.far, k), 1e-4)
        j0, j1 = np.sin(x)/x, np.where(x < .01, 1/3-x*x/30, (np.sin(x)/x-np.cos(x))/x**2)
        swing = g[:, None]*np.cos(np.outer(w, self.old))
        self.across, self.along, self.jumps = (1.5*(j0-j1)-1)@swing, (3*j1-1)@swing, []

    def pull(self, x):
        if not self.jumps:
            return 0.
        at, d = (np.stack(q) for q in zip(*self.jumps[::-1]))                   # jump, which way, atom: the latest first
        off = x-at
        r = np.sqrt((off**2).sum(1))
        u = np.minimum(r/self.far[1], len(self.far)-1.001)
        i, f, m = u.astype(int), u % 1, np.arange(len(at))[:, None]
        across, along = ((1-f)*q[i, m]+f*q[i+1, m] for q in (self.across, self.along))
        n = off/np.maximum(r, 1e-9)[:, None]
        return -(across[:, None]*d+((along-across)*(n*d).sum(1))[:, None]*n).sum(0)

    def jumped(self, at, d):
        self.jumps = (self.jumps+[(at, d)])[-len(self.old):]


def run(c, every=.2, watch=None):
    """Many atoms at once. Gives how far off the electrons were on average, with its error, how that was spread, when any got away, and the first electron's path.
    `watch(t, x)` is called after every jump, for tests."""
    rng, many, steps = np.random.default_rng(c.seed), c.atoms, round(c.time/c.wait)
    error = lambda q: float(q.std(ddof=1)/math.sqrt(len(q))) if len(q) > 1 else 0.
    z, amount = echo(c.width)
    fade, stiff, heavy = np.exp(-z*c.wait)[:, None, None], float(amount.sum().real), inertia(c.width)
    light, trail = Light(c, rng) if c.quantum else None, Trail(c) if c.own else None
    R, bin = np.linspace(0, 12, 60001), BIN*max(1e-9, natural(c))
    H = hold(c, R)
    slope = np.gradient(H, R)
    x, own, eye = np.zeros((3, many)), np.zeros((len(z), 3, many), complex), np.eye(3)[:, :, None]
    x[0], d = c.start, np.zeros((3, many))
    gone, path, drift, biggest, rough = np.full(many, np.nan), [[0., *x[:, 0].tolist()]], [[0., 0., 0.]], 0., 0
    sums, spread, count = np.zeros((2, many)), np.zeros(BINS+1), np.zeros(many)
    look, note = max(1, round(.1/c.wait)), max(1, round(every/c.wait))
    for k in range(1, steps+1):
        t = k*c.wait
        own *= fade
        on, coming = gently(t)
        F0, slopes = -own.sum(0).real, np.zeros((3, 3, many))
        F0[1] += heavy*c.throw*coming
        if trail:
            F0 += trail.pull(x)
        if light:
            f, g = light.next(None if c.even else d)
            F0, slopes = F0+on*f, slopes+on*g
        way = None
        if c.stray:
            way = rng.standard_normal((3, many))
            way /= np.sqrt((way**2).sum(0))
        d, left = np.zeros((3, many)), np.arange(many)         # Newton's way, for those electrons still to solve
        for go in range(30):
            D, s = d[:, left], slopes[:, :, left]
            at = x[:, left]+D/2
            r = np.sqrt((at**2).sum(0))
            h = on*np.interp(r, R, H)
            f = F0[:, left]+np.einsum("abe,be->ae", s, D)/2-h*at
            g = s-h*eye-on*np.interp(r, R, slope)*at[:, None]*at[None]/np.maximum(r, 1e-9)
            if c.stray:
                v = way[:, left]
                change = v*-(2*(v*f).sum(0)-stiff*(v*D).sum(0))/(np.einsum("ae,abe,be->e", v, g, v)-stiff)
            else:
                change = -np.linalg.solve(np.moveaxis(g-stiff*eye, 2, 0), (2*f-stiff*D).T[:, :, None])[:, :, 0].T
            size = np.sqrt((change**2).sum(0))
            change *= np.minimum(1, .1/np.maximum(size, 1e-30))                      # no leaps
            d[:, left] += change
            left = left[size > 1e-6]
            if not len(left):
                break
        rough += int(np.isnan(gone[left]).sum())
        own += amount[:, None, None]*d
        if trail:
            trail.jumped(x+d/2, d)
        x = x+d
        biggest = max(biggest, float(np.sqrt((d**2).sum(0))[np.isnan(gone)].max(initial=0)))
        r = np.sqrt((x**2).sum(0))
        gone = np.where(np.isnan(gone) & ~(r < c.out), t, gone)
        if watch:
            watch(t, x)
        if t > c.rest and k % look == 0:
            here = np.isnan(gone)
            sums += np.where(here, [r, r*r], 0)
            count += here
            spread += np.bincount(np.minimum(r[here]/bin, BINS).astype(int), minlength=BINS+1)
        if k % note == 0 and len(path) <= 300:
            path.append([round(t, 3), *x[:, 0].tolist()])
            drift.append([round(t, 3), float(x[1].mean()), error(x[1])])
        if not np.isnan(gone).any() and t > c.rest:
            break                                              # they have all got away
    ok = count > 0
    each = np.divide(sums, count, where=ok, out=np.zeros_like(sums))[:, ok]
    return dict(mean=float(sums[0].sum()/max(1, count.sum())), square=float(sums[1].sum()/max(1, count.sum())), error=error(each[0]), wobble=error(each[1]),
                spread=(spread/max(1, spread.sum())).tolist(), gone=sorted(float(t) for t in gone[~np.isnan(gone)]), biggest=biggest, rough=rough, path=path, drift=drift)


def natural(c):
    """The size that a cloud on a spring has in quantum mechanics, for the spring that the nucleus is like near its middle"""
    return math.sqrt(c.quantum/math.sqrt(max(1e-30, float(hold(c, np.zeros(1))[0]))*inertia(c.width)))


def ground_state(c, n=1200):
    """What quantum mechanics gives for the same pull, inertia and Planck's constant: how far off the electron is on average, and how that is spread"""
    M = inertia(c.width)
    size = 4*math.pi*c.quantum**2/(M*c.nucleus) if c.nucleus else 0
    h = max(10*natural(c), 7*size)/n
    r = (np.arange(n)+1)*h
    depth = np.cumsum(hold(c, r-h/2)*(r-h/2))*h
    a = c.quantum**2/(2*M*h*h)
    energy, shapes = np.linalg.eigh(np.diag(2*a+depth)-a*np.eye(n, k=1)-a*np.eye(n, k=-1))
    p = shapes[:, 0]**2                                        # this wave is r times the usual one, so its square is how likely each distance is
    return dict(mean=float((p*r).sum()), square=float((p*r*r).sum()), spread=np.bincount(np.minimum(r/(BIN*natural(c)), BINS).astype(int), p, BINS+1).tolist())


def light_adds(c):
    """What the light adds to the size of the cloud, by quantum mechanics: how far off the electron is when the light round it is treated by quantum mechanics as well, over
    how far off it is with light left out. For a spring this can be worked out exactly, and near its middle the nucleus pulls like one. It is a sum over all rates of how
    readily the electron follows a push, and the size of the quantum drops out."""
    _, w, g = waves(c.width, 5000)
    stiff = float(hold(c, np.zeros(1))[0])
    u = (np.arange(4000)+.5)/4000
    rate, share = 3*u/(1-u), 3/(1-u)**2/4000                  # taken at imaginary rates, where nothing resonates
    held = np.concatenate([(g*q*q/(q*q+w*w)).sum(1) for q in np.array_split(rate[:, None], 20)])
    return math.sqrt(float((share*(1/(stiff+held)-1/(stiff+g.sum()))).sum()*2/math.pi*math.sqrt(stiff*inertia(c.width))))


USUAL = .00005
LIGHT = (.00002, .00005, .0001, .0002, .0003, .0005, .0007, .001)
EVEN = (.00005, .0001, .0002, .0005, .001, .002, .003, .004, .006, .01)          # the same all over the atom
LONG = (.00005, .0005, .001, .002)                                        # waves shorter than about SHORT left out
SHORT = 1.25
NUCLEI = (.06, .25, .5, 1.)
WIDTHS = (.08, .18)
WAITS = (.005, .01, .05, .1, .2, .3, .5)
OFTEN = (.02, .01, .005, .0025, .00125)         # how often an electron jumps if chance picks the way


def num(q):
    """How a number is written in the name of a run: never as 5e-05, so that the browser writes it the same way"""
    return f"{q:.5f}".rstrip("0").rstrip(".")


def cases():
    usual, thrown = Case(quantum=USUAL), dict(start=.6, atoms=1, time=60., rest=50.)
    thrown["throw"] = round(round_speed(Case(), .6), 3)
    out = {"fall": Case(**thrown), "fall/any": Case(**thrown, stray=True), "fall/often": Case(**thrown, wait=.01)}
    out |= {f"free/{rule}/{num(t)}": Case(nucleus=0., throw=.2, atoms=96 if rule == "any" else 1, time=60., rest=50., stray=rule == "any", out=99., wait=t) for rule in ("pull", "any") for t in OFTEN}
    out |= {f"spring/{num(s)}": Case(spring=s, quantum=USUAL, even=True) for s in (.27, .54, 4.33)}
    out |= {f"light/{num(q)}": replace(usual, quantum=q) for q in LIGHT}
    out |= {f"even/{num(q)}": replace(usual, quantum=q, even=True) for q in EVEN} | {f"long/{num(q)}": replace(usual, quantum=q, short=SHORT) for q in LONG}
    out |= {f"nucleus/{num(z)}": replace(usual, nucleus=z) for z in NUCLEI} | {f"width/{num(a)}": replace(usual, width=a) for a in WIDTHS} | {f"wait/{num(t)}": replace(usual, wait=t) for t in WAITS}
    out |= {f"any/{num(t)}": replace(usual, wait=t, stray=True, even=True, time=150.) for t in OFTEN}
    return out | {"own": replace(usual, own=True), "later": replace(usual, time=1500., rest=1000.), "start": replace(usual, start=.1)}


def cached(c):
    return fr.CACHE/f"atom_{hashlib.sha1(json.dumps([SOLVER, asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(c)
    if not path.exists():
        path.write_text(json.dumps(run(c)), encoding="utf-8")
    return name, json.loads(path.read_text(encoding="utf-8"))


def tidy(x):
    return {k: tidy(v) for k, v in x.items()} if isinstance(x, dict) else [tidy(v) for v in x] if isinstance(x, (list, tuple)) else float(f"{x:.4g}") if isinstance(x, float) else x


def swings(width=.12):
    """What the browser needs to follow the electron's own light: how fast each swing fades and turns, and how much of it there is. They come in pairs, and one of each will do."""
    return [[float(f"{v:.10g}") for v in (a.real, a.imag, b.real, b.imag)] for a, b in zip(*echo(width)) if a.imag > 0]


def pack(runs):
    """What the lab needs"""
    all_, out, usual = cases(), {}, Case(quantum=USUAL)
    for name, q in runs.items():
        if q["rough"]:
            raise ValueError(f"{name}: {q['rough']} jumps were never solved")
        c = all_[name]
        if c.quantum and not c.spring:
            best = ground_state(c)
            out[name] = dict(mean=q["mean"], error=q["error"], gone=len(q["gone"]), atoms=c.atoms, plain=best["mean"], light=best["mean"]*light_adds(c), shared=1-sum(abs(a-b) for a, b in zip(q["spread"], best["spread"]))/2)
    paths = lambda name: [[p[0], math.hypot(*p[1:])] for p in runs[name]["path"]]
    return tidy(dict(ours=dict(quantum=USUAL, nucleus=usual.nucleus, width=usual.width, wait=usual.wait, short=SHORT), light=LIGHT, even=EVEN, long=LONG, nuclei=NUCLEI, widths=WIDTHS, waits=WAITS, often=OFTEN,
                     inertia=inertia(), adds=[[z, light_adds(replace(usual, nucleus=z))] for z in sorted((usual.nucleus, *NUCLEI))], runs=out,
                     springs=[[c.spring, runs[k]["square"], runs[k]["wobble"], 1.5*natural(c)**2*light_adds(c)**2] for k, c in all_.items() if c.spring],
                     falls={k: paths("fall/"+k if k else "fall") for k in ("", "any", "often")}, track=runs["fall"]["path"][:151],
                     free={rule: [[t, runs[f"free/{rule}/{num(t)}"]["drift"]] for t in OFTEN] for rule in ("pull", "any")}))|dict(echo=swings())


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for an electron near a nucleus are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and isinstance(data.get("runs"), dict) and isinstance(data.get("ours"), dict), "a part is missing")
    runs, c, all_ = data["runs"], Case(quantum=USUAL), cases()
    need(data["ours"] == dict(quantum=USUAL, nucleus=c.nucleus, width=c.width, wait=c.wait, short=SHORT)
         and [list(data.get(k, [])) for k in ("light", "even", "long", "nuclei", "widths", "waits", "often")] == [list(q) for q in (LIGHT, EVEN, LONG, NUCLEI, WIDTHS, WAITS, OFTEN)], "they were made with other settings")
    need(set(runs) == {k for k, c in all_.items() if c.quantum and not c.spring}, "a run is missing")
    for name, q in runs.items():
        need(isinstance(q, dict) and set(q) == {"mean", "error", "gone", "atoms", "plain", "light", "shared"} and all(map(number, q.values())) and 0 <= q["mean"] and 0 < q["plain"] and 0 < q["light"] and 0 <= q["gone"] <= q["atoms"] == all_[name].atoms, name)
    size = lambda k: runs[k]["mean"]/runs[k]["light"]
    need(all(abs(size(k)-1) < .03 for k in ("light/0.00002", f"even/{num(USUAL)}")), "in weak light the cloud should be as big as quantum mechanics says")
    need(all(size(a) < size(b)+.03 for a, b in zip([f"light/{num(q)}" for q in LIGHT[:6]], [f"light/{num(q)}" for q in LIGHT[1:6]])), "stronger light should make it bigger than that")
    need(isinstance(data.get("springs"), list) and len(data["springs"]) == 3 and all(abs(square/exact-1) < max(.03, 3*error/exact) for _, square, error, exact in data["springs"]), "an electron on a spring should do what the exact answer says")
    need(isinstance(data.get("adds"), list) and [q[0] for q in data["adds"]] == sorted((c.nucleus, *NUCLEI)) and all(number(q[1]) and q[1] > 0 for q in data["adds"]), "what the light adds is missing")
    free = data.get("free") or {}
    need(set(free) == {"pull", "any"} and all([q[0] for q in rows] == list(OFTEN) for rows in free.values()), "a pushed electron is missing")
    for name, path, size in [*((k, q, 2) for k, q in (data.get("falls") or {}).items()), *((f"{k}/{num(t)}", q, 3) for k, rows in free.items() for t, q in rows)]:
        need(isinstance(path, list) and len(path) == 301 and all(len(p) == size and all(map(number, p)) for p in path) and all(p[0] < q[0] for p, q in zip(path, path[1:])), f"the path {name or 'of the fall'} is missing")
    need(isinstance(data.get("track"), list) and len(data["track"]) == 151 and all(len(p) == 4 and all(map(number, p)) and abs(math.hypot(*p[1:])-q[1]) < 2e-3 for p, q in zip(data["track"], data["falls"][""])), "the places it fell through are missing")
    need(set(data["falls"]) == {"", "any", "often"} and all(max(r for t, r in path if t >= 30) < .02 for path in data["falls"].values()), "without random light it should fall in and stay there")
    ends = {rule: [path[-1][1] for _, path in rows] for rule, rows in free.items()}
    need(min(ends["pull"]) > .98*max(ends["pull"]) > ends["any"][-1] and all(a < b for a, b in zip(ends["any"], ends["any"][1:])), "a pushed electron should go further the more often it jumps, if chance picks the way, and equally far if not")
    need(isinstance(data.get("echo"), list) and len(data["echo"]) > 4 and all(len(q) == 4 and all(map(number, q)) and q[0] > 0 for q in data["echo"]), "what is left of a jump is missing")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a.add_argument("--list", action="store_true", help="only say which runs are missing")
    a = a.parse_args()
    if a.list:
        print("\n".join(k for k, c in cases().items() if not cached(c).exists()))
        return
    all_, runs = cases(), {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [(k, c) for k, c in all_.items() if k.startswith(a.only)]):
            c, runs[name] = all_[name], q
            best = ground_state(c)["mean"] if c.quantum and not c.spring else 0
            print(f"{name}: gone {len(q['gone'])}/{c.atoms} biggest {q['biggest']:.4f} rough {q['rough']}", f"mean {q['mean']:.4f}±{q['error']:.4f} quantum {best:.4f} with light {best*light_adds(c):.4f} over {q['mean']/best/light_adds(c):.3f}" if best else f"square {q['square']:.4g}±{q['wobble']:.2g} exact {1.5*natural(c)**2*light_adds(c)**2:.4g}" if c.spring else "", flush=True)
    if not a.only:
        data = pack(runs)
        check(data)
        OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
