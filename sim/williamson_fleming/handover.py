"""Does held light go with its charge when the charge is handed on from place to place?

    python -m sim.williamson_fleming.handover [--reuse] [--only ...]

In Fleming's aether nothing slides along. A pair forms beside a charge, one half of it annihilates with the charge
and the other half is left as the charge, a little further on (Quantum jumps, sections 3 and 4). Here each such step
adds that pair's dipole to the field: it closes the charge where it was and opens it at the new spot, and touches
nothing else. The pairs never move. Fleming gives no rule for when a step comes or which way it goes, so both are
set by hand.

Two copies run side by side, one with light and one without. Their difference is the light.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass
import gc
import math
import time

import numpy as np
import torch

from sim.williamson_fleming import charge_torque as ct, free_light_runs as fr, full_aether as fa
from sim.williamson_fleming.gpu_backend import gpu_available
from sim.williamson_fleming.gpu_torque import HeavyGPU
from sim.williamson_fleming.solver_3d import _yee_curl_B, sample_steps
from sim.williamson_fleming.torque_check import SOLVER, Heavy, ahead, back, finished, recorded

OUT = fr.ROOT/"output"/"handover.json"
# charge: where it is. x: where the light is. kept: size of the held pattern round the charge, against the start.
COLUMNS = ("t", "charge", "x", "kept", "near", "energy", "momentum", "bare_energy", "bare_momentum", "peak")
NEAR = .45


@dataclass(frozen=True)
class Carry:
    speed: float
    jump: float = 0.            # length of one step. 0 takes the shortest: one every `tick` solver steps
    beta: float = 1.
    axis: int = 0               # 0 across the light's spin, 2 along it
    law: str = "share"
    amplitude: float = .02
    align: float = .9
    width: float = .12
    ramp: float = 10.           # time taken to get up to speed
    periods: float = 100.
    every: float = 1.
    n: int = 64
    length: float = 2.
    step: float = .01
    tick: int = 10              # solver steps from one handover to the next. Ten in each T0 is far above any wave's frequency
    part: str = "both"          # the light turns about axis 2. "x" or "y" keeps only the half that swings about that axis
    flip: bool = False          # the same light with its field reversed


def travelled(c, t):
    """How far the charge should have gone by time t, rising smoothly to c.speed over c.ramp."""
    s = min(t/c.ramp, 1.)
    return c.speed*(c.ramp*(s**3-s**4/2)+max(t-c.ramp, 0.))


def places(c, steps):
    """[(solver step, place)] for each time the charge is handed on.

    Handovers fall midway between multiples of c.tick, where the measuring is done, and straddle the smooth path."""
    out, at = [], 0.
    for i in range(c.tick//2, steps+1, c.tick):
        x = travelled(c, (i+c.tick/2)*c.step)
        if c.jump:
            x = c.jump*math.floor(x/c.jump+.5)
        if x > at:
            out.append((i, x))
            at = x
    return out


class Charge:
    """A charge that can be handed on along one axis. If `whole`, the pair that takes over arrives with the settled
    field of both its halves. If not, only with a line of dipoles between them, and the rest has to spread from there."""

    def __init__(self, p0, h, axis, whole=False):
        self.h, self.axis, self.n, self.settled = h, axis, p0[0].shape[axis], p0 if whole else None
        self.k = math.tau*torch.fft.rfftfreq(self.n, h, dtype=torch.float64)
        shape = [1, 1, 1]
        shape[axis] = len(self.k)
        self.k = self.k.reshape(shape)
        self.wave = torch.fft.rfft(self.divergence(p0), dim=axis)
        self.last = None, None

    def divergence(self, p):
        return sum(x-torch.roll(x, 1, i) for i, x in enumerate(p))/self.h

    def at(self, x):
        return torch.fft.irfft(self.wave*torch.exp(-1j*self.k*x), self.n, dim=self.axis)

    def dipole(self, a, b):
        """The field of the pair that takes the charge from a to b. It lies along the step, between the two places.

        The box also holds an equal opposite charge, spread evenly. It must go along, or a uniform field would build
        up across the box as the distance grows. That is what taking off the average does."""
        change = self.h*torch.cumsum(self.at(b)-self.at(a), self.axis)
        return change-change.mean()

    def change(self, a, b):
        """{axis: what p gains there} when the charge goes from a to b."""
        if (a, b) != self.last[0]:
            if self.settled:
                self.last = (a, b), {i: shifted(x, b, self.h, self.axis)-shifted(x, a, self.h, self.axis) for i, x in enumerate(self.settled)}
            else:
                self.last = (a, b), {self.axis: self.dipole(a, b)}
        return self.last[1]

    def step(self, p, a, b, share=1.):
        """p after a share of the charge has gone from a to b."""
        change = self.change(a, b)
        return [x+share*change[i] if i in change else x for i, x in enumerate(p)]


def momentum(p, Pi, axis, h):
    """The field's momentum, the integral of p x Pi."""
    j, k = (axis+1) % 3, (axis+2) % 3
    mid = lambda x: (x+ahead(x, axis))/2
    return float((mid(p[j])*Pi[k]-mid(p[k])*Pi[j]).sum())*h**3


