"""What could keep two electrons apart? Ray Fleming's second charge.

In meet.py two alike melt into one as soon as they come near. Fleming says that there is a second charge besides the electric one, the matter charge: matter pushes matter away, and pulls antimatter in. An electron and a proton have the same amount of it. He gives it the same rules as Maxwell's, and the same strength as the electric charge ("The Zero-Point Universe", chapters 12, 14 and 15).
Here the wave in each of ours gets one. What makes the charge is the count: which way its pairs turn, and how much. That is ours to choose. So an electron and a positron have opposite ones, as Fleming wants.

The field is one number on each edge, t, and one at each place, x. The next place's wave looks turned by t about its own axis, and that is all it does:

    ½|s - u s' exp(k t)|²   instead of   ½|s - u s'|²
    energy of the field = (½|rate of t|² + ½|turns of t round a square|² + ½ (|rate of x|² + |x' - x + t|²)/reach²) / strength

Without `reach` it would be Maxwell's field once more. With it, the push fades beyond that distance.

    python -m sim.williamson_fleming.apart        all of it, then packed for the lab
"""
from __future__ import annotations

import base64
import json
import math
import os
import time
from pathlib import Path

import numpy as np
import torch

from . import gpu_both
from .both import COMPTON, F, HBAR, HOLD, TAU, Thing, axis, cross, cut, pure, seen, square, tidy, times, turn, undo
from .meet import COLS, Two, filed, poles, sheets

OUT = Path(__file__).with_name("output")/"apart.json"
LAG = 1                                                        # near the walls we take the mean of the second field over this long, times how far it reaches
ELECTRIC = (4*math.pi)**2/HBAR**2                              # as strong as this, two electrons push each other as hard as their electric charges do


class Matter(Thing):
    """A charge with a wave in it, and with the second charge as well. `strong` is how strongly it pushes, and `reach` how far, in steps. (t.b is how x changes, t.beta twice t round the axis, both for a wave that turns by 1 in a unit of time.)"""
    def __init__(self, *some, strong=1e-9, reach=10., **more):
        super().__init__(*some, **more)
        self.strong, self.reach = 4*strong, reach              # the wave turns by half of what a pair turns
        self.beta, self.a = torch.zeros_like(self.r), torch.zeros(4, *self.r.shape, dtype=F)

    def fields(self):
        return [*super().fields(), self.beta]

    def take(self, x):
        *x, self.beta = x
        super().take(x)

    def counting(self, s):
        return times(s, self.k)*(1-self.a[3])

    def round(self, H, s):
        return times(pure(H), s)-times(s, self.k)*(1-self.beta)

    def still(self, p, s, H, ur, uz, beta, parts=False):
        keep, self.beta = self.beta, beta
        e = super().still(p, s, H, ur, uz, True)
        self.beta = keep
        e["second"] = .5/self.strong*(sum((TAU/self.dist[a]*(cut(beta, a, 2)-cut(beta, a, 2, 1))**2).sum() for a in (0, 1))+(2*TAU/self.r[0]*beta[0]**2).sum()+(TAU/self.r*beta**2).sum()/self.reach**2)
        return e if parts else sum(e.values())

    def moving(self, p, s, H, ur, uz, beta, a):
        a, b, u = a[:3], a[3], (ur, uz)
        t = (self.site*self.m**2*square(cross(a, p))).sum()+.25*(self.site*square(times(pure(a), s)-times(s, self.k)*(1-b))).sum()+(TAU/self.r*square(cross(H, a))).sum()
        t = t+sum((self.edge[c]*square(cut(a, c, 2)-turn(u[c], cut(a, c, 2, 1)))).sum() for c in (0, 1))
        return t+(sum((self.edge[c]*(cut(b, c, 2)-cut(b, c, 2, 1))**2).sum() for c in (0, 1))+(self.site*b*b).sum()/self.reach**2)/self.strong

    def gauss(self, x, steps):
        """How the wheels have to turn along, and how x has to change"""
        with torch.no_grad():
            p, s, H, *u, _ = x
            m2, pp, ss, hh, r, A, ax = self.m**2, square(p), square(s), square(H), self.site, self.a, axis(s)
            inv_r = getattr(self, "_inv_r", None)
            if inv_r is None:
                inv_r = self._inv_r = TAU/self.r
            es = getattr(self, "_edge_s", None)
            if es is None:
                es = self._edge_s = [self.edge[c]/self.strong for c in (0, 1)]
            back = [undo(q) for q in u]
            size, other = r*(.7*m2*pp+.25*ss)+.7*TAU/self.r*hh, r*(.25*ss+1/self.reach**2/self.strong)
            for c in (0, 1):
                for end in (0, 1):
                    cut(size, c, 2, end).add_(self.edge[c])
                    cut(other, c, 2, end).add_(es[c])
            size = torch.stack([size, size, size, other])

            def rule(A):
                a, b = A[:3], A[3]
                out = r*(m2*(pp*a-(p*a).sum(0)*p)+.25*ss*a+.25*b*ax)+inv_r*(hh*a-(H*a).sum(0)*H)
                last = r*(.25*((a*ax).sum(0)+ss*b)+b/self.reach**2/self.strong)
                for c in (0, 1):
                    d = self.edge[c]*(cut(a, c, 2)-turn(u[c], cut(a, c, 2, 1)))
                    cut(out, c, 2).add_(d)
                    cut(out, c, 2, 1).sub_(turn(back[c], d))
                    d = es[c]*(cut(b, c, 2)-cut(b, c, 2, 1))
                    cut(last, c, 2).add_(d)
                    cut(last, c, 2, 1).sub_(d)
                return torch.cat([out, last[None]])
            want = torch.cat([.25*r*ax, (.25*r*ss)[None]])
            left = want-rule(A)
            z = left/size
            d, old, goal = z.clone(), (left*z).sum(), 1e-16*(want**2/size).sum()
            for _ in range(steps):
                if old <= goal:
                    break
                q = rule(d)
                k = old/(d*q).sum()
                A, left = A+k*d, left-k*q
                z = left/size
                new = (left*z).sum()
                d, old = z+new/old*d, new
            self.a = A

    def eases(self, x):
        inv_r = getattr(self, "_inv_r", None)
        if inv_r is None:
            inv_r = self._inv_r = TAU/self.r
        return [*super().eases(x), 1/(inv_r*(square(x[1])/4+(1/self.reach**2+1)/self.strong))]


