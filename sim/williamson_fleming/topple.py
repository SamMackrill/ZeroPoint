"""Does its spin last? A knock for our electron, with nothing that keeps it round.

The electron in both.py was made to look the same all round its axis, with a given amount of turning, the count. In along.py and meet.py it was let go in full space, but never for long, and nobody asked how it is turned.
Here one is knocked to one side and left alone for a long time. The rules keep the count. They also keep all of the spin, but not in the electron: waves can carry it off.

What is new next to along.py: the charge may leave the axis, so the edges of the grid must hear where its field comes from now, and what sort of magnet it has. We read both off the fields far out (`Loose.outside`), every now and then.

    python -m sim.williamson_fleming.topple        all of it, then packed for the lab
"""
from __future__ import annotations

import base64
import io
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from .along import Moving
from .both import COMPTON, F, HBAR, HOLD, Thing, cross, cut, seen, square, tidy, times, turn, undo
from .meet import Two, filed

OUT = Path(__file__).with_name("output")/"topple.json"
SLACK = 2.2                                                    # how many places off the middle of the grid the charge may get, before the grid moves. It goes round in small circles, and the grid needn't.


def patterns(x):
    """The patterns that a field in empty space can have, with two, three and four ends or so: how strong each is at x, and how it changes there along each way"""
    a, b, c = x
    o, one = 0*a, 1+0*a
    return [[(a, (one, o, o)), (b, (o, one, o)), (c, (o, o, one))],
            [(a*b, (b, a, o)), (b*c, (o, c, b)), (c*a, (c, o, a)), (a*a-b*b, (2*a, -2*b, o)), (2*c*c-a*a-b*b, (-2*a, -2*b, 4*c))],
            [(a*b*c, (b*c, a*c, a*b)), (a*(b*b-c*c), (b*b-c*c, 2*a*b, -2*a*c)), (b*(c*c-a*a), (-2*a*b, c*c-a*a, 2*b*c)), (c*(a*a-b*b), (2*a*c, -2*b*c, a*a-b*b)),
             (a*(2*a*a-3*b*b-3*c*c), (6*a*a-3*b*b-3*c*c, -6*a*b, -6*a*c)), (b*(2*b*b-3*a*a-3*c*c), (-6*a*b, 6*b*b-3*a*a-3*c*c, -6*b*c)), (c*(2*c*c-3*a*a-3*b*b), (-6*a*c, -6*b*c, 6*c*c-3*a*a-3*b*b))]]


