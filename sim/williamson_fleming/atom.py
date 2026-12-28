"""Why doesn't the electron fall into the nucleus? A charge with no mass near one that is held still, with and without random light.

This is ordinary 3D space, and the pairs line up only a little, so they answer in proportion and light doesn't act on light. Then the field is a sum of plain waves, and each one
swings by itself between the electron's jumps. The electron's charge is 1, the nucleus has `nucleus` of that, and both are round blurs `width` wide.

The electron has no mass. Every `wait` it jumps the way the pairs pull it, just far enough that the energy stays what it was. What pulls it, and what it leaves
behind, are taken half way along the jump. That makes each jump an equation to solve, and solving it roughly lets electrons escape that shouldn't. With `stray` each
jump goes in a direction that chance decides instead, as far as keeps the energy. Between jumps the waves swing by themselves, which is worked out exactly.

Random light: far-off matter soaks up light at the rate `loss` and gives it back at random, so that each wave has half a quantum on average, hf/2. That is what zero-point light
means. `quantum` is Planck's constant over 2π. Waves shorter than `short` are faded out, and that is our choice.

    python -m sim.williamson_fleming.atom            what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr

OUT = Path(__file__).with_name("output")/"atom.json"
SOLVER = 3
W0, A = 10*math.pi, .06
BINS, FAR = 50, .5            # how far off the electron was is counted in this many bins, up to here


@dataclass(frozen=True)
class Case:
    nucleus: float = .125
    quantum: float = 0.
    start: float = .2
    throw: float = 0.         # the speed it is thrown sideways at, held up until it has it
    spring: float = 0.        # hold it with a spring this stiff instead of a nucleus
    wait: float = .02
    stray: bool = False
    time: float = 600.
    rest: float = 60.         # when to start counting
    atoms: int = 16
    seed: int = 1
    short: float = 1.25
    width: float = .12
    box: float = 5.
    finest: float = 16.       # the shortest wave kept, as 2π over its length
    loss: float = .1
    out: float = 2.           # it has got away once it is this far off


class Waves:
    """The waves in a cube, all that differ. Wave k is Re[p e^{ikx}] along either of two directions across k, and p swings at w."""
    def __init__(self, c):
        self.unit = unit = 2*math.pi/c.box
        self.m = m = int(c.finest/unit)
        q = np.arange(-m, m+1)
        i, j, l = np.meshgrid(q[m:], q, q, indexing="ij")
        ok = ((i > 0) | (j > 0) | ((j == 0) & (l > 0))) & ((i*i+j*j+l*l)*unit**2 <= c.finest**2)
        self.i, self.j, self.l = i[ok], j[ok]+m, l[ok]+m
        self.kay = np.array([i[ok], j[ok], l[ok]])*unit
        self.k = np.sqrt((self.kay**2).sum(0))
        away = np.where(np.abs(self.kay[2]) < .9*self.k, np.array([[0.], [0.], [1.]]), np.array([[1.], [0.], [0.]]))
        one = np.cross(self.kay, away, axis=0)
        one /= np.sqrt((one**2).sum(0))
        self.across = np.array([one, np.cross(self.kay/self.k, one, axis=0)])      # which of the two, x y z, wave
        self.w = self.k/np.sqrt(1+self.k**2*(1+A*A*self.k**2)/W0**2)
        self.room = c.box**3
        self.shape = np.exp(-(self.k*c.width)**2/2)                             # of the electron
        self.stiff = float(4/3*(self.shape**2).sum()/self.room)                 # what a jump meets, in any direction
        self.inertia = float(4/3*(self.shape**2/self.w**2).sum()/self.room)     # push over speed gained
        # how big each of the four real parts of a wave is: p and its swing, one along and one a quarter of a wave behind
        self.random = np.sqrt(c.quantum*self.w/4*self.room)*np.exp(-(self.k*c.short/(2*math.pi))**4/2)

    def turned(self, x):
        """e^{ikx} for every wave and every electron"""
        ex = np.exp(1j*self.unit*np.arange(self.m+1)[:, None]*x[0])
        ey, ez = (np.exp(1j*self.unit*np.arange(-self.m, self.m+1)[:, None]*q) for q in x[1:])
        return ex[self.i]*ey[self.j]*ez[self.l]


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
    return r*math.sqrt(float(hold(c, np.array([r]))[0])/Waves(c).inertia)


def run(c, every=.2, watch=None):
    """Many atoms at once. Gives how far off the electrons were on average, with its error, how that was spread, when any got away, and the first electron's path.
    `watch(t, x, P, Q)` is called after every jump, for tests: P is every wave, and Q what it swings into."""
    rng, w, many, half = np.random.default_rng(c.seed), Waves(c), c.atoms, c.loss/2
    error = lambda q: float(q.std(ddof=1)/math.sqrt(len(q))) if len(q) > 1 else 0.
    on, n = np.exp(1j*w.w*c.wait)[:, None], len(w.k)
    U, W = np.zeros((2, 2, n, many), complex)                  # p - iq and p + iq, for a wave whose p swings into q
    if c.quantum:                                              # start with all the random light there will be
        a, b = (w.random[:, None]*(rng.standard_normal(U.shape)+1j*rng.standard_normal(U.shape)) for _ in range(2))
        U, W = a-1j*b, a+1j*b
    x = np.zeros((3, many))
    x[0] = c.start
    gone, path, drift, biggest, rough = np.full(many, np.nan), [[0., *x[:, 0].tolist()]], [[0., 0., 0.]], 0., 0
    sums, spread, count = np.zeros((2, many)), np.zeros(BINS+1), np.zeros(many)
    skip, look, note = 10, max(1, round(.1/c.wait)), max(1, round(every/c.wait))       # a tenth of the waves lose and gain light after each jump
    keep = math.exp(-half*skip*c.wait)
    noise = (w.random*math.sqrt(1-keep*keep))[:, None]
    weigh = 2/w.room*w.shape*w.across                          # half of the waves stand for all
    slope = -(weigh[:, :, None]*w.kay)                         # how that changes from place to place
    flat = lambda q: np.moveaxis(q, 0, -2).reshape(*q.shape[1:-1], 2*n)
    weigh, slope = flat(weigh), flat(slope).reshape(9, 2*n)

    def pull(P, at, t):
        """The pull at these places, and how it changes from there"""
        here, r = w.turned(at), np.sqrt((at**2).sum(0))
        both = (P*here).reshape(2*n, -1)
        f, g = weigh@both.real, (slope@both.imag).reshape(3, 3, -1)
        if c.throw and t < 2+c.wait/2:
            f[1] += w.inertia*c.throw/2
            return f, g
        h = hold(c, r)
        dh = (hold(c, r+1e-4)-hold(c, np.abs(r-1e-4)))/2e-4
        return f-h*at, g-h*np.eye(3)[:, :, None]-dh*at[:, None]*at[None]/np.maximum(r, 1e-9)

    for k in range(1, round(c.time/c.wait)+1):
        t = k*c.wait
        U *= on
        W *= on.conj()
        P, d = (U+W)/2, np.zeros((3, many))
        way = rng.standard_normal((3, many)) if c.stray else None
        if c.stray:
            way /= np.sqrt((way**2).sum(0))
        left = np.arange(many)                                 # Newton's way, for those electrons still to solve
        for go in range(30):
            f, g = pull(P[:, :, left] if len(left) < many else P, x[:, left]+d[:, left]/2, t)
            if c.stray:
                v = way[:, left]
                far = (v*d[:, left]).sum(0)
                change = v*-(2*(v*f).sum(0)-w.stiff*far)/(np.einsum("ae,abe,be->e", v, g, v)-w.stiff)
            else:
                change = -np.linalg.solve(np.moveaxis(g, 2, 0)-w.stiff*np.eye(3), (2*f-w.stiff*d[:, left]).T[:, :, None])[:, :, 0].T
            size = np.sqrt((change**2).sum(0))
            change *= np.minimum(1, .1/np.maximum(size, 1e-30))                      # no leaps
            d[:, left] += change
            left = left[size > 1e-4]                           # each round squares the error
            if not len(left):
                break
        rough += int(np.isnan(gone[left]).sum())
        drop = w.turned(x+d/2).conj()*w.shape[:, None]*np.einsum("sak,ae->ske", w.across, d)
        U -= drop
        W -= drop
        x = x+d
        biggest = max(biggest, float(np.sqrt((d**2).sum(0))[np.isnan(gone)].max(initial=0)))
        s = slice(k % skip, None, skip)
        U[:, s] *= keep
        W[:, s] *= keep
        if c.quantum:
            a, b = (noise[s]*(rng.standard_normal(U[:, s].shape)+1j*rng.standard_normal(U[:, s].shape)) for _ in range(2))
            U[:, s] += a-1j*b
            W[:, s] += a+1j*b
        r = np.sqrt((x**2).sum(0))
        gone = np.where(np.isnan(gone) & ~(r < c.out), t, gone)
        if watch:
            watch(t, x, (U+W)/2, (W-U)/2j)
        if t > c.rest and k % look == 0:
            here = np.isnan(gone)
            sums += np.where(here, [r, r*r], 0)
            count += here
            spread += np.bincount(np.minimum((r[here]/FAR*BINS).astype(int), BINS), minlength=BINS+1)
        if k % note == 0 and len(path) <= 300:
            path.append([round(t, 3), *x[:, 0].tolist()])
            drift.append([round(t, 3), float(x[1].mean()), error(x[1])])
        if not np.isnan(gone).any() and t > c.rest:
            break                                              # they have all got away
    ok = count > 0
    each = np.divide(sums, count, where=ok, out=np.zeros_like(sums))[:, ok]
    return dict(inertia=w.inertia, mean=float(sums[0].sum()/max(1, count.sum())), square=float(sums[1].sum()/max(1, count.sum())), error=error(each[0]), wobble=error(each[1]),
                spread=(spread/max(1, spread.sum())).tolist(), gone=sorted(float(t) for t in gone[~np.isnan(gone)]), biggest=biggest, rough=rough, path=path, drift=drift)


def ground_state(c, inertia, n=1200):
    """What quantum mechanics gives for the same pull, inertia and Planck's constant: how far off the electron is on average, and how that is spread"""
    size = 4*math.pi*c.quantum**2/(inertia*c.nucleus) if c.nucleus else 0
    h = 7*max(1.5*c.width, size)/n
    r = (np.arange(n)+1)*h
    depth = np.cumsum(hold(c, r-h/2)*(r-h/2))*h
    a = c.quantum**2/(2*inertia*h*h)
    energy, waves = np.linalg.eigh(np.diag(2*a+depth)-a*np.eye(n, k=1)-a*np.eye(n, k=-1))
    p = waves[:, 0]**2                                         # this wave is r times the usual one, so its square is how likely each distance is
    return dict(mean=float((p*r).sum()), square=float((p*r*r).sum()), spread=np.bincount(np.minimum((r/FAR*BINS).astype(int), BINS), p, BINS+1).tolist())


