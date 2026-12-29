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

import math
import os
import time
from pathlib import Path

import torch

from . import gpu_both
from .both import F, HBAR, HOLD, TAU, Thing, axis, cross, cut, pure, seen, square, times, turn, undo
from .meet import Two, poles, seen_size, shot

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
            size, other = r*(.7*m2*pp+.25*ss)+.7*TAU/self.r*hh, r*(.25*ss+1/self.reach**2/self.strong)
            for c in (0, 1):
                for end in (0, 1):
                    cut(size, c, 2, end).add_(self.edge[c])
                    cut(other, c, 2, end).add_(self.edge[c]/self.strong)
            size = torch.stack([size, size, size, other])

            def rule(A):
                a, b = A[:3], A[3]
                out = r*(m2*(pp*a-(p*a).sum(0)*p)+.25*ss*a+.25*b*ax)+TAU/self.r*(hh*a-(H*a).sum(0)*H)
                last = r*(.25*((a*ax).sum(0)+ss*b)+b/self.reach**2/self.strong)
                for c in (0, 1):
                    d = self.edge[c]*(cut(a, c, 2)-turn(u[c], cut(a, c, 2, 1)))
                    cut(out, c, 2).add_(d)
                    cut(out, c, 2, 1).sub_(turn(undo(u[c]), d))
                    d = self.edge[c]/self.strong*(cut(b, c, 2)-cut(b, c, 2, 1))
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
        return [*super().eases(x), 1/(TAU/self.r*(square(x[1])/4+(1/self.reach**2+1)/self.strong))]


def looks(t):
    """What `seen` gives, with the field of the second charge round the axis"""
    f = t.beta/2/t.r
    f = torch.cat([-f.flip(0), f])
    k, n = f.shape[0]//2, t.n
    f = (9*(f[k-2:2*k-2]+f[k-1:2*k-1])-f[k-3:2*k-3]-f[k:2*k])/16
    return seen(t) | dict(Tf=torch.stack([0*f, f, 0*f]))


class SecondSteps(gpu_both.Steps):
    """The same on a graphics card"""
    second = True

    def __init__(self, context, size):
        super().__init__(context, size)
        self.buffers |= {k: context.empty(self.items*16) for k in "tr"}
        for kernel, (i, j) in ((self.push, (16, 17)), (self.move, (8, 9))):
            kernel.set_buf(i, self.buffers["t"])
            kernel.set_buf(j, self.buffers["r"])

    def load(self, space):
        super().load(space)
        self.push.set_f32(18, 1/space.reach)
        self.push.set_f32(19, space.strong)
        for k, edges, places in (("t", space.t, space.x_), ("r", space.r, space.r_)):
            out = torch.stack([*(torch.nn.functional.pad(f, [0, 0]*(2-a)+[0, 1]) for a, f in enumerate(edges)), places], -1)
            self.write(k, out.numpy().reshape(-1, 4).astype("f4"))

    def save(self, space):
        super().save(space)
        for k, (edges, places) in (("t", ("t", "x_")), ("r", ("r", "r_"))):
            f = self.read(k, four=True)
            setattr(space, edges, [cut(f[..., a], a, 3).contiguous() for a in range(3)])
            setattr(space, places, f[..., 3].contiguous())


class Apart(Two):
    """Two on one grid, with the second charge. t and x_ are its field, r and r_ how fast they change."""
    on_card = SecondSteps

    def __init__(self, look, *some, strong, reach, weighs=1., **more):
        self.weighs, self.strong, self.reach, self.look = weighs, strong, reach, look
        super().__init__(look, *some, **more)

    def mend(self, tol=1e-12):
        """The fields of the two add up. Then how fast they change: what lies outside must fit to the count that is there."""
        self.t = [sum(self.lay_field(one, a) for one in self.ones) for a in range(3)]
        self.x_, self.r_ = torch.zeros_like(self.x[0]), torch.zeros_like(self.x[0])
        super().mend(tol)
        self.r_ = self.fits(-self.strong*self.count(), tol)
        self.r = [cut(self.r_, a, 3)-cut(self.r_, a, 3, 1) for a in range(3)]
        self.look = None

    def move_more(self, move):
        self.x_, self.r_, *more = (move(f[None])[0] for f in (self.x_, self.r_, *self.t, *self.r))
        self.t, self.r = more[:3], more[3:]

    def lay_field(self, one, a):
        x, y = (cut(q, a, 3)+(.5 if a == b else 0) for b, q in enumerate((self.x[0]-float(one["x"][0]), self.x[1])))
        if a == 2:
            return torch.zeros_like(x)
        f = self.look_up(self.look, "Tf", x, y, self.x.shape[3])[0][a]*one["turns"]
        return f if not one["over"] else f.flip(1, 2)*(1 if a == 0 else -1)

    def count(self):
        """How much the wave turns at each place, and which way"""
        return times(undo(self.s), self.v)[3]

    def fits(self, want, tol):
        """(1/reach² - differences between neighbours) x = want (conjugate gradients)"""
        size = 6+1/self.reach**2

        def rule(f):
            out = f/self.reach**2
            for a in range(3):
                d = cut(f, a, 3)-cut(f, a, 3, 1)
                cut(out, a, 3).add_(d)
                cut(out, a, 3, 1).sub_(d)
            return out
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
        super().step(dt, slow)
        slow = slow if torch.is_tensor(slow) else torch.full_like(self.x_, slow)
        self.r = [(r+dt*f)*cut(slow, a, 3) for a, (r, f) in enumerate(zip(self.r, push))]
        self.r_ = (self.r_+dt*middle)*slow
        self.t, self.x_ = [t+dt*r for t, r in zip(self.t, self.r)], self.x_+dt*self.r_


