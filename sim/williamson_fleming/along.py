"""Push an electron along. Does it do what a real one does?"""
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
from .both import COMPTON, F, HBAR, HOLD, Space, Thing, cross, cut, seen, square, tidy, times, turn, undo

OUT = Path(__file__).with_name("output")/"along.json"


class Moving(Space):
    """The same, between far-off plates that push the charge along with an even field `plates`. The grid steps along with it, but the pairs stay where they are."""
    def __init__(self, look, n, m, h, hold, magnet=0., off=0.):
        self.speed, self.plates, self.gap, self.up = torch.zeros(3, dtype=F), torch.zeros(3, dtype=F), 0., torch.tensor([0., 0., 1.], dtype=F)
        self.magnet = magnet
        super().__init__(look, n, m, h, hold, off=off)
        self.place, self.lag = self.where(), torch.zeros(3, dtype=F)
        c = torch.arange(n, dtype=F)-(n-1)/2
        self.edge = torch.nonzero(self.rim.flatten() > 0)[:, 0]
        card = gpu_both.card()
        self.card = card and gpu_both.Steps(card, (n, n, n))

    def where(self):
        """The middle of the charge, from where it began"""
        return self.middle()+torch.tensor(self.slid, dtype=F)

    def from_there(self, p):
        """Things that go along are shorter that way, and so are their fields"""
        v2 = float(square(self.speed))
        if v2 < 1e-12:
            return p
        v = self.speed.reshape(3, *[1]*(p.dim()-1))
        return p+(1/math.sqrt(1-v2)-1)/v2*(p*v).sum(0)*v

    def source(self):
        """Where the field seems to come from: off along the spin, and that is shorter too along the way it goes"""
        d, v, v2 = self.off*self.up, self.speed, float(square(self.speed))
        return self.middle()+(d if v2 < 1e-12 else d-(1-math.sqrt(1-v2))*(d@v)*v/v2)

    def far_off(self, a, b, side):
        return (1 if (a+1) % 3 == b else -1)*float(self.plates[3-a-b])

    def follow(self):
        super().follow()
        if self.gap:
            new = self.where()
            self.speed = self.speed+min(1., self.gap*self.m/4)*((new-self.place)/self.gap-self.speed)
            self.place = new

    def beyond(self):
        super().beyond()
        if not hasattr(self, "edge"):
            return
        # What the wheels near the walls should do, for a charge that goes along steadily and holds a magnet
        x, mid, far_mid, v = self.x.reshape(3, -1)[:, self.edge], self.middle(), self.source(), self.speed
        magnet = self.magnet*self.up
        fast = 1/math.sqrt(1-float(square(v)))
        self.wind = []
        for a in range(3):
            d, q = x-far_mid[:, None], x-mid[:, None]
            d[a] += .5
            q[a] += .5
            far, r = torch.sqrt(square(self.from_there(d))+.25), self.from_there(q)
            near = torch.sqrt(square(r)+.25)
            self.wind.append(-fast*cross(v[:, None].expand_as(d), d)[a]/far**3-(3*(magnet@r)*r[a]/near**2-magnet[a])/near**3/4/math.pi)

    def calm(self, dt):
        """Near the walls the wheels are led to turn as they would in open space, so that waves get out"""
        n = self.p.reshape(3, -1)[:, self.edge]
        n = n/torch.sqrt(square(n)).clamp(1e-9)
        k = .5*dt*self.rim.flatten()[self.edge]
        for a in range(3):
            full = torch.nn.functional.pad(self.e[a], [0, 0]*(2-a)+[0, 1])
            f = full.reshape(3, -1)
            f[:, self.edge] = (f[:, self.edge]+k*self.wind[a]*n)/(1+k)
            self.e[a] = cut(full, a, 3).clone()

    def go(self, time, dt=.25, open=True):
        self.gap = 8*dt
        if not (self.card and open):
            super().go(time, dt, open)
            self.turn_up()
            return self
        left = round(time/dt)
        self.card.load(self)
        while left:
            if float(self.middle().abs().max()) >= .7:       # only then does the grid have to move
                self.card.save(self)
                self.follow()
                self.card.load(self)
            else:
                self.follow()
            self.beyond()
            self.card.walls(self)
            self.card.go(min(left, 8), dt)
            self.p = self.card.read("p")
            left -= min(left, 8)
        self.card.save(self)
        self.time += round(time/dt)*dt
        self.turn_up()
        return self

    def turn_up(self):
        """Which way the spin points now, from how the energy runs round. (How much the pairs turn, `spin`, is counted by the wave itself, and it doesn't say how the whole thing is turned in space.)"""
        way = torch.tensor(self.runs()[1], dtype=F)
        self.up = way/torch.sqrt(square(way)).clamp(1e-9)

    # --- What it is like -----------------------------------------------------------------------
    def clock(self):
        """How the pairs in the wave stand now: one turn for all of them (a 3 by 3 table), and how much further they have turned for each step along x, y and z. We look at the pairs as the wave has turned them, so the wheels don't matter. At rest they then point away from the middle, all turned by the same."""
        x = self.x-self.middle()[:, None, None, None]
        weight = square(self.s)*(torch.sqrt(square(x)) < self.n/2-6)*torch.sqrt(square(self.p))
        some = torch.nonzero(weight.flatten() > 1e-4*weight.max())[:, 0]                      # the rest hardly counts
        s, p, x, weight = (f.reshape(-1, self.n**3)[:, some] for f in (self.s, self.p, x, weight[None]))
        weight = weight[0]
        q = turn(undo(s)/torch.sqrt(square(s)), p)
        q = q/torch.sqrt(square(q)).clamp(1e-12)
        there = self.from_there(x)
        there = there/torch.sqrt(square(there)).clamp(1e-9)
        lag = self.lag                                       # begin where we left off
        for _ in range(60):                                  # the slope that brings them most nearly in step
            a = lag@x
            c, s = torch.cos(a), torch.sin(a)
            back = torch.stack([c*q[0]+s*q[1], c*q[1]-s*q[0], q[2]])
            u, size, v = torch.linalg.svd((back*weight)@there.T)
            way = u@torch.diag(torch.tensor([1., 1., float(torch.sign(torch.linalg.det(u@v)))], dtype=F))@v
            want = way@there
            left, flat = want[0]*back[1]-want[1]*back[0], weight*(want[0]**2+want[1]**2)
            more = (weight*left*x).sum(1)/(flat*x*x).sum(1)
            lag = lag+more
            if float(more.abs().max()) < 1e-7:
                break
        self.lag = lag
        return way, lag.tolist(), float((want*back*weight).sum()/weight.sum())

    def steps(self, a):
        """How much further the wave is in its swing at each place than at the one before it along a, and how much of it there is. The wheels say how to compare the two. The wave counts turns by halves, so it swings once while its pairs turn twice."""
        here, there = cut(self.s, a, 3), times(self.u[a], cut(self.s, a, 3, 1))
        q = times(undo(here), there)
        return torch.atan2(q[3], q[0]), torch.sqrt(square(here)*square(there))

    def behind(self):
        """How much further behind in its swing the wave is for each step along x, y and z, on average"""
        return [-float((f*w).sum()/w.sum()) for f, w in map(self.steps, range(3))]

    def slice(self, a):
        """What the plane through the middle is like, with the way that it goes along x or z (a) and the other of the two: how much of the wave there is, where it is in its swing, and how well the pairs agree"""
        k = self.n//2
        much, agree = square(self.s)[:, k], torch.sqrt(square(self.p))[:, k]
        (f, v), (g, w) = ((q[:, k].numpy() for q in self.steps(b)) for b in (0, 2))
        return tuple(q if a == 0 else q.T for q in (much, torch.tensor(swing(f, v, g, w)), agree))

    def widths(self):
        """How far the wave is from its own middle, along x, y and z: the root of the average square"""
        ss = square(self.s)
        x = self.x-self.heart()[:, None, None, None]
        return torch.sqrt((x*x*ss).sum((1, 2, 3))/ss.sum()).tolist()

    def runs(self):
        """How much goes along x, y and z in all, and how much runs round its middle, about each of them"""
        flow = torch.stack(self.flow())
        x = self.x-self.heart()[:, None, None, None]
        return flow.sum((1, 2, 3)).tolist(), cross(x, flow).sum((1, 2, 3)).tolist()