def on_a_spring(c):
    """How far off an electron on a spring should be, as a mean square, if it jumps the way it is pulled. It comes from how each wave drives the
    electron and answers it, jump by jump. Good for weak light only."""
    w, r = Waves(c), math.exp(-c.loss/2*c.wait)
    a = np.linspace(0, math.pi, 100001)                                           # how far a swing gets from one jump to the next
    back, drive = np.zeros_like(a, complex), np.zeros_like(a)
    level, which = np.unique(np.round(w.k, 9), return_inverse=True)
    for i in range(len(level)):                                                   # waves of one length all swing alike
        here = which == i
        q, s, u, alike = w.w[here][0], w.shape[here][0], w.random[here][0], here.sum()
        echo = sum(p/(1-p) for p in (r*np.exp(1j*(v*q*c.wait-a)) for v in (1, -1)))/2       # what is left of every jump before
        back += alike*4/3*s*s/w.room*echo                                         # how the wave answers the electron's own jumps
        drive += alike*2*(2*s*u/w.room)**2*(1+2*echo.real)                        # and how hard it pushes
    return float(np.trapezoid(drive/abs(((w.stiff+c.spring)/2+back)*(np.exp(1j*a)-1)+c.spring)**2, a)/math.pi)


def heavier(c):
    """How fast the electron swings near the middle of the nucleus, and its inertia when shaken that fast, over its inertia when pushed slowly."""
    w, half = Waves(c), c.loss/2
    f = math.sqrt(float(hold(c, np.zeros(1))[0])/w.inertia)
    back = (4/3*w.shape**2/w.room*(f*f+1j*half*f)/(w.w**2+half*half-f*f-2j*half*f)).sum()
    return f, float(back.real/f/f/w.inertia)


