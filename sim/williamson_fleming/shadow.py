"""Could a push from all sides be gravity? Two round bodies in random light, in the flat world.

Fleming takes gravity to be a push. Random light comes from everywhere and presses on every body, and two bodies keep some of it off each other, so they are pushed together (Fatio's idea, ch. 17 of his book).
Here the light is a wave u with

    ∂²u/∂t² = ∇²u − 2·takes·∂u/∂t − stiff·u + noise

A body that takes light in has takes > 0, and then the noise is what it gives back. With as much noise as goes with that much taking (`gives` = 1) it gives back just as much as it would take in with that light all round it. A mirror has stiff > 0 instead.
All round, a rim takes in everything and gives back random light, so the light in between comes evenly from all sides.

The same is worked out as a sum over waves that go round each body and back and forth between the two. Forces are in units of the energy of the random light on each λ₀².

    python -m sim.williamson_fleming.shadow       what is missing is run, then packed for the lab
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, dataclass, replace
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import num, tidy

OUT = Path(__file__).with_name("output")/"shadow.json"
SOLVER = 1
MIDDLE, SPREAD = 2*math.pi, 3.                     # the light's usual rate, and how far it strays from it
STEP = .03
SECOND, FIRST = (-49/18, 3/2, -3/20, 1/90), (0, 3/4, -3/20, 1/60)


@dataclass(frozen=True)
class Body:
    takes: float = 2.           # how fast light dies away in it
    gives: float = 0.           # what it gives back, next to what it takes: 0 or 1
    stiff: float = 0.           # for a mirror
    radius: float = .8


KEEPS, EVEN, MIRROR = Body(), Body(gives=1.), Body(takes=0., stiff=(1.5*MIDDLE)**2)


@dataclass(frozen=True)
class Case:
    left: Body = KEEPS
    right: Body = KEEPS
    apart: float = 4.
    time: float = 4000.
    seed: int = 1
    box: tuple = (18., 12.5)
    cell: float = .0625
    step: float = STEP
    rim: float = 1.5


# --- Waves that go round ----------------------------------------------------------------------------
def bessel(many, z):
    """J_0 … J_many at z, a real or complex number"""
    z = complex(z)
    top = 2*((int(max(many, abs(z)))+int(6*math.sqrt(40+max(many, abs(z))))+20)//2)
    out, a, b, total = np.zeros(many+1, complex), 0j, 1e-290+0j, 0j
    for m in range(top, 0, -1):
        a, b = b, 2*m/z*b-a
        if abs(b) > 1e200:
            a, b, total, out = a*1e-200, b*1e-200, total*1e-200, out*1e-200
        if m-1 <= many:
            out[m-1] = b
        if (m-1) % 2 == 0:
            total += (2 if m > 1 else 1)*b
    return out/total


def hankel(many, x):
    """H_0 … H_many at a real x: waves that go out"""
    j = bessel(max(many, 2*int(x)+40), x).real
    log = math.log(x/2)+.5772156649015329
    ks = range(1, (len(j)-1)//2)
    y = [2/math.pi*(log*j[0]-2*sum((-1)**k*j[2*k]/k for k in ks)), 2/math.pi*(-j[0]/x+log*j[1]+sum((-1)**k*(j[2*k-1]-j[2*k+1])/k for k in ks))]
    for m in range(1, many):
        y.append(2*m/x*y[-1]-y[-2])
    return j[:many+1]+1j*np.array(y[:many+1])


def both(a):
    """From orders 0 … n to −n … n"""
    n = len(a)-1
    return np.concatenate([[(-1)**m*a[m] for m in range(n, 0, -1)], a])


def answer(body, w, n):
    """How strong the wave that goes out is, for each order of wave that comes in"""
    q = np.sqrt(complex(w*w-body.stiff, 2*w*body.takes))
    slope = lambda f: np.array([-f[1], *((f[m-1]-f[m+1])/2 for m in range(1, n+1))])
    J, H, I = bessel(n+1, w*body.radius), hankel(n+1, w*body.radius), bessel(n+1, q*body.radius)
    dJ, dH, dI = slope(J), slope(H), slope(I)
    J, H, I = J[:-1], H[:-1], I[:-1]
    t = -(q*dI*J-w*I*dJ)/(q*dI*H-w*I*dH)
    return np.concatenate([t[:0:-1], t])


def sums(left, right, apart, w, ways=None):
    """What the light at one rate does to two bodies, `apart` along x. For each source of light (all round, the left body, the right body), the push along x on the left body and the right one, and what they take in.
    The light all round has an even energy of 1, and each body gives back as much as goes with `gives` = 1."""
    n = int(math.ceil(w*max(left.radius, right.radius)))+7
    m = np.arange(-n, n+1)
    H = both(hankel(2*n, w*apart))
    # A wave that goes out from one body, as waves that come in to the other. From the left one to the right one is along +x.
    order = m[:, None]-m[None, :]                       # what comes out, what goes in
    to_right, to_left = H[2*n-order], H[2*n-order]*(-1.)**np.abs(order)
    tl, tr = answer(left, w, n), answer(right, w, n)
    size, one = len(m), np.eye(len(m))
    whole = np.block([[one, -to_left*tr[None, :]], [-to_right*tl[None, :], one]])
    ways = ways or 4*n+int(4*w*apart)+16
    turn = 2*math.pi*np.arange(ways)/ways
    waves = 1j**(m % 4)[:, None]*np.exp(-1j*m[:, None]*turn[None])/math.sqrt(ways)
    shift = np.exp(1j*w*apart/2*np.cos(turn))
    sources = {"round": (np.vstack([waves/shift, waves*shift]), np.zeros((2*size, ways)))}
    for name, t, at in (("left", tl, 0), ("right", tr, size)):
        out = np.zeros((2*size, size), complex)
        out[at:at+size] = np.diag(np.sqrt(np.maximum(0, 1-np.abs(1+2*t)**2))/2)
        far = np.zeros_like(out)
        far[size:] = to_right@out[:size]
        far[:size] = to_left@out[size:]
        sources[name] = far, out
    result = {}
    for name, (comes, own) in sources.items():
        into = np.linalg.solve(whole, comes)
        leaves = into+2*(np.concatenate([tl, tr])[:, None]*into+own)
        row = []
        for part in (slice(0, size), slice(size, None)):
            a, c = into[part], leaves[part]
            # Momentum that comes in with the light, less what goes out with it
            row.append(float((-.5j*w*(c[:-1]*c[1:].conj()-a[:-1]*a[1:].conj()).sum()).real))
        for part in (slice(0, size), slice(size, None)):
            row.append(float(.5*w*((np.abs(into[part])**2).sum()-(np.abs(leaves[part])**2).sum())))
        result[name] = np.array(row)*2/w**2            # so that the light all round has an energy of 1 on each λ₀²
    return result


def strength(w, step=STEP):
    """How much noise there is at this rate, after two rounds of the filter in `filtered`"""
    z = np.exp(1j*w*step)
    a, b = ringing(step)
    return np.abs((1-1/z**2)/(1-a/z+b/z**2))**4


def ringing(step):
    fade = math.exp(-SPREAD*step/2)
    return 2*fade*math.cos(math.sqrt(MIDDLE**2-SPREAD**2/4)*step), fade**2


RATES = np.linspace(.8, 22., 107)
FINE = np.linspace(.8, 22., 531)                   # light can ring between mirrors, so they need more


def expected(left, right, apart, rates=None):
    """The push along x on the left body and on the right one, and what each takes in, less what it gives back"""
    rates = (FINE if left.stiff or right.stiff else RATES) if rates is None else rates
    s, total = strength(rates)*rates, np.zeros(4)
    for w, f in zip(rates, s/s.sum()):
        q = sums(left, right, apart, float(w))
        total += f*(q["round"]+left.gives*q["left"]+right.gives*q["right"])
    return total


# --- The waves themselves ----------------------------------------------------------------------------
class Sheet:
    def __init__(self, c):
        import torch
        self.torch, self.c, f = torch, c, torch.float32
        n = self.n = [2*round(v/c.cell/2) for v in c.box]
        x, y = ((np.arange(m)+.5-m/2)*c.cell for m in n)
        X, Y = np.meshgrid(x, y, indexing="ij")
        takes, gives, stiff, self.spots = np.zeros(n), np.zeros(n), np.zeros(n), []
        end = np.minimum(np.minimum(np.arange(n[0]), n[0]-1-np.arange(n[0]))[:, None], np.minimum(np.arange(n[1]), n[1]-1-np.arange(n[1]))[None])*c.cell
        rim = 5*np.clip(1-end/c.rim, 0, 1)**2
        takes += rim
        gives += rim
        tiny = (np.arange(8)+.5)/8*c.cell-c.cell/2
        for body, at in ((c.left, -c.apart/2), (c.right, c.apart/2)):
            # How much of each cell is in the body
            part = np.zeros(n)
            for a in tiny:
                for b in tiny:
                    part += np.hypot(X+a-at, Y+b) < body.radius
            part /= 64
            takes += part*body.takes
            gives += part*body.takes*body.gives
            stiff += part*body.stiff
            i, j = np.nonzero(part)
            box = slice(i.min(), i.max()+1), slice(j.min(), j.max()+1)
            self.spots.append((box, *(torch.tensor(q[box], dtype=f) for q in (part*body.takes, part*body.takes*body.gives, part*body.stiff))))
        dt, flat = c.step, c.step**2/c.cell**2
        self.lap = [flat*s for s in SECOND]
        self.now, self.last = (torch.zeros(n[0]+6, n[1]+6, dtype=f) for _ in range(2))
        self.down, self.up = (torch.tensor(q, dtype=f) for q in (1/(1+dt*takes), 1-dt*takes))
        self.stiff = torch.tensor(dt*dt*stiff, dtype=f)
        self.where = torch.tensor(np.flatnonzero(gives))
        # Noise that goes with that much taking, in a filter that keeps it near the usual rate
        self.loud = torch.tensor(np.sqrt(4*gives.ravel()[np.flatnonzero(gives)]/c.cell**2/dt), dtype=f)
        self.ring = [torch.zeros(len(self.where), 4, dtype=f)]
        self.dice = torch.Generator().manual_seed(c.seed)
        self.rings = [torch.zeros(len(self.where), dtype=f) for _ in range(8)]
        self.time = 0.

    def noise(self):
        a, b = ringing(self.c.step)
        x = self.torch.randn(len(self.where), generator=self.dice)
        r = self.rings
        for k in (0, 4):
            x1, x2, y1, y2 = r[k:k+4]
            y = x-x2+a*y1-b*y2
            r[k:k+4] = x, x1, y, y1
            x = y
        return x*self.loud

    def advance(self, look=True):
        t, u, v, dt, h = self.torch, self.now, self.last, self.c.step, self.c.cell
        m = u[3:-3, 3:-3]
        new = (2+2*self.lap[0]-self.stiff)*m-self.up*v[3:-3, 3:-3]
        n0, n1 = self.n
        for j in (1, 2, 3):
            new += self.lap[j]*(u[3+j:3+j+n0, 3:-3]+u[3-j:3-j+n0, 3:-3]+u[3:-3, 3+j:3+j+n1]+u[3:-3, 3-j:3-j+n1])
        push = t.zeros(self.n)
        push.view(-1)[self.where] = self.noise()
        new = (new+dt*dt*push)*self.down
        seen = []
        if look:
            for box, takes, gives, stiff in self.spots:
                a, b = (slice(s.start+3, s.stop+3) for s in box)
                speed = (new[box]-v[a, b])/2/dt
                slope = sum(FIRST[j]*(u[a.start+j:a.stop+j, b]-u[a.start-j:a.stop-j, b]) for j in (1, 2, 3))/h
                own = push[box]*(gives > 0)
                seen += [float(((own-2*takes*speed-stiff*u[a, b])*slope).sum())*h*h, float(((2*takes*speed-own)*speed).sum())*h*h]
        self.last = u
        self.now = t.zeros_like(u)
        self.now[3:-3, 3:-3] = new
        self.time += dt
        return seen


def energy(step=STEP):
    """How much energy the random light has on each λ₀², for noise as strong as ours"""
    w = np.linspace(.01, math.pi/step, 6000)
    return float((strength(w, step)*w).sum()*(w[1]-w[0])/2/math.pi)


def run(c, warm=40.):
    s = Sheet(c)
    for _ in range(round(warm/c.step)):
        s.advance(look=False)
    rows, part = [], round(20/c.step)
    for _ in range(round(c.time/20)):
        rows.append(np.mean([s.advance() for _ in range(part)], 0))
    rows = np.array(rows)/energy(c.step)
    left, took_left, right, took_right = rows.T
    pull = (left-right)/2
    mean = lambda a: [float(a.mean()), float(a.std(ddof=1)/math.sqrt(len(a)))]
    return dict(left=mean(left), right=mean(right), pull=mean(pull), took=mean((took_left+took_right)/2))


# --- What it would take ------------------------------------------------------------------------------
# The Sun's edge as seen from Earth (how wide next to how far), how fast Earth falls towards it (m/s²), Earth's mass (kg), light speed (m/s), what the Sun gives off (W), and how fast Earth goes round it (m/s)
SUN, FALLS, EARTH, C, SUNLIGHT, ROUND = 6.957e8/1.495979e11, 5.930e-3, 5.972e24, 2.99792458e8, 3.828e26, 2.978e4


def earth():
    """If Earth were pushed towards the Sun by stopping light and keeping its energy, and the Sun let nothing through: how much energy Earth would take in each second, next to what the Sun gives off, and how many days it would take to get as much as Earth is worth (mc²).
    `drag` is how hard ordinary light coming from all sides would hold Earth back on its way round, next to the Sun's pull. More of it comes from ahead: 4/3 v/c of the whole push."""
    seen = math.pi*SUN**2/4/math.pi                # the share of the sky the Sun takes up
    power = EARTH*FALLS*C/seen
    return dict(power=power, suns=power/SUNLIGHT, days=EARTH*C**2/power/86400, drag=4/3*ROUND/C/seen)