def shifted(x, distance, h, axis):
    """x moved along an axis by any distance."""
    n = x.shape[axis]
    k = math.tau*torch.fft.rfftfreq(n, h, dtype=torch.float64)
    shape = [1, 1, 1]
    shape[axis] = len(k)
    return torch.fft.irfft(torch.fft.rfft(x, dim=axis)*torch.exp(-1j*k.reshape(shape)*distance), n, dim=axis)


class Kit:
    """What simulate() needs to know about the law. slow_pairs.py has another."""
    solver = SOLVER

    def make(self, c):
        return Heavy(c.n, c.length, c.beta, dt=c.step, law=c.law)

    def start(self, sim, c):
        """The settled field, how settled it is, the light's two patterns, its turns per T0, its half radius and its B."""
        return ct.start(sim, ct.Held(c.beta, n=c.n, law=c.law, align=c.align, width=c.width, amplitude=c.amplitude, step=c.step, length=c.length))

    def engine(self, sim):
        return HeavyGPU(sim) if gpu_available("float64") else sim

    def weigh(self, sims, states, here, axis):
        """More readings to add to each row, from both copies, once each has its B."""
        return []


def simulate(c, log=True, moves=None, judge=None, bring=None, watch=None, kit=Kit()):
    """`moves` gives {solver step: (from, to, share of the charge, where it now counts as being)}. Without it the
    charge goes all at once from each of places(c) to the next. `judge` is asked about the light at the end, given
    the solver, the settled field round the charge, the light and how fast the light is changing. `bring` lets each
    new pair bring light of its own: given the solver, the light's two patterns and its angular rate, it returns what
    to call after each move, with (solver step, from, to, share, both states before it, lit state after), for the lit state.
    `watch` is called at each sample with (solver step, cells the box has gone, the charge's own field, the light, how
    fast the light is changing, its angular rate)."""
    began = time.perf_counter()
    sims = [kit.make(c) for _ in range(2)]
    sim = sims[0]
    p0, left, P, f, half, B = kit.start(sim, c)
    w, h = math.tau*f, sim.h
    engines = [kit.engine(s) for s in sims]
    charge = Charge(p0, h, c.axis, getattr(c, "whole", False))
    if c.part != "both":        # a half swings to and fro, so it starts at full tilt and at rest
        P = [P["xy".index(c.part)]]*2
        B = [torch.zeros_like(x) for x in B]
    if c.flip:
        P, B = [[-x for x in q] for q in P], [-x for x in B]
    p = [a+b for a, b in zip(p0, P[0])]
    engines[0].load(p, sim.begin(p, B))
    engines[1].load(p0, [torch.zeros_like(x) for x in p0])
    engines[0].follow(engines[1])       # so the copy without light always goes first
    along = [torch.from_numpy(e[c.axis]) for e in (np.meshgrid(*e, indexing="ij") for e in sim.base.edges())]
    points = [np.meshgrid(*e, indexing="ij") for e in sim.base.edges()]
    norm = [sum(float((a*a).sum()) for a in q) for q in P]
    zero = [torch.zeros_like(x) for x in p0]
    for s in sims:
        s.B = zero
    rest = sims[1].energy(p0, zero)[0]
    steps = sample_steps(c.periods, c.every, c.step)
    if moves is None:
        moves, last = {}, 0.
        for i, x in places(c, int(steps[-1])):
            moves[i] = last, x, 1., x
            last = x
    newborn = bring(sim, P, w) if bring else None
    rows, failed, broke, done, at, gone, first, top = [], None, None, 0, 0., 0, None, 0.
    marks = sorted({int(x) for x in steps} | set(moves))
    sampled = {int(x) for x in steps}
    for target in marks:
        try:
            if target > done:
                for e, broke in zip(reversed(engines), ("without light", "with light")):
                    e.go(target-done)
            if target in moves:
                a, b, share, at = moves[target]
                broke = "handing on"
                before = [e.state() for e in engines] if newborn else None
                full = [e.hand(charge.change(a-gone*h, b-gone*h), share) for e in engines]
                if newborn:
                    lit = newborn(target, a-gone*h, b-gone*h, share, before, engines[0].state())
                    engines[0].load(*lit, fresh=False)
                    full[0] = float(sim.q(lit[0]).max())
                if not max(full) < 1:
                    raise FloatingPointError("The step needs more than full alignment")
                top = max(top, math.sqrt(full[1]))
        except FloatingPointError:
            failed = round(target*c.step, 3)
            break
        done = target
        if target not in sampled:
            continue
        states = [e.state() for e in engines]
        (total, _, _), (bare, _, _) = (s.energy(*x, e.solved()) for s, x, e in zip(sims, states, engines))
        push = [momentum(q, Pi, c.axis, h) for q, Pi in states]
        light = [a-b for a, b in zip(states[0][0], states[1][0])]
        moving = [a-b for a, b in zip(*(s.motion() for s in sims))]
        d = [a*a+(b/w)**2 for a, b in zip(light, moving)]
        size = sum(float(y.sum()) for y in d)
        # Weigh place by the square of the density, so thin light thrown off counts for little.
        x = sum(float((y*y*z).sum()) for y, z in zip(d, along))/sum(float((y*y).sum()) for y in d)
        here = at-gone*h
        close = sum(float(y[torch.from_numpy(sum((z-here*(i == c.axis))**2 for i, z in enumerate(e)) < NEAR**2)].sum())
                    for y, e in zip(d, points))
        Q = [[shifted(y, here, h, c.axis) for y in q] for q in P]
        dot = lambda a, q, k: sum(float((u*v).sum()) for u, v in zip(a, q))/k
        a, b = [dot(light, q, k) for q, k in zip(Q, norm)], [dot(moving, q, k*w) for q, k in zip(Q, norm)]
        first = first or size
        last = here, light, moving
        if watch:
            watch(target, gone, states[1][0], light, moving, w)
        rows.append([target*c.step, at, x+gone*h, math.sqrt((a[0]**2+a[1]**2+b[0]**2+b[1]**2)/2), close/first,
                     total-rest, push[0], bare-rest, push[1], float(torch.sqrt(sum(back(y*y, i) for i, y in enumerate(light))).max()),
                     *kit.weigh(sims, states, here, c.axis)])
        if log:
            print("   ", *(f"{float(z):.5g}" for z in rows[-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
        cells = round(at/h)-gone
        if cells:               # the box follows the charge
            for e in engines:
                e.roll(cells, c.axis)
            gone += cells
    extra = {}
    if judge:
        extra = dict(held=None)
        if failed is None:      # it can be 0, and then there is no light to ask about
            here, *light = last
            engines = e = None      # their room on the graphics card is needed
            gc.collect()
            extra = judge(sim, [shifted(y, here, h, c.axis) for y in p0], *light)
    return dict(config=asdict(c), solver=kit.solver, f=f, half=half, settle=left, rest=rest, failed=failed, broke=None if failed is None else broke, top=top, **extra,
                seconds=time.perf_counter()-began, rows=[[float(f"{z:.9g}") for z in r] for r in rows])


def limit(beta, law="share", align=.9, width=.12, a=.06, shortest=60.):
    """The speed at which some wave in open space can first keep step with the light and carry it off.

    Light held at angular rate w by a charge moving at u matches a wave k once w = W(k) + u k. Waves shorter than
    `shortest` are left out: the light holds next to none of them."""
    f, _, trapped, _, _ = fa.heavier_shape(beta, law, align, width, a)
    if not trapped:
        return 0.
    k = np.linspace(.01, shortest, 60001)
    wave = fa.W0*k/np.sqrt(fa.W0**2+k*k+(a*k*k)**2)
    return float(((math.tau*f-wave)/k).min())


def largest_step(align, width=.12, law="share", beta=1., n=64, length=2.):
    """The longest single step from rest that leaves every pair short of full alignment."""
    sim = Heavy(n, length, beta, law=law)
    p0, _ = ct.settle(sim, ct.Held(beta, n=n, law=law, align=align, width=width, length=length))
    charge = Charge(p0, sim.h, 0)
    low, high = 0., .4*length
    while high-low > 1e-4:
        middle = (low+high)/2
        if float(sim.q(charge.step(p0, 0., middle)).max()) < 1:
            low = middle
        else:
            high = middle
    return low


def trade():
    """(law, alignment, top speed, longest step) for the default charge size, weak to strong."""
    return [(law, a, round(limit(1., law, a), 5), round(largest_step(a, law=law), 4))
            for law in ("share", "barrier") for a in (.3, .5, .6, .7, .8, .9, .95)]


def cases():
    """All start at rest and speed up over 10 T0, unless they are named slow."""
    for u in (.005, .01, .02, .03, .04, .06):
        yield f"glide/{u:g}", Carry(u)
    for d in (.005, .01, .02, .03):
        yield f"jump/{d:g}", Carry(.01, jump=d)
    # A weaker charge under the stiffest law has about the same limit but can be handed on in longer steps.
    weaker = dict(align=.6, law="barrier")
    yield "hop/0", Carry(.01, **weaker)
    for d in (.005, .01, .02, .03, .04):
        yield f"hop/{d:g}", Carry(.01, jump=d, **weaker)
    for u in (.02, .03, .035, .04):
        yield f"slow/{u:g}", Carry(u, ramp=40., periods=140., every=2.)
    yield "check/fine", Carry(.02, n=96)
    yield "check/fine4", Carry(.04, n=96)
    yield "check/step", Carry(.02, step=.005)
    yield "check/wide", Carry(.03, n=80, length=2.5)
    yield "check/along", Carry(.02, axis=2)
    yield "check/along4", Carry(.04, axis=2)
    # Other laws put the limit elsewhere: about 0.096 c and 0.171 c.
    for u in (.03, .06, .09, .12):
        yield f"plain/{u:g}", Carry(u, beta=0.)
    for u in (.1, .15, .2):
        yield f"stiff/{u:g}", Carry(u, law="barrier", tick=2)
    # Nothing is sent out along the axis its source swings about, so motion along x should shake off only one half.
    for u in (.03, .04):
        for part in "xy":
            yield f"half/{u:g}{part}", Carry(u, part=part)
    # The light's own momentum. Averaging over light and reversed light removes all that is odd in its field.
    for u in (.01, .02):
        for flip in (False, True):
            yield f"mass/{u:g}{'-' if flip else '+'}", Carry(u, amplitude=.1, ramp=40., periods=140., tick=4, flip=flip)


def path(name):
    return fr.CACHE/f"handover_{name.replace('/', '_')}.json"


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
        r = simulate(c, log=False)
        fr.save(path(name), r)
        z = r["rows"][-1]
        print(f"{name:14s} charge at {z[1]:.3f}  light at {z[2]:.3f}  pattern {z[3]/r['rows'][0][3]:.3f}  near {z[4]:.3f}  "
              f"broke {r['failed']}  {r['seconds']:.0f}s", flush=True)
    if not args.only:
        runs = {}
        for name, c in cases():
            r = recorded(path(name), c)
            if r is None:
                raise SystemExit(f"{name} has no finished run with these settings, so nothing was packed")
            handovers = len(places(c, round((r["failed"] or c.periods)/c.step)))
            runs[name] = dict(r, handovers=handovers, limit=limit(c.beta, c.law, c.align, c.width))
        fr.save(OUT, dict(columns=COLUMNS, trade=trade(), runs=runs))


if __name__ == "__main__":
    main()
