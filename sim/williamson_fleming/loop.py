"""What could hold Williamson's loop? A closed line in the pairs, round which their dials go once.

John Williamson and Martin van der Mark drew an electron as light that goes round a small loop, and fits together only after two rounds. They took it as given that it stays there. When we sent light round their loop among Fleming's pairs, nearly all of it left before it had been round four times (double_loop.py).
Here we look for something in the pairs that keeps a wave on a loop. In whole.py each pair got a dial: it can turn right-handed waves into left-handed ones in step with all others, or early or late. Now think of a closed line, and let the dials go right round once if you walk round that line. Right at the line a wave has nothing that turns it back. So it has no weight there, and runs along the line at light speed.
(Roman Jackiw and Paolo Rossi found such waves in 1981, Nuclear Physics B 190, 681. Curtis Callan and Jeffrey Harvey showed that they go one way only, Nuclear Physics B 250, 427, 1985.)

`Flat` is a flat world that you can draw a loop in. There an edge does what the line does in full space: inside it the pairs agree the other way round.
`Can` works out all waves round a ring in full space that go round it by j, and `Space` lets a short one run.
Everything is in units in which hbar, the speed of light and the weight of a wave where all pairs are in step are 1.

    python -m sim.williamson_fleming.loop        all of it (some minutes), then packed for the lab
"""
from __future__ import annotations

import base64
import json
import math
import sys
from pathlib import Path

import numpy as np

from .both import tidy
from .whole import KEV, PM, Ball, pull_for

OUT = Path(__file__).with_name("output")/"loop.json"


# --- A flat world ----------------------------------------------------------------------------------------
class Flat:
    """A wave of two parts on a flat sheet, `n` places each way and `dx` apart. `p` says how far the pairs agree at each place, from 1 to -1 (the other way round). Along an edge between the two a wave runs at light speed, and only one way: with the -1 on its left."""
    def __init__(self, n=128, dx=.25, dt=.25):
        self.n, self.dx, self.dt, self.time = n, dx, dt, 0.
        x = (np.arange(n)-n/2+.5)*dx
        self.x, self.y = np.meshgrid(x, x, indexing="ij")
        k = 2*math.pi*np.fft.fftfreq(n, dx)
        kx, ky = np.meshgrid(k, k, indexing="ij")
        size = np.hypot(kx, ky)
        self.stay, self.go = np.cos(size*dt), -1j*np.sin(size*dt)/np.maximum(size, 1e-12)*(kx+1j*ky)
        self.back = -1j*np.sin(size*dt)/np.maximum(size, 1e-12)*(kx-1j*ky)
        near = np.clip((3-(n*dx/2-np.maximum(abs(self.x), abs(self.y))))/3, 0, 1)
        self.soak = 1-.12*near**2
        self.p, self.f = np.ones((n, n)), np.zeros((2, n, n), complex)

    def ring(self, size, soft=.5):
        self.p = np.tanh((np.hypot(self.x, self.y)-size)/soft)
        return self

    def put(self, x, y, angle, wide=2., turn=.3):
        """A short wave at (x, y) that sets off along `angle`, `wide` along its way and as narrow across it as an edge holds it. `turn` is how fast it turns along its way."""
        u, v = self.x-x, self.y-y
        along, off = u*math.cos(angle)+v*math.sin(angle), -u*math.sin(angle)+v*math.cos(angle)
        size = np.exp(-along**2/(2*wide**2)-np.log(2*np.cosh(np.clip(off, -300, 300)))+1j*turn*along)
        self.f = np.stack([size, size*np.exp(1j*angle)])
        self.f /= math.sqrt((abs(self.f)**2).sum()*self.dx**2)
        self.time = 0.
        return self

    def run(self, steps=1):
        half = np.exp(-.5j*self.dt*self.p)
        for _ in range(steps):
            a = np.fft.fft2(self.f*np.stack([half, half.conj()]), axes=(1, 2))
            a = np.stack([self.stay*a[0]+self.back*a[1], self.stay*a[1]+self.go*a[0]])
            self.f = np.fft.ifft2(a, axes=(1, 2))*np.stack([half, half.conj()])*self.soak
            self.time += self.dt
        return self

    def much(self):
        return (abs(self.f)**2).sum(0)*self.dx**2

    def levels(self, size, many=6, n=64, dx=.3):
        """The lowest energies on a round edge, worked out all at once on a smaller sheet"""
        s = Flat(n, dx).ring(size)
        k = 2*math.pi*np.fft.fftfreq(n, dx)
        F = np.fft.fft(np.eye(n), axis=0)/math.sqrt(n)
        D = F.conj().T@(k[:, None]*F)
        one = np.eye(n)
        H = np.zeros((2*n*n,)*2, complex)
        up, down = slice(0, n*n), slice(n*n, None)
        H[up, down] = np.kron(D, one)-1j*np.kron(one, D)
        H[down, up] = np.kron(D, one)+1j*np.kron(one, D)
        H[np.arange(n*n), np.arange(n*n)] = s.p.ravel()
        H[np.arange(n*n)+n*n, np.arange(n*n)+n*n] = -s.p.ravel()
        e = np.linalg.eigvalsh(H)
        return e[np.argsort(abs(e))][:many]


