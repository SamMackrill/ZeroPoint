"""Does light still hold itself together if the pairs also resist turning more as they line up?

    python -m sim.williamson_fleming.torque_check [--reuse] [--only ...]

free_light.py lets only the resistance to further alignment grow, by F(|p|). Here the resistance to turning,
including the torque between neighbours, grows as G = F^beta. From the energy

    B^2/2 + G (|v|^2 + a^2 |curl v|^2)/2g + V(p),    dp/dt = v = curl B

with momentum  Pi = B + curl[G v + a^2 curl(G curl v)]/g:

    dPi/dt = curl[ G' p (|v|^2 + a^2 |curl v|^2)/g - F p ] - sigma B.

Estimate. For a circular wave at the ceiling the frequency rises with strength only if
beta < (g/k^2 + 1 + a^2 k^2)/(2 (1 + a^2 k^2)) = (1 + 2 a w0)/(2 (1 + a w0)), which is 0.83 for a = 0.06. Above that,
strong light spreads. The factor 2 is there because the light turns the pairs that resist it. Round a charge
the pairs are held by the charge, the factor is 1 and the limit is about 1.65. For the real patch, whose pairs
do not all go in circles, patch_limit() gives 1.17.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import time
import warnings

import numpy as np
import torch

from sim.williamson_fleming import collocation as co, free_light as fl, free_light_runs as fr, full_aether as fa
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, sample_steps

OUT = fr.ROOT/"output"/"torque_check.json"
COLUMNS = ("t", "energy", "half", "peak")


def limit(a=.06):
    """Largest beta at which stronger light has a higher frequency, for a weak circular wave at the ceiling."""
    return (1+2*a*fa.W0)/(2*(1+a*fa.W0))


def patch_limit(name="coarse/hold", phases=16):
    """The same limit for a found patch. Where its pairs swing to and fro they turn fastest when least lined up,
    so growing resistance to turning costs them less. To lowest order in strength the shift in frequency goes as
    <q^2/4> - beta <q (|v|^2 + a^2 |curl v|^2)/2g>, averaged over the patch and a turn."""
    q = dict(fr.cases())[name]
    P, history = fr.state(q)
    sim = Heavy(q.n, q.length, 0.)
    w, up, down = math.tau*history[-1][2], 0., 0.
    for j in range(phases):
        z = complex(math.cos(math.tau*j/phases), -math.sin(math.tau*j/phases))
        s = sim.q([(x*z).real.contiguous() for x in P])
        T = sim.turning_energy([(x*z*-1j*w).real.contiguous() for x in P])
        up, down = up+float((s*s/4).sum()), down+float((s*T/(2*sim.g)).sum())
    return up/down


@dataclass(frozen=True)
class Torque:
    beta: float
    scale: float = 1.
    room: int = 10
    periods: float = 100.
    every: float = 5.
    step: float = .015
    law: str = "barrier"
    patch: str = "coarse/hold"      # whose resting patch in free_light_runs to start from
    push: float = 0.        # random push, share of the light's largest pair speed


def cases():
    for beta in (0., .4, .8, 1., 1.5):
        yield f"beta/{beta:g}", Torque(beta)
    yield "nolimit", Torque(0., law="plain")
    # With this ratio part of the trapping is cancelled, so match it with stronger light.
    yield "strong/0.4", Torque(.4, scale=round((1-.4/limit())**-.5, 3))
    for scale in (1.3, 1.6, 2.):
        yield f"strong/1x{scale:g}", Torque(1., scale=scale)
    yield "strong/0", Torque(0., scale=1.3)
    yield "step", Torque(1., step=.01)
    # The prediction: about 2.5 times the strength makes up for a ratio of 1, and nothing makes up for 1.5.
    long = dict(scale=2.5, periods=200., room=18)
    yield "both/hold", Torque(1., **long)
    yield "both/push", Torque(1., push=.1, **long)
    yield "both/step", Torque(1., step=.01, **long)
    yield "both/fine", Torque(1., scale=2.5, periods=200., room=24, patch="room/hold")
    yield "both/finepush", Torque(1., scale=2.5, periods=200., room=24, patch="room/hold", push=.1)
    yield "both/finestrong", Torque(1., scale=2.8, periods=200., room=24, patch="room/hold")
    yield "window/2", Torque(1., scale=2., periods=200., room=18)
    yield "window/2.2", Torque(1., scale=2.2, periods=200., room=18)
    yield "window/2.2push", Torque(1., scale=2.2, push=.1, periods=200., room=18)
    yield "both/share", Torque(1., law="share", scale=3.6, periods=200., room=18)
    # The default law for longer, pushed, weaker, stronger and on the finer grid.
    share = dict(law="share", periods=400., every=10., room=18)
    fine = dict(share, room=24, patch="room/hold")
    for scale in (3., 3.6, 4.):
        yield f"share/{scale:g}", Torque(1., scale=scale, **share)
    yield "share/3push", Torque(1., scale=3., push=.1, **share)
    yield "share/3.6push", Torque(1., scale=3.6, push=.1, **share)
    yield "share/fine", Torque(1., scale=3.6, **fine)
    yield "share/finepush", Torque(1., scale=3.6, push=.1, **fine)
    # The patch of free_light_runs, twice as long.
    long0 = dict(periods=400., every=10.)
    yield "longer/hold", Torque(0., room=18, **long0)
    yield "longer/push", Torque(0., push=.1, room=18, **long0)
    yield "longer/fine", Torque(0., room=24, patch="room/hold", **long0)
    yield "longer/finepush", Torque(0., push=.1, room=24, patch="room/hold", **long0)
    yield "longer/share", Torque(0., scale=3**.5, law="share", room=18, **long0)
    yield "longer/nolimit", Torque(0., law="plain", room=18, **long0)
    # The time stepping itself loses a little energy. These two show how much.
    yield "longer/step", Torque(0., step=.0075, room=18, **long0)
    yield "longer/nolimitstep", Torque(0., law="plain", step=.0075, room=18, **long0)
    yield "both/1.5", Torque(1.5, **long)
    yield "both/nolimit", Torque(0., law="plain", **long)


def growth(q, law):
    """(dF/dq)/F"""
    if law == "barrier":
        return 1/(1-q)
    if law == "plain":
        return torch.zeros_like(q)
    F, small = fa.stiffness(q, "share"), q < 1e-4
    safe = torch.where(small, torch.full_like(q, .5), q)
    return torch.where(small, 1/3+q*(2/5-1/9), (1/(1-safe)-F)/(2*safe*F))


def back(x, i):
    return torch.roll(x, 1, i)


def ahead(x, i):
    return torch.roll(x, -1, i)


class Heavy:
    """The energy above, with q = |p|^2 gathered at the grid's vertices so every term has one energy."""

    def __init__(self, n, length, beta, a=.06, dt=.015, loss=True, law="barrier"):
        self.law = law
        self.n, self.h, self.beta, self.a, self.dt, self.g = n, length/n, beta, a, dt, fa.W0**2
        base = fa.Aether(fa.Run(n=n, length=length, bare=True, law="barrier", reach=a))
        self.k2, self.base = base.k2, base
        self.sigma = [x/self.g for x in base.loss] if loss else None
        self.B, self.pace = None, co.Pace(self)

    def q(self, p):
        return sum((x*x+back(x*x, i))/2 for i, x in enumerate(p))

    def edges(self, s):
        return [(s+ahead(s, i))/2 for i in range(3)]

    def faces(self, s):
        out = []
        for i in range(3):
            j, k = [d for d in range(3) if d != i]
            t = s+ahead(s, j)
            out.append((t+ahead(t, k))/4)
        return out

    def turning(self, v, G):
        """[G v + a^2 curl(G curl v)]/g"""
        w = _yee_curl_E(*v, 1/self.h)
        c = _yee_curl_B(*(x*y for x, y in zip(self.faces(G), w)), 1/self.h)
        return [(x*y+self.a**2*z)/self.g for x, y, z in zip(self.edges(G), v, c)]

    def momentum(self, B, G):
        v = _yee_curl_B(*B, 1/self.h)
        return [b+x for b, x in zip(B, _yee_curl_E(*self.turning(v, G), 1/self.h))]

    def field(self, Pi, G, tolerance=1e-7):
        """Invert the momentum for B, starting from the last answer. The part of Pi with divergence, which
        only the absorbing edge makes, moves nothing and is dropped."""
        symbol = 1+float(G.min()+G.max())/2*(self.k2+self.a**2*self.k2**2)/self.g
        symbol = symbol*self.k2
        symbol[0, 0, 0] = 1
        def solve(x):
            return self.base._inverse(list(_yee_curl_E(*_yee_curl_B(*x, 1/self.h), 1/self.h)), symbol)
        B = self.B if self.B is not None else solve(Pi)
        for self.rounds in range(1, 500):
            change = solve([x-y for x, y in zip(Pi, self.momentum(B, G))])
            B = [b+x for b, x in zip(B, change)]
            size, last = (max(float(b.abs().max()) for b in y) for y in (B, change))
            if last <= tolerance*size:
                break
        else:
            warnings.warn(f"The field still changed by {last/size:.0e} after {self.rounds} rounds", RuntimeWarning, stacklevel=2)
        self.B = B
        return B

    def turning_energy(self, v):
        """|v|^2 + a^2 |curl v|^2 gathered at the vertices, as the adjoint of edges() and faces()."""
        w = _yee_curl_E(*v, 1/self.h)
        T = sum((x*x+back(x*x, i))/2 for i, x in enumerate(v))
        for i, x in enumerate(w):
            j, k = [d for d in range(3) if d != i]
            t = x*x+back(x*x, j)
            T = T+self.a**2*(t+back(t, k))/4
        return T

    def rates(self, p, Pi):
        q = self.q(p)
        if not float(q.max()) < 1:
            raise FloatingPointError("The pairs passed full alignment")
        F = fa.stiffness(q, self.law)
        G = F**self.beta
        return self.moves(p, self.field(Pi, G), q, F, G)

    def moves(self, p, B, q, F, G):
        v = _yee_curl_B(*B, 1/self.h)
        T = self.turning_energy(v)
        # dV/dq = F/2 and dG/dq = beta G growth.
        pull = self.edges(F-self.beta*G*growth(q, self.law)*T/self.g)
        push = _yee_curl_E(*(x*y for x, y in zip(pull, p)), 1/self.h)
        if self.sigma:
            return v, [-x-s*b for x, s, b in zip(push, self.sigma, B)]
        return v, [-x for x in push]

    def advance(self, p, Pi, steps):
        """Move on by a number of solver steps, in intervals as long as is safe. See collocation.py."""
        def solve(m):
            nonlocal p, Pi
            p, Pi = self.interval(p, Pi, m*self.dt)

        def march(m):
            nonlocal p, Pi
            p, Pi = self.march(p, Pi, 1, m*self.dt)
        co.cover(steps, self.pace.parts(float(self.q(p).max()), steps), solve, march)
        return p, Pi

    def interval(self, p, Pi, H, tolerance=1e-9, sweeps=40):
        """One interval, solved plainly and tightly. HeavyGPU reaches the same answer with a better guess and inverse."""
        s, n = co.STAGES, self.n
        c, b, A = co.gauss(s)
        l, V = np.linalg.eig(A)
        U, V = (torch.from_numpy(x.astype(complex)) for x in (np.linalg.inv(V), V))
        A, b, l = torch.from_numpy(H*A), torch.from_numpy(H*b), torch.from_numpy(l.astype(complex))[:, None, None, None, None]
        mix = lambda W, x: torch.tensordot(W, x, 1)
        k = (2*torch.sin(math.pi*torch.arange(n, dtype=torch.float64)/n)/self.h)**2
        k2 = k[:, None, None]+k[None, :, None]+k[None, None, :]
        k2[0, 0, 0] = 1
        p, Pi = torch.stack(list(p)), torch.stack(list(Pi))
        F = fa.stiffness(self.q(p), self.law)
        B = torch.stack(self.field(Pi, F**self.beta)).expand(s, 3, n, n, n).clone()
        found, M, sizes, shares = [], np.zeros((sweeps,)*2), [], []
        for k in range(sweeps):
            v = torch.stack([torch.stack(_yee_curl_B(*x, 1/self.h)) for x in B])
            P, R, left, sway = p+mix(A, v), [], [], []
            for x, y in zip(P, B):
                q = self.q(x)
                if not float(q.max()) < 1:
                    raise co.Stuck
                F = fa.stiffness(q, self.law)
                G = F**self.beta
                R.append(torch.stack(self.moves(x, y, q, F, G)[1]))
                left.append(-torch.stack(self.momentum(y, G)))
                sway.append(torch.log(1-q))
            R = torch.stack(R)
            left = Pi+mix(A, R)+torch.stack(left)
            if sizes and sizes[-1] < tolerance*float(B.norm()):
                self.pace.check(float((sway[-1]-sway[0]).abs().max()), H)
                self.B = list(B[-1])
                return tuple(list(x+mix(b, y)) for x, y in ((p, v), (Pi, R)))
            left = torch.stack([torch.stack(_yee_curl_E(*_yee_curl_B(*x, 1/self.h), 1/self.h)) for x in left])
            symbol = k2*(1+float(G.min()+G.max())/2*(k2+self.a**2*k2**2)/self.g+(H*l)**2*k2)
            found.append(mix(V, torch.fft.ifftn(torch.fft.fftn(mix(U, left+0j), dim=(2, 3, 4))/symbol, dim=(2, 3, 4))).real)
            M[k, :k+1] = M[:k+1, k] = [float((x*found[-1]).sum()) for x in found]
            sizes.append(math.sqrt(M[k, k]))
            if not math.isfinite(sizes[-1]) or k > 12 and sizes[-1] > .5*sizes[-9]:
                raise co.Stuck
            shares.append(co.mixed(M, shares))
            B = B+sum(float(w)*x for w, x in zip(shares[-1], found))
        raise co.Stuck

    def march(self, p, Pi, steps, dt):
        """The same by Runge-Kutta steps."""
        add = lambda a, b, c: [x+c*y for x, y in zip(a, b)]
        for _ in range(steps):
            a1, b1 = self.rates(p, Pi)
            a2, b2 = self.rates(add(p, a1, dt/2), add(Pi, b1, dt/2))
            a3, b3 = self.rates(add(p, a2, dt/2), add(Pi, b2, dt/2))
            a4, b4 = self.rates(add(p, a3, dt), add(Pi, b3, dt))
            p = [x+dt/6*(k+2*l+2*m+n) for x, k, l, m, n in zip(p, a1, a2, a3, a4)]
            Pi = [x+dt/6*(k+2*l+2*m+n) for x, k, l, m, n in zip(Pi, b1, b2, b3, b4)]
        return p, Pi

    # HeavyGPU can be driven in these ways too, with its state on the graphics card.

    def load(self, p, Pi, fresh=True):
        self.now = p, Pi

    def state(self):
        return self.now

    def go(self, steps):
        self.now = self.advance(*self.now, steps)

    def solved(self):
        """B now."""
        self.B = None
        return self.field(self.now[1], fa.stiffness(self.q(self.now[0]), self.law)**self.beta)

    def hand(self, change, share):
        """Add a share of a change {axis: field} to p. Returns the largest q after it."""
        p = [x+share*change[i] if i in change else x for i, x in enumerate(self.now[0])]
        self.now = p, self.now[1]
        return float(self.q(p).max())

    def roll(self, cells, axis):
        """Move the box on by whole cells."""
        self.now = tuple([torch.roll(x, -cells, axis) for x in y] for y in self.now)
        self.B = None

    def follow(self, twin):
        """HeavyGPU can start from the answer of a copy that differs only by some light. Here it changes nothing."""

    def energy(self, p, Pi, B=None):
        """Total, density at the edges and largest |p|. B can be given if it has been solved for already."""
        q = self.q(p)
        G = fa.stiffness(q, self.law)**self.beta
        if B is None:
            B = self.field(Pi, G)
        self.B = B
        v = _yee_curl_B(*B, 1/self.h)
        w = _yee_curl_E(*v, 1/self.h)
        pair = [x*x*y/(2*self.g) for x, y in zip(v, self.edges(G))]
        store = fa.potential(q, self.law)
        face = [b*b/2+self.a**2*x*x*y/(2*self.g) for b, x, y in zip(B, w, self.faces(G))]
        density = [x+y/3 for x, y in zip(pair, self.edges(store))]
        return sum(float(x.sum()) for x in pair+face+[store])*self.h**3, density, float(q.max())**.5