class Loose(Moving):
    """One that may turn any way. `shift` is how far from the middle of the charge the electric field seems to come from, and `up` the magnet. `ways` is the spin that it should have, and `rub` how much the walls of the hole rub."""
    misfit, mend = Two.misfit, Two.mend

    def __init__(self, look, n, m, h, hold, magnet=0., off=0., ways=HBAR/2, rub=0.):
        self.shift, self.ways, self.rub = torch.tensor([0., 0., off], dtype=F), ways, rub
        super().__init__(look, n, m, h, hold, magnet=1., off=off)
        self.up, self.away = torch.tensor([0., 0., magnet], dtype=F), False          # is what is on the card newer than what we have here?
        if self.card and not self.card.context.has_fp64:          # what we read far out needs double precision
            self.card = None

    def source(self):
        return self.middle()+self.shift

    def turn_up(self):
        """(What `up` is, we read off the fields.)"""

    def follow(self):
        """As in `Space`, but on the new edges that stick out the wheels stand still and haven't turned. After a long time those near the walls have turned far, each about its own axis. A copy of the last ones would then tear the field."""
        for a, x in enumerate(self.middle().tolist()):
            if abs(x) < SLACK:
                continue
            ahead, k = x > 0, a+1
            last_u, last_e = (q[a].narrow(k, q[a].shape[k]-1 if ahead else 0, 1).clone() for q in (self.u, self.e))

            def move(f):
                n = f.shape[k]
                return torch.cat([f.narrow(k, 1, n-1), f.narrow(k, n-1, 1)] if ahead else [f.narrow(k, 0, 1), f.narrow(k, 0, n-1)], k)
            self.p, self.w, self.s, self.v = (move(f) for f in (self.p, self.w, self.s, self.v))
            self.u, self.e = [move(f) for f in self.u], [move(f) for f in self.e]
            end = self.u[a].shape[k]-1 if ahead else 0
            self.u[a].narrow(k, end, 1).copy_(torch.cat([torch.ones_like(last_u[:1]), torch.zeros_like(last_u[1:])]))
            self.e[a].narrow(k, end, 1).copy_(turn(undo(last_u), last_e) if ahead else last_e)
            self.slid[a] += 1 if ahead else -1

    # --- What it looks like from far off -------------------------------------------------------------
    def through(self):
        """The electric field through each square, and the magnetic one along each edge, both along the way that the pairs point"""
        electric, magnetic = [], []
        for a in range(3):
            b, c = (a+1) % 3, (a+2) % 3
            one, two = times(cut(self.u[b], c, 3), cut(self.u[c], b, 3, 1)), times(cut(self.u[c], b, 3), cut(self.u[b], c, 3, 1))
            turned = times(one, undo(two))
            low, high = cut(self.p, c, 3), cut(self.p, c, 3, 1)
            pairs = cut(low, b, 3)+turn(cut(self.u[b], c, 3), cut(low, b, 3, 1))+turn(cut(self.u[c], b, 3), cut(high, b, 3))+turn(one, cut(high, b, 3, 1))
            electric.append(-2*torch.sign(turned[0])*(turned[1:]*pairs/4).sum(0))
            magnetic.append((self.e[a]*(cut(self.p, a, 3)+turn(self.u[a], cut(self.p, a, 3, 1)))/2).sum(0))
        return electric, magnetic

    def outside(self, mid=None, fields=None):
        """What the fields are like far out, for the electric and for the magnetic one: how much charge, how strong the two ends of it are (a vector), and how much of the field that leaves out. We fit all that we know a field in empty space can do, with what comes from inside and what comes from the walls. `mid` is the middle of the charge, and `fields` what the card says about the places in `rings`."""
        rings = self.rings()
        mid = self.middle() if mid is None else mid
        if fields is None:
            fields = [torch.cat([f.flatten()[some] for f, (some, _, _) in zip(field, ring)]) for field, ring in zip(self.through(), rings)]
        k, out = self.n/2-7, []
        for ring, want in zip(rings, fields):
            rows = []
            for a, (_, _, x) in enumerate(ring):
                y = x-mid[:, None]
                r = torch.sqrt(square(y))
                cols = [y[a]/r**3]
                for ends, row in enumerate(patterns(y/k), 1):
                    near, far = (r/k)**(-2*ends-1), (2*ends+1)*y[a]/k*(r/k)**(-2*ends-3)
                    for g, slope in row:
                        cols += [(far*g-slope[a]*near)/k**2, slope[a]/k**2]
                rows.append(torch.stack(cols, 1))
            A = torch.cat(rows)
            fit = torch.linalg.solve(A.T@A, A.T@want)
            out.append((float(fit[0]), fit[[1, 3, 5]]*k, float(torch.sqrt(square((A@fit-want)[None]).sum()/square(want[None]).sum()))))
        return out

    def rings(self, inner=.7, many=8000):
        """Where we look at the fields: about so many squares (or edges) along each way, all between `inner` of the way to the walls and just in front of them. For each way, which of its squares they are, what the card calls them, and where they are."""
        if not hasattr(self, "_rings"):
            n, k, self._rings = self.n, self.n/2-7, []
            site = torch.arange(n**3).reshape(n, n, n)
            for kind in (0, 1):
                ring = []
                for a in range(3):
                    b, c = (a+1) % 3, (a+2) % 3
                    f = lambda q: cut(q, a, 3) if kind else cut(cut(q, b, 3), c, 3)
                    x, here = f(self.x).clone(), f(site).flatten()
                    for q in (a,) if kind else (b, c):
                        x[q] += .5
                    r = torch.sqrt(square(x)).flatten()
                    some = torch.nonzero((r < k) & (r > inner*k))[:, 0]
                    some = some[torch.randperm(len(some), generator=torch.Generator().manual_seed(1))[:many].sort().values]
                    ring.append((some, (6*here[some]+2*a+kind).to(torch.int32), x.reshape(3, -1)[:, some]))
                self._rings.append(ring)
            self._where = torch.cat([w for ring in self._rings for _, w, _ in ring]).numpy()
        return self._rings

    def look_far(self, mid=None, fields=None):
        (charge, ends, _), (_, magnet, _) = self.outside(mid, fields)
        self.shift, self.up = ends/charge, -4*math.pi*magnet     # (a wheel takes the other way round, so this field has the other sign, as in `Moving.beyond`)

    # --- As time goes on -----------------------------------------------------------------------------
    def go(self, time, dt=.25, every=8., back=True):
        """The walls hear of it every `every` units of 1/m where the charge is and what its fields are like, and whenever the grid moves. With `back` false, everything stays on the card until we need it here (`fetch`)."""
        left, every, end = round(time/dt), max(8, round(every/self.m/dt)), self.time+round(time/dt)*dt
        if self.card and not self.away:
            self.card.load(self)
        self.away, k = bool(self.card), every
        while left:
            if k >= every:
                self.hear()
                k = 0
            step = min(left, 40, every-k)
            if self.card:
                self.card.go(step, dt)
            else:
                self.steps(step, dt)
            left, k = left-step, k+step
            mid = (self.card or self).middle()
            if float(mid.abs().max()) >= SLACK:
                if self.card:
                    for a, x in enumerate(mid.tolist()):
                        for _ in range(math.floor(abs(x)-SLACK)+1):
                            self.card.slide(a, x > 0)
                            self.slid[a] += 1 if x > 0 else -1
                else:
                    self.follow()
                k = every
        self.time = end
        return self.fetch() if back else self

    def hear(self):
        """Tell the walls"""
        if not self.card:
            self.look_far()
            self.beyond()
            return
        many = [sum(len(some) for some, _, _ in ring) for ring in self.rings()]
        mid = self.card.middle()
        self.look_far(mid, self.card.field_at(self._where).split(many))
        self.card.walls_of([(1., mid, mid+self.shift, torch.zeros(3, dtype=F), self.up)])

    def fetch(self):
        """Everything back from the card. It keeps the turns in single precision, so they aren't quite of length one, and that would show in the energy."""
        if self.away:
            self.card.save(self)
            self.u, self.away = [u/torch.sqrt(square(u)) for u in self.u], False
        return self

    def steps(self, k, dt):
        """The same without a graphics card"""
        slow = 1/(1+.5*dt*self.rim)
        for _ in range(k):
            way = self.p/torch.sqrt(square(self.p)).clamp(1e-9)
            super().step(dt, slow)
            less = self.rub*dt*(self.w*way).sum(0)*way          # (the places have gone their step already)
            self.w, self.p = self.w-less, self.p-dt*less

    # --- What it is like -----------------------------------------------------------------------------
    def count(self):
        return float(times(undo(self.s), self.v)[3].sum())

    def knock(self, much, way=(.3, 1., .5)):
        """More of the wave on one side than on the other, but as much count as before. The fields must fit to the wave again (`mend`), and that changes the count a little, so go over it a few times."""
        self.fetch()
        begin, x = self.count(), self.x-self.heart()[:, None, None, None]
        more = 1+much*sum(w*torch.tanh(self.m*q/2) for w, q in zip(way, x))
        self.s, self.v = self.s*more, self.v*more
        for _ in range(25):
            less = math.sqrt(begin/self.count())
            self.s, self.v = self.s*less, self.v*less
            self.mend()
            if abs(self.count()/begin-1) < 1e-4:
                break
        return self

    def thick(self):
        """How much energy there is at each place. What is on an edge or a square we share out among its ends or corners."""
        m2, pp, ss = self.m**2, square(self.p), square(self.s)
        e = .5*m2*square(self.w)+.5*square(self.v)+m2*self.h**2/8*(pp-1)**2+.5*self.hold**2*pp*ss
        for a in range(3):
            b = (a+1) % 3
            edge = .5*m2*square(cut(self.p, a, 3)-turn(self.u[a], cut(self.p, a, 3, 1)))+.5*square(cut(self.s, a, 3)-self.along(self.u, self.s, a))+.5*square(self.e[a])
            one, two = times(cut(self.u[a], b, 3), cut(self.u[b], a, 3, 1)), times(cut(self.u[b], a, 3), cut(self.u[a], b, 3, 1))
            around = 4*(1-(one*two).sum(0))
            for i in (0, 1):
                cut(e, a, 3, i).add_(edge/2)
                for j in (0, 1):
                    cut(cut(e, a, 3, i), b, 3, j).add_(around/4)
        return e

    def row(self, rate):
        """What it is like now, in units of 1/m and m (`WHAT`). A little of the wave gets lost at the walls, with its energy. We put that back in, or it would look as if the electron itself had got lighter."""
        m = self.m
        if self.away:
            many = [sum(len(some) for some, _, _ in ring) for ring in self.rings()]
            mid = self.card.middle()
            (charge, ends, _), sums = self.outside(mid, self.card.field_at(self._where).split(many))[0], torch.from_numpy(self.card.measure_one(self))
            energy, count, much, heart, (xx, yy, zz, xy, yz, zx), along, spin = *sums[:3], sums[3:6]/sums[2], sums[6:12], sums[12:15], sums[15:]
            shape = torch.stack([xx, xy, zx, xy, yy, yz, zx, yz, zz]).reshape(3, 3)/much-torch.outer(heart, heart)
            energy, count, spin = float(energy), float(count), (spin-torch.linalg.cross(heart, along)).tolist()
        else:
            (charge, ends, _), heart, mid, ss = self.outside()[0], self.heart(), self.middle(), square(self.s)
            x = self.x-heart[:, None, None, None]
            shape, energy, count, spin = torch.einsum("axyz,bxyz,xyz->ab", x, x, ss)/ss.sum(), self.energy(), self.count(), self.runs()[1]
        (sizes, axes), self.at = torch.linalg.eigh(shape), heart
        return [self.time*m, energy/m+(2*self.ways-count)*rate/2, count/2/self.ways, *(q/self.ways for q in spin), *((ends/charge+mid-heart)*m).tolist(), *(sizes.sqrt()*m).tolist(), *axes[:, 2].tolist(), charge]


