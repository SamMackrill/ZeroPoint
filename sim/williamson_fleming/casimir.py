"""Could Casimir's push hold a nucleus together? Mirrors in random light, first two plates and then two balls.

Fleming calls the Casimir effect the model for every force (The Zero-Point Universe, ch. 3), and says that the nuclear force is that same effect between protons and neutrons (ch. 25, and "The Nuclear Force
Computed as the Casimir Effect Between Spheres"). He worked it out with a shortcut for balls that nearly touch, and asked for a sum that is also good when they don't. Here it is.

Plates. Light only goes to and fro here, across two thin films that lie side by side. Each film holds charges that are free to move. A wave E that gets to a film sets them going, and they send out waves both ways:

    du/dt = E − G u,     what they send out is −G u,

so long waves are turned back, and waves much shorter than 2π/G go through. We let random light with Planck's zero-point energies in from both ends, and add up how hard the light on each side pushes on each film.

Balls. Both are thin shells that hold charges free to move, and w says how well they reflect: perfect mirrors have an endless w, and waves much shorter than 2π/w go through. With one ball, each wave that goes
round it comes back T times as strong (Mie's sum, at imaginary pitches). With two, light goes back and forth between them. The energy is

    ℏc/2π ∫ dκ log det(1 − X²),     X = √T U √T,

where U takes the waves of one ball over to the other. This is the scattering sum of Emig, Graham, Jaffe and Kardar (2007) and of Lambrecht, Maia Neto and Reynaud (2006). We write U as a sum over plane waves that die
away from one ball to the other. All its terms are above zero then, so nothing cancels. Since every part of X² fades steadily as the balls move apart, so does the pull: for these balls it can only grow as they get closer.

Pairs. What if protons stop the pairs, and not light? If each pair hands its swing on to the next, waves of swinging pairs go through the aether too, and they have zero-point energy as light does. We take the
simplest kind: pairs swing one way only, and a wave of pitch k has ω² = Ω² + c²k², where Ω is how fast a pair swings by itself. A ball holds the pairs in its skin, by as much as w says, just as it held light: a flat
skin turns back a fifth of the waves of length 2π/w. In the sum κ is then never less than Ω/c, which makes the pull fade sooner with distance.

The balls have a radius of 1 in the sums, energies are in ℏc/radius, and pulls in ℏc/radius².

    python -m sim.williamson_fleming.casimir       what is missing is run, then packed for the lab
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

OUT = Path(__file__).with_name("output")/"casimir.json"
SOLVER = 1
# What we know of protons: sizes in fm (CODATA 2022, and the 2010 one that Fleming used), ℏc in MeV fm, and how far apart an electric and a magnetic field pull its insides (Particle Data Group, fm³)
RADIUS, HIS_RADIUS, HBARC, FINE = .84075, .8775, 197.327, 1/137.036
STRETCH, TURN = 11.2e-4, 2.5e-4
PROTONS = dict(radius=RADIUS, his=HIS_RADIUS, hbarc=HBARC, fine=FINE, stretch=STRETCH, turn=TURN)
NEWTON = 160.218                                             # an MeV/fm in newtons
GAPS = [float(f"{g:.3g}") for g in np.geomspace(.04, 12, 27)]     # between the balls, in radii
FLEMING = round(2*math.pi*RADIUS/.7, 3)                        # shells that let waves shorter than 0.7 fm through, as he pictures them
CLEAR = [math.inf, 100., 30., 10., FLEMING, 3., 1., .3, .1, .03, .01, .003, .001]  # w, how well they reflect
HOLDS = [math.inf, 100., 30., 15., FLEMING, 3., 1., .3]      # the same for pairs
SLOW = [0., .05, .1, .17, .25, .35, .5, .7, .95]             # how fast pairs swing by themselves, in c/radius
REACH = [*GAPS, 15., 20., 30.]                               # the gaps for pairs, in radii
WAIT = 60                                                    # let light cross the gap this often before we count, and more often between better mirrors, where it takes longer to build up
PLATES = {                                                   # how far apart, G, the highest pitch that we let in (in radians), and a step in time
    "usual": (1., 6., 8., 1/32), "gap/0.5": (.5, 6., 8., 1/32), "gap/0.75": (.75, 6., 8., 1/32), "gap/1.5": (1.5, 6., 8., 1/32), "gap/2": (2., 6., 8., 1/32),
    "film/3": (1., 3., 8., 1/32), "film/12": (1., 12., 8., 1/32), "film/20": (1., 20., 8., 1/32), "quick/12": (1., 6., 12., 1/32), "quick/16": (1., 6., 16., 1/32), "step": (1., 6., 8., 1/64)}


# --- Two balls --------------------------------------------------------------------------------------
def bessel(z, n):
    """The logs of I and K of order l + ½, and z times the slope of those logs, for l = 0…n"""
    k = np.zeros(n+2)
    r = 1+1/z
    k[1] = math.log(r)
    for l in range(1, n+1):
        r = 1/r+(2*l+1)/z
        k[l+1] = k[l]+math.log(r)
    q, t = np.zeros(n+2), 0.
    for l in range(n+60, -1, -1):
        t = 1/((2*l+3)/z+t)
        if l <= n+1:
            q[l] = t
    i = np.concatenate([[0.], np.cumsum(np.log(q[:n]))])
    nu = np.arange(n+1)+.5
    return (i+math.log(-math.expm1(-2*z)/2)+z+.5*math.log(2/math.pi/z), k[:n+1]-z+.5*math.log(math.pi/2/z),
            nu+z*q[:n+1], nu-z*np.exp(k[1:n+2]-k[:n+1]))


def back(z, w, n):
    """The logs of how strongly a ball sends back each magnetic and each electric wave, and of what a ball that simple waves can't enter sends back"""
    i, k, di, dk = bessel(z, n)
    simple, both, inner, outer = i-k+math.log(math.pi/2), np.exp(i+k), .5+di, -.5-dk
    if math.isinf(w):
        return simple, simple+np.log(inner/outer), simple
    skin = simple-np.log1p(1/(w*both))                        # for pairs that are held in the skin it is the same as for magnetic waves
    return skin, simple+np.log(inner/outer)-np.log1p(z*z/(w*both*inner*outer)), skin