SOLVER = 3      # raise when the numbers change for the same settings. 1 stopped the inner solve too soon at large tilt, 2 lost energy


def stands(solver, config):
    """Whether what this version recorded with these settings (a dict) still holds. We made 104 of the 106 runs of gradual.py and own_light.py
    with both 2 and 3. The 88 under `share` gave the same light near the charge, to 0.4 points at every sample, but for three in which a small
    disturbance grows, and those end alike. Those under `barrier` were out by up to 13 points, and by more where the light swells. Strong light
    with no charge to hold it goes another way after about 100 T0, so recordings of that by 2 don't stand either."""
    return solver == SOLVER or solver == 2 and config["law"] == "share" and "align" in config and not config.get("bare")


def recorded(file, config):
    """The finished recording of these settings, by a solver whose numbers still stand, or None."""
    if not file.exists():
        return None
    try:
        r = json.loads(file.read_text(encoding="utf-8"))
    except ValueError:          # damaged, so record it again
        return None
    return r if r["config"] == asdict(config) and stands(r.get("solver"), r["config"]) else None


def finished(file, config):
    return recorded(file, config) is not None


class Checkpoint:
    """The state of a long run, saved every few minutes so that a stopped run can carry on."""

    def __init__(self, file, config, every=300.):
        self.file, self.every, self.last = file, every, time.perf_counter()
        self.config = json.dumps(dict(asdict(config), solver=SOLVER))

    def load(self):
        if self.file is None or not self.file.exists():
            return None
        with np.load(self.file) as z:
            if str(z["config"]) != self.config:
                return None
            split = lambda x: [torch.from_numpy(y.copy()) for y in x]
            return split(z["p"]), split(z["Pi"]), z["rows"].tolist(), int(z["done"]), float(z["seconds"])

    def save(self, p, Pi, rows, done, seconds):
        if self.file is None or time.perf_counter()-self.last < self.every:
            return
        part = self.file.with_suffix(".part.npz")
        np.savez(part, config=self.config, p=torch.stack(list(p)).numpy(), Pi=torch.stack(list(Pi)).numpy(),
                 rows=np.array(rows), done=int(done), seconds=seconds)
        part.replace(self.file)
        self.last = time.perf_counter()

    def clear(self):
        if self.file is not None:
            self.file.unlink(missing_ok=True)