AMOUNTS = (.0005, .001, .002, .003, .004, .006, .01)
NUCLEI = (.06, .25, .5)
WAITS = (.0025, .005, .01, .1, .2, .3, .5)
FREE = (.02, .01, .005, .0025, .00125)          # how often a pushed electron jumps
USUAL = .002
WEAK = (.00025, .0005, .001)  # weak enough that every wave can be let in
SHORT = (2., 1.25, .8, .6, 0.)
CHECKS = [["", "As above"], ["short/2", "Leaving out waves shorter than about 2 λ₀"], ["short/0.8", "Letting in waves down to about 0.8 λ₀"], ["short/0.6", "Letting in waves down to about 0.6 λ₀"], ["short/0", "Letting in every wave"], ["box/4", "Box 4 λ₀ wide"], ["box/7", "Box 7 λ₀ wide"],
          ["loss/0.05", "Light lost half as fast"], ["loss/0.2", "Light lost twice as fast"], ["finest/20", "Finer detail in the electron’s own field"], ["start/0.6", "Starting further off"]]


def cases():
    thrown = dict(start=.6, atoms=1, time=60., rest=40.)
    thrown["throw"] = round(round_speed(Case(), .6), 3)
    out = {"fall": Case(**thrown), "fall/any": Case(**thrown, stray=True), "fall/box": Case(**thrown, box=8., loss=.02), "fall/often": Case(**thrown, wait=.01)}
    out |= {f"free/{rule}/{t:g}": Case(nucleus=0., start=0., throw=.2, atoms=12 if rule == "any" else 1, time=60., rest=40., stray=rule == "any", loss=.01, out=99., wait=t) for rule in ("pull", "any") for t in FREE}
    out["spring"] = Case(spring=.54, start=0., quantum=1e-4, atoms=48)
    out["spring/short"] = replace(out["spring"], short=.8)
    for rule in ("", "any/"):
        base = Case(quantum=USUAL, stray=bool(rule))
        out |= {f"{rule}light/{q:g}": replace(base, quantum=q) for q in AMOUNTS} | {f"{rule}all/{q:g}": replace(base, quantum=q, short=0.) for q in WEAK}
        out |= {f"{rule}nucleus/{z:g}": replace(base, nucleus=z) for z in NUCLEI} | {f"{rule}wait/{t:g}": replace(base, wait=t) for t in WAITS}
        for k, _ in CHECKS[1:]:
            what, value = k.split("/")
            out[f"{rule}check/{k}"] = replace(base, **{what: float(value)})
    return out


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