def spots(n):
    """Where to take e^(−y) times a polynomial, and the logs of how much each place counts, so that n places give its sum exactly (Gauss and Laguerre). NumPy's own can't go beyond n = 185."""
    y = np.linalg.eigvalsh(np.diag(2*np.arange(n)+1.)+np.diag(np.arange(1., n), 1)+np.diag(np.arange(1., n), -1))
    before, now = np.zeros(n), np.exp(-y/2)
    size = now**2
    for k in range(n-1):
        before, now = now, ((2*k+1-y)*now-k*before)/(k+1)
        size += now**2
    return y, -np.log(size)-y


def pull(gap, w=math.inf, n=None, pitches=40, simple=False, slow=0.):
    """The energy of two balls and how hard they pull on each other. n is the finest pattern of waves round a ball that we count. `simple` waves are those of the pairs, which swing with `slow` by themselves."""
    n = n or int(6/gap)+14
    d = 2+gap
    y, lwy = spots(n+2)                                       # enough for the sum over plane waves to come out exactly
    t, wt = np.polynomial.legendre.leggauss(pitches)
    energy = force = 0.
    for u, wu in zip(2.5*(1+t)/(1-t), wt*5/(1-t)**2):         # u = 2 κ gap, from 0 to ∞
        if u > 60:
            continue
        z = math.hypot(u/2/gap, slow)
        magnetic, electric, plain = back(z, w, n)
        x = 1+y/(z*d)
        s, lw = np.sqrt(x*x-1), .5*(lwy-math.log(z*d)-z*d)
        for m in range(n+1):
            l = np.arange(max(m, 0 if simple else 1), n+1)
            logs, ratio = np.zeros((n+2, n+2)), np.ones((n+2, n+2))  # Legendre's functions, each next to the last
            logs[m] = m*np.log(s)+.5*sum(math.log((2*k-1)/(2*k)) for k in range(1, m+1))
            ratio[m] = x*math.sqrt(2*m+1)
            for k in range(m, n+1):
                if k > m:
                    ratio[k] = ((2*k+1)*x-math.sqrt(k*k-m*m)/ratio[k-1])/math.sqrt((k+1)**2-m*m)
                logs[k+1] = logs[k]+np.log(ratio[k])
            if simple:
                hold = np.exp(lw+logs[l]+.5*(np.log(2*l+1)+plain[l])[:, None])
                fade = -x*z
            else:
                p = np.exp(lw+logs[l]+.5*(np.log((2*l+1)/(l*(l+1)))+plain[l])[:, None])
                below = np.where((l > m)[:, None], 1/ratio[np.maximum(l-1, 0)], 0)
                a, b = p*(l[:, None]*x-np.sqrt(np.maximum(l*l-m*m, 0))[:, None]*below)/s, p*m/s
                te, tm = np.exp(.5*(electric-plain)[l])[:, None], np.exp(.5*(magnetic-plain)[l])[:, None]
                hold, fade = np.vstack([np.hstack([te*a, te*b]), np.hstack([tm*b, tm*a])]), np.concatenate([-x*z, -x*z])
            e, v = np.linalg.eigh(hold@hold.T)
            slope = np.sum((v.T@hold)**2*fade, 1)
            e = np.clip(e, 0, 1-1e-14)
            part = (1 if m == 0 else 2)*wu/(2*gap)/(2*math.pi)
            energy += part*np.sum(np.log1p(-e*e))
            force += part*np.sum(-2*e*slope/(1-e*e))
            if e[-1] < 1e-9:
                break
    return float(energy), float(force)


