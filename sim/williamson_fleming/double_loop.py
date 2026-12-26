"""Williamson and van der Mark's double loop, launched among pairs that carry the whole field.

Their electron (1997) is one wavelength of circularly polarised light that goes twice round a loop before it closes.
The light twists once on the way, so its electric field always points inward, or always outward. They take it
as given that the light stays in. Here we launch it and see whether pairs that carry the whole field keep it in, with
and without a charge in the middle. The equations are those of torque_check.py.

The start is this lab's reading of the paper, which gives no field at each place. The light sits in a tube round the
path. Its electric field turns once in the frame of the path, and its magnetic field is as strong and square to it, so
that the energy flows along the path. The electric part is how far the pairs line up, p. Both are then made free of
divergence: in these equations div p can never change, so light that starts with no charge can't gain one. A second kind
of start ("wave") lets the pattern move off at the rate of a wave of that length, whatever magnetic field that takes.

The paper's light looks charged from outside, because its electric field always points inward, or always outward.
Light can't do that here without a charge for the field to end on. So the runs called "ring" spread a charge along the path,
which lines up the pairs all round it. The runs called "own" put back just the ends that were taken out of the start. There are as many
of each sign, so from far off they look like no charge. In "own/strong" they are as strong beside the light as in the start as drawn.
Like any charge here, these stay where they are put.

    python -m sim.williamson_fleming.double_loop            all runs, on the graphics card if there is one
    python -m sim.williamson_fleming.double_loop --left charge/3 ring   and --slow: two sets it needs first
    python -m sim.williamson_fleming.double_loop --reuse    from the cache
"""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, dataclass
import gzip
import json
import math
from pathlib import Path
import time

import numpy as np
import torch

from sim.williamson_fleming import charge_torque as ct, free_light_runs as fr, full_aether as fa
from sim.williamson_fleming.geometry import build_torus_curve, seed_frame_fields
from sim.williamson_fleming.solver_3d import _yee_curl_B, _yee_curl_E
from sim.williamson_fleming.torque_check import Heavy, back

OUT = Path(__file__).with_name("output")/"double_loop.json"
SOLVER = 3
TUBE = .5           # the tube's radius over the loop's, as in the plan
WALL = .8           # width of the light across the tube, over the tube's radius
NEAR = 4            # light within this many loop radii of the middle counts as still there


@dataclass(frozen=True)
class Loop:
    wavelength: float = 3.  # so that the loop is four times as big as the reach of the torque, .06
    amplitude: float = .02
    align: float = 0.       # what the charge in the middle lines up. 0 is no charge
    twist: int = 1          # turns of the field in the frame of the path. 1 is the paper's
    beta: float = 1.
    n: int = 128
    length: float = 3.2
    turns: float = 2.       # how long to run, in turns of light with this wavelength in empty space
    step: float = .01
    law: str = "share"
    kind: str = "loop"      # or "wave", "ring" or "own" (see above), or "held" for the light that a charge can hold


def cases():
    boxes = {3.: 3.2, 2.: 2.4, 1.: 1.6}
    for w, length in boxes.items():
        yield f"free/{w:g}", Loop(w, length=length)
        yield f"charge/{w:g}", Loop(w, align=.9, length=length, turns=4.)
    yield "strong", Loop(amplitude=.3)
    yield "strong/charge", Loop(amplitude=.3, align=.6, turns=4.)
    yield "ring", Loop(align=.9, kind="ring", turns=4.)
    yield "ring/strong", Loop(amplitude=.3, align=.6, kind="ring", turns=4.)
    yield "own", Loop(align=.9, kind="own", turns=4.)
    yield "own/strong", Loop(amplitude=0., align=.2, kind="own", turns=4.)      # amplitude 0: whatever goes with that charge
    yield "held", Loop(2., align=.9, kind="held", length=2.4, turns=4.)
    for name, change in dict(wave=dict(kind="wave"), back=dict(twist=-1), double=dict(twist=2), light=dict(beta=0.)).items():
        yield name, Loop(**change)
        yield f"{name}/charge", Loop(align=.9, turns=4., **change)
    yield "fine", Loop(n=180)
    yield "fine/charge", Loop(align=.9, turns=4., n=180)
    yield "fine/ring", Loop(align=.9, kind="ring", turns=4., n=180)
    yield "wide", Loop(length=4.8)
    yield "wide/charge", Loop(align=.9, turns=4., length=4.8)
    yield "wide/ring", Loop(align=.9, kind="ring", turns=4., length=4.8)