# --- The runs ------------------------------------------------------------------------------------
ELECTRON, UP, ACROSS = HBAR/2, (0., 0., 1.), (1., 0., 0.)
# On a grid, waves as short as its steps lag behind light. A wave that goes at more than about 55% of light speed loses itself to them, all at once. So we stop before that.
RUNS = {
    # Spin, n, m, h/m and k/m, how wide to begin, the plates' field over m², which way, the speeds that we aim at, and how long it goes on by itself at each, times m
    "electron": (ELECTRON, 100, .4, 1, HOLD, 6, .05, UP, (.2, .4), 200),
    "electron/fast": (ELECTRON, 100, .4, 1, HOLD, 6, .05, UP, (.5,), 100),
    "electron/coarse": (ELECTRON, 80, .5, 1, HOLD, 6, .05, UP, (.2, .4), 200),
    "electron/right": (ELECTRON, 100, .28, 6, 8., 2.5, .05, UP, (.2, .4), 100),
    "middle/across": (40, 72, .4, 1, HOLD, 4, .03, ACROSS, (.2, .4), 200),
    "middle/up": (40, 72, .4, 1, HOLD, 4, .03, UP, (.2, .4), 200),
    "small/across": (2, 64, .3, 1, HOLD, 2.5, .02, ACROSS, (.2, .4), 200),
    "small/up": (2, 64, .3, 1, HOLD, 2.5, .02, UP, (.2, .4), 200),
}
FULL = ("electron", "electron/fast")                           # the ones with an electron's charge and our usual rules, on the best grid
TURNED = (ELECTRON, 80, .5, 1, HOLD, 6, .02, ACROSS, 900)     # and one that is pushed gently across its spin for so long
WHAT = "time given x y z turned lag_x lag_y lag_z sure wide_x wide_y wide_z energy px py pz spin up_x up_y up_z jx jy jz push".split()