# --- The runs ---------------------------------------------------------------------------------------
KINDS = dict(keep=(KEEPS, KEEPS), even=(EVEN, EVEN), mirror=(MIRROR, MIRROR), one=(EVEN, KEEPS))
APART = tuple(2+.5*i for i in range(13))
TAKES = (.1, .2, .5, 1., 2.)
THIN = replace(KEEPS, takes=.2)


def cases():
    out = {f"{k}/4": Case(*pair, time=12000.) for k, pair in KINDS.items()}
    out |= {f"keep/{num(d)}": Case(apart=d, time=12000.) for d in (2.4, 6.)}
    out["even/2.4"] = Case(EVEN, EVEN, apart=2.4, time=12000.)
    out["thin/4"] = Case(THIN, THIN, time=12000.)
    keep = Case(time=6000.)
    return out | {"seed": replace(keep, seed=2), "wide": replace(keep, box=(24., 18.)), "cell": replace(keep, cell=.045, step=.02)}


def cached(c):
    return fr.CACHE/f"shadow_{hashlib.sha1(json.dumps([SOLVER, asdict(c)], sort_keys=True).encode()).hexdigest()[:12]}.json"


def one(job):
    name, c = job
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    path = cached(c)
    if not path.exists():
        fr.save(path, run(c))
    return name, json.loads(path.read_text(encoding="utf-8"))