def shortcut(gap):
    """The energy and the pull of two perfect mirrors if each small piece of one ball only sees the piece of the other that is straight across. That is right when they nearly touch."""
    return -math.pi**3/1440/gap**2, math.pi**3/720/gap**3


def his(gap):
    """The pull by the formula that Fleming used. It is that shortcut for a simpler kind of wave, and it leaves a small part out."""
    return math.pi**3/720/gap**3/(2+gap)


def afar(d):
    """The energy of two perfect mirrors far apart, with the next two terms (Emig, Graham, Jaffe and Kardar)"""
    return -(143/16+7947/160/d**2+2065/32/d**3)/math.pi/d**7


def real(d):
    """The pull of two real protons, in MeV/fm, d fm apart. It is an estimate, from how little a steady field stretches and turns them (Casimir and Polder), and it is only sure when they are far apart."""
    return 7*HBARC/4/math.pi/d**8*(23*(STRETCH**2+TURN**2)-14*STRETCH*TURN)


# --- Two plates in random light ---------------------------------------------------------------------
def spectrum(f, quick):
    """The strength of the light at pitch f (in radians), from one side. Planck's zero-point light, with the shortest waves left out: no film can hold those back, and they push on both sides alike."""
    return f/4/math.pi*np.exp(-(f/quick)**2)


def inside(f, gap, g, step):
    """How much stronger the light between the films is than the light outside, at each pitch"""
    slow = 2/step*np.tan(f*step/2)                            # a wave of pitch f, as the films feel it when time goes in steps
    r = -g/(g-1j*slow)
    return (1-abs(r)**4)/abs(1-r*r*np.exp(2j*f*gap))**2


def meant(gap, g, quick, step):
    """How hard the light should push each film towards the other"""
    f = (np.arange(200000)+.5)*math.pi/step/200000
    return float(np.sum(2*spectrum(f, quick)*(1-inside(f, gap, g, step)))*(f[1]-f[0]))


def endless(gap, g):
    """The same if light of every pitch is let in"""
    k = (np.arange(200000)+.5)*40/gap/200000
    r = (g/(g+k))**2*np.exp(-2*k*gap)
    return float(np.sum(k*r/(1-r))*(k[1]-k[0])/math.pi)


def wait(g):
    """How often light crosses the gap before we count. It fades by about (pitch/G)² each time, so light that came late still counts for less than 0.0005."""
    return round(WAIT*max(1, (g/6)**2))


def plates(name, worlds=48, long=8192, rounds=16):
    """Films in random light: the push on them from outside and from between them, and how sure we are of the difference"""
    gap, g, quick, step = PLATES[name]
    n, between, skip, every = int(long/step), round(gap/step), int(wait(g)*gap/step), []
    f = 2*math.pi*np.fft.rfftfreq(n, step)
    size = np.sqrt(spectrum(f, quick)*(f[1]-f[0]))*n/2
    a, b = (1-g*step/2)/(1+g*step/2), step/2/(1+g*step/2)
    for turn in range(rounds):
        r = np.random.default_rng([turn, *(round(1000*x) for x in PLATES[name])])
        light = [np.fft.irfft(size*(r.normal(size=(worlds, f.size))+1j*r.normal(size=(worlds, f.size))), n, axis=1).T.copy() for _ in range(2)]
        right, left = np.zeros((between, worlds)), np.zeros((between, worlds))
        u, v, was, had, out, into = (np.zeros(worlds) for _ in range(6))
        for k in range(n):
            o = k % between
            p, q = light[0][k], light[1][k]                  # from the left and from the right
            c, d = left[o].copy(), right[o].copy()           # what gets to the left film and to the right one from between them
            u, v = a*u+b*(p+c+was), a*v+b*(q+d+had)
            was, had = p+c, q+d
            right[o], left[o] = p-g*u, q-g*v
            if k >= skip:
                out += p*p+(c-g*u)**2+q*q+(d-g*v)**2
                into += c*c+right[o]**2+d*d+left[o]**2
        every.append(np.array([out, into])/(n-skip)/2)
    out, into = np.concatenate(every, 1)
    return dict(outside=float(out.mean()), between=float(into.mean()), push=float((out-into).mean()), sure=float((out-into).std(ddof=1)/math.sqrt(out.size)))


