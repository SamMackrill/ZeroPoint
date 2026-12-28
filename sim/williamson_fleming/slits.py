"""Do two slits need fields faster than light? One photon at a time, with a wave all round it and a centre that is handed on.

Fleming's photon is a row of central pairs, each of which lives for half a wave, with a wave front of other pairs all round. "Anything in the way of the wave front can affect the movement of the central pair" (The Zero-Point
Universe, p. 45). It goes through two slits, he says, because its fields spread sideways "at a rate much faster than the speed of light" (p. 147). Here we let them spread at light speed, and see.

The wave. The world is flat, and lengths are in waves and times in turns, so light speed is 1. The pairs hand a wave φ on to their neighbours,

    n² φ_tt + n² σ φ_t = φ_xx + s² φ_yy,

where s = 1 unless we let it spread faster sideways, n is 1 but for a piece of glass, and σ is only there in black things: the front of the wall, and the edges of our world. The lamp A sends out a short pulse to all sides.
A wall with two slits is 6 waves away, and a screen is 10 waves behind that.

The centre. The wave holds the energy u = (n² φ_t² + φ_x² + s² φ_y²)/2 at each place, and hands on S = −φ_t (φ_x, s² φ_y) of it. We let the centre go where the energy goes, with the speed S/u. With s = 1 that is never faster than light,
because 2|φ_t φ_x| ≤ φ_t² + φ_x². (Otherwise it is v_x² + v_y²/s² that can't pass 1/n².) Where black things take energy from the wave, they take the centre with the same chance. So if centres start out where the energy does, they stay where the energy is, and that is all that
it takes to make fringes. In `hop` the centre sits still while a pair lives, and then the next pair forms as far along as the energy went on average meanwhile. In `straight` it takes no notice of the wave.

    python -m sim.williamson_fleming.slits         what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"slits.json"
SOLVER = 3
TAU = 2*math.pi
FROM, TO = 6., 10.                                           # from the lamp to the wall, and from there to the screen
PULSE, RING, FAN = 2., 1., 40                                # how long the pulse is; where centres start, and within how many degrees of the middle
DEEP, CORE, EDGE = 1., .13, 1.5                              # the black front of the wall, what is behind it, and the black edges of our world
USUAL = dict(apart=3., wide=1., shut="", glass=0., side=1., half=9., cells=24, wall=True)
BINS = .25                                                   # the screen is counted in strips this wide
JIGGLES = 16                                                 # how many pieces of glass we take turns with
SIDES = (1., 1.1, 1.2, 1.3, 1.4, 1.5, 2.)
WIDE = {1.: 9., 1.1: 9., 1.2: 9., 1.3: 11., 1.4: 12., 1.5: 13., 2.: 18.}


def world(apart=3., wide=1., shut="", glass=0., side=1., half=9., cells=24, wall=True):
    h = 1/cells
    x = np.arange(round((FROM+2.5+EDGE+TO+1+EDGE)*cells)+1)*h-(FROM+2.5+EDGE)
    y = np.arange(2*round((half+EDGE)*cells)+1)*h-(half+EDGE)
    ramp = lambda q: np.clip(q, 0, 1)**2
    black = 9*np.maximum(np.maximum(ramp((x[0]+EDGE-x)/EDGE), ramp((x-x[-1]+EDGE)/EDGE))[:, None], ramp((abs(y)-half)/EDGE)[None])
    keep, dense = np.ones(black.shape), np.ones(black.shape)
    hole = {k: abs(y-s*apart/2) <= wide/2+1e-9 for k, s in (("upper", 1), ("lower", -1)) if k != shut}
    if wall:
        solid = ~np.any(list(hole.values()), axis=0)
        inside = (x > -DEEP-1e-9) & (x < 1e-9)
        black += (np.where(inside, 14*ramp((x+DEEP)/DEEP), 0))[:, None]*solid[None]
        keep[np.ix_((x > -CORE) & (x < 1e-9), solid)] = 0
        if glass and "upper" in hole:                        # light goes `glass` waves further in it than it would without
            dense[np.ix_(inside, hole["upper"])] = (1+glass/DEEP)**2
    return dict(x=x, y=y, h=h, dt=h/2/max(1., side/1.2), black=black, keep=keep, dense=dense, side=side, apart=apart, wide=wide, hole=hole, wall=wall)


def lamp(t):
    return math.sin(TAU*t)*math.exp(-((t-3*PULSE)/PULSE)**2/2)


def step(a, b, w, t, i, j):
    """One step in time for the wave"""
    f, q = np.zeros_like(a), w["side"]**2
    f[1:-1, 1:-1] = a[2:, 1:-1]+a[:-2, 1:-1]-2*a[1:-1, 1:-1]+q*(a[1:-1, 2:]+a[1:-1, :-2]-2*a[1:-1, 1:-1])
    f[i, j] += lamp(t)
    half = w["black"]*w["dt"]/2
    return (2*a-b*(1-half)+(w["dt"]/w["h"])**2*f/w["dense"])/(1+half)*w["keep"]


def flows(a, b, c, w):
    """The energy at each place, where it goes, and how much of it black things take"""
    t, x, y = (c-b)/2/w["dt"], np.zeros_like(a), np.zeros_like(a)
    x[1:-1], y[:, 1:-1] = (a[2:]-a[:-2])/2/w["h"], (a[:, 2:]-a[:, :-2])/2/w["h"]
    q, tt = w["side"]**2, w["dense"]*t*t
    return (tt+x*x+q*y*y)/2, -t*x, -q*t*y, w["black"]*tt


def leaving(cells=24):
    """When the energy goes through a ring round the lamp, as if nothing were in its way: the time by which each hundredth of it has gone"""
    w = world(half=7., cells=cells, wall=False)
    i, j, r = round(-(FROM+w["x"][0])*cells), len(w["y"])//2, round(RING*cells)
    a, b, went = np.zeros(w["black"].shape), np.zeros(w["black"].shape), []
    for k in range(round((6*PULSE+4)/w["dt"])):
        c = step(a, b, w, k*w["dt"], i, j)
        went.append(max(0., float(flows(a, b, c, w)[2][i, j+r])))
        a, b = c, a
    total = np.cumsum(went)
    return [float(np.interp(q*total[-1], total, w["dt"]*np.arange(len(went)))) for q in np.linspace(0, 1, 101)]


def shine(how="flow", photons=0, hop=.5, seed=0, leave=None, **given):
    """One pulse, with many centres that take no notice of each other. How much energy gets to each strip of the screen, and where the centres end up."""
    given = USUAL | given
    w, r = world(**given), np.random.default_rng([seed, round(1000*given["glass"])])
    x, y, h, dt, side = (w[k] for k in ("x", "y", "h", "dt", "side"))
    i, j, s = round((-FROM-x[0])/h), len(y)//2, round((TO-x[0])/h)
    a, b, lit, middle = np.zeros(w["black"].shape), np.zeros(w["black"].shape), np.zeros(len(y)), []
    n = round((FROM+TO+6*PULSE+4)/dt)
    way = np.radians(r.uniform(-FAN, FAN, photons))
    go = np.interp(r.uniform(0, 100, photons), np.arange(101), leave) if photons else np.zeros(0)
    px, py, end = -FROM+RING*np.cos(way), RING*np.sin(way), np.zeros(photons, int)      # 0 on its way, 1 in the wall, 2 on the screen, 3 past the edge
    hit, when, through = np.full(photons, np.nan), np.full(photons, np.nan), np.zeros(photons, int)
    sums, fastest = np.zeros((4, photons)), 0.
    open_at = lambda v: np.any([abs(v-q*w["apart"]/2) <= w["wide"]/2 for k, q in (("upper", 1), ("lower", -1)) if k in w["hole"]], axis=0) if w["wall"] else np.ones(len(v), bool)
    for k in range(n):
        c = step(a, b, w, k*dt, i, j)
        u, sx, sy, lost = flows(a, b, c, w)
        lit += sx[s]*dt
        middle.append(sx[s, j])
        on = np.where((end == 0) & (go <= k*dt))[0]
        if len(on):
            X, Y = px[on], py[on]
            p, q = (X-x[0])/h, (Y-y[0])/h
            p0, q0 = np.clip(p.astype(int), 0, len(x)-2), np.clip(q.astype(int), 0, len(y)-2)
            p, q = p-p0, q-q0
            at = lambda f: (f[p0, q0]*(1-q)+f[p0, q0+1]*q)*(1-p)+(f[p0+1, q0]*(1-q)+f[p0+1, q0+1]*q)*p
            U = at(u)+1e-300
            if how == "straight":
                nx, ny, taken = X+np.cos(way[on])*dt, Y+np.sin(way[on])*dt, np.zeros(len(on), bool)
            else:
                vx, vy = at(sx)/U, at(sy)/U
                taken = r.uniform(size=len(on)) < -np.expm1(-at(lost)/U*dt)
                fastest = max(fastest, float(np.max(np.hypot(vx, vy))))
                if how == "flow":
                    nx, ny = X+vx*dt, Y+vy*dt
                else:                                        # each pair lives for `hop`, and then the next one forms further along
                    sums[:, on] += [vx*U*dt, vy*U*dt, U*dt, np.full(len(on), dt)]
                    done = sums[3, on] >= hop-1e-9
                    nx, ny = np.where(done, X+hop*sums[0, on]/sums[2, on], X), np.where(done, Y+hop*sums[1, on]/sums[2, on], Y)
                    sums[:, on[done]] = 0
            cross = (X < -CORE/2) & (nx >= -CORE/2)          # at the wall: through a slit, or into it
            wy = Y+(ny-Y)*np.where(cross, (-CORE/2-X)/np.where(cross, nx-X, 1), 0)
            free = open_at(wy)
            through[on[cross & free]] = np.sign(wy[cross & free])
            into = taken | (cross & ~free)
            end[on[into]] = np.where(abs(X[into]) < 1.2*DEEP, 1, 3)
            there = ~into & (X < TO) & (nx >= TO)
            part = (TO-X[there])/(nx-X)[there]
            hit[on[there]], when[on[there]], end[on[there]] = (Y+0*nx)[there]+part*(ny-Y)[there], (k+part)*dt, 2
            px[on], py[on] = nx, ny
        a, b = c, a
    edges = np.arange(-given["half"], given["half"]+BINS/2, BINS)
    so_far = (np.cumsum(lit)-(lit+lit[0])/2)*h
    strips = np.diff(np.interp(edges, y, so_far)).tolist()
    middle = np.maximum(middle, 0)
    out = dict(light=strips, back=float(np.sum(middle*np.arange(n)*dt)/np.sum(middle)))
    if photons:
        on = end == 2
        out |= dict(photons=photons, ends=[int(np.sum(end == e)) for e in range(4)], hits=np.histogram(hit[on], edges)[0].tolist(), fastest=fastest, crossed=int(np.sum(np.sign(hit[on]) != through[on])))
    return out


# --- Running, packing and checking -------------------------------------------------------------------
def cases():
    many = dict(photons=100000)
    out = {"flow": many, "straight": dict(how="straight", **many), "upper": dict(shut="lower", **many), "lower": dict(shut="upper", **many), "open": dict(wall=False), "fine": dict(cells=32, **many)}
    out |= {f"hop/{q:g}": dict(how="hop", hop=q, **many) for q in (.125, .25, .5, 1.)}
    out |= {f"glass/{q:g}": dict(glass=q, **many) for q in (.25, .5, .75, 1.)}
    out |= {f"jiggle/{k}": dict(glass=(k+.5)/JIGGLES, photons=12000, seed=k) for k in range(JIGGLES)}
    out |= {f"side/{s:g}": dict(side=s, half=WIDE[s]) for s in SIDES}
    out |= {f"apart/{q:g}": dict(apart=q) for q in (2., 2.5, 3.5, 4.)}
    return out


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    c = cases()[name]
    path = fr.CACHE/f"slits_{hashlib.sha1(json.dumps([SOLVER, c, FAN]).encode()).hexdigest()[:12]}.json"
    if not path.exists():
        fr.save(path, shine(**c, leave=leaving(c.get("cells", 24)) if c.get("photons") else None))
    return name, json.loads(path.read_text(encoding="utf-8"))


def places(q, strips=None):
    """Where the strips are, and where the bright fringe next to the middle one is"""
    light = strips or q["light"]
    y = (np.arange(len(light))+.5)*BINS-len(light)*BINS/2
    v = (np.array(light)+light[::-1])/2
    for i in range(len(v)//2+2, len(v)-1):
        if v[i-1] < v[i] >= v[i+1] and v[i] > .1*max(v):
            a, b, c = v[i-1:i+2]
            return y, float(y[i]+BINS*(a-c)/(a-2*b+c)/2)
    return y, None


def astray(q):
    """How many of the dots would have to move for them to lie as the light does, and how many that would be by chance alone, if each dot landed where it liked with the odds that the light gives: on average, and in 19 tries out of 20 at most"""
    light, hits = np.maximum(q["light"], 0), np.array(q["hits"])
    n, odds = int(hits.sum()), light/light.sum()
    tries = np.random.default_rng(1).multinomial(n, odds, 1000)
    chance = np.sum(abs(tries/n-odds), 1)/2
    return float(np.sum(abs(hits/n-odds))/2), float(np.mean(chance)), float(np.quantile(chance, .95))


def dark(strips):
    """How much gets to the dark places next to the middle, for each photon in the bright middle"""
    v, n = np.array(strips, float), len(strips)//2
    v = v+v[::-1]
    low = min(range(n, n+12), key=lambda i: v[i]+v[i+1])
    return float((v[low]+v[low+1])/max(1e-9, v[n]+v[n+1]))


def pack(runs):
    out = {k: dict(q) for k, q in runs.items() if not k.startswith("jiggle")}
    all_ = [q for k, q in runs.items() if k.startswith("jiggle")]
    out["jiggle"] = dict(light=np.mean([q["light"] for q in all_], 0).tolist(), hits=np.sum([q["hits"] for q in all_], 0).tolist(), ends=np.sum([q["ends"] for q in all_], 0).tolist(), photons=sum(q["photons"] for q in all_))
    return tidy(dict(runs=out, leave=leaving(), astray={k: astray(q) for k, q in out.items() if "hits" in q})) | dict(set=dict(source=FROM, screen=TO, pulse=PULSE, ring=RING, fan=FAN, deep=DEEP, core=CORE, edge=EDGE, bins=BINS, sides=list(SIDES)))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the two slits are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    names = [k for k in cases() if not k.startswith("jiggle")]+["jiggle"]
    need(isinstance(data, dict) and set(data) == {"runs", "leave", "astray", "set"} and set(data["runs"]) == set(names), "a run is missing")
    need(data["set"] == dict(source=FROM, screen=TO, pulse=PULSE, ring=RING, fan=FAN, deep=DEEP, core=CORE, edge=EDGE, bins=BINS, sides=list(SIDES)), "they were made in another room")
    need(len(data["leave"]) == 101 and all(map(number, data["leave"])) and data["leave"][0] >= 0 and data["leave"][-1] <= 6*PULSE+4 and all(b >= a for a, b in zip(data["leave"], data["leave"][1:])), "when they leave is missing")
    runs = data["runs"]
    for name, q in runs.items():
        half = cases().get(name, {}).get("half", 9.)
        need(isinstance(q, dict) and isinstance(q.get("light"), list) and len(q["light"]) == round(2*half/BINS) and all(map(number, q["light"])) and max(q["light"]) > 0, f"the light of {name} isn't whole")
        if "photons" in cases().get(name, dict(photons=1)):
            need(all(k in q for k in ("hits", "ends", "photons")) and len(q["hits"]) == len(q["light"]) and all(isinstance(v, int) and v >= 0 for v in q["hits"]+q["ends"]), f"the hits of {name} aren't whole")
            need(sum(q["ends"]) == q["photons"] and sum(q["hits"]) <= q["ends"][2] <= q["photons"] and q["ends"][2] > .05*q["photons"], f"some photons of {name} got lost")
            need(name == "jiggle" or 0 <= q["fastest"] <= 1+1e-6, f"a centre of {name} went faster than light")
    # Without a centre that heeds the wave there are no fringes, and with one they are where the light is
    off = data["astray"]
    need(isinstance(off, dict) and set(off) == {k for k, q in runs.items() if "hits" in q} and all(isinstance(q, list) and len(q) == 3 and all(map(number, q)) and all(abs(a-b) < 2e-3 for a, b in zip(q, astray(runs[k]))) for k, q in off.items()), "how many dots are out of place doesn't fit the dots")
    need(off["flow"][0] < 1.8*off["flow"][1] and off["fine"][0] < 1.7*off["fine"][1] and off["straight"][0] > .5, "centres that go with the energy should follow the light")
    need(off["hop/0.125"][0] < .08 and off["hop/0.5"][0] < .2 < off["hop/1"][0], "short hops should nearly do, and long ones shouldn't")
    need(all(off[k][0] < 2*off[k][1] for k in ("upper", "lower", "glass/0.25", "glass/0.5", "glass/0.75", "glass/1", "jiggle")), "centres should follow the light with a slit shut or with glass too")
    need(dark(runs["flow"]["hits"]) < .2 and dark(runs["jiggle"]["hits"]) > .5 and dark(runs["hop/0.5"]["hits"]) < .35, "the fringes should be clear, and jiggling glass should wash them out")
    need(runs["flow"]["crossed"] == 0, "no centre should land on the other side of the middle")
    # The fringes tell how quickly the wave spreads sideways: they are further apart by its square
    first = [places(runs[f"side/{s:g}"])[1] for s in SIDES]
    need(all(f is not None for f in first) and all(b > a for a, b in zip(first, first[1:])) and abs(first[-1]/first[0]-4) < .6, "faster sideways should mean fringes further apart")
    late = [(runs[k]["back"]-runs["open"]["back"], math.hypot(FROM, q/2)+math.hypot(TO, q/2)-FROM-TO) for k, q in (("apart/2", 2), ("apart/2.5", 2.5), ("flow", 3), ("apart/3.5", 3.5), ("apart/4", 4))]
    need(all(way < t < way+.13 for t, way in late), "by way of the slits light should come later by as much as the way is longer, and a little more, as most of it goes through the outer half of each slit")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(name, "next fringe", places(q)[1], "back", round(q["back"], 3), *(("ends", q["ends"], "astray", [round(v, 3) for v in astray(q)], "dark", round(dark(q["hits"]), 3), round(dark(q["light"]), 3), "fastest", q["fastest"], "crossed", q["crossed"]) if "hits" in q else ()), flush=True)
    if not a.only:
        data = json.loads(json.dumps(pack(runs)))
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