def looks(t):
    """What `seen` gives, with the field of the second charge round the axis"""
    f = t.beta/2/t.r
    f = torch.cat([-f.flip(0), f])
    k, n = f.shape[0]//2, t.n
    f = (9*(f[k-2:2*k-2]+f[k-1:2*k-1])-f[k-3:2*k-3]-f[k:2*k])/16
    return seen(t) | dict(Tf=torch.stack([0*f, f, 0*f]))


def whole_push(look, k):
    """How much count there is in one of them, as someone far away feels it: the field of something wide that fades as exp(-k r)/r looks as if there were more of it in the middle"""
    much = times(undo(look["s"]), look["v"])[3][1:]
    r, z = (torch.arange(q, dtype=F) for q in much.shape)
    z = z-(len(z)-1)/2
    much = much*TAU*torch.where(r > 0, r, .125)[:, None]     # the column on the axis itself is half a step wide
    mid = (much*z).sum()/much.sum()
    far = k*torch.sqrt(r[:, None]**2+(z-mid)**2)
    return float((much*torch.sinh(far)/far.clamp(1e-9)).sum())


class SecondSteps(gpu_both.Steps):
    """The same on a graphics card"""
    second = True

    def __init__(self, context, size):
        super().__init__(context, size)
        self.buffers |= {k: context.empty(self.items*16) for k in "tr"}
        for kernel, (i, j) in ((self.push, (16, 17)), (self.move, (8, 9))):
            kernel.set_buf(i, self.buffers["t"])
            kernel.set_buf(j, self.buffers["r"])
        self.buffers["mean"], self.soaked = context.empty(self.items*16), context.empty(self.items*16)
        self.push.set_buf(20, self.buffers["mean"])
        self.push.set_buf(21, self.soaked)
        self.move.set_buf(10, self.soaked)
        for i, n in enumerate(size, 12):
            self.move.set_i32(i, n)

    def load(self, space):
        super().load(space)
        self.push.set_f32(18, 1/space.reach)
        self.move.set_f32(11, 1/space.reach)
        self.push.set_f32(19, space.strong)
        self.push.set_f32(22, LAG*space.reach)
        self.push.set_f32(23, space.rub)
        if self.context.has_fp64:
            self._init_diag()["meas"].set_f64(15, 1/space.reach)
        for k, edges, places in (("t", space.t, space.x_), ("r", space.r, space.r_), ("mean", space.mean, torch.zeros_like(space.r_))):
            out = np.zeros((*self.size, 4), np.float32)
            for a, f in enumerate(edges):
                sl = [slice(None)]*3
                sl[a] = slice(0, self.size[a]-1)
                out[(*sl, a)] = f.numpy()
            out[..., 3] = places.numpy()
            self.write(k, out)

    def save(self, space):
        super().save(space)
        for k, edges, places in (("t", "t", "x_"), ("r", "r", "r_"), ("mean", "mean", None)):
            f = self.read(k, four=True)
            setattr(space, edges, [cut(f[..., a], a, 3).contiguous() for a in range(3)])
            if places:
                setattr(space, places, f[..., 3].contiguous())


