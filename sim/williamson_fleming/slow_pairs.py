"""The pairs in 3D where light slows near a charge: is the light that slow_light.py finds still held when it is strong?

    python -m sim.williamson_fleming.slow_pairs [--reuse] [--only ...]

slow_light.py works out weak light round a still charge from its shape alone. This is the same rule on the grid of
torque_check.py, for light of any strength and pairs that lie any way. With q = |p|^2 the energy is

    |B|^2/2M + G (|v|^2 + a^2 |curl v|^2)/2g + V(p),    dp/dt = v = curl H,    H = B/M,    M = (F + p F')^m

and B has no ends. The momentum that goes with it is  Pi = B + curl[G v + a^2 curl(G curl v)]/g, and

    dPi/dt = curl[ (G' (|v|^2 + a^2 |curl v|^2)/g + M' |H|^2 - F) p ] - sigma B,    ' = d/dq.

The new term, M' |H|^2, says that a magnetic field pulls the pairs further into line, because that lets it relax.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import json
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import charge_torque as ct, free_light_runs as fr, full_aether as fa, gradual as gr, handover as ho, slow_light as sl
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.ring_trap import tangential
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E, sample_steps
from sim.williamson_fleming.torque_check import Heavy, ahead, back, growth

SOLVER = 1
OUT = fr.ROOT/"output"/"slow_pairs.json"
COLUMNS = ("t", "energy", "near", "onward", "rate", "peak")
NEAR = .45


class Slowed(Heavy):
    """Heavy, with a magnetic constant that rises as the pairs line up."""

    def __init__(self, *args, slow=1., **more):
        super().__init__(*args, **more)
        self.slow = slow

    def magnetic(self, q):
        """M and dM/dq, for numpy arrays or torch tensors."""
        m = self.slow
        if self.law == "share":
            return (1-q)**-m, m*(1-q)**(-m-1)
        if self.law == "barrier":
            S = (1+q)/(1-q)**2
            return S**m, m*S**(m-1)*(3+q)/(1-q)**3
        raise ValueError(self.law)

    def stiff(self, p):
        """F, G, M and dM/dq at the grid's corners."""
        q = self.q(p)
        if not float(q.max()) < 1:
            raise FloatingPointError("The pairs passed full alignment")
        F = fa.stiffness(q, self.law)
        return F, F**self.beta, *self.magnetic(q)

    def drive(self, B, M):
        """H = B/M"""
        return [x/y for x, y in zip(B, self.faces(M))]

    def momentum(self, B, G, M):
        return [b+x for b, x in zip(B, _yee_curl_E(*self.turning(_yee_curl_B(*self.drive(B, M), 1/self.h), G), 1/self.h))]

    def field(self, Pi, G, M, tolerance=1e-7):
        ratio = G/M
        symbol = self.k2*(1+float(ratio.min()+ratio.max())/2*(self.k2+self.a**2*self.k2**2)/self.g)
        symbol[0, 0, 0] = 1
        solve = lambda x: self.base._inverse(list(_yee_curl_E(*_yee_curl_B(*x, 1/self.h), 1/self.h)), symbol)
        B = self.B if self.B is not None else solve(Pi)
        for _ in range(500):
            change = solve([x-y for x, y in zip(Pi, self.momentum(B, G, M))])
            B = [b+x for b, x in zip(B, change)]
            size, last = (max(float(b.abs().max()) for b in y) for y in (B, change))
            if last <= tolerance*size:
                self.B = B
                return B
        raise RuntimeError(f"The field was not found: it still changed by {last/size:.0e}")

    def flux(self, H):
        """|H|^2 gathered at the corners, as the adjoint of faces()."""
        out = 0.
        for i, x in enumerate(H):
            j, k = [d for d in range(3) if d != i]
            t = x*x+back(x*x, j)
            out = out+(t+back(t, k))/4
        return out

    def rates(self, p, Pi):
        F, G, M, dM = self.stiff(p)
        B = self.field(Pi, G, M)
        H = self.drive(B, M)
        v = _yee_curl_B(*H, 1/self.h)
        q = self.q(p)
        pull = self.edges(F-self.beta*G*growth(q, self.law)*self.turning_energy(v)/self.g-dM*self.flux(H))
        push = _yee_curl_E(*(x*y for x, y in zip(pull, p)), 1/self.h)
        return v, [-x-(s*b if self.sigma else 0) for x, s, b in zip(push, self.sigma or push, B)]

    def advance(self, p, Pi, steps):
        """Plain Runge-Kutta steps, to check gpu_slow.py against."""
        return self.march(p, Pi, steps, self.dt)

    def solved(self):
        self.B = None
        _, G, M, _ = self.stiff(self.now[0])
        return self.field(self.now[1], G, M, 1e-9)

    def begin(self, p, B):
        _, G, M, _ = self.stiff(p)
        return self.momentum(B, G, M)

    def energy(self, p, Pi, B=None):
        if B is None:
            _, G, M, _ = self.stiff(p)
            B = self.field(Pi, G, M)
        self.B, self.v = B, _yee_curl_B(*self.drive(B, self.stiff(p)[2]), 1/self.h)
        density = self.density(p, B)
        return float(density.sum())*self.h**3, density, float(self.q(p).max())**.5

    def motion(self):
        return self.v

    def density(self, p, B, p0=None):
        """Energy at the corners. With the settled field p0, what the light adds to it."""
        F, G, M, _ = self.stiff(p)
        H = self.drive(B, M)
        out = M*self.flux(H)/2+G*self.turning_energy(_yee_curl_B(*H, 1/self.h))/(2*self.g)+fa.potential(self.q(p), self.law)
        if p0 is None:
            return out
        q0 = self.q(p0)
        off = [a-b for a, b in zip(p, p0)]
        cross = sum((a*b+back(a*b, i))/2 for i, (a, b) in enumerate(zip(off, p0)))
        return out-fa.potential(q0, self.law)-fa.stiffness(q0, self.law)*cross