# --- The runs ------------------------------------------------------------------------------------
# All in units of 1/m and m. One spin of ½ is `spin` in the solver's units, and says how strong the charge is: an electron's for HBAR/2 (both.py).
RAW = Path(os.environ.get("TOPPLE_RAW", OUT.with_name("topple_raw")))
MADE = 1                                                       # goes up if the runs would come out differently, so that old and new ones don't get mixed
WHAT = "time energy count jx jy jz x y z short middle long ax ay az charge".split()
AT = {k: i for i, k in enumerate(WHAT)}
LONG = 3000.                                                   # how long we follow most of them, in units of 1/m
PLACES, STEP, FAST = 16, 1.15, .5                              # a film has so many places each way, so far from each other, and shows energy that runs at up to this part of light speed


def settled(spin, h, hold, n, m):
    """The round one at rest, on a grid of its own that reaches into the corners of the box: what it is like, and what `seen` gives"""
    file = RAW/f"one_{spin:g}_{h:g}_{hold:g}_{n}_{m:g}.pt"
    if file.exists():
        return torch.load(file)
    wide = 6 if spin > 600 else 4 if spin >= 40 else 2.5
    t = Thing(math.ceil(.71*n)+6, m, h*m, hold*m).mix(1, wide).settle(spin, tol=2e-5).centred(tol=2e-5)
    out = t.report(), seen(t)
    file.parent.mkdir(exist_ok=True)
    torch.save(out, file)
    return out