class Apart(Two):
    """Two on one grid, with the second charge. t and x_ are its field, r and r_ how fast they change. If `rub` is more than 0, what they do dies down: it slows how pairs get longer and shorter, and so the walls of a hole. That takes energy away, but no count, and all fields still fit to what makes them."""
    on_card, rub = SecondSteps, 0.

    def __init__(self, look, *some, strong, reach, weighs=1., **more):
        self.weighs, self.strong, self.reach, self.look = weighs, strong, reach, look
        super().__init__(look, *some, **more)

    def mend(self, tol=1e-12):
        """The fields of the two add up. Then how fast they change: what lies outside must fit to the count that is there."""
        self.t = [sum(self.lay_field(one, a) for one in self.ones) for a in range(3)]
        self.x_, self.r_ = torch.zeros_like(self.x[0]), torch.zeros_like(self.x[0])
        super().mend(tol)
        self.r_ = self.fits(-self.strong*self.count(), tol, self.open_space())
        self.r = [cut(self.r_, a, 3)-cut(self.r_, a, 3, 1) for a in range(3)]
        self.mean = [r.clone() for r in self.r]
        self.look = None

    def move_more(self, move, a, ahead):
        """The new places at the edge go on as the last ones did, or the field would be torn there. (x_ and t get large with time. Only their differences count.)"""
        def on(f, b=None):
            f = move(f[None])[0]
            if a != b:
                new, last, before = (f.select(a, -k if ahead else k-1) for k in (1, 2, 3))
                new.copy_(2*last-before)
            return f
        self.x_, self.r_ = on(self.x_), on(self.r_)
        self.t, self.r, self.mean = ([on(f, b) for b, f in enumerate(q)] for q in (self.t, self.r, self.mean))

    def lay_field(self, one, a):
        x, y = (cut(q, a, 3)+(.5 if a == b else 0) for b, q in enumerate((self.x[0]-float(one["x"][0]), self.x[1])))
        if a == 2:
            return torch.zeros_like(x)
        f = self.look_up(self.look, "Tf", x, y, self.x.shape[3])[0][a]*one["turns"]
        return f if not one["over"] else f.flip(1, 2)*(1 if a == 0 else -1)

    def count(self):
        """How much the wave turns at each place, and which way"""
        return times(undo(self.s), self.v)[3]

    def open_space(self):
        """The field of the two just outside each wall, for (which way, which end)"""
        full, out = whole_push(self.look, 1/self.reach), {}
        for a in range(3):
            for end in (0, 1):
                x = self.x.select(a+1, -end).clone()
                x[a] += 2*end-1
                far = [torch.sqrt(square(x-one["x"][:, None, None])) for one in self.ones]
                out[a, end] = -self.strong/4/math.pi*sum(one["turns"]*full*torch.exp(-d/self.reach)/d for one, d in zip(self.ones, far))
        return out

    def fits(self, want, tol, outside=None):
        """(1/reach² - differences between neighbours) x = want (conjugate gradients). `outside` says what x is just beyond the walls."""
        size, wall = 6+1/self.reach**2, torch.zeros_like(want)
        if outside:
            want = want.clone()
            for (a, end), f in outside.items():
                want.select(a, -end).add_(f)
                wall.select(a, -end).add_(1)

        def rule(f):
            out = f/self.reach**2+wall*f
            for a in range(3):
                d = cut(f, a, 3)-cut(f, a, 3, 1)
                cut(out, a, 3).add_(d)
                cut(out, a, 3, 1).sub_(d)
            return out
        context = gpu_both.card()
        if context and context.has_fp64:
            goal = tol*float((want*(want/size)).sum())
            return gpu_both.laplace(context, want, torch.full_like(want, size), goal, 1000,
                                    wall=wall, reach2=self.reach**2)
        x, left = torch.zeros_like(want), want
        z = left/size
        d, old = z.clone(), (left*z).sum()
        goal = tol*old
        for _ in range(1000):
            if old <= goal:
                break
            q = rule(d)
            k = old/(d*q).sum()
            x, left = x+k*d, left-k*q
            z = left/size
            new = (left*z).sum()
            d, old = z+new/old*d, new
        return x

    def press(self, much):
        """Give each one a knock towards the other. That turns its wave further, the further out it is. `much` is how much motion it gets, over what it weighs."""
        if self._card_loaded:
            self.card.press_two(self, much)
            return
        mass = self.weighs*self.m
        for side, sign in zip(self.sides(), (-1, 1)):
            ways = float((self.count()*side).sum())
            angle = much*mass/ways*sign*(self.x[0]-float(self.middle()[0]))*side
            q = torch.stack([torch.cos(angle), 0*angle, 0*angle, torch.sin(angle)])
            self.s, self.v = torch.where(side, times(self.s, q), self.s), torch.where(side, times(self.v, q), self.v)

    def off_count(self):
        """By how much the field doesn't fit to the count, at each place. The rules keep it as it is."""
        f = self.r_/self.reach**2+self.strong*self.count()
        for a in range(3):
            cut(f, a, 3).add_(self.r[a])
            cut(f, a, 3, 1).sub_(self.r[a])
        return f

    def outside(self):
        """The energy that the second field has beyond the walls. What is missing in Gauss's law at the outermost places is what goes on out there."""
        off, wall = self.off_count(), torch.zeros_like(self.r_, dtype=torch.bool)
        for a in range(3):
            for end in (0, -1):
                wall.select(a, end).fill_(True)
        return -.5/self.strong*float((off*self.r_)[wall].sum())

    def electric(self):
        """How much electric charge there is in each unit cube of the grid, from the electric field lines that begin there. Each of the two has 1 or -1 in all, spread over the space where the pairs don't agree."""
        field = []
        for a in range(3):
            b, c = (a+1) % 3, (a+2) % 3                           # the field along a goes through a square with sides along b and c
            one, two = times(cut(self.u[b], c, 3), cut(self.u[c], b, 3, 1)), times(cut(self.u[c], b, 3), cut(self.u[b], c, 3, 1))
            turned = times(one, undo(two))
            low, high = cut(self.p, c, 3), cut(self.p, c, 3, 1)   # the pairs at its corners, each brought to the first one
            pairs = cut(low, b, 3)+turn(cut(self.u[b], c, 3), cut(low, b, 3, 1))+turn(cut(self.u[c], b, 3), cut(high, b, 3))+turn(one, cut(high, b, 3, 1))
            field.append(-2*torch.sign(turned[0])*(turned[1:]*pairs/4).sum(0))
        return sum(cut(f, a, 3, 1)-cut(f, a, 3) for a, f in enumerate(field))/4/math.pi

    def pieces(self, least=.1):
        """The waves can break into pieces, with next to nothing between them (less than `least` of what there is where there is most). How much of them is in each, the largest first, and how much electric charge is nearest to each?"""
        ss = square(self.s)
        left, found = ss > least*ss.max(), []
        whole, inside = ss[left].sum(), self.rim == 0
        while left.any():
            piece, size = torch.zeros_like(ss), 0
            piece.view(-1)[(ss*left).argmax()] = 1                 # begin at one place only, as two pieces can be equally strong
            piece = piece[None, None].float()
            while size < float(piece.sum()):
                size = float(piece.sum())
                for _ in range(8):
                    piece = torch.nn.functional.max_pool3d(piece, 3, 1, 1)*left
            piece = piece[0, 0] > 0
            found.append((float(ss[piece].sum()/whole), self.x[:, piece]))
            left = left & ~piece
        found = sorted((q for q in found if q[0] > .005), key=lambda q: -q[0])
        charge = self.electric()*inside[:-1, :-1, :-1]*inside[1:, 1:, 1:]
        some = charge.abs() > 1e-5                                 # (the rest is next to nothing, even all of it together)
        where, much = self.x[:, :-1, :-1, :-1][:, some]+.5, charge[some]
        near = torch.stack([torch.cat([torch.cdist(part.T, places.T).amin(1) for part in where.split(4096, 1)]) for _, places in found]).argmin(0)
        return [q[0] for q in found], [float(much[near == i].sum()) for i in range(len(found))]

    def along(self, u, s, a):
        s, zero = super().along(u, s, a), torch.zeros_like(self.t[a])
        return times(s, torch.stack([torch.cos(self.t[a]), zero, zero, torch.sin(self.t[a])]))

    def gap(self, a):
        return cut(self.x_, a, 3, 1)-cut(self.x_, a, 3)+self.t[a]

    def square_of(self, a, b):
        """How the field turns round each square"""
        return cut(self.t[a], b, 3)+cut(self.t[b], a, 3, 1)-cut(self.t[a], b, 3, 1)-cut(self.t[b], a, 3)

    def energy(self):
        return super().energy()+self.second()

    def second(self):
        """The energy of the second field"""
        e = sum(square(self.r[a][None]).sum()+(self.gap(a)**2).sum()/self.reach**2+(self.square_of(a, (a+1) % 3)**2).sum() for a in range(3))
        return float(e+(self.r_**2).sum()/self.reach**2)/2/self.strong

    def step(self, dt, slow):
        """The same without a graphics card"""
        push, middle = [], torch.zeros_like(self.x_)
        for a in range(3):
            gap = self.gap(a)
            push.append(self.strong*times(undo(self.along(self.u, self.s, a)), cut(self.s, a, 3))[3]-gap/self.reach**2)
            cut(middle, a, 3).add_(gap)
            cut(middle, a, 3, 1).sub_(gap)
        for a in range(3):
            b = (a+1) % 3
            q = self.square_of(a, b)
            cut(push[a], b, 3).sub_(q)
            cut(push[a], b, 3, 1).add_(q)
            cut(push[b], a, 3, 1).sub_(q)
            cut(push[b], a, 3).add_(q)
        way = self.p/torch.sqrt(square(self.p)).clamp(1e-9)
        super().step(dt, slow)
        if self.rub:                                              # (the places have gone their step already)
            less = self.rub*dt*(self.w*way).sum(0)*way
            self.w, self.p = self.w-less, self.p-dt*less
        # Near the walls what swings is soaked up, and the field that the two have there anyway stays: that is the `mean` of what was there lately. (No wave of this field takes longer than 2π·reach to swing once.) What is taken from the edges changes the places too, or the field would no longer fit to the count (`off_count`), as if a charge stood there.
        self.r, self.r_ = [r+dt*f for r, f in zip(self.r, push)], self.r_+dt*middle
        for a, (r, mean) in enumerate(zip(self.r, self.mean)):
            mean = self.mean[a] = mean+dt/LAG/self.reach*(r-mean)
            soaked = (mean-r)*(1-cut(slow, a, 3))
            r.add_(soaked)
            cut(self.r_, a, 3).sub_(self.reach**2*soaked)
            cut(self.r_, a, 3, 1).add_(self.reach**2*soaked)
        self.t, self.x_ = [t+dt*r for t, r in zip(self.t, self.r)], self.x_+dt*self.r_


