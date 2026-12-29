"""Can a ring of pairs go on turning? The ring of our study of knots, set turning about the upright.

In 1997 John Williamson and Martin van der Mark drew the electron as light that goes round and round. Its spin is that of the light. An electron keeps its spin for ever, so nothing may carry it away.
In our study of knots, a ring that turns gives off waves, and loses most of its spin within ten units of time. There the pairs far away are free to turn, however slowly.
Now suppose that all pairs would rather point up, as a compass needle does in a field. We call how strongly they do the `hold`. Then a pair that is pushed aside swings back and forth at a rate of its own, and the hold is just that rate. Waves with a slower rate than that can't get away. It is why light stays trapped in our first studies too.

    energy = that of the knots + 2 hold² (1 - how much the pair points up), summed over space

    python -m sim.williamson_fleming.keep       all of it, then packed for the lab
"""
from __future__ import annotations

import json
import math

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr, knots
from sim.williamson_fleming.atom import tidy
from sim.williamson_fleming.hedgehog import cross
from sim.williamson_fleming.knots import HBAR, KINDS, NEAR, TIP, UNIT, WAY, cut, dot, steep

OUT = knots.OUT.with_name("keep.json")
# How strongly pairs are held, the grid and the box for it, and the spins that we give a ring at rest. The last of them is more than it can keep.
REST = {.4: dict(h=.25, wide=14., spins=(0, .1, .2, .3, .35, .4)), .8: dict(h=.2, wide=11., spins=(0, .2, .4, .5, .6, .65))}
SPUN = dict(wide=27., h=.3, near=4., time=22, runs=[[0., .3], [0., .5], [0., .8], [.4, .3], [.4, .5], [.4, .8]])   # hold, and how fast we set the pairs turning
LONG = dict(hold=.4, spin=.3, wide=14., h=.3, slid=.3, time=100)
DOUBLE = dict(hold=.4, spin=.4, wide=13., h=.2, slid=TIP, time=80)


def solve(m, f):
    """x, if the matrix with these six numbers for each place, and the same ones across, takes it to f"""
    a, b, c, d, e, q = m
    A, B, C, D, E, F = d*q-e*e, c*e-b*q, b*e-c*d, a*q-c*c, b*c-a*e, a*d-b*b
    return np.stack([A*f[0]+B*f[1]+C*f[2], B*f[0]+D*f[1]+E*f[2], C*f[0]+E*f[1]+F*f[2]])/(a*A+b*B+c*C)


class Held(knots.Pairs):
    """Pairs that would rather point up. While `spins` isn't None, they settle as they would in a world that turns with the ring, so that at the end the whole has just that spin."""
    def __init__(self, wide, h, hold):
        super().__init__(wide, h)
        self.hold, self.spins, self.rate = hold, None, 0.

    def heft(self):
        """The spin of the whole if all pairs turn once in 2π units of time, over 2"""
        z = self.p[2]
        return float((1-z*z+sum(d*d for d in steep(z, self.h))).sum())*self.h**3/UNIT

    def push(self):
        near, sky, g = super().push()
        z, up = self.p[2], np.full(self.p.shape[1:], 2*self.hold**2, np.float32)
        sky += 2*self.hold**2*float((1-z).sum())*self.h**3/UNIT
        if self.spins:
            heft = self.heft()
            self.rate = self.spins/2/heft
            sky += self.spins*self.rate/2
            up -= 2*self.rate**2*(z+sum(steep(d, self.h)[a] for a, d in enumerate(steep(z, self.h))))
        f = -up*z*self.p
        f[2] += up
        for a in range(3):
            f[cut(a, 0)] = f[cut(a, -1)] = 0
        return near, sky, g+f

    def rest(self, spin, steps=300):
        """Let it settle with this much spin, and set it turning"""
        self.spins, self.rate = spin, 0.
        track = self.settle(steps)
        self.spins = None
        self.turned(self.rate)
        return track

    def links(self):
        """For each two neighbours, how the way of pointing turns from the one to the other. In `knots` we take it from the two neighbours on either side of a pair. That is less good where pairs change fast."""
        for a in range(3):
            lo, hi = cut(a, slice(None, -1)), cut(a, slice(1, None))
            yield lo, hi, cross(self.p[hi], self.p[lo])/self.h

    def drive(self):
        p, v, h = self.p, self.v, self.h
        f, m = self.push()[2]/2, np.zeros((6, *p.shape[1:]), np.float32)
        m[0] = m[3] = m[5] = 1
        for lo, hi, u in self.links():
            p0, p1, v0, v1 = p[lo], p[hi], v[lo], v[hi]
            a, b, w = dot(v0, u), dot(v1, u), (cross(v1, p0)+cross(p1, v0))/h
            both = a*v0+b*v1
            f[lo] += (cross(both, p1)/h-w*a-u*dot(w, v0))/2
            f[hi] += (cross(p0, both)/h-w*b-u*dot(w, v1))/2
            for k, (i, j) in enumerate(((0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2))):
                q = u[i]*u[j]/2
                m[k][lo[1:]] += q
                m[k][hi[1:]] += q
        out = solve(m, f-dot(f, p)*p)-dot(v, v)*p
        for a in range(3):
            out[cut(a, 0)] = out[cut(a, -1)] = 0
        return out.astype(np.float32)

    def moving(self):
        return float(dot(self.v, self.v).sum()+sum((dot(self.v[lo], u)**2+dot(self.v[hi], u)**2).sum()/2 for lo, hi, u in self.links()))*self.h**3/UNIT

    def spin(self, within=math.inf):
        v, w = self.v, np.stack([-self.p[1], self.p[0], 0*self.p[0]])
        t = dot(v, w)
        for lo, hi, u in self.links():
            t[lo[1:]] += dot(v[lo], u)*dot(w[lo], u)/2
            t[hi[1:]] += dot(v[hi], u)*dot(w[hi], u)/2
        return 2*float((t*(dot(self.x, self.x) < within**2)).sum())*self.h**3/UNIT

    def facing(self):
        """By which angle the ring has turned: the mean over the pairs in the middle"""
        x, p, near = self.x, self.p, dot(self.x, self.x) < 6
        return math.atan2(float((p[1]*x[0]-p[0]*x[1])[near].sum()), float((p[0]*x[0]+p[1]*x[1])[near].sum()))