def as_on_a_spring():
    """For weak light the pull is that of a spring, and then we can work out how far off the electron is, on average. Gives that over what quantum
    mechanics says for a spring, for each choice of the shortest wave let in."""
    out = []
    for nucleus in sorted({Case().nucleus, *NUCLEI}):
        c = Case(quantum=1e-4, nucleus=nucleus)
        k = float(hold(c, np.zeros(1))[0])
        out.append([nucleus, [[s, math.sqrt(on_a_spring(replace(c, spring=k, short=s))*math.sqrt(k*Waves(c).inertia)/c.quantum/1.5)] for s in SHORT]])
    return out


def pack(runs):
    """What the lab needs. Runs with random light are named after their rule, `pull` or `any`."""
    all_, out, spreads = cases(), {}, {}
    for name, q in runs.items():
        c = all_[name]
        if not c.quantum or c.spring:
            continue
        rule, what = ("any", name[4:]) if c.stray else ("pull", name)
        best = ground_state(c, q["inertia"])
        out[f"{rule}/{what}"] = dict(mean=q["mean"], error=q["error"], gone=len(q["gone"]), atoms=c.atoms, quantum=best["mean"], shared=1-sum(abs(a-b) for a, b in zip(q["spread"], best["spread"]))/2)
        if what == f"light/{USUAL:g}":
            spreads |= {rule: q["spread"], "quantum": best["spread"]}
    paths = lambda name: [[p[0], math.hypot(*p[1:])] for p in runs[name]["path"]]
    c = Case()
    return tidy(dict(ours=dict(quantum=USUAL, nucleus=c.nucleus, start=c.start, width=c.width, short=c.short, wait=c.wait, box=c.box), amounts=AMOUNTS, nuclei=NUCLEI, waits=WAITS, checks=CHECKS, weak=WEAK,
                     inertia=runs["fall"]["inertia"], quantum=[out[f"pull/light/{q:g}"]["quantum"] for q in AMOUNTS], runs=out, spreads=spreads, spring=as_on_a_spring(),
                     springs=[[runs[k]["square"], runs[k]["wobble"], on_a_spring(all_[k])] for k in ("spring", "spring/short")], heavier=heavier(c),
                     falls={k: paths("fall/"+k if k else "fall") for k in ("", "any", "box", "often")}, track=runs["fall"]["path"][:91],
                     free={rule: [[t, runs[f"free/{rule}/{t:g}"]["drift"]] for t in FREE] for rule in ("pull", "any")}))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for an electron near a nucleus are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and isinstance(data.get("runs"), dict) and isinstance(data.get("ours"), dict), "a part is missing")
    runs, c = data["runs"], Case()
    need(data["ours"] == dict(quantum=USUAL, nucleus=c.nucleus, start=c.start, width=c.width, short=c.short, wait=c.wait, box=c.box) and [list(data.get(k, [])) for k in ("amounts", "nuclei", "waits", "weak")] == [list(q) for q in (AMOUNTS, NUCLEI, WAITS, WEAK)]
         and [list(q) for q in data.get("checks", [])] == CHECKS, "they were made with other settings")
    need(set(runs) == {("" if c.stray else "pull/")+k for k, c in cases().items() if c.quantum and not c.spring}, "a run is missing")
    for name, q in runs.items():
        need(isinstance(q, dict) and set(q) == {"mean", "error", "gone", "atoms", "quantum", "shared"} and all(map(number, q.values())) and 0 < q["mean"] and 0 < q["quantum"] and 0 <= q["gone"] <= q["atoms"], name)
    need(isinstance(data.get("quantum"), list) and data["quantum"] == [runs[f"pull/light/{q:g}"]["quantum"] for q in AMOUNTS] and all(a < b for a, b in zip(data["quantum"], data["quantum"][1:])), "what quantum mechanics says is missing")
    free = data.get("free") or {}
    need(set(free) == {"pull", "any"} and all([q[0] for q in rows] == list(FREE) for rows in free.values()), "a pushed electron is missing")
    for name, path, size in [*((k, q, 2) for k, q in (data.get("falls") or {}).items()), *((f"{k}/{t:g}", q, 3) for k, rows in free.items() for t, q in rows)]:
        need(isinstance(path, list) and len(path) == 301 and all(len(p) == size and all(map(number, p)) for p in path) and all(p[0] < q[0] for p, q in zip(path, path[1:])), f"the path {name or 'of the fall'} is missing")
    need(isinstance(data.get("track"), list) and len(data["track"]) == 91 and all(len(p) == 4 and all(map(number, p)) and abs(math.hypot(*p[1:])-q[1]) < 2e-3 for p, q in zip(data["track"], data["falls"][""])), "the places it fell through are missing")
    need(isinstance(data.get("heavier"), list) and len(data["heavier"]) == 2 and all(map(number, data["heavier"])) and data["heavier"][1] > 1, "its inertia at the rate it swings is missing")
    need(set(data["falls"]) == {"", "any", "box", "often"} and all(max(r for t, r in path if t >= 40) < .12 for path in data["falls"].values()), "without random light it should fall in and stay there")
    ends = {rule: [path[-1][1] for _, path in rows] for rule, rows in free.items()}
    need(min(ends["pull"]) > .98*max(ends["pull"]) > 2*ends["any"][-1] and all(a < b for a, b in zip(ends["any"], ends["any"][1:])), "a pushed electron should go further the more often it jumps, if chance picks the way, and equally far if not")
    need(isinstance(data.get("springs"), list) and len(data["springs"]) == 2 and all(abs(square/exact-1) < max(.03, 3*error/exact) for square, error, exact in data["springs"]), "an electron on a spring should do what the exact answer says")
    need([q[0] for q in data.get("spring", [])] == sorted({c.nucleus, *NUCLEI}) and all([x[0] for x in q[1]] == list(SHORT) and all(a[1] < b[1] for a, b in zip(q[1], q[1][1:])) for q in data["spring"]), "the exact answer for weak light is missing")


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
            print(f"{name}: mean {q['mean']:.4f}±{q['error']:.4f} square {q['square']:.6f} gone {len(q['gone'])}/{c.atoms} biggest {q['biggest']:.3f}", f"quantum {ground_state(c, q['inertia'])['mean']:.4f}" if c.quantum and c.nucleus and not c.spring else "", f"foretold {on_a_spring(c):.6f}" if c.spring else "", flush=True)

    if not a.only:
        data = pack(runs)
        check(data)
        OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