def samples(c):
    """The solver steps to stop at: often in the first turn, when most of it happens."""
    turns = np.concatenate([np.arange(24)/24, np.arange(1, c.turns+.01, 1/8)])
    return sorted({round(float(t)*c.wavelength/c.step) for t in turns})


def rate(wavelength, a=.06):
    """Turns per T0 of a weak wave of this length among pairs with no charge near."""
    k = math.tau/wavelength
    return fa.W0*k/math.sqrt(fa.W0**2+k*k+(a*k*k)**2)/math.tau


def radius(wavelength):
    return build_torus_curve(beta=TUBE, wavelength=wavelength, n=64).major_radius


def tube(points, c, magnetic=False):
    """The paper's light at a phase and a quarter turn before it, at the places where each part of the field is kept."""
    curve = build_torus_curve(beta=TUBE, wavelength=c.wavelength, n=600, uniform_arclength=True)
    width, out = WALL*curve.tube_radius, []
    for lag in (0., -math.pi/2):
        field = seed_frame_fields(curve, k=c.twist, chi0=lag)[int(magnetic)]
        parts = []
        for i, pts in enumerate(points):
            P = np.stack(np.meshgrid(*pts, indexing="ij"), -1).reshape(-1, 3)
            part = np.zeros(len(P))
            close = np.flatnonzero((np.hypot(P[:, 0], P[:, 1]) < 2*curve.major_radius+5*width) & (abs(P[:, 2]) < curve.tube_radius+6*width))
            for some in np.array_split(close, max(1, len(close)//20000)):
                # Blended along the path. Taking the nearest point of the path alone would leave jumps where its two turns
                # pass each other, and the finer the grid the more energy those would hold.
                d2 = ((P[some, None]-curve.X[None])**2).sum(2)
                part[some] = np.exp(-d2/(2*width**2))@field[:, i]*curve.wavelength/len(field)/(math.sqrt(math.tau)*width)
            parts.append(torch.from_numpy(part.reshape((len(pts[0]),)*3)))
        out.append(parts)
    return out


def along_the_path(points, c):
    """The field of a charge spread evenly along the path, as soft as the light's tube. Its size is arbitrary."""
    curve = build_torus_curve(beta=TUBE, wavelength=c.wavelength, n=600, uniform_arclength=True)
    width, x = WALL*curve.tube_radius, np.linspace(1e-3, 40, 40001)
    pull = np.concatenate([[0], np.cumsum((x[1:]**2*np.exp(-x[1:]**2/2)+x[:-1]**2*np.exp(-x[:-1]**2/2))/2*np.diff(x))])/x**3
    out = []
    for i, pts in enumerate(points):
        P, part = np.stack(np.meshgrid(*pts, indexing="ij"), -1).reshape(-1, 3), []
        for some in np.array_split(P, len(P)//20000+1):
            d = some[:, None]-curve.X[None, ::4]
            part.append((d[:, :, i]*np.interp(np.sqrt((d**2).sum(2))/width, x, pull)).mean(1))
        out.append(torch.from_numpy(np.concatenate(part).reshape((len(pts[0]),)*3)))
    return out


def at_corners(fields, faces=False):
    """Each part of a field averaged to the corners of the grid."""
    if not faces:
        return [(x+back(x, i))/2 for i, x in enumerate(fields)]
    out = []
    for i, x in enumerate(fields):
        j, k = [d for d in range(3) if d != i]
        t = x+back(x, j)
        out.append((t+back(t, k))/4)
    return out


class Judge:
    """How much energy the light has at each place, over and above the settled field, and how much of it goes round."""

    def __init__(self, sim, p0):
        self.sim, self.p0 = sim, p0
        self.q0 = sim.q(p0)
        self.V0, self.F0 = fa.potential(self.q0, sim.law), fa.stiffness(self.q0, sim.law)
        x = np.meshgrid(*(sim.base.xv,)*3, indexing="ij")
        self.x, self.y = torch.from_numpy(x[0].copy()), torch.from_numpy(x[1].copy())
        self.r = np.sqrt(sum(v*v for v in x))

    def density(self, p, Pi):
        sim = self.sim
        q = sim.q(p)
        G = fa.stiffness(q, sim.law)**sim.beta
        B = sim.field(Pi, G, 1e-5)
        T = sim.turning_energy(_yee_curl_B(*B, 1/sim.h))
        off = [a-b for a, b in zip(p, self.p0)]
        cross = sum((a*b+back(a*b, i))/2 for i, (a, b) in enumerate(zip(off, self.p0)))
        store = fa.potential(q, sim.law)-self.V0-self.F0*cross
        flux = 0.
        for i, b in enumerate(B):
            j, k = [d for d in range(3) if d != i]
            t = b*b+back(b*b, j)
            flux = flux+(t+back(t, k))/8
        return flux+G*T/(2*sim.g)+store

    def turning(self, p, Pi):
        """The field's angular momentum about the axis, the integral of r x (p x Pi)."""
        a, b = at_corners(p), at_corners(Pi, faces=True)
        gx, gy = a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2]
        return float((self.x*gy-self.y*gx).sum())*self.sim.h**3


def launch(c: Loop):
    """The solver, the settled field, the light as two patterns a quarter turn apart, its turns per T0, and B."""
    sim = Heavy(c.n, c.length, c.beta, dt=c.step, law=c.law)
    if c.kind in ("own", "ring"):
        p0 = None
    elif c.align:
        held = ct.Held(c.beta, n=c.n, law=c.law, align=c.align, amplitude=c.amplitude, step=c.step, length=c.length)
        p0, _, P, f, _, B = ct.start(sim, held)
    else:
        p0 = [torch.zeros((c.n,)*3, dtype=torch.float64) for _ in range(3)]
    if c.kind != "held":
        k2 = sim.k2.clone()
        k2[0, 0, 0] = 1
        free = lambda v: list(_yee_curl_B(*sim.base._inverse(list(_yee_curl_E(*v, 1/sim.h)), k2), 1/sim.h))
        raw = tube(sim.base.edges(), c)
        P = [free(q) for q in raw]
        sim.kept = [sum(float((x*x).sum()) for x in q)/sum(float((x*x).sum()) for x in r) for q, r in zip(P, raw)]
        top = math.sqrt(max(float(sim.q(q).max()) for q in P))
        size = c.amplitude/top
        if c.kind == "own":
            charge = [x-y for x, y in zip(raw[0], P[0])]
            much = c.align/math.sqrt(float(sim.q(charge).max()))
            p0, _ = ct.relax(sim, [much*x for x in charge], c.align)
            size = size or much
        elif c.kind == "ring":
            charge = along_the_path(sim.base.edges(), c)
            much = c.align/math.sqrt(float(sim.q(charge).max()))
            p0, _ = ct.relax(sim, [much*x for x in charge], c.align)
        P, f = [[size*x for x in q] for q in P], rate(c.wavelength)
        faces = (sim.base.xv, sim.base.xc, sim.base.xc), (sim.base.xc, sim.base.xv, sim.base.xc), (sim.base.xc, sim.base.xc, sim.base.xv)
        if c.kind != "wave":        # a field free of divergence at the faces is the curl of one at the edges
            inside = sim.base._inverse(list(_yee_curl_B(*tube(faces, c, True)[0], 1/sim.h)), k2)
            B = [size*x for x in _yee_curl_E(*inside, 1/sim.h)]
        else:
            B = list(sim.base._inverse(list(_yee_curl_E(*(math.tau*f*x for x in P[1]), 1/sim.h)), k2))
    return sim, p0, P, f, B


def spin(wavelength=3., twist=1, n=128):
    """The loop's angular momentum in units of its energy over 2 pi times its frequency, as launched and in empty space.

    First as drawn, then with a magnetic field that has no ends, and then with an electric field that has none either."""
    c = Loop(wavelength, twist=twist, n=n)
    sim, p0, P, _, B = launch(c)
    faces = (sim.base.xv, sim.base.xc, sim.base.xc), (sim.base.xc, sim.base.xv, sim.base.xc), (sim.base.xc, sim.base.xc, sim.base.xv)
    judge, out = Judge(sim, p0), []
    drawn, magnetic = tube(sim.base.edges(), c)[0], tube(faces, c, True)[0]
    # How much smaller than the drawing the launched light is. P is the drawing with a part square to it taken out.
    size = sum(float((x*x).sum()) for x in P[0])/sum(float((x*y).sum()) for x, y in zip(P[0], drawn))
    for p, b in ((drawn, magnetic), (drawn, [x/size for x in B]), (P[0], B)):
        energy = sum(float((x*x).sum()) for x in [*p, *b])/2*sim.h**3
        out.append(judge.turning(p, b)*math.tau/wavelength/energy)
    return out


def overlap(sim, P, c):
    """Share of the light, by its size squared, that has the shape of light a charge can hold, whichever way that lies."""
    f, _, _, r, shape = fa.heavier_shape(c.beta, c.law, .9, .12)
    points = [np.meshgrid(*e, indexing="ij") for e in sim.base.edges()]
    total, own = sum(float((x*x).sum()) for q in P for x in q), 0.
    for axis in range(3):       # light that swings about each of the three axes
        X = []
        for i, x in enumerate(points):
            R = np.sqrt(sum(y*y for y in x))
            j, k = (axis+1) % 3, (axis+2) % 3
            part = {j: -x[k], k: x[j]}.get(i, 0*R)/np.maximum(R, 1e-9)
            X.append(torch.from_numpy(part*np.interp(R, r, shape, left=0, right=0)))
        size = sum(float((x*x).sum()) for x in X)
        own += sum(sum(float((x*y).sum()) for x, y in zip(X, q))**2 for q in P)/size
    return own/total


class Camera:
    """Keeps the light's energy on the sheet through the loop and on one across it, and how the pairs lie on the first."""

    def __init__(self, sim, c):
        self.sim, self.span, self.frames = sim, 5*radius(c.wavelength), []
        self.fine, self.coarse = np.linspace(-self.span, self.span, 51), np.linspace(-self.span, self.span, 21)

    def sheet(self, x, places, across=False):
        """x at the corners, between them by straight lines, on z = 0 (or y = 0)."""
        n, h = self.sim.n, self.sim.h
        s = (x[:, n//2, :] if across else x[:, :, n//2]).numpy()
        at = places/h+n/2
        i = np.floor(at).astype(int)
        u = at-i
        s = s[i]*(1-u)[:, None]+s[i+1]*u[:, None]
        return s[:, i]*(1-u)+s[:, i+1]*u

    def __call__(self, t, density, p):
        a = at_corners(p)
        self.frames.append((t, self.sheet(density, self.fine), self.sheet(density, self.fine, True), np.array([self.sheet(x, self.coarse) for x in a])))

    def pack(self):
        t, flat, across, pairs = zip(*self.frames)
        light, pairs = np.array([flat, across]), np.array(pairs)
        top = [float(max(x[0].max(), x[1].max())) for x in light.transpose(1, 0, 2, 3)]
        # Each frame of the light is stored over its own peak, as a square root, so that thin light still shows.
        q = np.rint(255*np.sqrt(np.clip(light, 0, None)/np.array(top)[None, :, None, None])).astype(np.uint8)
        size = float(abs(pairs).max())
        s = np.rint(127*np.sign(pairs)*np.sqrt(abs(pairs)/size)).astype(np.int8)
        pack = lambda x: base64.b64encode(gzip.compress(x.tobytes(), 9, mtime=0)).decode("ascii")
        return dict(t=[round(x, 3) for x in t], fine=len(self.fine), coarse=len(self.coarse), span=self.span, top=top, size=size, light=pack(q), pairs=pack(s))


def simulate(c: Loop, log=True, camera=False):
    from sim.williamson_fleming.gpu_torque import HeavyGPU
    from sim.williamson_fleming.gpu_backend import gpu_available
    began = time.perf_counter()
    sim, p0, P, f, B = launch(c)
    w = math.tau*f
    p = [a+b for a, b in zip(p0, P[0])]
    Pi = sim.momentum(B, fa.stiffness(sim.q(p), c.law)**c.beta)
    judge, engine = Judge(sim, p0), HeavyGPU(sim) if gpu_available("float64") else sim
    film = Camera(sim, c) if camera else None
    order = np.argsort(judge.r.ravel())
    r = judge.r.ravel()[order]
    norm = [sum(float((x*x).sum()) for x in q) for q in P]
    dot = lambda a, q, k: sum(float((x*y).sum()) for x, y in zip(a, q))/k
    rows, failed, done = [], None, 0
    for target in samples(c):
        try:
            if target > done:
                p, Pi = engine.advance(p, Pi, int(target-done))
        except FloatingPointError:
            failed = round(int(target)*c.step, 3)
            break
        done = target
        sim.B = None
        density = judge.density(p, Pi)
        s = np.cumsum(density.numpy().ravel()[order])*sim.h**3
        total, near = float(s[-1]), float(s[np.searchsorted(r, NEAR*radius(c.wavelength))-1])
        off, moving = [a-b for a, b in zip(p, p0)], _yee_curl_B(*sim.B, 1/sim.h)
        a, b = [dot(off, q, k) for q, k in zip(P, norm)], [dot(moving, q, k*w) for q, k in zip(P, norm)]
        # The part of the light that still has the pattern it was launched with, going the way it was sent
        onward = ((a[0]+b[1])**2+(a[1]-b[0])**2)/4
        rows.append([target*c.step, total, near, float(r[np.searchsorted(s, total/2)]), onward, judge.turning(p, Pi), math.sqrt(float(sim.q(p).max()))])
        if film:
            film(target*c.step, density, p)
        if log and len(rows) % 10 == 1:
            print("   ", *(f"{float(z):.5g}" for z in rows[-1]), f"{time.perf_counter()-began:.0f}s", flush=True)
    out = dict(config=asdict(c), solver=SOLVER, f=f, radius=radius(c.wavelength), overlap=overlap(sim, P, c), kept=getattr(sim, "kept", None),
               failed=failed, seconds=time.perf_counter()-began, rows=[[float(f"{z:.9g}") for z in r] for r in rows])
    return dict(out, film=film.pack()) if film else out


def leftover(c, listen=20., every=.05):
    """What is still near once the rest has gone: [turns of the light so far, share near, turns per T0, share above the ceiling].

    The pairs at 200 places near the middle are followed for `listen` T0 after the run. The rate is where their swinging, summed
    over the places, has its strongest peak. The last number is the share of that swinging, by its size squared, at rates no wave
    in open space can have."""
    from sim.williamson_fleming.gpu_torque import HeavyGPU
    from sim.williamson_fleming.gpu_backend import gpu_available
    sim, p0, P, f, B = launch(c)
    p = [a+b for a, b in zip(p0, P[0])]
    Pi = sim.momentum(B, fa.stiffness(sim.q(p), c.law)**c.beta)
    judge, engine = Judge(sim, p0), HeavyGPU(sim) if gpu_available("float64") else sim
    near = torch.from_numpy(judge.r < NEAR*radius(c.wavelength))
    first = float(judge.density(p, Pi).sum())
    pick = np.random.default_rng(1).choice(np.flatnonzero((judge.r < .45).ravel()), 200, replace=False)
    p, Pi = engine.advance(p, Pi, round(c.turns*c.wavelength/c.step))
    heard = []
    for _ in range(round(listen/every)):
        heard.append(np.concatenate([(a-b).numpy().ravel()[pick] for a, b in zip(p, p0)]))
        p, Pi = engine.advance(p, Pi, round(every/c.step))
    heard = np.array(heard)-np.mean(heard, axis=0)
    power = (abs(np.fft.rfft(heard*np.hanning(len(heard))[:, None], n=20*len(heard), axis=0))**2).sum(1)
    rates = np.fft.rfftfreq(20*len(heard), every)
    sim.B = None
    share = float(judge.density(p, Pi)[near].sum())/first
    return [c.turns+listen/c.wavelength, share, float(rates[power.argmax()]), float(power[rates > fa.band_top(sim.a)].sum()/power.sum())]


def guided(slow, both=True, turns=6, n=96, length=3.2):
    """Share of the light still near after 0, 1, 2... turns if light goes `slow` times slower along the path than elsewhere.

    This is a path drawn by hand, to see what it would take. Nothing here says why pairs would do it. Either the electric and
    the magnetic constant both rise there, by `slow`, or only the electric one does, by its square. The pairs' weight is left
    out, since this light turns far below the ceiling."""
    c = Loop(n=n, length=length)
    sim, _, P, _, B = launch(c)
    h, thick = sim.h, TUBE*radius(c.wavelength)

    def ease(points, k):
        x = np.meshgrid(*points, indexing="ij")
        d = np.hypot(np.hypot(x[0], x[1])-thick/TUBE, x[2])
        return torch.from_numpy(1/(1+(k-1)/(1+np.exp((d/thick-1.5)/.15))))
    faces = (sim.base.xv, sim.base.xc, sim.base.xc), (sim.base.xc, sim.base.xv, sim.base.xc), (sim.base.xc, sim.base.xc, sim.base.xv)
    F = [ease(e, slow if both else slow**2) for e in sim.base.edges()]
    M = [ease(e, slow if both else 1) for e in faces]
    p = P[0]
    if not both:    # the same wave lines up softer pairs more, and the ends that puts on the field lines are taken out
        k2 = sim.k2.clone()
        k2[0, 0, 0] = 1
        p = list(_yee_curl_B(*sim.base._inverse(list(_yee_curl_E(*(x/torch.sqrt(k) for x, k in zip(p, F)), 1/h)), k2), 1/h))
    pull = lambda p: _yee_curl_E(*(k*x for k, x in zip(F, p)), 1/h)
    push = lambda B: _yee_curl_B(*(k*x for k, x in zip(M, B)), 1/h)
    dt, per = .5*h, round(slow*c.wavelength/(.5*h))
    edge = [np.stack([abs(x) for x in np.meshgrid(*points, indexing="ij")]).max(0) for points in sim.base.edges()]
    keep = [torch.from_numpy(np.exp(-12*dt*np.clip((x-.78*length/2)/(.22*length/2), 0, 1)**2)) for x in edge]
    near = torch.from_numpy(np.sqrt(sum(x*x for x in np.meshgrid(*(sim.base.xv,)*3, indexing="ij"))) < NEAR*radius(c.wavelength))

    def share(p, B):
        corner = lambda x, i: (x+back(x, i))/2
        d = sum(corner(k*x*x, i) for i, (x, k) in enumerate(zip(p, F)))
        for i, (b, m) in enumerate(zip(B, M)):
            j, k = [e for e in range(3) if e != i]
            d = d+corner(corner(m*b*b, j), k)
        return float(d.sum()), float(d[near].sum())
    first, inside = share(p, B)
    out = [inside/first]
    B = [b-dt/2*x for b, x in zip(B, pull(p))]
    for step in range(1, turns*per+1):
        p = [(x+dt*y)*k for x, y, k in zip(p, push(B), keep)]
        new = [b-dt*x for b, x in zip(B, pull(p))]
        if step % per == 0:
            out.append(share(p, [(x+y)/2 for x, y in zip(B, new)])[1]/first)
        B = new
    return out


COLUMNS = ("t", "energy", "near", "half", "onward", "turning", "peak")
SHOWN = ("free/3", "charge/3", "ring", "free/2", "charge/2", "free/1", "charge/1", "strong", "strong/charge", "ring/strong", "back", "back/charge", "held")  # those with a film
LEFT = ("charge/3", "ring")     # and those whose leftover light is followed for longer
SLOW = (1, 2, 3, 4, 5, 7, 10, 14)   # how many times slower light goes on the path in guided()


def number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def whole(name, c, r):
    """Raise ValueError unless this run is finished, made with today's settings, and filmed if the lab shows it."""
    if not isinstance(r, dict) or r.get("solver") != SOLVER or r.get("config") != asdict(c):
        raise ValueError(f"{name} is missing, or was made with other settings or an older solver")
    rows, times = r.get("rows") or [], [round(k*c.step, 6) for k in samples(c)]
    if r.get("failed") is not None:
        times = [t for t in times if t < r["failed"]]
    if len(rows) < 2 or [round(row[0], 6) for row in rows] != times:
        raise ValueError(f"{name} didn't finish, or skips a time")
    if not all(len(row) == len(COLUMNS) and all(number(v) for v in row) for row in rows) or not all(number(r.get(k)) for k in ("f", "radius", "overlap")):
        raise ValueError(f"{name} holds numbers that aren't")
    if name in SHOWN:
        film = r.get("film") or {}
        if film.get("t") != [round(t, 3) for t in times] or len(film.get("top") or []) != len(times) or not all(number(film.get(k)) for k in ("span", "size")):
            raise ValueError(f"{name} has no film, or one with other times")
        for key, size in (("light", 2*film["fine"]**2), ("pairs", 3*film["coarse"]**2)):
            if len(gzip.decompress(base64.b64decode(film.get(key) or ""))) != size*len(times):
                raise ValueError(f"The film of {name} is damaged")


def check(data):
    """Raise ValueError unless every run and every extra set is here, whole, and made with today's settings."""
    runs, wanted = data.get("runs") or {}, dict(cases())
    if list(data.get("columns") or []) != list(COLUMNS) or data.get("near") != NEAR:
        raise ValueError("The loop results have the wrong columns or count a different region")
    if set(runs) != set(wanted):
        raise ValueError(f"The loop results lack or have too many of these runs: {sorted(set(runs) ^ set(wanted))}")
    for name, c in wanted.items():
        whole(name, c, runs[name])
    left, spins, slowed = data.get("left") or {}, data.get("spin") or [], data.get("slowed") or {}
    if set(left) != set(LEFT) or not all(len(q) == 4 and all(number(x) for x in q) for q in left.values()):
        raise ValueError("The loop results lack what is left at the end")
    if [q[0] for q in spins if q] != [1, -1, 2] or not all(len(q) == 4 and all(number(x) for x in q) for q in spins):
        raise ValueError("The loop results lack the loops' spin")
    if set(slowed) != {"both", "electric"} or not all([q[0] for q in rows if q] == list(SLOW) and all(len(q) == 8 and all(number(x) and 0 <= x <= 1 for x in q[1:]) for q in rows) for rows in slowed.values()):
        raise ValueError("The loop results lack the paths drawn by hand, on which light goes slower")


def path(name):
    return fr.CACHE/f"loop_{name.replace('/', '_')}.json"


def fresh(name, c):
    try:
        whole(name, c, json.loads(path(name).read_text(encoding="utf-8")))
    except (OSError, EOFError, ValueError, TypeError, KeyError):
        return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true", help="keep runs already in the cache")
    parser.add_argument("--only", nargs="*", help="names of the runs to do")
    parser.add_argument("--left", nargs="*", default=[], help="names of the runs to follow for longer, to hear what stays")
    parser.add_argument("--slow", action="store_true", help="only see what a path drawn by hand would keep, on the processor")
    args = parser.parse_args()
    todo = dict(cases())
    if args.slow:
        fr.save(path("slowed"), dict(solver=SOLVER, slowed={key: [[s, *guided(s, key == "both")] for s in SLOW] for key in ("both", "electric")}))
        return
    for name in args.left:
        fr.save(path("left_"+name), dict(solver=SOLVER, config=asdict(todo[name]), left=leftover(todo[name])))
    for name in [] if args.left else args.only or todo:
        if args.reuse and fresh(name, todo[name]):
            continue
        print(name, flush=True)
        r = simulate(todo[name], camera=True)
        fr.save(path(name), r)
        print(f"{name}: {r['rows'][-1][2]/r['rows'][0][1]:.4f} of the light still near, turning {r['rows'][0][5]*math.tau*r['f']/r['rows'][0][1]:.3f}, shape {r['overlap']:.5f}, {r['seconds']:.0f} s", flush=True)
    if not args.only and not args.left:
        runs = {name: json.loads(path(name).read_text(encoding="utf-8")) for name in todo}
        for name in set(runs)-set(SHOWN):
            runs[name].pop("film", None)
        spins = [[twist, *(float(f"{x:.6g}") for x in spin(twist=twist))] for twist in (1, -1, 2)]
        left = {}
        for name in LEFT:
            r = json.loads(path("left_"+name).read_text(encoding="utf-8"))
            if r["solver"] != SOLVER or r["config"] != asdict(todo[name]):
                raise SystemExit(f"What is left of {name} was heard with other settings. Run again with --left {name}.")
            left[name] = [float(f"{x:.6g}") for x in r["left"]]
        slowed = json.loads(path("slowed").read_text(encoding="utf-8"))
        if slowed["solver"] != SOLVER:
            raise SystemExit("The paths drawn by hand are from an older version. Run again with --slow.")
        slowed = {key: [[s, *(float(f"{x:.5g}") for x in shares)] for s, *shares in rows] for key, rows in slowed["slowed"].items()}
        data = dict(columns=COLUMNS, near=NEAR, spin=spins, left=left, slowed=slowed, runs=runs)
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