# --- The runs ------------------------------------------------------------------------------------
# The solver works in units of 1/m and m, as in meet.py. How strong the second charge is, we say in times as strong as the electric one, and how far it reaches in 1/m. An electron with a stronger one is bigger for the same weight, so 1/m is more pm (`pm`).
RAW = Path(os.environ.get("APART_RAW", OUT.with_name("apart_raw")))
RULES = 2                                                      # goes up if the runs would come out differently, so that old and new ones don't get mixed. (1 had other walls.)
REACH, STRENGTHS, PUSHES = 10, [1, 200, 400, 1400], [.05, .1, .2, .3]     # for the films. A push is how much motion each gets, over what it weighs.
WHO = {"electron": dict(), "positron": dict(q=-1, turns=-1), "proton": dict(q=-1)}     # what the other one is. Our proton weighs as much as our electron.
BEGIN, LONG, BOX, FINE, SHOWN, EVERY = 13, 200, (76, 40, 40), .5, (52, 28), 2      # pm, zeptoseconds, and then in 1/m
FILMS = [("electron", s, p) for s in STRENGTHS for p in PUSHES]+[(who, s, .1) for who in ("positron", "proton") for s in (1, 1400)]
LATER = {("electron", 1, .05): (300, BOX, EVERY), ("electron", 200, .05): (300, BOX, EVERY), ("electron", 1400, .3): (1100, (84, 60, 60), 3)}         # these take longer. Until when, in which box, and how often do we look?
ROUGH, REACHES, MANY = .8, [2.5, 5, 10, 20], [100, 200, 400, 700, 1000, 1400, 2000, 2800, 4000]     # for the map: how hard two may be pushed before they melt
MAP = [(s, r) for r in REACHES for s in MANY]+[(1, max(REACHES))]
STEPS = [0, .0125, .025, .05, .075, .1, .15, .2, .25, .3, .4, .5]
WHAT = "time energy count x0 y0 z0 x1 y1 z1 wave0 wave1 share grid_x grid_y second between".split()
AT = {k: i for i, k in enumerate(WHAT)}
BURST = 9                                                      # one that is larger than this, in 1/m, has burst: its own push has torn it into lumps, or into a ring. The others stay below 7.5.
JOINED = .03                                                   # two touch if more than this part of their waves is `between` them
TOP = 1.6                                                      # as strong a field of the second charge as the films can show, in m
LIGHT = 299.792458                                             # pm in a thousand zeptoseconds