def ready(spin, n, m, h=1, hold=HOLD, width=6., tol=2e-5):
    """One at rest, settled, and put in full space"""
    t = Thing(math.ceil(.71*n)+5, m, h*m, hold*m).mix(1, width).settle(spin, tol=tol).centred(tol=tol)
    r = t.report()
    return r, Moving(seen(t), n, m, h*m, hold*m, magnet=r["magnet"]/m, off=r["off"]/m)


class Ride:
    """Push it, let go of it, and keep an account. Everything that we write down is in units of 1/m."""
    def __init__(self, job, begun):
        spin, n, self.m, h, hold, width, push, way, *_ = job
        self.r, self.s = ready(spin, n, self.m, h, hold, width)
        m, self.begun = self.m, begun
        self.weight, self.push, self.way, self.dt = self.r["energy"]*m, push*m*m, torch.tensor(way, dtype=F), min(.25, .75/hold/m)
        self.rows, self.had, self.turned, self.pace, self.last = [], 0., 0., self.r["rate"]*m, (0., self.s.clock()[0])
        self.tick = round(5/m/self.dt/8)*8*self.dt           # we look that often
        self.look(0.)

    def look(self, pushed):
        s, m = self.s, self.m
        along, round_ = s.runs()
        now, _, sure = s.clock()
        lag = s.behind()
        k, gone = now@self.last[1].T, s.time-self.last[0]
        more = math.atan2(float(k[0, 1]-k[1, 0]), float(k[0, 0]+k[1, 1]))
        more += math.tau*round((self.pace*gone-more)/math.tau)   # whole turns that we didn't see
        self.turned += more
        if gone:
            self.pace, self.last = more/gone, (s.time, now)
        self.rows.append([s.time*m, self.had, *(s.where()*m).tolist(), self.turned, *(q/m for q in lag), sure, *(w*m for w in s.widths()), s.energy()/m, *(p/m for p in along), s.spin()[2], *s.up.tolist(), *round_, pushed/m/m])

    def on(self, field):
        self.s.plates = field*self.way
        self.s.go(self.tick, self.dt)
        self.had += field*self.tick                          # the field times the time
        self.look(field)

    def up_to(self, speed):
        """Push until that should give it this speed, harder and then less hard"""
        want, ramp, field = speed/math.sqrt(1-speed*speed)*self.weight/4/math.pi, 20/self.m, 0.
        while self.had < want-1e-9:
            field = min(self.push, max((want-self.had)/ramp, .02*self.push), field+self.push*self.tick/ramp, (want-self.had)/self.tick)
            self.on(field)

    def alone(self, time):
        for _ in range(round(time/self.m/self.tick)):
            self.on(0.)

    def tell(self, *more):
        print(f"{time.time()-self.begun:6.0f} s", *more, [round(q, 3) for q in self.rows[-1]], flush=True)


