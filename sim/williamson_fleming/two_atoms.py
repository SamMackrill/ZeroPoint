"""Do two atoms pull on each other? Two electrons, each held to a nucleus of its own, with the same random light going past both.

The electrons and the light are those of `atom.py`: no mass, a jump every `wait`, each just far enough that the energy stays what it was, in open space among pairs that line
up only a little. A nucleus has as much charge as its electron, so nothing is left over to pull or push. Here a spring of stiffness `hold` keeps the electron to it, and the
nuclei stay where they are, `apart` from each other.

When one electron jumps the pairs between them turn, and a little later the other electron feels it. `cross` works out what it feels from the waves of open space. The random
light at the two places is alike for waves much longer than the gap and unlike for short ones. With `shared` off, each atom gets light of its own instead.

Everything here answers in proportion, so what the pull should be on average can also be worked out: by quantum mechanics (`exact`), and for these jumps (`jumping`). It is in proportion to the quantum.

    python -m sim.williamson_fleming.two_atoms       what is missing is run, then packed for the lab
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
from sim.williamson_fleming.atom import Case as One, echo, gently, hold, inertia, num, tidy, waves

OUT = Path(__file__).with_name("output")/"two_atoms.json"
SOLVER = 2
LATE = 10.                     # how long after the light has gone by the other electron still feels a jump. After that only the settled field is left
TIME, PAIRS = 819.2, 256       # of one batch, for jumps every 0.1
REST = lambda c: 60. if c.hold > .5 else 200.    # when to start counting. Held loosely, electrons that sway opposite ways take longer to settle, as they shed so little light


@dataclass(frozen=True)
class Case:
    apart: float = 1.
    hold: float = .54
    shared: bool = True
    turn: float | None = None  # with this, each electron can only slide along a rod: the first along the line between the atoms, the second at this angle to it
    wait: float = .1
    width: float = .12
    batches: int = 10
    seed: int = 1


def shapes(x):
    """How alike a wave is at two places, averaged over every way it can go: pulling along the line between them and across it. x is 2π times the gap over the wave's length."""
    x = np.maximum(x, 1e-4)
    j0, j1 = np.sin(x)/x, np.where(x < .01, 1/3-x*x/30, (np.sin(x)/x-np.cos(x))/x**2)
    return np.stack([3*j1, 1.5*(j0-j1)])


def alike(k, R, h=1e-3):
    """The same, and how it changes with the gap, once and twice"""
    low, mid, high = (shapes(k*(R+d)) for d in (-h, 0, h))
    return mid, (high-low)/2/h, (high-2*mid+low)/h/h


WAYS = [0, 1, 1]                                              # along the line, and twice across it
STILL = np.array([2, -1])/(4*math.pi)                         # the pull between two dipoles at rest, along the line and across it, times the gap cubed, once they are too far apart for their blurs to matter


def cross(R, t, width=.12):
    """What one electron feels a time t after the other has jumped, per λ₀ jumped, and how that changes with the gap: along the line and across it"""
    k, w, g = waves(width, 6000)
    left, slope, _ = alike(k, R)
    grown = g[:, None]*(1-np.cos(np.outer(w, t)))
    return left@grown, slope@grown


def settled(c):
    """The same long after. It has to be that of the two blurs, as the light is. With that of two points the energy is not quite kept, and electrons that jump to and fro by the same amount each time get wilder and wilder.
    Two blurs that overlap would push on each other directly as well. That is left out. It would change the pull by 0.04% for atoms 0.8 λ₀ apart, but by a fifth if the blurs were 0.15 λ₀ wide."""
    k, _, g = waves(c.width, 6000)
    left, slope, _ = alike(k, c.apart)
    return left@g, slope@g