# --- The runs ------------------------------------------------------------------------------------
# Everything is in units of 1/m and m, as in meet.py. How strong the second charge is, we say in times as strong as the electric one, and how far it reaches in 1/m.
RAW = Path(os.environ.get("APART_RAW", Path(__file__).with_name("output")/"apart_raw"))
BOX = 60, 40, 40
REACHES, MANY = [2.5, 5, 10, 20], [1, 100, 200, 400, 700, 1000, 1400, 2000, 2800, 4000]
MAP = [(s, r) for r in REACHES for s in MANY]
WHAT = "time energy count x0 y0 z0 x1 y1 z1 wave0 wave1 share grid_x grid_y second between".split()
AT = {k: i for i, k in enumerate(WHAT)}


def settled(strong, reach, m):
    """One with an electron's charge and spin, settled: what it is like, and what `looks` gives. We begin from two uneven ones and keep the one with less energy."""
    file = RAW/f"one_{strong:g}_{reach:g}_{m:g}.pt"
    if file.exists():
        return torch.load(file)
    torch.set_num_threads(1)
    n, found = math.ceil(math.hypot((BOX[0]+24)/2, BOX[1]/2)/m)+6, []
    for seed in ((1, 2) if m > .7 else (1,)):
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


def ride(strong, reach, m, other, apart, push, long, box=BOX, every=4.8, film=False):
    """Two at rest, `apart` from each other, each then pushed towards the other until it has `push` times as much motion as it weighs. What becomes of them until `long`?"""
    torch.set_num_threads(int(os.environ.get("APART_THREADS", 2)))
    r, look = settled(strong, reach, m)
    s = Apart(look, [2*round(b/m/2) for b in box], m, m, HOLD*m, [dict(), other], round(apart/m), magnet=r["magnet"]/m, off=r["off"]/m, strong=strong*ELECTRIC, reach=reach/m, weighs=r["energy"])
    dt, rows, shots, full, begun = min(.25, .75/HOLD/m), [], [], float(square(s.s).max()), time.time()
    s.rate, tick = r["rate"]*m/2, max(1, round(every/m/dt/8))*8*dt
    knocks = round(16/m/dt/8) if push else 0
    left = knocks
    while True:
        ss, slid = square(s.s), torch.tensor(s.slid, dtype=F)
        rows.append([s.time*m, s.energy()/m, float(s.count().sum()), *(m*v for one in s.ones for v in (one["x"]+slid).tolist()), *(float((ss*side).sum()) for side in s.sides()), s.share, *(m*slid[:2]).tolist(), s.second()/m, between(s)])
        if film:
            shots.append(shot(s, full))
        if s.time*m >= long-1e-6:
            break
        for _ in range(round(tick/dt/8)):
            if left:
                s.press(push/knocks)
                left -= 1
            s.go(8*dt, dt)
    print(f"{time.time()-begun:5.0f} s", strong, reach, m, other, apart, push, "gap", [round(rows[i][AT["x1"]]-rows[i][AT["x0"]], 1) for i in range(0, len(rows), max(1, len(rows)//6))], "between", round(rows[-1][AT["between"]], 3), "energy", round(rows[0][1]), round(rows[-1][1]), flush=True)
    return dict(start={k: r[k] for k in ("energy", "rate", "wide", "off", "size", "g", "poles")}, size=seen_size(m), rows=rows, film=shots)