def radius(s):
    """How far from the middle the pairs point straight down, on average"""
    q = knots.loops(s, knots.toward(math.radians(178), .7))
    middle = (np.array(s.p.shape[1:3])-1)/2
    return float(np.mean([np.hypot(*(v[:, :2]-middle).T).mean() for v in q]))*s.h


def rest(hold):
    """Rings that turn steadily, with more and more spin"""
    how, out = REST[hold], []
    s = Held(how["wide"], how["h"], hold).ring(**KINDS["one"])
    for spin in how["spins"]:
        track = s.rest(spin, 400 if not out else 250)
        out.append(dict(spin=spin, energy=track[-1], still=abs(track[-1]-track[-50]), rate=s.rate, heft=s.heft(), radius=radius(s), charges=s.charges()))
    return out


def watched(s, time, every=1, two=False):
    """What becomes of it: the spin near it, by which angle it has turned, and all the energy that there is. If it has two rings, also how far they are apart, until they are one."""
    out = {k: [] for k in ("spin", "turned", "energy", "apart")}
    s.time, last, angle = 0., s.facing(), 0.
    for t in range(time+1):
        while s.time < t-1e-6:
            s.swing()
        now = s.facing()
        angle += (now-last+math.pi) % (2*math.pi)-math.pi
        last = now
        gap = knots.apart(s) if two else 0
        if gap is None:
            break
        if t % every == 0:
            for k, v in zip(out, (s.spin(NEAR), angle, s.energy()+s.moving(), gap)):
                out[k].append(v)
    return {**out, "all": s.spin(), "rounds": knots.turns(s), "linked": s.linked(), "charges": s.charges(), "fell": t if gap is None else 0}


def spun(hold, rate):
    """A ring at rest, and then the pairs near it are set turning. No wave comes back from the edges of the box in this time."""
    s = Held(SPUN["wide"], SPUN["h"], hold).ring(**KINDS["one"])
    s.rest(0, 300)
    s.turned(rate, SPUN["near"])
    return watched(s, SPUN["time"])


def kept(name, hold, spin, wide, h, slid, time):
    """A ring or the double loop that turns steadily, and gets a push"""
    s = Held(wide, h, hold).ring(**KINDS[name])
    s.rest(spin, 400)
    first = dict(before=s.spin(NEAR), rate=s.rate, had=s.energy()+s.moving())
    s.slide(slid, WAY).turned(s.rate)
    out = {**first, **watched(s, time, 2, name == "double")}
    if out["fell"]:
        # We stop it there and let it settle. Is it a ring with two twists?
        s.settle(700)
        two = Held(wide, h, hold).ring(**KINDS["two"])
        out |= dict(end=s.energy(), became=knots.turns(s), two=two.settle(500)[-1])
    return out


def jobs():
    return [("spun/%s/%s" % (h, r), spun, (h, r)) for h, r in SPUN["runs"]]+[("rest/%s" % h, rest, (h,)) for h in REST]+[("long", kept, ("one", *LONG.values())), ("double", kept, ("double", *DOUBLE.values()))]


def world():
    return dict(rest={str(k): v for k, v in REST.items()}, spun=SPUN, long=LONG, double=DOUBLE, near=NEAR, hbar=HBAR)