def shot(s, full, top):
    """A picture in three dimensions round the middle of the wave, in 8 bits: how much of the wave there is (the root of its share of `full`), and how fast the energy runs along x, y and z. Next to nothing runs where there is next to no energy (`top` is the most there was anywhere at the start), so there we let it fade."""
    at = (torch.arange(PLACES, dtype=F)-(PLACES-1)/2)*STEP/s.m
    where = torch.stack(torch.meshgrid(at, at, at, indexing="ij"), -1)+(s.at if s.away else s.heart())+(s.n-1)/2
    if s.away:
        f = torch.from_numpy(s.card.shot_one(s, where.reshape(-1, 3).numpy(), full, 2e-3*top)).double().T
        f = torch.cat([f[3:], .5+.5*f[:3]/FAST])
    else:
        flow, wave = torch.stack(s.flow())/(s.thick()+2e-3*top), torch.sqrt(square(s.s)/full)[None]
        f = torch.nn.functional.grid_sample(torch.cat([wave, .5+.5*flow/FAST])[None], where.flip(-1)[None]*2/(s.n-1)-1, align_corners=True)[0]
    return base64.b64encode(torch.floor(255.99*f.clamp(0, 1)).numpy().astype("u1").tobytes()).decode()


def pause(h, hold, m, most):
    """The longest step in time that is safe where there is as much as `most` of the wave. The more there is of it, the faster the pairs there swing back."""
    return min(.25, .75/hold/m, 1.6/math.sqrt(12+(h*m)**2+hold**2*most))