# --- Running, packing and checking -------------------------------------------------------------------
def cases():
    balls = {f"ball/{sort(w)}/{g}": ("ball", g, w) for w in CLEAR for g in GAPS}
    more = {"check/fine/0.04": ("ball", .04, math.inf, 200, 48), "check/fine/1": ("ball", 1., math.inf, 40, 60), "check/afar": ("ball", 60., math.inf), "check/near": ("ball", .025, math.inf, 176, 40),
            "simple/0.1": ("simple", .1), "simple/1": ("simple", 1.), "simple/3": ("simple", 3.)}
    pairs = {f"pairs/{sort(w)}/{s:g}": ("pairs", w, s) for w in HOLDS for s in SLOW}
    return balls | more | {"plates/"+k: ("plates", k) for k in PLATES} | pairs


def sort(w):
    return "mirror" if math.isinf(w) else f"{w:g}"


def run(c):
    if c[0] == "plates":
        return plates(c[1])
    if c[0] == "simple":
        return pull(c[1], simple=True)
    if c[0] == "pairs":
        return [pull(g, c[1], simple=True, slow=c[2]) for g in REACH]
    return pull(c[1], c[2], *(c[3:] if len(c) > 3 else ()))


def one(name):
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    c = cases()[name]
    path = fr.CACHE/f"casimir_{hashlib.sha1(json.dumps([SOLVER, c, [*PLATES[c[1]], wait(PLATES[c[1]][1])] if c[0] == 'plates' else 0]).encode()).hexdigest()[:12]}.json"
    if not path.exists():
        fr.save(path, run(c))
    return name, json.loads(path.read_text(encoding="utf-8"))