def called(job):
    return "/".join(q if isinstance(q, str) else f"{q:g}" for q in job)


def pm(r):
    """How many pm 1/m is, for one that weighs what an electron does"""
    return COMPTON*r["energy"]/HBAR


def room(reach):
    """How large a box the runs for the map need"""
    return (60, 40, 40) if reach < 15 else (84, 60, 60)


def settled(strong, reach, m):
    """One with an electron's charge and spin, settled: what it is like, and what `looks` gives. On the coarse grid we begin from two uneven ones and keep the one with less energy."""
    file = RAW/f"one_{strong:g}_{reach:g}_{m:g}.pt"
    if file.exists():
        return torch.load(file)
    torch.set_num_threads(1)
    long, wide, _ = room(reach) if m == ROUGH else BOX
    n, found = math.ceil(math.sqrt((long/2+14)**2+wide**2/2)/m)+6, []          # so far that it reaches from one of the two to the furthest corner
    for seed in ((1, 2) if m == ROUGH else (1,)):
        t = Matter(n, m, m, HOLD*m, strong=strong*ELECTRIC, reach=reach/m).mix(seed, 6).settle(HBAR/2, tol=2e-5).centred(tol=2e-5)
        found.append((t.report() | dict(poles=poles(t), strong=strong, reach=reach, m=m), looks(t)))
    best = min(found, key=lambda q: q[0]["energy"])
    best[0]["others"] = [r["energy"] for r, _ in found]
    file.parent.mkdir(exist_ok=True)
    torch.save(best, file)
    return best


def between(s):
    """How much of the waves is within 1/m of the plane halfway between the two"""
    ss = square(s.s)
    return float((ss*(s.x[0].abs()*s.m < 1)).sum()/ss.sum())