def through(takes, radius=.8):
    """Roughly how much light gets through the middle of a body, if none is thrown back"""
    return math.exp(-4*takes*radius)


def pack(runs):
    all_, out = cases(), {}
    for name, q in runs.items():
        says = expected(all_[name].left, all_[name].right, all_[name].apart)
        out[name] = q | dict(says=dict(zip(("left", "right", "took_left", "took_right"), map(float, says))))
    live = {}
    for k, (a, b) in KINDS.items():
        live[k] = [[expected(replace(a, takes=v), replace(b, takes=v), d).tolist() for d in APART] for v in (TAKES if k != "mirror" else (0.,))]
    return tidy(dict(ours=dict(radius=KEEPS.radius, takes=KEEPS.takes, stiff=MIRROR.stiff), runs=out, live=dict(apart=APART, takes=TAKES, kinds=live), earth=earth()))


def check(data):
    """Raise ValueError unless every run the lab draws on is here, with numbers that bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for bodies in random light are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and all(isinstance(data.get(k), dict) for k in ("ours", "runs", "live", "earth")), "a part is missing")
    need(data["ours"] == dict(radius=KEEPS.radius, takes=KEEPS.takes, stiff=tidy(MIRROR.stiff)), "they were made with other settings")
    runs = data["runs"]
    need(set(runs) == set(cases()), "a run is missing")
    for name, q in runs.items():
        need(set(q) == {"left", "right", "pull", "took", "says"} and all(len(q[k]) == 2 and all(map(number, q[k])) and q[k][1] >= 0 for k in ("left", "right", "pull", "took")), name)
        for k, says in (("left", q["says"]["left"]), ("right", q["says"]["right"]), ("pull", (q["says"]["left"]-q["says"]["right"])/2), ("took", (q["says"]["took_left"]+q["says"]["took_right"])/2)):
            need(abs(q[k][0]-says) < 4*q[k][1]+.02*abs(says)+1e-4, f"the waves and the sum should agree for {name}")
    live = data["live"]
    need(live["apart"] == list(APART) and live["takes"] == list(TAKES) and set(live["kinds"]) == set(KINDS), "the curves are for other settings")
    for k, rows in live["kinds"].items():
        need(len(rows) == (1 if k == "mirror" else len(TAKES)) and all(len(r) == len(APART) and all(len(v) == 4 and all(map(number, v)) for v in r) for r in rows), f"the curves for {k} are broken")
    keep, even, one_ = (live["kinds"][k][-1] for k in ("keep", "even", "one"))
    need(max(abs(v[0]*d/keep[4][0]/APART[4]-1) for v, d in zip(keep, APART)) < .06, "the push should go down with distance as gravity would in a flat world")
    need(all(abs(v[0]) < .01*w[0] for v, w in zip(even[2:], keep[2:])), "bodies that give back what they take should not be pushed together")
    need(all(abs(v[1]) < .01*v[0] for v in one_), "only the one that gives back should be pushed")
    e = data["earth"]
    need(set(e) == {"power", "suns", "days", "drag"} and 1.8e36 < e["power"] < 2.1e36 and 20 < e["drag"] < 30, "the numbers for Earth are off")


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--only", default="")
    a.add_argument("--workers", type=int, default=1)
    a.add_argument("--list", action="store_true", help="only say which runs are missing")
    a = a.parse_args()
    all_ = cases()
    if a.list:
        print("\n".join(k for k, c in all_.items() if not cached(c).exists()))
        return
    runs = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, q in pool.map(one, [(k, c) for k, c in all_.items() if k.startswith(a.only)]):
            runs[name] = q
            print(name, *(f"{k} {v[0]:.4f} ± {v[1]:.4f}" for k, v in q.items()), flush=True)
    if not a.only:
        data = pack(runs)
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