def engine(sim):
    """What carries a Slowed on: the graphics card, or itself."""
    if not gpu_available("float64"):
        return sim
    from sim.williamson_fleming.gpu_slow import SlowGPU
    return SlowGPU(sim)


@dataclass(frozen=True)
class Slow:
    slow: float = 1.            # m
    crests: int = 4             # of the light, round the charge
    amplitude: float = .02      # the largest swing of a pair; 1 is full alignment
    align: float = .9
    beta: float = 1.
    law: str = "share"
    width: float = .12
    n: int = 64
    length: float = 2.
    periods: float = 100.
    every: float = .5
    step: float = .01
    launch: float | None = None     # the light of this m instead, where m itself holds none
    bare: bool = False          # the same light with no charge


@dataclass(frozen=True)
class Walk(gr.Relay):
    """The charge handed on step by step, as in gradual.py, carrying in-and-out light."""
    slow: float = 1.
    crests: int = 4
    launch: float | None = None
    bare: bool = False


@dataclass(frozen=True)
class Path:
    """Williamson's loop, with a charge spread along its path that slows light (double_loop.py has the loop)."""
    slow: float = 1.
    align: float = .9
    amplitude: float = .02
    wavelength: float = 3.
    turns: float = 6.
    beta: float = 1.
    law: str = "share"
    n: int = 128
    length: float = 3.2
    step: float = .01


class Kit(ho.Kit):
    solver = SOLVER

    def make(self, c):
        return Slowed(c.n, c.length, c.beta, dt=c.step, law=c.law, slow=c.slow)

    def start(self, sim, c):
        return through(sim, c)

    def engine(self, sim):
        return engine(sim)


def cases():
    # Weak to strong. Round a charge that lines pairs up by 90%, a swing of about .14 is as strong as this light can be.
    for m in (0., 1.):
        for amplitude in (.02, .05, .08, .11):
            yield f"still/{m:g}/{amplitude:g}", Slow(m, amplitude=amplitude)
    for crests in (2, 3, 5):
        yield f"crests/{crests}", Slow(1., crests)
    # Light that this charge should let go of: one crest, and the same light with no charge there.
    yield "crests/1", Slow(1., 1, launch=.7)
    yield "bare", Slow(1., bare=True)
    yield "fine", Slow(1., n=96)
    yield "finer", Slow(1., n=128)
    yield "faint", Slow(1., amplitude=.01, n=96)
    yield "wide", Slow(1., n=96, length=3.)
    # How long light of each strength keeps its shape, on two grids. Stronger light shakes itself apart sooner.
    for m in (0., 1.):
        for amplitude, periods in ((.05, 60), (.03, 150), (.02, 300), (.015, 400)):
            yield f"last/{m:g}/{amplitude:g}", Slow(m, amplitude=amplitude, n=96, periods=periods)
    for amplitude, periods in ((.05, 60), (.03, 150), (.02, 300)):
        yield f"last/1/{amplitude:g}/128", Slow(1., amplitude=amplitude, n=128, periods=periods)
    # The charge handed on in tiny steps, at 1% to 10% of c, with and without the slowing.
    wide = dict(n=96, length=3.)
    for d, hops in ((.001, 1000), (.002, 1000), (.004, 500), (.006, 400), (.01, 300)):
        for m in (0., 1.):
            yield f"glide/{m:g}/{d:g}", Walk(d, .1, hops, slow=m, after=10., **wide)
    # And in steps of a tenth of a wavelength.
    for m in (0., 1.):
        yield f"walk/{m:g}/2%", Walk(.1, 5., 20, slow=m, after=10., **wide)
    # Williamson's loop, slowed by its own charge
    for align in (.9, .95):
        for m in (0., 1., 2., 3.):
            yield f"loop/{m:g}/{align:g}", Path(m, align)