def build(workers=3):
    from concurrent.futures import ProcessPoolExecutor
    out = {}
    with ProcessPoolExecutor(workers) as pool:
        for name, got in pool.map(knots.run, jobs()):
            print(name, json.dumps(tidy(got))[:300], flush=True)
            at, _, key = name.partition("/")
            if key:
                out.setdefault(at, {})[key] = got
            else:
                out[at] = got
    return tidy(out)


def most(rows, hold):
    """The spin at which the ring turns just as fast as a pair swings by itself"""
    for a, b in zip(rows, rows[1:]):
        if a["rate"] < hold <= b["rate"]:
            return a["spin"]+(b["spin"]-a["spin"])*(hold-a["rate"])/(b["rate"]-a["rate"])
    raise ValueError("The results for rings that turn are damaged: none turns as fast as a pair swings")


def main():
    data = json.loads(json.dumps(build()))
    data["set"] = json.loads(json.dumps(tidy(world())))
    data["most"] = {k: most(v, float(k)) for k, v in data["rest"].items()}
    OUT.with_suffix(".tmp").write_text(json.dumps(data), encoding="utf-8")
    check(data)
    OUT.with_suffix(".tmp").unlink()
    fr.save(OUT, data)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for rings that turn are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for rings that turn are damaged: {why}")
    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    need(isinstance(data, dict) and set(data) == {"spun", "rest", "long", "double", "most", "set"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(world()))), "they were made in another world")
    def swung(v, long, round=1, linked=1):
        need(all(len(v[k]) == long and all(number(x) for x in v[k]) for k in ("spin", "turned", "energy", "apart")), "part of a run is missing")
        need(v["spin"][0] > 0, "a run should start with some spin")
        need(max(v["energy"])/min(v["energy"]) < 1.002, "energy should be kept")
        need(v["charges"] == 0 and abs(v["linked"]-linked) < .05*linked and v["rounds"] == [[round], [round]], "a ring should stay whole")
    need(set(data["spun"]) == {"%s/%s" % (h, r) for h, r in SPUN["runs"]}, "a ring that we set turning is missing")
    kept, pace = {}, {}
    for h, r in SPUN["runs"]:
        v = data["spun"]["%s/%s" % (h, r)]
        swung(v, SPUN["time"]+1)
        kept[h, r], pace[h, r] = v["spin"][-1]/v["spin"][0], (v["turned"][-1]-v["turned"][-7])/6
    need(all(kept[0., r] < .45 for h, r in SPUN["runs"] if not h), "without a hold a ring should lose most of its spin")
    need(kept[.4, .3] > .8 and all(kept[.4, r] > 1.3*kept[0., r] for r in (.3, .5, .8)), "with a hold it should keep more of it")
    need(all(0 < pace[.4, r] < .42 for r in (.3, .5, .8)) and kept[.4, .8] < .7, "a ring that turns too fast should give off spin until it is slow enough")
    need(set(data["rest"]) == {str(h) for h in REST} == set(data["most"]), "a hold is missing")
    for h, how in REST.items():
        rows = data["rest"][str(h)]
        need([v["spin"] for v in rows] == list(how["spins"]) and all(set(v) == {"spin", "energy", "still", "rate", "heft", "radius", "charges"} and all(number(x, 0) for x in v.values()) and v["still"] < .002 and v["charges"] == 0 and .7 < v["radius"] < 2 for v in rows), "a ring that turns steadily is missing, or hasn't settled")
        need(all(a["energy"] < b["energy"] and a["rate"] < b["rate"] and a["radius"] < b["radius"] for a, b in zip(rows, rows[1:])), "with more spin a ring should be bigger, turn faster and cost more")
        need(abs(data["most"][str(h)]-most(rows, h)) < 1e-3, "the most spin is wrong")
    need(data["most"]["0.4"] < data["most"]["0.8"] < HBAR/8, "a ring should keep only a small part of an electron's spin")
    v = data["long"]
    swung(v, LONG["time"]//2+1)
    need(v["spin"][-1] > .85*v["spin"][0] and v["turned"][-1] > 20 and v["rate"] < LONG["hold"], "a ring that turns slowly should keep its spin for long")
    v = data["double"]
    swung(v, (v["fell"]+1)//2, 2, 2)
    need(number(v["had"], 2) and number(v["two"], 1.9, v["had"]) and abs(v["end"]/v["two"]-1) < .012 and v["became"] == [[1], [1]], "the double loop should become a ring with two twists")
    need(20 < v["fell"] < DOUBLE["time"] and v["spin"][-1] > .8*v["spin"][0] and v["rate"] < DOUBLE["hold"] and v["apart"][-1] > .3, "the double loop should fall over while it keeps its spin")


if __name__ == "__main__":
    main()
