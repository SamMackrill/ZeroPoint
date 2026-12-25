"""What if the pair that takes over from a charge brings light of its own?

    python -m sim.williamson_fleming.own_light [--reuse] [--only ...]

In gradual.py the charge is handed on over a long step but its light is left behind. Fleming's new electron is a
different one, and it "must have the same energy and momentum" as the old, "or the excess energy must be emitted in
some other way" (Quantum jumps, p. 2). So here the pair's electron arrives already holding light. Its positron is taken
to be an electron with every field reversed, so it brings the opposite light and cancels what the old electron held.
That the pair brings light, and that a positron is such a mirror image, are this lab's additions.

The new light may be out of step with the old. Then the positron doesn't cancel the old light, and what is left over has
nothing to hold it.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math

import numpy as np
import torch

from sim.williamson_fleming import free_light_runs as fr, full_aether as fa, gradual as gr, handover as ho
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E


OUT = fr.ROOT/"output"/"own_light.json"


@dataclass(frozen=True)
class Birth(gr.Relay):
    n: int = 96
    length: float = 3.
    late: float = 0.            # how far the new light is out of step with the old, in turns
    seed: int = 0               # not 0: out of step by a random amount at each step instead
    before: float = 1.          # time before the first step
    rest: float = 0.            # time between one step and the next
    whole: bool = False         # the pair arrives with its whole settled field, not just a line between its halves
    mirror: bool = True         # the positron brings the opposite light, which cancels the old
    follow: bool = False        # each instalment falls in with the light already at its place, as that light slows. Only for late = 0

    @property
    def periods(self):
        return self.before+self.hops*(self.fade+self.rest)-self.rest+self.after


def moves(c):
    """As in gradual.py, with a wait before the first step and rests between them."""
    if c.follow and (c.late or c.seed):
        raise ValueError("New light cannot both fall in with the light that is there and be out of step with it")
    if c.part != "both":
        raise ValueError("New light is made of both of the held light's patterns, so it cannot match a half")
    whole, rest, before = (round(x/c.step) for x in (c.fade, c.rest, c.before))
    return {before+i+i//whole*rest: m for i, m in gr.moves(c).items()}


def lateness(c):
    return np.random.default_rng(c.seed).random(c.hops) if c.seed else np.full(c.hops, c.late)


class Newborn:
    """Adds the new pair's light in the same instalments as its charge, turning at the rate of settled light."""

    def __init__(self, c, sim, P, w):
        self.c, self.sim, self.P, self.w = c, sim, P, w
        k2 = sim.k2.clone()
        k2[0, 0, 0] = 1
        # curl B is how fast the pairs line up. Light at phase s is P[0] cos s + P[1] sin s.
        self.B = [list(sim.base._inverse(list(_yee_curl_E(*q, 1/sim.h)), k2)) for q in P]
        self.late, self.hop, self.seen, self.phase, self.places = lateness(c), None, 0, [0., 0.], None

    def stiff(self, p):
        return fa.stiffness(self.sim.q(p), self.sim.law)**self.sim.beta

    def at(self, x):
        """The two patterns, and the B that goes with each, for light held at x."""
        return [[ho.shifted(y, x, self.sim.h, self.c.axis) for y in q] for q in (*self.P, *self.B)]

    def find(self, places, states):
        """Phase of the light at each place."""
        speeds = []
        for p, Pi in states:
            self.sim.B = None
            speeds.append(_yee_curl_B(*self.sim.field(Pi, self.stiff(p)), 1/self.sim.h))
        self.sim.B = None
        light, moving = ([a-b for a, b in zip(*q)] for q in ((s[0] for s in states), speeds))
        dot = lambda u, v: sum(float((a*b).sum()) for a, b in zip(u, v))/sum(float((b*b).sum()) for b in v)
        return [math.atan2(dot(light, q[1])-dot(moving, q[0])/self.w, dot(light, q[0])+dot(moving, q[1])/self.w) for q in places]

    def __call__(self, i, a, b, share, before, after):
        c, (p, Pi) = self.c, after
        hop = (i-round(c.before/c.step))//(round(c.fade/c.step)+round(c.rest/c.step))
        if self.places is None or self.places[0] != (a, b):
            self.places = (a, b), [self.at(a), self.at(b)]
        if hop != self.hop:
            old, = self.find(self.places[1][:1], before)
            self.hop, self.seen, self.phase = hop, i, [old+math.tau*self.late[hop]]*2
        elif c.follow and i-self.seen >= .1/c.step:
            old, new = self.find(self.places[1], before)
            self.seen, self.phase = i, [old+math.tau*self.late[hop], new]
        for (*P, B0, B1), phase, sign in zip(self.places[1], self.phase, (-1 if c.mirror else 0, 1)):
            s = phase+self.w*(i-self.seen)*c.step
            x, y = sign*share*math.cos(s), sign*share*math.sin(s)
            p = [u+x*v+y*z for u, v, z in zip(p, *P)]
            # The old light goes with the resistance it had until now, the new comes with what its place has from now on.
            stiff = self.stiff(before[0][0] if sign < 1 else p)
            Pi = [u+v for u, v in zip(Pi, self.sim.momentum([self.w*(x*z-y*v) for v, z in zip(B0, B1)], stiff))]
        return p, Pi


def simulate(c, log=False):
    return ho.simulate(c, log=log, moves=moves(c), judge=gr.held, bring=lambda *q: Newborn(c, *q))


def cases():
    # A step of one wavelength, with new light that turns at the settled rate or falls in with what is there.
    for fade in (1., 1.5, 2., 3., 5.):
        yield f"steady/{fade:g}", Birth(1., fade)
    for fade in (1.5, 2., 3., 5., 10.):
        yield f"follow/{fade:g}", Birth(1., fade, follow=True)
    for d in (.3, .5):
        yield f"short/{d:g}", Birth(d, 2., follow=True)
    yield "old/2", Birth(1., 2., mirror=False, follow=True)
    yield "late/2", Birth(1., 2., late=.5)
    # A pair that arrives all at once with its whole field, out of step by more and more.
    for late in (0., .0625, .125, .25, .5, .75):
        yield f"whole/{late:g}", Birth(1., .01, whole=True, late=late)
    # Four steps in a row, averaging 20% of c. The box wraps round, so it has to be longer than the walk, or the charge
    # comes back to the light it left at the start.
    wide = dict(hops=4, n=160, length=5.)
    yield "walk/2", Birth(1., 2., rest=3., follow=True, **wide)
    yield "walk/random", Birth(1., .01, rest=4.99, whole=True, seed=1, **wide)
    for fade in (2., 5.):
        yield f"stiff/{fade:g}", Birth(1., fade, law="barrier", follow=True)
    yield "check/fine", Birth(1., 2., n=128, follow=True)
    yield "check/wide", Birth(1., 2., n=128, length=4., follow=True)
    yield "check/step", Birth(1., 2., step=.005, follow=True)
    yield "check/along", Birth(1., 2., axis=2, follow=True)


def path(name):
    return fr.CACHE/f"own_{name.replace('/', '_')}.json"


def check(data):
    """Stop if packed results lack anything the lab shows, or were made with other settings."""
    gr.check_runs(data, cases())


def main():
    args = gr.arguments(__doc__)
    gr.record(cases(), path, simulate, args)
    if not args.only:
        gr.pack(OUT, dict(columns=ho.COLUMNS, runs=gr.collect(cases(), path)), check)


if __name__ == "__main__":
    main()