def through(sim, c):
    """In-and-out light round a settled charge: p of its two patterns, a quarter turn apart, its turns per T0, and B of the first."""
    p0, left = ct.settle(sim, c)
    f, half, r, shape = sl.light("through", c.law, c.beta, c.slow if c.launch is None else c.launch, c.align, c.crests, points=2*sl.POINTS, span=2*sl.SPAN)
    X, base, A = tangential(c.crests, c.crests), sim.base, [[], []]
    for i, pts in enumerate(((base.xv, base.xc, base.xc), (base.xc, base.xv, base.xc), (base.xc, base.xc, base.xv))):
        x = np.meshgrid(*pts, indexing="ij")
        part = X(*x)[i]*np.interp(np.sqrt(sum(y*y for y in x)), r, shape, left=0, right=0)
        for out, y in zip(A, (part.real, part.imag)):
            out.append(torch.from_numpy(y.copy()))
    P = [list(_yee_curl_B(*q, 1/sim.h)) for q in A]
    size = c.amplitude/math.sqrt(max(float((sim.q(P[0])+sim.q(P[1])).max()), 1e-300))
    A, P = ([[size*x for x in q] for q in y] for y in (A, P))
    # p = curl(A), so H = dA/dt, and B follows once M is known for the pairs with the light in place.
    H = [math.tau*f*x for x in A[1]]
    p = [a+b for a, b in zip(p0, P[0])]
    return p0, left, P, f, half, [x*y for x, y in zip(H, sim.faces(sim.stiff(p)[2]))]


def easiest(sim, v, M, rounds=400):
    """The H with curl H = v that costs the least energy M |H|^2/2. That is the one whose B = M H has no ends."""
    k2, m, h = sim.k2.clone(), sim.faces(M), sim.h
    k2[0, 0, 0] = 1
    H = list(sim.base._inverse(list(_yee_curl_E(*v, 1/h)), k2))
    rise = lambda s: [(s-back(s, i))/h for i in range(3)]
    ends = lambda B: sum((ahead(x, i)-x)/h for i, x in enumerate(B))
    ease = lambda s: torch.fft.irfftn(torch.fft.rfftn(s)/k2, s=s.shape)
    s, left = torch.zeros_like(M), ends([x*y for x, y in zip(m, H)])
    d = z = ease(left)
    size, enough = float((left*z).sum()), 1e-18*sum(float((x*y*y).sum()) for x, y in zip(m, H))
    for _ in range(rounds):         # conjugate gradients
        if size <= enough:
            break
        a = -ends([x*y for x, y in zip(m, rise(d))])
        t = size/float((d*a).sum())
        s, left = s+t*d, left-t*a
        z = ease(left)
        size, old = float((left*z).sum()), size
        d = z+size/old*d
    return [x+y for x, y in zip(H, rise(s))]


def looped(sim, c):
    """The settled field, the loop's two patterns a quarter turn apart, its turns per T0 and B.

    Light turns more slowly where it goes more slowly. The rate is the one that makes the energy of moving that of lining up."""
    from sim.williamson_fleming import double_loop as dl
    loop = dl.Loop(c.wavelength, c.amplitude, c.align, n=c.n, length=c.length, law=c.law)
    charge = dl.along_the_path(sim.base.edges(), loop)
    much = c.align/math.sqrt(float(sim.q(charge).max()))
    p0, _ = ct.relax(sim, [much*x for x in charge], c.align)
    k2 = sim.k2.clone()
    k2[0, 0, 0] = 1
    free = lambda v: list(_yee_curl_B(*sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2), 1/sim.h))
    P = [free(q) for q in dl.tube(sim.base.edges(), loop)]
    size = c.amplitude/math.sqrt(max(float(sim.q(q).max()) for q in P))
    P = [[size*x for x in q] for q in P]
    _, G, M, _ = sim.stiff(p0)
    zero = [torch.zeros_like(x) for x in p0]
    push = 1e-3
    lined = float(sim.density([a+push*b for a, b in zip(p0, P[0])], zero, p0).sum())/push**2
    H = easiest(sim, P[1], M)
    moving = float((M*sim.flux(H)/2+G*sim.turning_energy(P[1])/(2*sim.g)).sum())
    w = math.sqrt(lined/moving)
    return p0, P, w/math.tau, [w*x*y for x, y in zip(H, sim.faces(M))]