def ride(name):
    """One of the runs. It gives back how it was at rest, all that we looked at, and pictures of it at rest and at each speed."""
    torch.set_num_threads(int(os.environ.get("ALONG_THREADS", 1)))
    begun, job = time.time(), RUNS[name]
    t, a = Ride(job, begun), 0 if job[7] == ACROSS else 2
    t.alone(20)
    marks, seen_ = [len(t.rows)], [t.s.slice(a)]
    for v in job[8]:
        t.up_to(v)
        marks.append(len(t.rows))
        t.alone(job[9])
        marks.append(len(t.rows))
        seen_.append(t.s.slice(a))
        t.tell(name, v)
    return dict(start=t.r, rows=t.rows, marks=marks, slices=[[f.tolist() for f in q] for q in seen_])


def tipped(job=TURNED):
    """The electron-sized one, pushed gently across its spin. If its charge sits at one end, the push should make the spin go round like a leaning top."""
    torch.set_num_threads(int(os.environ.get("ALONG_THREADS", 1)))
    t = Ride(job, time.time())
    while t.s.time*t.m < job[8]:
        t.on(min(t.push, t.push*(t.s.time*t.m+5)/40))
    t.tell("tipped")
    return dict(start=t.r, rows=t.rows)


def run(raw):
    """All of the runs, one after another. Each is written to the file `raw` once it has ended, so that one can stop and go on."""
    done = json.loads(raw.read_text()) if raw.exists() else {}
    for name in [*RUNS, "tipped"]:
        if name not in done:
            done[name] = tipped() if name == "tipped" else ride(name)
            raw.write_text(json.dumps(done))
    return done


# --- For the browser -------------------------------------------------------------------------------
AT = {k: i for i, k in enumerate(WHAT)}
REACH = 15.                                                    # how much of each picture we keep, on each side of the middle, in 1/m


def slope(t, x):
    """How fast x grows, from the straight line that fits best"""
    t, x = np.asarray(t), np.asarray(x)
    return float(((t-t.mean())*x).sum()/((t-t.mean())**2).sum())