def launch(c):
    """The resting patch of free_light_runs at c.scale times its strength: solver, p, B and the light's angular rate."""
    q = dict(fr.cases())[c.patch]
    P, history = fr.state(q)
    x = -q.length/2+np.arange(q.n)*q.length/q.n
    u = np.clip((q.length/2-abs(x))/.5, 0, 1)
    fade = torch.from_numpy(u*u*(3-2*u))
    P = [torch.nn.functional.pad(c.scale*y*fade[:, None, None]*fade[None, :, None]*fade[None, None, :], (c.room,)*6)
         for y in P]
    n, length = q.n+2*c.room, q.length*(1+2*c.room/q.n)
    sim = Heavy(n, length, c.beta, dt=c.step, law=c.law)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    inverse_curl = lambda v: list(sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2))
    w = math.tau*history[-1][2]
    p = list(_yee_curl_B(*inverse_curl([y.real.contiguous() for y in P]), 1/sim.h))
    B = inverse_curl([w*y.imag.contiguous() for y in P])
    if c.push:
        rng = np.random.default_rng(1)
        speed = max(float(y.abs().max()) for y in _yee_curl_B(*B, 1/sim.h))
        z = [torch.from_numpy(rng.normal(size=(n,)*3)) for _ in range(3)]
        z = _yee_curl_E(*sim.base._inverse(z, torch.exp(sim.k2/(2*20**2))), 1/sim.h)
        r2 = sum(y*y for y in np.meshgrid(*(sim.base.xc,)*3, indexing="ij"))
        v = _yee_curl_B(*(torch.from_numpy(np.exp(-r2/(2*.4**2)))*y for y in z), 1/sim.h)
        size = max(float(y.abs().max()) for y in v)
        B = [b+c.push*speed/size*y for b, y in zip(B, inverse_curl(v))]
    return sim, p, B, w