def pack(runs):
    """What the lab draws on: the pull of the balls for each gap and each w, and the plates"""
    balls = {sort(w): [[*runs[f"ball/{sort(w)}/{g}"]] for g in GAPS] for w in CLEAR}
    films = {k: dict(runs["plates/"+k], sum=meant(*PLATES[k]), endless=endless(*PLATES[k][:2])) for k in PLATES}
    return tidy(dict(gaps=GAPS, clear=[None if math.isinf(w) else w for w in CLEAR], balls=balls, plates=films, more={k: runs[k] for k in cases() if k.startswith(("check", "simple"))},
                     holds=[None if math.isinf(w) else w for w in HOLDS], slow=SLOW, reach=REACH, pairs={sort(w): [[[*q] for q in runs[f"pairs/{sort(w)}/{s:g}"]] for s in SLOW] for w in HOLDS})) | dict(protons=PROTONS)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for Casimir's push are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    row = lambda r, n: isinstance(r, list) and len(r) == n and all(map(number, r))
    parts = lambda q, names: isinstance(q, dict) and set(q) == set(names)
    near = lambda a, b, by: abs(a/b-1) <= by
    names = [sort(w) for w in CLEAR]
    need(parts(data, {"gaps", "clear", "balls", "plates", "more", "protons", "holds", "slow", "reach", "pairs"}) and parts(data["balls"], names) and parts(data["pairs"], [sort(w) for w in HOLDS]) and parts(data["plates"], PLATES), "a run is missing")
    need(data["gaps"] == GAPS and data["clear"] == [None if math.isinf(w) else w for w in CLEAR], "the balls are at other places")
    need(data["protons"] == PROTONS, "protons have other numbers")
    for name, rows in data["balls"].items():
        need(isinstance(rows, list) and len(rows) == len(GAPS) and all(row(q, 2) for q in rows), f"the balls of {name} aren't whole")
        need(all(e < 0 < f for e, f in rows), f"balls of {name} should pull on each other")
        # The pull can only grow as they get closer, and the energy that it gives is what the energies say
        need(all(a[1] > b[1] and a[0] < b[0] for a, b in zip(rows, rows[1:])), f"the pull of {name} should grow as the balls get closer")
        for (g, a), (h, b) in zip(zip(GAPS, rows), zip(GAPS[1:], rows[1:])):
            need(b[1]*(h-g) < b[0]-a[0] < a[1]*(h-g), f"the pull and the energy of {name} at {g} don't fit")
    for a, b in zip(names, names[1:]):
        need(all(q[1] > p[1] for q, p in zip(data["balls"][a], data["balls"][b])), f"{b} should pull less than {a}")
    mirror, more = data["balls"]["mirror"], data["more"]
    need(parts(more, [k for k in cases() if k.startswith(("check", "simple"))]) and all(row(q, 2) for q in more.values()), "a check is missing")
    need(near(more["check/fine/0.04"][1], mirror[0][1], 1e-3) and near(more["check/fine/1"][0], pull(1.)[0], 1e-3), "finer sums should give the same")
    need(near(more["check/afar"][0], afar(62.), 1e-3), "far apart the balls should pull as the known sum says")
    ratio = [more["check/near"][0]/shortcut(.025)[0], mirror[0][0]/shortcut(.04)[0]]
    need(1 > ratio[0] > ratio[1] > .88, "nearly touching, the balls should pull as small plates do")
    need(all(near(more[f"simple/{g:g}"][0], shortcut(g)[0]/2*r, .02) for g, r in ((.1, 1.012), (1., 1.012))), "simple waves should give the known pull")
    # Pairs: more pull if they are held better, less if they swing faster by themselves, and always more the closer the balls are
    need(data["holds"] == [None if math.isinf(w) else w for w in HOLDS] and data["slow"] == SLOW and data["reach"] == REACH, "the pairs were taken elsewhere")
    pairs = [data["pairs"][sort(w)] for w in HOLDS]
    need(all(isinstance(q, list) and len(q) == len(SLOW) and all(isinstance(rows, list) and len(rows) == len(REACH) and all(row(r, 2) and r[0] < 0 < r[1] for r in rows) for rows in q) for q in pairs), "a run with pairs isn't whole")
    need(all(a[1] > b[1] for q in pairs for rows in q for a, b in zip(rows, rows[1:])), "the pull of pairs should grow as the balls get closer")
    need(all(b[1]*(h-g) < b[0]-a[0] < a[1]*(h-g) for q in pairs for rows in q for (g, a), (h, b) in zip(zip(REACH, rows), zip(REACH[1:], rows[1:]))), "the pull and the energy of pairs don't fit")
    need(all(a[1] >= b[1] and m[-1][1] > n[-1][1] for q in pairs for m, n in zip(q, q[1:]) for a, b in zip(m, n)), "pairs that swing faster should pull less")
    need(all(a[1] > b[1] for p, q in zip(pairs, pairs[1:]) for m, n in zip(p, q) for a, b in zip(m, n)), "pairs that are held less should pull less")
    need(near(pairs[0][0][-1][0], -1/4/math.pi/32**3, .05), "far apart, pairs that are held should pull as the known sum says")
    for name, q in data["plates"].items():
        need(parts(q, {"outside", "between", "push", "sure", "sum", "endless"}) and all(map(number, q.values())), f"the plates of {name} aren't whole")
        need(near(q["sum"], meant(*PLATES[name]), 1e-3) and near(q["endless"], endless(*PLATES[name][:2]), 1e-3), f"the sum for the plates of {name} isn't right")
        need(abs(q["outside"]-q["between"]-q["push"]) < 6e-4*q["outside"] and 0 < q["sure"] < .02 and abs(q["push"]-q["sum"]) < 3.5*q["sure"], f"the plates of {name} should be pushed as the sum says")
        need(near(q["outside"], PLATES[name][2]**2/4/math.pi, .02), f"the light outside the plates of {name} should push as hard as its strength says")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a = a.parse_args()
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [k for k in cases() if k.startswith(a.only)]):
            runs[name] = q
            print(name, q, *((f"sum {meant(*PLATES[name[7:]]):.5f}", f"endless {endless(*PLATES[name[7:]][:2]):.5f}") if name.startswith("plates") else ()), flush=True)
    if not a.only:
        data = json.loads(json.dumps(pack(runs)))
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
