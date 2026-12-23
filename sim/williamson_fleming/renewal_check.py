"""Are permanent pairs a fair stand-in for pairs that vanish and are replaced?

    python -m sim.williamson_fleming.renewal_check [--reuse] [--workers 2]

Fleming: when a rotating zepton dies "a new one takes its place in the empty spot conserving angular
momentum by continuing the rotation" (The Zero-Point Universe, ch. 6). If that is exact, renewal changes
nothing and permanent pairs are the same model. Here the handover is made imperfect in three ways:

  spot        the new pair keeps a fraction `keep` of the rotation of the one it replaces
  neighbours  the new pair takes the average rotation of the pairs within about `reach`
  jitter      the new pair keeps all of it on average, with a random error `error` (share of the local spin)

Every grid cell holds `pairs` pairs that die at random with mean life `life`. Their alignment is always
passed on: with s = 0 it is the field itself, so the equations leave no freedom to lose it.
Losing rotation dv in a cell sends the shock  M dB = curl(dv)  through the medium.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import asdict, dataclass
import json
import math

import numpy as np
import torch

from sim.williamson_fleming import full_aether as fa
from sim.williamson_fleming.full_aether_runs import CACHE, ROOT
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E

OUT = ROOT/"output"/"renewal_check.json"
# hbar/(4 m c^2) for an electron-positron pair against 1/(3.93e19 per second), the electron's turn in Fleming.
LIVES_PER_TURN = 79.
SHORT = 1/(LIVES_PER_TURN*fa.mode().f)      # that ratio applied to the trapped light, in T0

TIME = 38.      # about 100 turns of the trapped light
EVERY = 4       # solver steps between batches of renewal


@dataclass(frozen=True)
class Renewal:
    life: float
    rule: str = "spot"
    keep: float = 0.
    reach: float = .03
    error: float = 0.
    pairs: int = 8
    seed: int = 1


class Renewed(fa.Aether):
    def __init__(self, run, renewal):
        super().__init__(run)
        self.since = 0
        self.renewal, self.gen = renewal, torch.Generator().manual_seed(renewal.seed)
        self.near = torch.exp(-self.k2*renewal.reach**2/2)

    def renew(self, dt):
        q, n = self.renewal, self.run.n
        deaths = torch.poisson(torch.full((q.pairs, n, n, n), dt/q.life, dtype=torch.float64), generator=self.gen)
        v = self.velocity()
        if q.rule == "spot":
            lost = 1-(q.keep**deaths).mean(0)
            dv = [-lost*x for x in v]
        elif q.rule == "neighbours":
            lost = (deaths > 0).to(torch.float64).mean(0)
            smooth = self._inverse(v, self.near**-max(1., dt/q.life))   # several generations in one go
            dv = [lost*(a-x) for a, x in zip(smooth, v)]
        else:
            size = q.error*torch.sqrt(sum(x*x for x in v)/3)*torch.sqrt(deaths.sum(0))/q.pairs
            dv = [size*torch.randn(size.shape, generator=self.gen, dtype=torch.float64) for _ in v]
        shock = self._inverse(list(_yee_curl_E(*dv, 1/self.h)), self.M)
        self.B = [b+x for b, x in zip(self.B, shock)]

    def advance(self, steps):
        while steps:
            n = min(steps, EVERY-self.since)
            super().advance(n)
            steps, self.since = steps-n, self.since+n
            if self.since == EVERY:
                self.renew(EVERY*self.dt)
                self.since = 0


def predicted(renewal, a=.06):
    """Energy loss per T0 for weak light, from the share of its energy that is pair rotation."""
    m = fa.mode(a=a)
    r, h = m.r, m.r[1]-m.r[0]
    A = np.diag(2/h**2+2/r**2)-np.diag(np.ones(len(r)-1), 1)/h**2-np.diag(np.ones(len(r)-1), -1)/h**2
    e, Q = np.linalg.eigh(A)
    c = (Q.T@(r*m.p))**2
    lost = {"spot": 1-renewal.keep, "neighbours": 1-np.exp(-e*renewal.reach**2/2), "jitter": 0.}[renewal.rule]
    return float((lost*c).sum()/((1+fa.W0**2/e+a*a*e)*c).sum()/renewal.life)


def cases():
    base = dict(n=48, periods=TIME)
    yield "exact", fa.Run(**base), Renewal(SHORT, keep=1.)
    for life in (1000., 100., 10., 1.):
        yield f"still/{life:g}", fa.Run(**base), Renewal(life)
    yield "still/100fine", fa.Run(n=64, periods=TIME), Renewal(100.)
    yield "still/100one", fa.Run(**base), Renewal(100., pairs=1)
    for keep in (.99, .999, .9999, .99999):
        yield f"keep/{keep}", fa.Run(**base), Renewal(SHORT, keep=keep)
    yield "keep/0.9999fine", fa.Run(n=64, periods=TIME), Renewal(SHORT, keep=.9999)
    for reach in (.003, .01, .03):
        yield f"near/{reach}", fa.Run(**base), Renewal(SHORT, "neighbours", reach=reach)
    yield "near/slow", fa.Run(**base), Renewal(10., "neighbours", reach=.03)
    for error in (.01, .1):
        yield f"jitter/{error}", fa.Run(**base), Renewal(SHORT, "jitter", error=error)
    yield "jitter/0.1one", fa.Run(**base), Renewal(SHORT, "jitter", error=.1, pairs=1)


def config(run, renewal):
    return json.loads(json.dumps(dict(run=asdict(run), renewal=asdict(renewal))))


def path(name):
    return CACHE/f"renew_{name.replace('/', '_')}.json"


def work(name, run, renewal, threads):
    torch.set_num_threads(threads)
    r = fa.simulate(run, lambda q: Renewed(q, renewal))
    r["config"], r["predicted"] = config(run, renewal), predicted(renewal)
    path(name).write_text(json.dumps(r, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    CACHE.mkdir(parents=True, exist_ok=True)
    jobs = [c for c in cases() if not (args.reuse and path(c[0]).exists() and
            json.loads(path(c[0]).read_text(encoding="utf-8"))["config"] == config(*c[1:]))]
    threads = max(1, (torch.get_num_threads()-1)//args.workers)
    with ProcessPoolExecutor(args.workers) as pool:
        waiting = {pool.submit(work, *job, threads): job[0] for job in jobs}
        for done in as_completed(waiting):
            r = done.result()
            a, z = r["rows"][0], r["rows"][-1]
            print(f"{waiting[done]:18s} energy {z[1]/a[1]:.4f} predicted {math.exp(-r['predicted']*z[0]):.4f} "
                  f"wave {z[3]:.4f} {r['seconds']:.0f}s failed {r['failed']}", flush=True)
    runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name, *_ in cases()}
    OUT.write_text(json.dumps(dict(columns=fa.COLUMNS, short=SHORT, runs=runs), separators=(",", ":"),
                              allow_nan=False)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