def follow(c: Path, log=True):
    """[turns, share near, largest |p|] as the loop goes round. A turn is the light's own."""
    from sim.williamson_fleming import double_loop as dl
    began = time.perf_counter()
    sim = Slowed(c.n, c.length, c.beta, dt=c.step, law=c.law, slow=c.slow)
    p0, P, f, B = looped(sim, c)
    p = [a+b for a, b in zip(p0, P[0])]
    run = engine(sim)
    run.load(p, sim.begin(p, B))
    near = torch.from_numpy(np.sqrt(sum(x*x for x in np.meshgrid(*(sim.base.xv,)*3, indexing="ij"))) < dl.NEAR*dl.radius(c.wavelength))
    marks, rows, done, first, failed = [round(k/4/f/c.step) for k in range(round(4*c.turns)+1)], [], 0, None, None
    for target in marks:
        try:
            run.go(target-done)
        except FloatingPointError:
            failed = target*c.step
            break
        done = target
        p, _ = run.state()
        density = sim.density(p, run.solved(), p0)
        first = first or float(density.sum())
        rows.append([target*c.step*f, float(density[near].sum())/first, math.sqrt(float(sim.q(p).max()))])
        if log:
            print("   ", *(f"{x:.4g}" for x in rows[-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
    return dict(config=asdict(c), solver=SOLVER, f=f, failed=failed, seconds=time.perf_counter()-began, rows=[[float(f"{z:.6g}") for z in r] for r in rows])


def simulate(c: Slow, log=True, watch=None):
    """`watch` is called at each sample as handover.simulate calls it."""
    began = time.perf_counter()
    sim = Slowed(c.n, c.length, c.beta, dt=c.step, law=c.law, slow=c.slow)
    p0, left, P, f, half, B = through(sim, c)
    w = math.tau*f
    p = [a+b for a, b in zip(p0, P[0])]
    run = engine(sim)
    run.load(p, sim.begin(p, B))
    x = np.meshgrid(*(sim.base.xv,)*3, indexing="ij")
    near = torch.from_numpy(sum(y*y for y in x) < NEAR**2)
    norm = [sum(float((x*x).sum()) for x in q) for q in P]
    dot = lambda a, q, k: sum(float((x*y).sum()) for x, y in zip(a, q))/k
    rows, failed, done, last = [], None, 0, 0.
    for target in sample_steps(c.periods, c.every, c.step):
        try:
            run.go(int(target-done))
        except FloatingPointError:
            failed = round(int(target)*c.step, 3)
            break
        done = target
        p, Pi = run.state()
        B = run.solved()
        _, _, M, _ = sim.stiff(p)
        density = sim.density(p, B, p0)
        off, moving = [a-b for a, b in zip(p, p0)], _yee_curl_B(*sim.drive(B, M), 1/sim.h)
        if watch:
            watch(int(target), 0, p0, off, moving, w)
        a, b = [dot(off, q, k) for q, k in zip(P, norm)], [dot(moving, q, k*w) for q, k in zip(P, norm)]
        # The part of the light that still has the pattern it was launched with, going the way it was sent, and how fast it turns
        now = complex(a[0]+b[1], a[1]-b[0])/2
        phase = math.atan2(now.imag, now.real)
        gap = (int(target)-(rows[-1][-1] if rows else 0))*c.step
        drift = (phase-last-w*gap+math.pi) % math.tau-math.pi if gap else 0.
        last = phase
        rows.append([target*c.step, float(density.sum())*sim.h**3, float(density[near].sum())*sim.h**3, abs(now),
                     f+drift/math.tau/gap if gap else f, math.sqrt(float(sim.q(p).max())), int(target)])
        if log and len(rows) % 10 == 1:
            print("   ", *(f"{float(z):.6g}" for z in rows[-1][:-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
    return dict(config=asdict(c), solver=SOLVER, f=f, half=half, settle=left, failed=failed, seconds=time.perf_counter()-began,
                rows=[[float(f"{z:.9g}") for z in r[:-1]] for r in rows])


def path(name):
    return fr.CACHE/f"slow_{name.replace('/', '_')}.json"


def finished(file, c):
    if not file.exists():
        return False
    r = json.loads(file.read_text(encoding="utf-8"))
    return r.get("solver") == SOLVER and r["config"] == asdict(c)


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
        fr.save(path(name), ho.simulate(c, moves=gr.moves(c), kit=Kit()) if isinstance(c, Walk) else follow(c) if isinstance(c, Path) else simulate(c))


if __name__ == "__main__":
    main()