# --- Full space ------------------------------------------------------------------------------------------
def bessel(l, x):
    """The waves J_l of a round pond, from the top downwards"""
    x = np.maximum(np.asarray(x, float), 1e-9)
    top = int(max(l, x.max()))+30
    top += top % 2
    up, now, out, add = np.zeros_like(x), np.full_like(x, 1e-250), np.zeros_like(x), np.zeros_like(x)
    for m in range(top, -1, -1):
        if m == l:
            out = now.copy()
        if m % 2 == 0:
            add = add+(2*now if m else now)
        up, now = now, 2*m/x*now-up
        big = abs(now) > 1e200
        if big.any():
            for a in (up, now, add, out):
                a[big] *= 1e-200
    return out/add


CALM = 2.


def dials(r, z, size, flat=1., calm=CALM):
    """How the pairs swing round a round line of radius `size`, as sig + i pi, and still to be brought to 1. Walk round the line, and the dials go round once. Walk through the ring, from far below to far above, and they do so too. A greater `flat` makes that quicker, and further than about `calm` from the ring all pairs are soon in step."""
    lib = np if isinstance(z, np.ndarray) else __import__("torch")
    z = flat*calm*lib.sinh(z/calm)
    return (r*r+z*z-size**2)+2j*size*z


class Can:
    """All waves in a round can, `wide` from its middle to its wall and `long`, that go round its axis by `j` (a half, three halves and so on). `many` is how many ways they can swing outwards, and along.
    There are four parts: the right-handed wave with its spin up and down, and the left-handed one. The pairs are given as sig + i pi for each place (distance from the axis, height). The dials below the middle are early by as much as those above are late, and then all sums are real."""
    def __init__(self, j=.5, wide=9., long=18., many=15, nr=100, nz=90):
        self.j, self.wide, self.long, self.nz = j, wide, long, nz
        low, high = round(j-.5), round(j+.5)
        x = np.linspace(.5, 4*many+20+high, 20000)
        v = bessel(high, x)
        i = np.nonzero(v[:-1]*v[1:] < 0)[0]
        a, b = x[i], x[i+1]
        for _ in range(45):
            m = (a+b)/2
            same = bessel(high, a)*bessel(high, m) > 0
            a, b = np.where(same, m, a), np.where(same, b, m)
        self.k = np.append(0, (a+b)/2)[:many]/wide
        g, w = np.polynomial.legendre.leggauss(nr)
        self.r = (g+1)*wide/2
        self.w = w*wide/2*self.r
        self.z = (np.arange(nz)-nz//2)*long/nz
        self.q = 2*math.pi/long*np.arange(-many, many+1)

        def shape(l, first):
            f = np.array([bessel(l, q*self.r) if q else first for q in self.k])
            size = np.sqrt((f*f)@self.w)
            return f/np.where(size > 1e-9, size, 1)[:, None]
        # One way to swing just rises towards the wall, and the parts that go round once more don't have it
        self.up, self.down = shape(low, (self.r/wide)**low), shape(high, 0*self.r)

    def matrix(self, pairs):
        nk, nq = len(self.k), len(self.q)
        n = nk*nq
        f = np.fft.fft(np.fft.ifftshift(pairs, axes=1), axis=1).real/self.nz
        d = (np.arange(nq)[:, None]-np.arange(nq)[None]) % self.nz
        turn = lambda s: np.einsum("kr,rm,lr->klm", s*self.w, f, s, optimize=True)[:, :, d].transpose(0, 2, 1, 3).reshape(n, n)
        H, i = np.zeros((4*n, 4*n)), np.arange(n)
        out, along = np.repeat(self.k, nq), np.tile(self.q, nk)
        for c, way in ((0, 1), (2, -1)):
            H[c*n+i, c*n+i], H[(c+1)*n+i, (c+1)*n+i] = way*along, -way*along
            H[c*n+i, (c+1)*n+i] = H[(c+1)*n+i, c*n+i] = way*out
        for c, s in ((0, self.up), (1, self.down)):
            t = turn(s)
            H[c*n:(c+1)*n, (c+2)*n:(c+3)*n], H[(c+2)*n:(c+3)*n, c*n:(c+1)*n] = t, t.T
        for c in (1, 3):
            H[c*n:c*n+nq], H[:, c*n:c*n+nq] = 0, 0
            H[range(c*n, c*n+nq), range(c*n, c*n+nq)] = 99.
        return H

    def ring(self, size, flat=1., calm=CALM):
        x = dials(self.r[:, None], self.z[None], size, flat, calm)
        x[:, 0] = x[:, 0].real                                  # the top of the can is its bottom, too
        return x/abs(x)

    def fields(self, wave):
        """The four parts of a wave at each place"""
        along = np.exp(1j*np.outer(self.q, self.z))/math.sqrt(2*math.pi*self.long)
        return [np.einsum("kr,kq,qz->rz", s, w, along, optimize=True) for s, w in zip((self.up, self.down)*2, wave.reshape(4, len(self.k), len(self.q)))]

    def on_the_line(self, pairs, size):
        """The wave that belongs to the line. There is just one for each j, and its energy is near j/size below zero."""
        e, v = np.linalg.eigh(self.matrix(pairs))
        i = min(np.nonzero(abs(e) < .995)[0], key=lambda i: abs(e[i]+self.j/size), default=None)
        return e, (None if i is None else float(e[i])), (None if i is None else v[:, i])


def spin_round(size, js, **can):
    """The energies that a wave can have on a ring. (For each wave with j and an energy below zero there is one that goes round by -j with that energy above zero. The dials let it run one way only.)"""
    out = []
    for j in js:
        c = Can(j, **can)
        low = c.on_the_line(c.ring(size), size)[1]
        if low is None or low < -.95:
            break
        out.append([j, -low])
    return out


REACH = 1., 1.1, 1.2, 1.3, 1.4                                # up to which energy the pairs feel the waves
JS = tuple(k+.5 for k in range(7))


class Sea:
    """What a ring weighs if all places below zero are taken"""
    def __init__(self, js=JS, **can):
        self.cans = [Can(j, **can) for j in js]
        self.free = [np.linalg.eigvalsh(c.matrix(np.ones((len(c.r), c.nz), complex))) for c in self.cans]

    def weigh(self, size, flat=1., calm=CALM):
        add, shares = np.zeros(len(REACH)), []
        for c, free in zip(self.cans, self.free):
            pairs = c.ring(size, flat, calm)
            e, low, v = c.on_the_line(pairs, size)
            if c.j == .5:
                wave, parts = -low, c.fields(v)
            e, free = e[abs(e) < 50], free[abs(free) < 50]
            shares.append([2*float(Ball.reach(cut, e).sum()-Ball.reach(cut, free).sum())/4/math.sqrt(math.pi) for cut in REACH])
            add += shares[-1]
        a, b, p, q = parts
        c = self.cans[0]
        vol = 2*math.pi*c.w[:, None]*c.long/c.nz
        much, runs = sum(abs(f)**2 for f in parts), 2*(a.conj()*b-p.conj()*q).real
        r, z = c.r[:, None], c.z[None]
        return dict(size=size, flat=flat, calm=calm, wave=wave, sea=add.tolist(), last=shares[-1], count=float((much*vol).sum()), radius=math.sqrt(float((much*vol*(r*r+z*z)).sum())), moment=abs(float((runs*r*vol).sum())))


LIMITS = .8, 1., 1.3, 1.6                                     # up to which momentum the pairs feel a wave at all


def felt(p, limit):
    """How much of a wave with the momentum `p` a pair feels: all of it if it is slow, and hardly any beyond `limit`"""
    return np.exp(-.5*(p/limit)**4)


class Plain:
    """The plainer way to draw the line. Pairs just don't feel fast waves, and every place below zero is taken by one wave that counts in full."""
    def __init__(self, limit, js=JS, **can):
        self.limit, self.cans, self.on = limit, [Can(j, **can) for j in js], []
        for c in self.cans:
            k, q = np.repeat(c.k, len(c.q)), np.tile(c.q, len(c.k))
            p = np.hypot(k, q)
            on = np.concatenate([(p < 1.75*limit) & ((part % 2 == 0) | (k > 0)) for part in range(4)])
            self.on.append((np.nonzero(on)[0], np.tile(felt(p, limit), 4)[on]))
        self.free = [self.levels(n, np.ones((len(c.r), c.nz), complex)) for n, c in enumerate(self.cans)]
        self.least = float(min(abs(e).min() for e in self.free))

    def levels(self, n, pairs):
        (i, f), c = self.on[n], self.cans[n]
        bare = c.matrix(0*pairs)
        return np.linalg.eigvalsh(bare[np.ix_(i, i)]+f[:, None]*(c.matrix(pairs)-bare)[np.ix_(i, i)]*f)

    def weigh(self, size):
        """All of it, and the wave on the line by itself"""
        all_, wave = 0., None
        for n, c in enumerate(self.cans):
            e = self.levels(n, c.ring(size))
            all_ += abs(self.free[n]).sum()-abs(e).sum()
            if wave is None:
                wave = float(abs(e).min())
        return [float(all_)+wave, wave]


def plain_ball(limit, sizes, wide=12., fast=5., top=16, n=260):
    """The same for the ball of pairs in whole.py: the least that a free wave weighs, and what a ball of each size does"""
    ball = Ball(wide, fast, top, n)

    def waves(sig, pi):
        out = []
        for K in range(top+1):
            for parity in (0, 1) if len(ball.k[K]) else ():
                H, parts = ball.matrix(K, parity, sig, pi)
                N, bare = len(ball.k[K]), np.zeros_like(H)
                for a, (_, _, way) in enumerate(parts):
                    U, V = slice(2*a*N, (2*a+1)*N), slice((2*a+1)*N, (2*a+2)*N)
                    bare[U, V] = bare[V, U] = way*np.diag(ball.k[K])
                f = np.tile(felt(ball.k[K], limit), 2*len(parts))
                out.append((K, parity, np.linalg.eigvalsh(bare+f[:, None]*(H-bare)*f)))
        return out
    free = waves(np.ones(n), np.zeros(n))
    least, rows = min(abs(e).min() for _, _, e in free), []
    for size in sizes:
        now = waves(*ball.turned(size))
        sea = sum((2*K+1)*(abs(f).sum()-abs(e).sum())/2 for (K, _, e), (_, _, f) in zip(now, free))
        sinks = min((e[abs(e).argmin()] for K, _, e in now if K == 0), key=abs)
        rows.append([size, float(sea+max(sinks, 0)), float(sinks)])
    return dict(limit=limit, least=float(least), rows=rows)


class Space:
    """A short wave in full space, on a ring of pairs that are held still. The box has `n` places each way, `dx` apart."""
    def __init__(self, size=4., n=72, dx=.3, dt=.1, js=(.5, 1.5, 2.5, 3.5), weights=(.77, 1., .77, .36)):
        import torch
        from .polarise import C, F, lines
        torch.set_num_threads(8)
        self.torch, self.lines, self.size, self.n, self.dx, self.dt, self.time = torch, lines, size, n, dx, dt, 0.
        x = (torch.arange(n, dtype=F)-n/2+.5)*dx
        self.x = torch.stack(torch.meshgrid(x, x, x, indexing="ij"))
        self.out, self.round = torch.hypot(self.x[0], self.x[1]), torch.atan2(self.x[1], self.x[0])
        pairs, far = dials(self.out, self.x[2], size), torch.hypot(self.out-size, self.x[2])
        self.pairs = pairs/pairs.abs().clamp(1e-9)*torch.tanh(far/dx)          # right on the line there is no way that a dial could point
        self.near = torch.sqrt((self.out-size)**2+self.x[2]**2) < 2.5
        k = 2*math.pi*torch.fft.fftfreq(n, dx, dtype=F)
        K = torch.stack(torch.meshgrid(k, k, k, indexing="ij"))
        long = torch.sqrt((K**2).sum(0))
        self.stay, self.go = torch.cos(long*dt).to(C), -1j*torch.sin(long*dt)/long.clamp(1e-9)*K
        wall = ((3-(n*dx/2-self.x.abs().amax(0)))/3).clamp(0, 1)**2
        self.soak = 1-.1*wall
        right = torch.zeros((2, n, n, n), dtype=C)
        left = right.clone()
        for j, weight in zip(js, weights):
            c = Can(j, 12., 24., 20, 160, 192)
            _, low, v = c.on_the_line(c.ring(size), size)
            parts = c.fields(v)
            i, m = abs(c.r-size).argmin(), c.nz//2
            sign = np.sign(parts[0][i-6:i+7, m-6:m+7].real.sum())                            # so that they all start in step at one side of the ring
            a, b, p, q = (self.lay(c, sign*f) for f in parts)
            one, more = torch.exp(1j*(j-.5)*self.round), torch.exp(1j*(j+.5)*self.round)
            right += weight*torch.stack([a*one, 1j*b*more])
            left += weight*torch.stack([p*one, 1j*q*more])
        # The same waves with an energy above zero
        flip = lambda f: torch.stack([f[1].conj(), -f[0].conj()])
        self.right, self.left = flip(left), -flip(right)
        self.scale()

    def lay(self, c, f):
        torch = self.torch
        r, t = torch.from_numpy(c.r), torch.from_numpy(np.array(f))
        i = torch.searchsorted(r, self.out.contiguous()).clamp(1, len(r)-1)-1
        u = ((self.out-r[i])/(r[i+1]-r[i])).clamp(0, 1)
        z = (self.x[2]/(c.long/c.nz)+c.nz//2).clamp(0, c.nz-1.001)
        j = z.long()
        v = z-j
        return (1-u)*(1-v)*t[i, j]+u*(1-v)*t[i+1, j]+(1-u)*v*t[i, j+1]+u*v*t[i+1, j+1]

    def scale(self):
        much = math.sqrt(float(self.much().sum()))
        self.right, self.left = self.right/much, self.left/much

    def back(self):
        """The same wave, sent off the other way"""
        flip = lambda f: self.torch.stack([f[1].conj(), -f[0].conj()])
        self.right, self.left = flip(self.right), flip(self.left)
        return self

    def in_step(self):
        self.pairs = self.torch.ones_like(self.pairs)
        return self

    def much(self):
        return ((self.right.abs()**2+self.left.abs()**2).sum(0))*self.dx**3

    def run(self, steps):
        torch, size = self.torch, self.pairs.abs().clamp(1e-12)
        c, s = torch.cos(self.dt/2*size), -1j*torch.sin(self.dt/2*size)/size
        turn, back = s*self.pairs, s*self.pairs.conj()

        def fly(f, way):
            a = torch.fft.fftn(f, dim=(1, 2, 3))
            return torch.fft.ifftn(self.stay*a+way*self.lines(self.go)(a), dim=(1, 2, 3))
        for _ in range(steps):
            r, l = c*self.right+turn*self.left, c*self.left+back*self.right
            r, l = fly(r, 1), fly(l, -1)
            self.right, self.left = self.soak*(c*r+turn*l), self.soak*(c*l+back*r)
            self.time += self.dt
        return self

    def report(self):
        """How much is left, how much of it is on the line, where round the ring the middle of that is (in turns), and how close together it is (1 if all of it is in one place)"""
        much = self.much()
        on = much*self.near
        mid = complex((on*self.torch.exp(1j*self.round)).sum())/max(float(on.sum()), 1e-12)
        return [self.time, float(much.sum()), float(on.sum()), math.atan2(mid.imag, mid.real)/2/math.pi, abs(mid)]


CLOUD = 20, 20, 8                                              # a film has so many places each way
SIDE = .92                                                     # and they are so far from each other


def shot(s, full):
    """A picture in 8 bits: the root of how much there is at each place, next to `full`"""
    torch = s.torch
    at = [(torch.arange(k, dtype=torch.float64)-(k-1)/2)*SIDE for k in CLOUD]
    where = torch.stack(torch.meshgrid(*at, indexing="ij"), -1)*2/s.dx/(s.n-1)
    soft = torch.nn.functional.avg_pool3d(s.much()[None, None], 3, 1, 1)
    f = torch.nn.functional.grid_sample(soft, where.flip(-1)[None].to(soft), align_corners=True)[0, 0]
    return base64.b64encode(torch.floor(255.99*torch.sqrt(f/full).clamp(0, 1)).numpy().astype("u1").tobytes()).decode()


def film(way, long=100., shown=100., every=1., pictures=True, **how):
    s = Space(**how)
    full = float(s.torch.nn.functional.avg_pool3d(s.much()[None, None], 3, 1, 1).max())
    if way == "against":
        s.back()
    if way == "step":
        s.in_step()
    rows, shots = [], []
    for _ in range(round(long/every)+1):
        rows.append(s.report())
        if pictures and s.time < shown+1e-6:
            shots.append(shot(s, full))
        s.run(round(every/s.dt))
    return dict(rows=rows, film=shots)


WAYS = "along", "against", "step"
SIZES = 1., 1.5, 2., 3., 4., 5., 6.
THIN = tuple(round(.5+.1*k, 1) for k in range(21))
BALLS = tuple(round(.5+.1*k, 1) for k in range(11))
HOLDS = tuple(round(.7+.1*k, 1) for k in range(24))
SHAPES = tuple((flat, calm) for calm in (1., 1.5, 2., 3.) for flat in (.8, 1., 1.3))
SHAPED = 1., 1.2, 1.4, 1.6
TRIED = dict(usual={}, wide=dict(wide=11., long=22., many=18, nr=120, nz=110), fast=dict(many=20, nr=120, nz=120))
FINE = dict(wide=12., long=24., many=22, nr=170, nz=140)
SET = dict(pm=PM, electron=KEV, reach=list(REACH), ring=4., calm=CALM, cloud=list(CLOUD), side=SIDE, every=1.)


def flat_run(way="along", long=100., **how):
    """The flat world: a short wave on a round edge of radius 7"""
    s = Flat(**how)
    if way != "step":
        s.ring(7.)
    s.put(7., 0., math.pi/2*(-1 if way == "against" else 1))
    rows = []
    for _ in range(round(long/5)+1):
        much = s.much()
        on = much*(abs(np.hypot(s.x, s.y)-7) < 2)
        mid = (on*np.exp(1j*np.arctan2(s.y, s.x))).sum()
        rows.append([s.time, float(much.sum()), float(on.sum()), math.atan2(mid.imag, mid.real)/2/math.pi])
        s.run(round(5/s.dt))
    return rows


def make():
    say = lambda *a: print(*a, flush=True)
    flat = dict(runs={way: flat_run(way) for way in WAYS}, fine=flat_run(n=256, dx=.125, dt=.125), levels=[[size, *sorted(Flat().levels(size, 6))] for size in (3., 5., 7.)])
    say(flat["levels"], [flat["fine"][-1], flat["runs"]["along"][-1]])
    rounds = [[size, spin_round(size, JS, **FINE)] for size in SIZES]
    say(rounds)
    sea = Sea()
    hold = [sea.weigh(size) for size in HOLDS]
    shapes = [sea.weigh(size, *how) for how in SHAPES for size in SHAPED]
    checks = [dict(name=k, **Sea(**how).weigh(1.5)) for k, how in TRIED.items()]
    for q in (*hold, *shapes, *checks):
        say(q["size"], q["flat"], q["calm"], round(q["wave"], 4), np.round(np.array(q["sea"])+q["wave"], 4), round(q["radius"], 3), round(q["moment"], 3))
    plain = dict(loop=[], ball=[plain_ball(limit, BALLS) for limit in LIMITS], checks=[])
    for limit in LIMITS:
        p = Plain(limit)
        plain["loop"].append(dict(limit=limit, least=p.least, rows=[[size, *p.weigh(size)] for size in THIN]))
    for how in (dict(wide=11., long=22., many=18, nr=120, nz=110), dict(many=20, nr=120, nz=120)):
        plain["checks"].append([1., *Plain(1.3, **how).weigh(1.)])
    say(plain)
    films = {way: film(way, shown=100. if way == "along" else 40.) for way in WAYS}
    films["fine"] = film("along", pictures=False, n=96, dx=.225, dt=.075, every=1.5)
    for k, f in films.items():
        say(k, np.round(f["rows"][::20], 3).tolist())
    return tidy(dict(set=dict(**SET, pull=[pull_for(c) for c in REACH], share=[math.erfc(1/c) for c in REACH]), flat=flat, rounds=rounds, hold=hold, shapes=shapes, checks=checks, plain=plain, films=films))


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for the loop are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the loop are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    need(isinstance(data, dict) and set(data) == {"set", "flat", "rounds", "hold", "shapes", "checks", "plain", "films"}, "something is missing")
    need(data["set"] == tidy(dict(**SET, pull=[pull_for(c) for c in REACH], share=[math.erfc(1/c) for c in REACH])), "they were made in another world")
    flat = data["flat"]
    for rows in (*(flat["runs"][way] for way in WAYS), flat["fine"]):
        need([q[0] for q in rows] == [5.*k for k in range(21)] and all(len(q) == 4 and all(map(number, q)) and 0 <= q[2] <= q[1] < 1.0001 for q in rows), "a run in the flat world is missing")
    need(min(q[2] for q in (*flat["runs"]["along"], *flat["fine"])) > .94 and max(flat["runs"][way][-1][2] for way in WAYS[1:]) < .06, "the loop in the flat world doesn't tell the ways apart")
    need([q[0] for q in flat["levels"]] == [3, 5, 7] and all(abs(sorted(map(abs, q[1:]))[2*k]*q[0]-k-.5) < .07 for q in flat["levels"] for k in range(3)), "the energies in the flat world are missing")
    need([q[0] for q in data["rounds"]] == list(SIZES), "the energies on a ring are missing")
    for size, q in data["rounds"]:
        need([j for j, _ in q] == [k+.5 for k in range(len(q))] and all(number(e, 0, .951) for _, e in q) and [e for _, e in q] == sorted(e for _, e in q), "the energies on a ring are damaged")
        need(size < 4 or len(q) >= 4 and all(abs(e*size-j) < .11 for j, e in q[:4]), "a wave doesn't need two rounds")
    for name, many in (("hold", len(HOLDS)), ("shapes", 4*len(SHAPES)), ("checks", len(TRIED))):
        need(len(data[name]) == many and all(len(q["sea"]) == len(q["last"]) == len(REACH) and all(map(number, (*q["sea"], *q["last"]))) and number(q["wave"], 0, 1) and number(q["count"], .999, 1.001) and number(q["radius"], 1, 4) and number(q["moment"], .5, 3) for q in data[name]), "a loop in the filled sea is missing")
    kinds = lambda name: [(q["size"], q["flat"], q["calm"]) for q in data[name]]
    need(kinds("hold") == [(size, 1, CALM) for size in HOLDS], "a size is missing")
    need(kinds("shapes") == [(size, *how) for how in SHAPES for size in SHAPED], "a shape is missing")
    need([q["name"] for q in data["checks"]] == list(TRIED) and kinds("checks") == [(1.5, 1, CALM)]*len(TRIED), "a check is missing")
    least = [min(q["wave"]+q["sea"][i] for q in data["hold"]) for i in range(len(REACH))]
    need(least == sorted(least) and least[0] < .8 and least[3] < .97 and least[4] > 1.01, "how far the loop holds itself has changed")
    all_alike = [q["wave"]+q["sea"][0] for q in data["checks"]]
    need(max(all_alike)-min(all_alike) < .002, "it depends on the space that we gave it")
    for name, sizes in (("loop", THIN), ("ball", BALLS)):
        rows = data["plain"][name]
        need([q["limit"] for q in rows] == list(LIMITS) and all([p[0] for p in q["rows"]] == list(sizes) and all(number(p[1], q["least"], 9) and number(p[2], -1.1, 1.1) for p in q["rows"]) and number(q["least"], .85, 1.05) for q in rows), f"the {name} holds itself in the plainer sums, or a size of it is missing")
        need(all(q["rows"] == sorted(q["rows"], key=lambda p: p[1]) for q in rows), f"the {name} has a best size in the plainer sums")
    need(all(abs(q[1]-data["plain"]["loop"][2]["rows"][THIN.index(1.)][1]) < .005 for q in data["plain"]["checks"]), "the plainer sums depend on the space that we gave them")
    films = data["films"]
    need(set(films) == {*WAYS, "fine"}, "a film is missing")
    for way in WAYS:
        need([q[0] for q in films[way]["rows"]] == list(range(101)) and len(films[way]["film"]) == (101 if way == "along" else 41), "a film is too short")
        need(all(isinstance(f, str) and len(base64.b64decode(f, validate=True)) == math.prod(CLOUD) for f in films[way]["film"]), "a picture is damaged")
    need([q[0] for q in films["fine"]["rows"]] == [1.5*k for k in range(68)], "the film on a finer grid is too short")
    for f in films.values():
        need(all(len(q) == 5 and all(map(number, q)) and 0 <= q[2] <= q[1] < 1.0001 for q in f["rows"]), "a film is damaged")
    need(min(q[2] for q in films["along"]["rows"]) > .94 and max(films[way]["rows"][40][2] for way in WAYS[1:]) < .05, "the line doesn't tell the ways apart")


if __name__ == "__main__":
    data = make()
    check(data)
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