def _encode_shot(much, count, r_, full, rate, top):
    show = lambda f: base64.b64encode(torch.floor(255.99*f.clamp(0, 1)).T.numpy().astype("u1").tobytes()).decode()
    return [show(torch.sqrt(much/full)), show(.5+.5*torch.sign(count)*torch.sqrt(count.abs()/full/rate)), show(.5-.5*r_/top)]


def shot(s, full, top):
    """What the plane is like in which the two stand, seen from above, in 8 bits: how much of the waves there is (the root of its share of `full`), how much of it turns one way or the other, and how strong the field of the second charge is there, over `top`"""
    sz = shown(s.m)
    if getattr(s, "_card_loaded", False):
        if s.card.can_shot(sz):
            much, count, r_ = s.card.shot_slice(sz)
            return _encode_shot(much, count, r_, full, s.rate, top)
        s.card.save(s)
    k, (nx, ny) = s.x.shape[3]//2, sz
    a, b = (s.x.shape[1]-nx)//2, (s.x.shape[2]-ny)//2
    at = slice(a, a+nx), slice(b, b+ny)
    much, count = square(s.s[:, *at, k]), times(undo(s.s[:, *at, k]), s.v[:, *at, k])[3]
    return _encode_shot(much, count, s.r_[(*at, k)], full, s.rate, top)


def shown(m):
    return [2*round(b/m/2) for b in SHOWN]


SET = dict(compton=COMPTON, spin=HBAR/2, rows=WHAT, reach=REACH, strengths=STRENGTHS, pushes=PUSHES, begin=BEGIN, long=LONG, m=FINE, rough=ROUGH, size=shown(FINE), cols=COLS, reaches=REACHES)


def pair(strong, reach, m, other, apart, box):
    """Two on a grid, at rest, and what one of them is like"""
    r, look = settled(strong, reach, m)
    return Apart(look, [2*round(b/m/2) for b in box], m, m, HOLD*m, [dict(), other], round(apart/m), magnet=r["magnet"]/m, off=r["off"]/m, strong=strong*ELECTRIC, reach=reach/m, weighs=r["energy"]), r