def light(c, steps, pairs, rng):
    """Random light at the two atoms of many pairs, for a quantum of 1: how it pulls on their electrons, and how that changes along the line. Both are [atom, way, time, pair].
    It comes round again after `steps`."""
    k, w, g = waves(c.width)
    top, each = int(np.argmax(w)), math.tau/(steps*c.wait)
    pull, change = np.zeros((2, 2, 3, steps, pairs), np.float32)
    for part in (slice(0, top), slice(top, None)):             # two lengths of wave can swing at the same rate
        kk, power, bins = k[part], (g*w)[part]/2, np.rint(w[part]/each).astype(int)
        add = lambda q: np.stack([np.bincount(bins, power*v, steps//2+1) for v in q])
        P = np.bincount(bins, power, steps//2+1)
        on = np.flatnonzero(P > 1e-12*P.max())
        P, KK = P[on], add(np.outer([.2, .4], kk*kk))[:, on]
        C, S, B = (add(q)[:, on] for q in alike(kk, c.apart)) if c.shared else np.zeros((3, 2, len(on)))
        for way, i in enumerate(WAYS):
            half = []
            for sign in (1, -1):                               # what the two feel in common goes with how the slopes differ, and the other way about
                whole, both, rest = 2*np.maximum(P+sign*C[i], 1e-30), -2*sign*S[i], 2*(KK[i]+sign*B[i])
                n, m = rng.standard_normal((2, len(on), pairs, 2)).view(complex)[..., 0]
                half.append((np.sqrt(whole)[:, None]*n, (both/np.sqrt(whole))[:, None]*n+np.sqrt(np.maximum(rest-both**2/whole, 0))[:, None]*m))
            (same, unlike), (other, like) = half
            for out, atom, v in ((pull, 0, same+other), (pull, 1, same-other), (change, 0, like+unlike), (change, 1, like-unlike)):
                turning = np.zeros((steps//2+1, pairs), complex)
                turning[on] = v/2
                out[atom, way] += np.fft.irfft(turning, steps, axis=0)*steps/2
    return pull, change


def batch(c, rng, time=TIME, pairs=None):
    """Follows many pairs of atoms in light of their own. Gives for each pair the pull between its atoms, what the same light does to each atom by itself, the twist on the second rod, and how
    far and how much alike the electrons swing in each way."""
    rest, steps, pairs = REST(c), round(time/c.wait), pairs or max(16, round(PAIRS*c.wait/.1))
    f, g = light(c, steps, pairs, rng)
    z, amount = echo(c.width)
    z, amount = z[z.imag > -1e-9], amount[z.imag > -1e-9]    # one of each two that mirror each other will do, but some fade without turning
    amount = np.where(z.imag > 1e-9, 2, 1)*amount
    fade, heavy, many = np.exp(-z*c.wait)[:, None, None, None, None], float(amount.sum().real), round((c.apart+LATE)/c.wait)
    K, D = felt(c, many)
    end, end_ = settled(c)
    felt_ = np.stack([K-end[:, None], D-end_[:, None]])[:, :, ::-1].astype(np.float32)
    end, end_ = end[WAYS, None], end_[WAYS, None]
    past = np.zeros((3, 2*many, 2*pairs), np.float32)
    x, own = np.zeros((2, 2, 3, pairs)), np.zeros((len(z), 2, 2, 3, pairs), complex)        # together and each by itself, atom, way, pair
    rod = None if c.turn is None else np.array([[1, 0, 0], [math.cos(math.radians(c.turn)), math.sin(math.radians(c.turn)), 0]])[:, :, None]
    pull, twist, square, alike_, n = np.zeros((2, pairs)), np.zeros((2, pairs)), np.zeros(3), np.zeros(3), 0
    for i in range(steps):
        own *= fade
        on, j = gently(i*c.wait)[0], i % many
        F = on*f[:, :, i]-own.sum(0).real
        seen = np.stack([(felt_[:, WAYS[way]]@past[way, j:j+many]).reshape(2, 2, pairs) for way in range(3)], 2)[:, ::-1]      # from the other one's jumps
        other = x[0, ::-1]
        F[0] += seen[0]+end*other
        outside = F+own.sum(0).real
        if rod is not None:
            F = rod*(rod*F).sum(2, keepdims=True)
        d = 2*(F-c.hold*x)/(heavy+c.hold)
        if i*c.wait > rest:
            mid = x+d/2
            change = np.stack([on*g[:, :, i]]*2)
            change[0] += np.array([-1, 1])[:, None, None]*(seen[1]+end_*other)
            pull += (mid*change*np.array([1, -1])[:, None, None]).sum((1, 2))/2
            twist += mid[:, 1, 0]*outside[:, 1, 1]-mid[:, 1, 1]*outside[:, 1, 0]
            square += (mid[0]**2).mean((0, 2))
            alike_ += (mid[0, 0]*mid[0, 1]).mean(1)
            n += 1
        own += amount[:, None, None, None, None]*d
        x = x+d
        past[:, j] = past[:, j+many] = d[0].transpose(1, 0, 2).reshape(3, 2*pairs)
    return dict(pull=pull[0]/n, alone=pull[1]/n, twist=(twist[0]-twist[1])/n, square=square/n, alike=alike_/n)


def felt(c, many):
    """`cross` at every jump, smoothed over to the settled field at the end"""
    t = np.arange(1, many+1)*c.wait
    u = np.clip((c.apart+LATE-t)/3, 0, 1)
    u = u*u*(3-2*u)
    return [end+(q-end)*u for q, end in zip(cross(c.apart, t, c.width), (v[:, None] for v in settled(c)))]


def run(c):
    got = [batch(c, np.random.default_rng([c.seed, i])) for i in range(c.batches)]
    all_ = {k: np.concatenate([q[k] for q in got]) for k in ("pull", "alone", "twist")}
    mean = lambda q: [float(q.mean()), float(q.std(ddof=1)/math.sqrt(len(q)))]
    square, alike_ = (np.mean([q[k] for q in got], 0) for k in ("square", "alike"))
    return dict(pull=mean(all_["pull"]-all_["alone"]), plain=mean(all_["pull"]), twist=mean(all_["twist"]), square=square.tolist(), alike=[float(a/b) if b else 0. for a, b in zip(alike_, square)])


# --- What quantum mechanics says ------------------------------------------------------------------
def follows(c, u):
    """How far an electron goes for a steady push that grows as e^(ut), over the push, and how much of that reaches the other one: along the line and across it, and how that changes with the gap.
    At such rates nothing resonates, which makes the sums smooth."""
    k, w, g = waves(c.width, 6000)
    share = u[:, None]**2/(u[:, None]**2+w*w)
    left, slope, _ = alike(k, c.apart)
    return 1/(c.hold+share@g), left@(g*(1-share)).T, slope@(g*(1-share)).T


def exact(c, n=600):
    """The pull and the twist that quantum mechanics gives for two electrons on springs, for a quantum of 1. The energy of the two is lower the nearer they are."""
    v = (np.arange(n)+.5)/n
    a, T, D = follows(c, 3*v/(1-v))
    share = 3/(1-v)**2/n/math.tau
    if c.turn is None:
        aT = a*T
        return float((2*a*T*a*D/(1-aT**2))[WAYS]@share@np.ones(3))*-1., 0.
    lean = math.cos(math.radians(c.turn)), -math.sin(math.radians(c.turn))
    q = a*a*T[0]/(1-(a*T[0]*lean[0])**2)
    return -float((2*q*lean[0]**2*D[0])@share), float((2*q*lean[0]*lean[1]*T[0])@share)


def jumping(c, n=60000):
    """What our electrons should do on average, jumps and all, added up over how fast the light swings. The oftener they jump the nearer this comes to `exact`. It also works when each atom has
    light of its own, where quantum mechanics has nothing to say. Beyond about 2 λ₀ too much cancels in the sum for it to be of use."""
    k, w, g = waves(c.width, n)
    z, amount = echo(c.width)
    many = round((c.apart+LATE)/c.wait)
    rates = np.linspace(0, w.max(), 4000)
    turn = np.exp(1j*np.outer(np.arange(1, many+1)*c.wait, rates))
    speed = lambda r: -2j*np.tan(r*c.wait/2)                   # how much is jumped each time, over how far off the electron is
    settling = 2*np.exp(1j*rates*c.wait)/(1+np.exp(1j*rates*c.wait))
    T, D = (end*settling+((q-end)@turn)*speed(rates) for q, end in zip(felt(c, many), (v[:, None] for v in settled(c))))
    T, D = (np.stack([np.interp(w, rates, v.real)+1j*np.interp(w, rates, v.imag) for v in q]) for q in (T, D))
    left = sum(b*q/(1-q) for q, b in ((np.exp((1j*w-a)*c.wait), b) for a, b in zip(z, amount)))
    a = 1/(c.hold+(amount.sum().real/2+left)*speed(w))
    one, two = a/(1-(a*T)**2), a*a*T/(1-(a*T)**2)
    C, slope, _ = alike(k, c.apart) if c.shared else np.zeros((3, 2, len(k)))
    both = 2*(one.conj()*two).real+C*(abs(one)**2+abs(two)**2)
    return -float(((two.real*slope+D.real*both)*g*w/2).sum(1)[WAYS].sum())


def laws(c):
    """London's law for atoms close together and Casimir and Polder's for atoms far apart, for a quantum of 1"""
    a, rate = 1/c.hold/(4*math.pi), math.sqrt(c.hold/inertia(c.width))
    return .75*rate*a*a*6/c.apart**7, 23/(4*math.pi)*a*a*7/c.apart**8


GAPS = (.8, .9, 1., 1.2, 1.5, 2.)
APART = (.8, 1., 1.5, 2., 3.)      # with light of its own for each
ANGLES = (0., 22.5, 45., 67.5, 90.)
NUCLEUS = round(float(hold(One(nucleus=1.), np.zeros(1))[0]), 3)                 # how stiffly a nucleus with as much charge as the electron holds it, near its middle
SWEEP = tuple(round(float(v), 3) for v in np.geomspace(.75, 10, 53))


HOLDS = (.4, .54, 1., NUCLEUS)                                                   # how stiffly an electron can be held in the lab


def cases():
    out = {f"gap/{num(R)}": Case(apart=R, batches={1.2: 20, 1.5: 60, 2.: 300}.get(R, 10)) for R in GAPS}
    out |= {f"own/{num(R)}": Case(apart=R, shared=False, wait=.05, batches=8) for R in APART}
    out |= {f"rod/{num(q)}": Case(apart=.8, turn=q) for q in ANGLES}
    near = Case(apart=.8)
    return out | {"wait/0.05": replace(near, wait=.05, batches=20), "wait/0.02": replace(near, wait=.02, batches=50), "width/0.1": replace(near, width=.1), "width/0.15": Case(width=.15),
                  "hold/0.4": replace(near, hold=.4), "hold/1": replace(near, hold=1., batches=20), "hold/nucleus": replace(near, hold=NUCLEUS, batches=100), "loose/0.8": replace(near, hold=.4, shared=False, wait=.05, batches=40)}


def cached(c):
    return fr.CACHE/f"two_atoms_{hashlib.sha1(json.dumps([SOLVER, asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(c)
    if not path.exists():
        path.write_text(json.dumps(run(c)), encoding="utf-8")
    return name, json.loads(path.read_text(encoding="utf-8"))


def says(c):
    """The pull and the twist that quantum mechanics gives, and what our jumping electrons should come to on average. With light of its own for each atom there is only the second."""
    jumps = jumping(c) if c.turn is None else None
    return *(exact(c) if c.shared else (jumping(replace(c, wait=.02)), 0.)), jumps


def pack(runs):
    """What the lab needs. Everything is for a quantum of 1, and goes up in proportion to it."""
    all_, near = cases(), Case()
    out = {}
    for name, q in runs.items():
        pull, twist, jumps = says(all_[name])
        out[name] = dict(pull=q["pull"][0], error=q["pull"][1], plain=q["plain"][0], spread=q["plain"][1], says=pull, jumps=pull if jumps is None else jumps, square=q["square"], alike=q["alike"])
        if all_[name].turn is not None:
            out[name] |= dict(twist=q["twist"][0], wobble=q["twist"][1], turns=twist)
    sweep = [[R, exact(replace(near, apart=R))[0], *laws(replace(near, apart=R))] for R in SWEEP]
    own = [[R, jumping(replace(near, apart=R, shared=False, wait=.02))] for R in SWEEP if R <= 6]
    holds = [[h, [[R, exact(replace(near, apart=R, hold=h))[0]] for R in SWEEP if R < 2.2]] for h in HOLDS]
    rods = [[q, *exact(replace(near, apart=.8, turn=float(q)))] for q in range(0, 91, 3)]
    return tidy(dict(ours=dict(hold=near.hold, wait=near.wait, width=near.width, nucleus=NUCLEUS, inertia=inertia()), gaps=GAPS, apart=APART, angles=ANGLES, runs=out, sweep=sweep, holds=holds, own=own, rods=rods))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for two atoms are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    near, all_ = Case(), cases()
    need(isinstance(data, dict) and isinstance(data.get("runs"), dict) and isinstance(data.get("ours"), dict), "a part is missing")
    need(data["ours"].get("hold") == near.hold and data["ours"].get("wait") == near.wait and data["ours"].get("width") == near.width and [list(data.get(k, [])) for k in ("gaps", "apart", "angles")] == [list(q) for q in (GAPS, APART, ANGLES)], "they were made with other settings")
    runs = data["runs"]
    need(set(runs) == set(all_), "a run is missing")
    for name, q in runs.items():
        want = {"pull", "error", "plain", "spread", "says", "jumps", "square", "alike"} | ({"twist", "wobble", "turns"} if all_[name].turn is not None else set())
        need(isinstance(q, dict) and set(q) == want and all(number(v) for k, v in q.items() if k not in ("square", "alike")) and all(len(q[k]) == 3 and all(map(number, q[k])) for k in ("square", "alike")) and q["error"] >= 0, name)
        need(abs(q["pull"]-q["jumps"]) < 4*q["error"]+(.03*abs(q["says"]) if all_[name].turn is not None else 0)+1e-9 and abs(q["jumps"]/q["says"]-1) < (.03 if all_[name].shared else .06) if q["says"] else abs(q["pull"]) < 1e-9, f"{name} should pull as hard as the sums say")
        need("twist" not in want or abs(q["twist"]-q["turns"]) < 4*q["wobble"]+.04*abs(q["turns"]), f"{name} should twist as hard as the sums say")
    need(all(runs[f"gap/{num(R)}"]["pull"] > 2*runs[f"gap/{num(R)}"]["error"] for R in GAPS), "atoms in the same light should pull on each other")
    need(all(runs[f"own/{num(R)}"]["pull"] < 0 for R in APART), "atoms with light of their own should push each other away")
    need(runs["loose/0.8"]["pull"] > 0, "held loosely and close together they should pull even in light of their own")
    need(isinstance(data.get("sweep"), list) and [q[0] for q in data["sweep"]] == [float(f"{R:.4g}") for R in SWEEP] and all(len(q) == 4 and all(map(number, q)) and min(q) > 0 for q in data["sweep"]), "the curve is missing")
    share = [q[1]/q[2] for q in data["sweep"] if q[0] >= 1]
    need(all(a > b for a, b in zip(share, share[1:])) and abs(data["sweep"][-1][1]/data["sweep"][-1][3]-1) < .05, "the pull should fall below the law for near atoms as they are moved apart, and end on the law for far ones")
    need(isinstance(data.get("own"), list) and len(data["own"]) > 20 and all(len(q) == 2 and all(map(number, q)) and q[1] < 0 for q in data["own"]), "the curve for light of their own is missing")
    need(isinstance(data.get("holds"), list) and [q[0] for q in data["holds"]] == list(HOLDS) and all(len(q[1]) > 10 and all(len(p) == 2 and all(map(number, p)) and min(p) > 0 for p in q[1]) for q in data["holds"]), "the curves for other springs are missing")
    need(isinstance(data.get("rods"), list) and [q[0] for q in data["rods"]] == list(range(0, 91, 3)) and all(len(q) == 3 and all(map(number, q)) and q[1] >= -1e-9 and q[2] <= 1e-9 for q in data["rods"]), "the curve for rods is missing")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=2)
    a.add_argument("--list", action="store_true", help="only say which runs are missing")
    a = a.parse_args()
    all_ = cases()
    if a.list:
        print("\n".join(k for k, c in all_.items() if not cached(c).exists()))
        return
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [(k, c) for k, c in all_.items() if k.startswith(a.only)]):
            runs[name], (pull, twist, jumps) = q, says(all_[name])
            print(f"{name}: pull {q['pull'][0]:.4g}±{q['pull'][1]:.2g} plain {q['plain'][0]:.4g}±{q['plain'][1]:.2g} should be {pull:.4g}", "" if jumps is None else f"with these jumps {jumps:.4g}", f"twist {q['twist'][0]:.4g}±{q['twist'][1]:.2g} should be {twist:.4g}" if all_[name].turn is not None else "", "alike", [round(v, 3) for v in q["alike"]], flush=True)
    if not a.only:
        data = pack(runs)
        check(data)
        OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