def ride(spin=HBAR/2, h=1., hold=HOLD, n=176, m=.25, knock=0., long=LONG, tick=100., calm=0, rub=0., film=False):
    """One that is let go. It gets its knock after `calm` ticks."""
    torch.set_num_threads(int(os.environ.get("TOPPLE_THREADS", 3)))
    r, look = settled(spin, h, hold, n, m)
    s, begun = Loose(look, n, m, h*m, hold*m, magnet=r["magnet"]/m, off=r["off"]/m, ways=spin, rub=rub), time.time()
    full, top, rows, shots = float(square(s.s).max()), float(s.thick().max()), [], []
    dt = pause(h, hold, m, full*(1+knock)**2.7)
    s.mend()                                                    # laid on this grid, its fields don't quite fit to the wave. What is left over would act like a thing of its own, nailed to the grid.
    tick, before = round(tick/m/dt/8)*8*dt, s.row(r["rate"])
    while True:
        if knock and len(rows) == calm:
            before = s.row(r["rate"])
            s.knock(knock)
        rows.append(s.row(r["rate"]))
        if film:
            shots.append(shot(s, full, top))
        if s.time*m >= long-1e-6:
            break
        s.go(tick, dt, back=False)
    print(f"{time.time()-begun:5.0f} s", dict(spin=spin, h=h, hold=hold, n=n, m=m, knock=knock, rub=rub), "energy", *(round(q[1], 1) for q in (before, rows[calm], rows[-1])), "spin", *(round(turns(q), 3) for q in rows[::max(1, len(rows)//8)]), flush=True)
    return dict(start={k: r[k] for k in ("energy", "rate", "size", "off", "magnet")}, spin=spin, h=h, hold=hold, n=n, m=m, knock=knock, calm=calm, before=before, rows=rows, magnet=(s.up*m).tolist(), film=shots)


def turns(row):
    """How much spin it has, over what it should have"""
    return math.sqrt(sum(row[AT[k]]**2 for k in ("jx", "jy", "jz")))


# What each run is, by name. Those that share a name before the / are drawn together.
# On a coarse grid one that has toppled loses its spin much too fast (`check`), so the places lie close together.
RUNS = {
    **{f"check/{k}": dict(knock=.6, n=n, m=m, long=6000) for k, n, m in (("coarse", 64, .8), ("wide", 128, .5), ("fine", 128, .35), ("finest", 176, .25), ("narrow", 96, .5))},
    **{f"film/{k}": dict(tick=9.6, calm=10, film=True, **q) for k, q in dict(light=dict(knock=.25, long=2000), hard=dict(knock=.6, long=4000), rubbed=dict(knock=.6, rub=.03, long=4000), strong=dict(spin=40, knock=.6, long=2000, n=128)).items()},
    **{f"knock/{q:g}": dict(knock=q, long=2000) for q in (0, .1, .2, .3, .4, .5, .6, .8)},
    "weight/slow": dict(knock=.6, rub=.02, long=9000, n=128, m=.35),
    **{f"charge/{q:g}": dict(spin=q, knock=.6, n=128, m=m) for q, m in ((250, .3), (100, .25), (40, .25), (20, .2))},
    **{f"rule/{h:g}/{k:g}": dict(h=h, hold=k, knock=.6, n=128, m=m) for h, k, m in ((2.5, 3, .35), (1, 8, .25), (6, 8, .25))},
}


def run(raw, jobs=RUNS, make=ride, made=MADE):
    """All of the runs, one after another. Each is written to the file `raw` once it has ended, so that one can stop and go on."""
    done = json.loads(raw.read_text()) if raw.exists() else dict(made=made, runs={})
    if done.get("made") != made:
        raise ValueError(f"The runs in {raw} were made by older rules. Leave them, and set TOPPLE_RAW to a new folder.")
    for name, job in jobs.items():
        if name not in done["runs"]:
            print(name, end=" ", flush=True)
            done["runs"][name] = make(**job)
            raw.parent.mkdir(exist_ok=True)
            raw.write_text(json.dumps(done))
    return {name: done["runs"][name] for name in jobs}


# --- For the browser -------------------------------------------------------------------------------
SET = dict(hold=HOLD, compton=COMPTON, electron=HBAR/2, rows=WHAT, places=PLACES, step=STEP, fast=FAST)
ELECTRON = 510.99895                                           # keV


def sheets(film, fine=(82, 60, 60, 60)):
    """The four things that each `shot` of a film gives, as four big pictures (WebP). Each frame is a row in them: the slices through it from one side to the other, side by side."""
    from PIL import Image
    n, out = PLACES, []
    shots = np.stack([np.frombuffer(base64.b64decode(q), "u1").reshape(4, n, n, n) for q in film])
    for k, quality in enumerate(fine):
        file = io.BytesIO()
        Image.fromarray(shots[:, k].transpose(0, 2, 1, 3).reshape(len(film)*n, n*n)).save(file, "WEBP", quality=quality, method=6)
        out.append(base64.b64encode(file.getvalue()).decode())
    return out


def strong(r):
    """How strong the charge is, in electron ones"""
    return math.sqrt(HBAR/2/r["spin"])


def left(r, last=5):
    """How much of its spin is left at the end, on average over the last rows"""
    rows = r["rows"][-last:]
    return sum(turns(q) for q in rows)/len(rows)/turns(r["before"])


def weighs(r, last=5):
    """What it weighs at the end, next to before its knock"""
    rows = r["rows"][-last:]
    return sum(q[AT["energy"]] for q in rows)/len(rows)/r["before"][AT["energy"]]


def brings(r):
    """How much energy the knock brings with it, in keV, for one that weighs what an electron does"""
    return (r["rows"][r["calm"]][AT["energy"]]/r["before"][AT["energy"]]-1)*ELECTRON


def lies(r, last=5):
    """How its longest side lies to its spin at the end, in degrees: 0 for one that is upright, 90 for one that has toppled"""
    of = lambda q: math.degrees(math.acos(min(1, abs(sum(q[AT["a"+k]]*q[AT["j"+k]] for k in "xyz"))/turns(q))))
    return sum(map(of, r["rows"][-last:]))/last


def pace(r):
    """How fast its longest side goes round its spin, in radians in a time of 1/m: the average over the last half of a film"""
    rows, all = r["rows"][len(r["rows"])//2:], 0.
    for p, q in zip(rows, rows[1:]):
        one, two = (torch.tensor([row[AT["a"+k]] for k in "xyz"], dtype=F) for row in (p, q))
        up = torch.tensor([p[AT["j"+k]] for k in "xyz"], dtype=F)/turns(p)
        one, two = one-(one@up)*up, two-(two@up)*up
        all += math.asin(max(-1, min(1, float(torch.sign(one@two)*(torch.linalg.cross(one, two)@up)/one.norm()/two.norm()))))
    return all/(rows[-1][0]-rows[0][0])


def slips(r, high=.71, low=.6):
    """How much of a spin of ½ one that has toppled loses in a time of 1000/m, while it has between `high` and `low` of it: a straight line through the rows (least squares), or None if there are too few"""
    rows = [(q[AT["time"]], turns(q)) for q in r["rows"]]
    first = next((i for i, q in enumerate(rows) if q[1] < high), len(rows))
    rows = rows[first:next((i for i, q in enumerate(rows) if q[1] < low), len(rows))]
    if len(rows) < 5:
        return None
    x, y = (np.array(q) for q in zip(*rows))
    return -1000*float(((x-x.mean())*(y-y.mean())).sum()/((x-x.mean())**2).sum())


def longer(r, last=5):
    """How much longer its longest side is than the next one, at the end"""
    return sum(q[AT["long"]]/q[AT["middle"]] for q in r["rows"][-last:])/last


def pack(runs):
    """What the lab needs"""
    about = lambda r: dict(start={k: r["start"][k] for k in ("energy", "size", "off")}, n=r["n"], m=r["m"], spin=r["spin"], strong=strong(r), calm=r["calm"], before=r["before"], brings=brings(r))
    ends = lambda r: dict(**about(r), left=left(r), weighs=weighs(r), lies=lies(r), longer=longer(r))
    group = lambda name: [r for k, r in runs.items() if k.startswith(name+"/")]
    few = lambda r: [[q[AT["time"]], turns(q)/turns(r["before"]), q[AT["energy"]]/r["before"][AT["energy"]]] for q in r["rows"]]
    return tidy(dict(set=SET, films={k.split("/")[1]: dict(**about(r), rows=r["rows"], pace=pace(r), weighs=weighs(r), sheets=sheets(r["film"])) for k, r in runs.items() if k.startswith("film/")},
                     knocks=[dict(**ends(r), knock=r["knock"], rows=few(r)) for r in group("knock")],
                     slow=dict(n=runs["weight/slow"]["n"], m=runs["weight/slow"]["m"], rows=few(runs["weight/slow"])), charges=[ends(r) for r in group("charge")], rules=[dict(**ends(r), h=r["h"], hold=r["hold"]) for r in group("rule")],
                     checks=[dict(name=k.split("/")[1], n=r["n"], m=r["m"], slips=slips(r), rows=few(r)) for k, r in runs.items() if k.startswith("check/")]))


def check(data):
    """Raise ValueError unless every number and picture the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for one that topples are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for one that topples are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def about(r):
        need(number(r["n"], 8) and number(r["m"], .01, 1) and all(number(r["start"][k], 0) for k in ("energy", "size")) and number(r["start"]["off"]) and number(r["spin"], 1) and number(r["strong"], .9) and number(r["brings"], -1), "what one is like is missing")
        need(len(r["before"]) == len(WHAT) and all(map(number, r["before"])) and .9 < turns(r["before"]) < 1.05, "what one was like before its knock is missing")

    def over_time(rows, wide=3):
        need(len(rows) > 5 and all(len(q) == wide and all(map(number, q)) for q in rows) and all(q[0] > p[0] for p, q in zip(rows, rows[1:])), "part of a run is missing")
    need(isinstance(data, dict) and set(data) == {"set", "films", "knocks", "slow", "charges", "rules", "checks"}, "something is missing")
    need(data["set"] == tidy(SET), "they were made in another world")
    named = lambda part: {k.split("/", 1)[1]: q for k, q in RUNS.items() if k.startswith(part+"/")}
    need(set(data["films"]) == set(named("film")), "a film is missing")
    for name, job in named("film").items():
        r = data["films"][name]
        about(r)
        over_time(r["rows"], len(WHAT))
        need(number(r["pace"]) and number(r["weighs"], .9, 1.1), "how fast one goes round, or what it weighs, is missing")
        need(r["calm"] == job["calm"] and abs(r["rows"][-1][0]-job.get("long", LONG)) < 10, "a film stops too soon")
        # (The waves that the knock stirs up shake the fields far out by a few parts in a hundred as they go by, and with them our reading of the charge.)
        need(all(.97 < q[AT["count"]] < 1.01 and .9 < q[AT["charge"]] < 1.1 for q in r["rows"]) and all(.97 < q[AT["charge"]] < 1.03 for q in r["rows"][len(r["rows"])//2:]), "one has lost its charge, or some of its count")
        need(len(r["sheets"]) == 4 and all(filed(text) == [PLACES**2, PLACES*len(r["rows"])] for text in r["sheets"]), "part of a film is missing, or can't be read")
    for part, key in (("knocks", "knock"), ("charges", "charge"), ("rules", "rule")):
        need(len(data[part]) == len(named(key)), "a run is missing")
        for r in data[part]:
            about(r)
            need(number(r["left"], 0, 1.1) and number(r["weighs"], .9, 1.1) and number(r["lies"], 0, 90) and number(r["longer"], 1, 3), "how one ends is missing")
    need([q["knock"] for q in data["knocks"]] == [q["knock"] for q in named("knock").values()], "a knock is missing")
    for q in data["knocks"]:
        over_time(q["rows"])
    need((data["slow"]["n"], data["slow"]["m"]) == (RUNS["weight/slow"]["n"], RUNS["weight/slow"]["m"]), "the slow one is another run")
    over_time(data["slow"]["rows"])
    need({q["name"]: (q["n"], q["m"]) for q in data["checks"]} == {k: (q["n"], q["m"]) for k, q in named("check").items()}, "a check is missing")
    for q in data["checks"]:
        need(q["name"] == "coarse" and q["slips"] is None or number(q["slips"], 0, 1), "how fast one loses its spin is missing")
        over_time(q["rows"])


if __name__ == "__main__":
    kept = pack(run(RAW/"runs.json"))
    check(kept)
    OUT.write_text(json.dumps(kept, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