def simulate(c: Torque, log=True, keep=None):
    start = time.perf_counter()
    sim, p, B, _ = launch(c)
    engine = HeavyGPU(sim) if gpu_available("float64") else sim
    Pi = sim.momentum(B, fa.stiffness(sim.q(p), c.law)**c.beta)
    radius = np.concatenate([np.sqrt(sum(z*z for z in np.meshgrid(*e, indexing="ij"))).ravel() for e in sim.base.edges()])
    order = np.argsort(radius)
    rows, failed, done = [], None, -1
    checkpoint = Checkpoint(keep, c)
    saved = checkpoint.load()
    if saved:
        p, Pi, rows, done, spent = saved
        start -= spent
        sim.B = None
    engine.load(p, Pi)
    for target in sample_steps(c.periods, c.every, c.step):
        if target <= done:
            continue
        try:
            engine.go(int(target-max(done, 0)))
            p, Pi = engine.state()
        except FloatingPointError:
            failed = round(int(target)*c.step, 3)
            break
        done = target
        total, density, peak = sim.energy(p, Pi, engine.solved())
        s = np.cumsum(np.concatenate([y.numpy().ravel() for y in density])[order])
        rows.append([target*c.step, total, float(radius[order][np.searchsorted(s, s[-1]/2)]), peak])
        if log:
            print("   ", *(round(float(y), 5) for y in rows[-1]), f"{time.perf_counter()-start:.0f}s", flush=True)
        checkpoint.save(p, Pi, rows, done, time.perf_counter()-start)
    checkpoint.clear()
    return dict(config=asdict(c), solver=SOLVER, failed=failed, seconds=time.perf_counter()-start, rows=np.round(rows, 10).tolist())


def path(name):
    return fr.CACHE/f"torque_{name.replace('/', '_')}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--only", nargs="+", help="run names or groups; does not pack")
    args = parser.parse_args()
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    for name, c in cases():
        if args.only and name not in args.only and name.split("/")[0] not in args.only:
            continue
        if args.reuse and finished(path(name), c):
            continue
        print(name, flush=True)
        r = simulate(c, keep=path(name).with_suffix(".npz"))
        fr.save(path(name), r)
    if not args.only:
        runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name, _ in cases()}
        fr.save(OUT, dict(columns=COLUMNS, circular=limit(), limit=patch_limit(), runs=runs))


if __name__ == "__main__":
    main()