def coasts(r, way, m):
    """What it did while nobody pushed it, at each speed, next to how it was at rest. `lag` is how much further behind the wave is in its swing for each unit of length. `given` is what the plates gave it to get there, and `flow` how much energy goes along: the same thing, if the walls take nothing."""
    rows, (rest, *marks), out = np.array(r["rows"]), r["marks"], []
    col = lambda part, k: part[:, AT[k]]
    a, still, pictures = "xyz"[way], rows[1:rest], [[np.array(f) for f in q] for q in r["slices"]]
    pace, energy = slope(col(still, "time"), col(still, "turned")), col(still, "energy").mean()
    for i in range(0, len(marks), 2):
        q = rows[marks[i]:marks[i+1]]                           # the plates are off from the second row on that they are
        t, x = col(q, "time"), col(q, a)
        half = len(q)//2
        v = slope(t, x)
        others = [b for b in "xyz" if b != a]
        lag = float(col(q, "lag_"+a).mean())
        out.append(dict(v=v, first=slope(t[:half], x[:half]), last=slope(t[half:], x[half:]), far=float(x[-1]-x[0]), time=float(t[-1]-t[0]), given=float(4*math.pi*col(q, "given")[-1]/m),
                        aside=float(max(np.ptp(col(q, b)) for b in others)), pace=slope(t, col(q, "turned"))/pace, lag=lag, sure=sure(pictures[1+i//2], lag, m),
                        long=float((col(q, "wide_"+a)/col(still, "wide_"+a).mean()).mean()), wide=[float((col(q, "wide_"+b)/col(still, "wide_"+b).mean()).mean()) for b in others],
                        energy=float(col(q, "energy").mean()/energy), flow=float(col(q, "p"+a).mean()), spin=float(col(q, "spin").mean()/col(still, "spin").mean())))
    return dict(rate=pace, energy=float(energy), lots=out)


def swing(f, v, g, w):
    """Where the wave is in its swing at each place of a cut, from how much further it is from one place to the next, along the first way (f) and the second (g). We take what fits those best, and most where there is most of the wave (v and w)."""
    least = 1e-6*max(v.max(), w.max())
    v, w = v+least, w+least

    def ends(a, b):
        out = np.zeros((len(f)+1, len(f)+1))
        out[1:] += a
        out[:-1] -= a
        out[:, 1:] += b
        out[:, :-1] -= b
        return out
    much = np.pad(v, ((1, 0), (0, 0)))+np.pad(v, ((0, 1), (0, 0)))+np.pad(w, ((0, 0), (1, 0)))+np.pad(w, ((0, 0), (0, 1)))
    x, left = np.zeros_like(much), ends(v*f, w*g)
    z = left/much
    way, was = z, (left*z).sum()
    for _ in range(4000):
        q = ends(v*np.diff(way, axis=0), w*np.diff(way, axis=1))
        k = was/(way*q).sum()
        x, left = x+k*way, left-k*q
        z = left/much
        now = (left*z).sum()
        if now < 1e-20*much.max():
            break
        way, was = z+now/was*way, now
    return x-x[len(f)//2, len(f)//2]


def sure(cut_, lag, m):
    """How well the stripes that go with this lag fit a picture: 1 if the wave everywhere is where they say"""
    much, where, _ = cut_
    d = much*np.exp(1j*(where+lag*m*np.arange(len(much))[:, None]))
    return float(abs(d.sum())/much.sum())


def picture(cut_, m):
    """One of the pictures, cut to size, in whole numbers of 8 bits: how much of the wave there is (its root), where it is in its swing, and how well the pairs agree"""
    much, where, agree = cut_
    w, c = np.clip(1-agree**2, 0, 1)**2, np.arange(len(much))
    mid = [float((w.sum(1-k)*c).sum()/w.sum()) for k in (0, 1)]
    k = [max(0, round(q-REACH/m)) for q in mid]
    far = min(round(2*REACH/m)+1, len(much)-max(k))
    show = lambda f: base64.b64encode(np.floor(f[k[0]:k[0]+far, k[1]:k[1]+far]).astype("u1").tobytes()).decode()
    return dict(n=far, step=m, middle=[mid[0]-k[0], mid[1]-k[1]], much=show(255*np.sqrt(much/much.max())), swing=show(256*(where/math.tau % 1) % 256), agree=show(255*np.clip(agree, 0, 1)))


def pack(raw):
    """What the lab and the page need"""
    out = dict(set=dict(compton=COMPTON, rows=WHAT), runs={}, cuts=[], tipped=[])
    for name, job in RUNS.items():
        r, way = raw[name], 0 if job[7] == ACROSS else 2
        out["runs"][name] = dict(spin=job[0], m=job[2], h=job[3], hold=job[4], way=way, **{"start_"+k: r["start"][k] for k in ("energy", "rate", "wide", "off", "size")}, **coasts(r, way, job[2]))
    shown = [[np.array(f) for f in q] for q in [*raw["electron"]["slices"], raw["electron/fast"]["slices"][1]]]
    out["cuts"] = [dict(v=v, **picture(q, RUNS["electron"][2])) for v, q in zip([0, *(l["v"] for k in FULL for l in out["runs"][k]["lots"])], shown)]
    out["tipped"] = [[q[AT["time"]], q[AT["x"]], math.degrees(math.acos(max(-1, min(1, q[AT["up_z"]])))), q[AT["up_x"]], q[AT["spin"]]] for q in raw["tipped"]["rows"][::6]]
    return tidy(out)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results for the electron that we push along are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the electron that we push along are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most
    need(isinstance(data, dict) and set(data) == {"set", "runs", "cuts", "tipped"}, "something is missing")
    need(data["set"] == tidy(dict(compton=COMPTON, rows=WHAT)), "they were made in another world")
    need(set(data["runs"]) == set(RUNS), "a run is missing")
    for name, r in data["runs"].items():
        job = RUNS[name]
        need([r[k] for k in ("spin", "m", "h", "hold", "way")] == [*tidy([job[0], *job[2:5]]), 0 if job[7] == ACROSS else 2], "a run was made with other numbers")
        need(all(number(r[k], 0) for k in ("rate", "energy", "start_energy", "start_rate", "start_wide", "start_size")) and number(r["start_off"]) and len(r["lots"]) == len(job[8]), "part of a run is missing")
        for want, l in zip(job[8], r["lots"]):
            need(all(number(l[k]) for k in ("v", "first", "last", "far", "time", "given", "aside", "pace", "lag", "sure", "long", "energy", "flow", "spin")) and all(number(w) for w in l["wide"]), "part of a run is missing")
            g = 1/math.sqrt(1-l["v"]**2)
            need(abs(l["v"]-want) < .04 and l["last"] > .97*l["first"], "it should go on at the speed that we gave it")
            need(abs(l["pace"]*g-1) < .02 and abs(l["energy"]/g-1) < .03 and abs(l["long"]*g-1) < .09, "it should do what Einstein says")
            need(l["spin"] > .99 and l["sure"] > .95, "it should keep its spin, and its wave should have stripes")
    cuts = data["cuts"]
    need(len(cuts) == 4 and cuts[0]["v"] == 0 and [c["v"] for c in cuts[1:]] == [l["v"] for k in FULL for l in data["runs"][k]["lots"]], "a picture is missing")
    for c in cuts:
        need(c["step"] == RUNS["electron"][2] and len(c["middle"]) == 2 and all(number(v, 0, c["n"]) for v in c["middle"]), "part of a picture is missing")
        for k in ("much", "swing", "agree"):
            try:
                long = len(base64.b64decode(c[k], validate=True))
            except ValueError as error:
                raise ValueError(f"The results for the electron that we push along are damaged: a picture can't be read ({error!r})") from error
            need(long == c["n"]**2, "a picture has the wrong size")
    need(len(data["tipped"]) > 20 and all(len(q) == 5 and all(number(v) for v in q) for q in data["tipped"]), "the run across its spin is missing")


if __name__ == "__main__":
    kept = pack(run(Path(os.environ.get("ALONG_RAW", OUT.with_name("along_raw.json")))))
    for k, r in kept["runs"].items():
        print(k, {q: v for q, v in r.items() if q != "lots"}, *r["lots"], sep="\n  ")
    print(*kept["tipped"][::4], sep="\n")
    check(kept)
    OUT.write_text(json.dumps(kept, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