def ride(strong, reach, m, other, apart, push, long, box=BOX, every=EVERY, top=None, stop=False):
    """Two at rest, `apart` from each other, each then pushed towards the other until it has `push` times as much motion as it weighs. What becomes of them until `long`, or with `stop` until they part or touch? With `top`, a film as well."""
    torch.set_num_threads(int(os.environ.get("APART_THREADS", 2)))
    s, r = pair(strong, reach, m, other, apart, box)
    dt, rows, shots, full, begun = min(.25, .75/HOLD/m), [], [], float(square(s.s).max()), time.time()
    s.rate, tick = r["rate"]*m/2, max(1, round(every/m/dt/8))*8*dt
    left = knocks = round(16/m/dt/8) if push else 0

    def record():
        slid = torch.tensor(s.slid, dtype=F)
        if s._card_loaded:
            e, cnt, pl, waves, sec, btw = s.card.measure_row(s)
            rows.append([s.time*m, e/m, cnt, *(m*v for x in pl for v in (x+slid).tolist()), *waves, s.share, *(m*slid[:2]).tolist(), sec/m, btw])
        else:
            ss = square(s.s)
            rows.append([s.time*m, s.energy()/m, float(s.count().sum()), *(m*v for x in s.places() for v in (x+slid).tolist()), *(float((ss*side).sum()) for side in s.sides()), s.share, *(m*slid[:2]).tolist(), s.second()/m, between(s)])
        if top:
            shots.append(shot(s, full, top*m))

    with s.resident(save=False):
        while True:
            record()
            if s.time*m >= long-1e-6 or stop and ending(rows):
                break
            for _ in range(round(tick/dt/8)):
                if left:
                    s.press(push/knocks)
                    left -= 1
                s.go(8*dt, dt)
    print(f"{time.time()-begun:5.0f} s", strong, reach, m, other, apart, push, "gap", [round(q[AT["x1"]]-q[AT["x0"]], 1) for q in rows[::max(1, len(rows)//6)]], "between", round(rows[-1][AT["between"]], 3), "energy", round(rows[0][1]), round(rows[-1][1]), flush=True)
    return dict(start={k: r[k] for k in ("energy", "rate", "wide", "off", "size", "g", "poles")}, rows=rows, film=shots)


def ending(rows):
    """How does it end? They "melt" if they touch, or they "part" without that. None if that isn't clear yet. (The lump can get so long that little of it is `between` the two. That doesn't mean that they have come apart again.)"""
    gap = [q[AT["x1"]]-q[AT["x0"]] for q in rows]
    return "melt" if max(q[AT["between"]] for q in rows) > JOINED else "part" if gap[-1] > min(min(gap)+3, gap[0]+1) else None


def film(job):
    """One of the films: `who` meets an electron, how strong the second charge is, and how hard they are pushed"""
    who, strong, push = job
    one, (long, box, every) = pm(settled(strong, REACH, FINE)[0]), LATER.get(job, (LONG, BOX, EVERY))
    return ride(strong, REACH, FINE, WHO[who], BEGIN/one, push, long/1000*LIGHT/one, box, every, TOP)


def hardest(strong, reach):
    """How hard may two electrons be pushed together before they get so near that they touch? They begin 24/m apart. If nobody pushes them, from there they part (one pair just hung where it was). That is on a coarse grid. For each push that we tried: did they part without touching? If each of them has burst already, there is nothing to try."""
    if settled(strong, reach, ROUGH)[0]["size"] > BURST:
        return {}
    box, tried = room(reach), {0: True}
    low, high = 0, len(STEPS)
    while high-low > 1:
        k = (low+high)//2
        push = STEPS[k]
        tried[push] = ending(ride(strong, reach, ROUGH, dict(), 24, push, 200+6/push, box, 4.8, stop=True)["rows"]) == "part"
        low, high = (k, high) if tried[push] else (low, k)
    return tried


def brings(strong, reach, push):
    """How much energy the two bring with them, in keV: that of their motion, and what it took to bring them to where they begin"""
    return 2*510.99895*(math.sqrt(1+push**2)-1)+510.99895/settled(strong, reach, ROUGH)[0]["energy"]*law(strong, reach)


def law(strong, reach, d=round(24/ROUGH)*ROUGH):
    """The energy that it takes to bring two from far away to `d` (in 1/m) from each other. If we don't say, that is where they begin on the coarse grid."""
    return (4*math.pi+strong*ELECTRIC*whole_push(settled(strong, reach, ROUGH)[1], ROUGH/reach)**2*math.exp(-d/reach)/4/math.pi)/d


def lopsided(strong, reach, apart, box, much=.8):
    """Two on the coarse grid whose waves have been knocked to one side, but with as much count as before. `settled` only knows round ones, and two that meet head on are just as even on all sides. Nothing would ever tell them which way to fall. (A knock half as hard isn't enough: a single one then stays nearly round for a long time.)"""
    s, r = pair(strong, reach, ROUGH, dict(), apart, box)
    more = 1+much*torch.tanh(ROUGH*s.x[1]/2)+much/2*torch.tanh(ROUGH*s.x[2]/2)
    s.s, s.v = s.s*more, s.v*more
    for _ in range(25):                                           # the fields must fit to the waves again, and that changes the count a little
        less = math.sqrt(2*HBAR/float(s.count().sum()))
        s.s, s.v, s.look = s.s*less, s.v*less, settled(strong, reach, ROUGH)[1]
        s.mend()
        if abs(float(s.count().sum())/2/HBAR-1) < 1e-3:
            break
    return s, r


def at_rest(s, r, dt=.25):
    """Let the walls of the holes rub until nothing changes any more. What do the two weigh then, with all that is beyond the walls? A little of the waves gets lost there, and that must count too. (Not longer than 4000/m: two that don't push each other drift about, and in the end one runs into a wall.)"""
    s.rub, weights = .2, []
    while len(weights) < 12 or s.time*s.m < 4000 and max(weights[-6:])/min(weights[-6:]) > 1+2e-5:
        s.go(200*dt, dt)
        weights.append((s.energy()+s.outside())/s.m+(2*HBAR-float(s.count().sum()))*r["rate"]/2)
    return weights


def alone(strong, reach):
    """What one weighs at rest: half of what two weigh that are far apart, less their push"""
    s, r = lopsided(strong, reach, 40, (80, 48, 48) if reach < 15 else (100, 64, 64))
    weights = at_rest(s, r)
    a, b = s.places()
    return (weights[-1]-law(strong, reach, ROUGH*float(torch.sqrt(square(a-b)))))/2


def melted(strong, reach, push=.5):
    """What do two weigh as one, next to two that are far apart? If that is less than 1, two would rather be one. We push them into each other and wait until they are at rest. Also what one weighs next to a round one, how much of the waves is in each of the `pieces` in the end, and how much electric charge."""
    torch.set_num_threads(int(os.environ.get("APART_THREADS", 2)))
    if settled(strong, reach, ROUGH)[0]["size"] > BURST:
        return None
    begun, dt = time.time(), .25
    one = alone(strong, reach)
    s, r = lopsided(strong, reach, 24, (84, 60, 60) if reach < 15 else (110, 84, 84))
    for _ in range(10):
        s.press(push/10)
        s.go(8*dt, dt)
    while between(s) < JOINED:
        if s.time*ROUGH > 200:
            raise RuntimeError(f"Two with a second charge of {strong:g}, felt to {reach:g}/m, didn't melt")
        s.go(8*dt, dt)
    weights = at_rest(s, r, dt)
    shares, charges = s.pieces()
    out = dict(weighs=weights[-1]/2/one, one=one/r["energy"], shares=shares, charges=charges, count=float(s.count().sum())/2/HBAR, time=s.time*ROUGH)
    print(f"{time.time()-begun:5.0f} s", strong, reach, push, out, [round(w/2/one, 4) for w in weights[::max(1, len(weights)//8)]], flush=True)
    return out


def run(raw):
    """All of the runs, one after another. Each is written to the file `raw` once it has ended, so that one can stop and go on."""
    done = json.loads(raw.read_text()) if raw.exists() else dict(rules=RULES, films={}, map={}, melted={})
    if done.get("rules") != RULES:
        raise ValueError(f"The runs in {raw} were made by older rules. Leave them, and set APART_RAW to a new folder.")
    for part, jobs, act in (("films", FILMS, film), ("map", MAP, lambda q: list(hardest(*q).items())), ("melted", MAP, lambda q: melted(*q))):
        for job in jobs:
            name = called(job)
            if name not in done[part]:
                done[part][name] = act(job)
                raw.parent.mkdir(exist_ok=True)
                raw.write_text(json.dumps(done))
    return done


# --- For the browser -------------------------------------------------------------------------------
def pack(raw):
    """What the lab needs"""
    about = lambda r: {k: r[k] for k in ("energy", "rate", "wide", "size", "off", "g")}
    out = dict(set=SET, films={}, map=[])
    for name, r in raw["films"].items():
        out["films"][name] = dict(start=about(r["start"]), rows=r["rows"], sheets=sheets(r["film"], shown(FINE), (60, 45, 92)))
    for name, tried in raw["map"].items():
        strong, reach = (float(q) for q in name.split("/"))
        r, look = settled(strong, reach, ROUGH)
        tried = sorted([float(p), bool(ok), brings(strong, reach, float(p))] for p, ok in tried)
        out["map"].append(dict(strong=strong, reach=reach, start=about(r), felt=whole_push(look, ROUGH/reach), melted=raw["melted"][name], tried=tried, bears=max((q[2] for q in tried if q[1]), default=None)))
    out["map"].sort(key=lambda q: (q["reach"], q["strong"]))
    return tidy(out)


def check(data):
    """Raise ValueError unless every number and picture the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for the second charge are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the second charge are damaged: {why}")

    def number(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)

    def whole(start):
        need(all(number(start[k]) and start[k] > 0 for k in ("energy", "rate", "wide", "size")) and number(start["off"]) and number(start["g"]), "what one is like is missing")
    need(isinstance(data, dict) and set(data) == {"set", "films", "map"}, "something is missing")
    need(data["set"] == tidy(SET), "they were made in another world")
    need(set(data["films"]) == {called(q) for q in FILMS}, "a film is missing")
    for job in FILMS:
        r, long = data["films"][called(job)], LATER.get(job, (LONG,))[0]
        rows, one = r["rows"], pm(r["start"])
        whole(r["start"])
        need(len(rows) > 1 and all(len(q) == len(WHAT) and all(number(v) for v in q) for q in rows), "part of a run is missing")
        need(all(q[0] > p[0] for p, q in zip(rows, rows[1:])) and 0 <= rows[-1][0]*one/LIGHT*1000-long < 5, "a run stops too soon")
        need(abs((rows[0][AT["x1"]]-rows[0][AT["x0"]])*one-BEGIN) < .5, "two don't begin where they should")
        nx, ny = data["set"]["size"]
        need(len(r["sheets"]) == 3 and all(filed(text) == [COLS*nx, -(-len(rows)//COLS)*ny] for text in r["sheets"]), "part of a film is missing, or can't be read")
    need([(q["strong"], q["reach"]) for q in data["map"]] == sorted(MAP, key=lambda q: q[::-1]), "part of the map is missing")
    for q in data["map"]:
        whole(q["start"])
        need(number(q["felt"]) and (len(q["tried"]) > 1) == (q["start"]["size"] < BURST), "part of the map is missing")
        if not q["tried"]:
            need(q["bears"] is None and q["melted"] is None, "one that has burst can't bear anything")
            continue
        lump = q["melted"]
        need(.8 < lump["weighs"] < 2 and .95 < lump["one"] < 1.01 and number(lump["time"]) and .9 < lump["count"] < 1.01, "what two weigh as one is missing")
        need(all(number(q) and 0 < q <= 1 for q in lump["shares"]) and lump["shares"] == sorted(lump["shares"], reverse=True) and all(number(q) for q in lump["charges"]), "what has become of two that melted makes no sense")
        need(.95 < sum(lump["shares"]) < 1.001 and len(lump["charges"]) == len(lump["shares"]) and abs(sum(lump["charges"])-2) < .25, "what has become of two that melted is missing")
        need(all(number(p) and isinstance(ok, bool) and number(e) for p, ok, e in q["tried"]), "part of the map is missing")
        need(q["tried"] == sorted(q["tried"], key=lambda v: (not v[1], v[0])) and not q["tried"][-1][1], "those that are pushed harder should be the ones that melt")
        need(q["bears"] == max(v[2] for v in q["tried"] if v[1]), "how much energy they bear is wrong")


if __name__ == "__main__":
    kept = pack(run(RAW/"runs.json"))
    check(kept)
    OUT.write_text(json.dumps(kept, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
