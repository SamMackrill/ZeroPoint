"""Do 82 charges line up 82 times as much of the aether as one?

Ray Fleming writes that "the polarization of the quantum field is uniform for any polarizer-particle": each unit of charge always does the same. Then 82 of them close together, as in a nucleus of lead, should do 82 times as much. Here we ask that of Paul Dirac's full sea, and then of what was read off lead.

`split` puts all pairs in an even field and finds how much further than in proportion they lean, and why. `torn` lets a field run on until it pulls a pair right out. `magnet` does the same as `split` for a magnet, which light can feel.
`gathered` adds up all pairs round a nucleus. The waves are followed from the centre outwards and from far away inwards, so there is no box and no grid of waves (Eduard Wichmann and Norman Kroll did this sum first, in 1956). `level` finds the orbit of a muon or an electron, and `lines` what a detector should then read. READ has what detectors did read. `dive` lets the nucleus grow until its innermost place for an electron sinks into the sea.
Everything is in units in which hbar, the speed of light and the weight of the electron are 1.

    python -m sim.williamson_fleming.lean        all of it (about half a minute), then packed for the lab
"""
from __future__ import annotations

import json
import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

from .both import tidy
from .whole import PM

OUT = Path(__file__).with_name("output")/"lean.json"
ALPHA = 1/137.035999
EV = 510998.95                                                    # the electron's weight in eV
FM = PM*1e3                                                       # hbar/mc of an electron in fm
MUON, UNIT = 206.7682827, 1822.888486                            # how heavy a muon and an atomic mass unit are, next to an electron
TURNS = tuple(range(1, 9))                                        # with how many units of turning a wave goes round the nucleus. Each further one matters far less.
SKIN = 2.30/(4*math.log(3))                                       # fm. A nucleus doesn't end at once.
# Protons, mean weight, and the radius of the charge (fm, Angeli and Marinova 2013)
METALS = dict(Ba=(56, 137.327, 4.8386), Hg=(80, 200.59, 5.4581), Tl=(81, 202.972, 5.4666), Pb=(82, 207.2, 5.5012), U=(92, 238.03, 5.8571))
ENDS = {"4f5/2-3d3/2": ((4, 3), (3, 2)), "4f7/2-3d5/2": ((4, -4), (3, -3)), "5g7/2-4f5/2": ((5, 4), (4, 3)), "5g9/2-4f7/2": ((5, -5), (4, -4))}
# What germanium detectors read when a muon falls from one orbit to the next (eV, and one standard error): Tauscher et al. 1975, Dixit et al. 1975 and Vuilleumier et al. 1976, from table VIII of SLAC-PUB-1889. That review adds that the first of them comes out some 10 eV higher with the gold line that the others used.
# `rest` is what everything else does together (tables VII): a second pair in a row, light that jostles the muon, the pull on the nucleus, and the electrons outside.
READ = (("Ba", "4f5/2-3d3/2", 19, ((441376, 13), (441371, 12))), ("Ba", "4f7/2-3d5/2", 1, ((433926, 12), (433910, 12))),
        ("Ba", "5g7/2-4f5/2", -23, ((201282, 9),)), ("Ba", "5g9/2-4f7/2", -27, ((199915, 9),)),
        ("Hg", "5g7/2-4f5/2", -51, ((416100, 28),)), ("Hg", "5g9/2-4f7/2", -65, ((410292, 28),)),
        ("Tl", "5g7/2-4f5/2", -50, ((426851, 29),)), ("Tl", "5g9/2-4f7/2", -67, ((420741, 29),)),
        ("Pb", "5g7/2-4f5/2", -52, ((437754, 16), (437762, 13))), ("Pb", "5g9/2-4f7/2", -68, ((431363, 14), (431341, 11))))
VOLT = 1-8.16e-6                                                  # an eV has grown by that much since 1975, because the volt is known better
R = np.geomspace(1e-4, 10, 400)                                   # where we look at the cloud
SHOW = (1, 20, 40, 56, 82, 92, 118, 140, 155, 165)
MIDDLE = {155: -.65, 165: -.87}                                   # In these nuclei the innermost place for an electron lies in the lower half of the gap. It is still empty, so what parts full from empty places has to pass below it.
SEE = tuple(float(10**(-3+.05*k)) for k in range(73))             # where the lab shows it
FIELDS = (.3, .5, 1., 2., 4.)


# --- An even field ----------------------------------------------------------------------------------------
def split(n=400):
    """How much further than in proportion all pairs together lean in an even field, next to what Werner Heisenberg and Hans Euler found in 1936. First because a pair that leans gets stiffer, then because the field also drives the waves on, so each pair's lean keeps changing, and that carries it further.
    A wave with the push p along the field and the gap 2e turns over at the rate F/2e² (times what it has across). Look at it from its own leaning place. There it leans again, a little, because that place moves. Both are worked out to the fourth power of the field."""
    s, w = np.polynomial.legendre.leggauss(n)
    y = 6*(s+1)
    p, w = np.sinh(y), 6*w*np.cosh(y)
    e = np.sqrt(1+p*p)
    all_across = 2/(8*math.pi**3)*math.pi/2*360*math.pi**2
    return [float(all_across*(w*q).sum()) for q in (-1/(64*e**11), 9*p*p/(16*e**11))]


def torn(field, far=30., steps=60000):
    """How likely a field pulls a pair right out, once it has driven the wave all the way past its home. `field` is next to m²c³/e·hbar, 1.3 million million million volts a metre."""
    t = np.linspace(-far, far, steps+1)/field
    dt, a, b = t[1]-t[0], 1., -2*far
    size = math.hypot(a, b)

    def low(p):
        w = math.hypot(p, 1)
        q = np.array([-1, p+w], complex) if p > 0 else np.array([p-w, 1], complex)
        return q/np.linalg.norm(q)
    a, b = low(-far)
    push = field*(t[:-1]+dt/2)
    w = np.hypot(push, 1)
    c, s = np.cos(w*dt), np.sin(w*dt)/w
    for u, v, q in zip(c.tolist(), s.tolist(), push.tolist()):
        a, b = (u-1j*v*q)*a-1j*v*b, -1j*v*a+(u+1j*v*q)*b
    return float(1-abs(np.vdot(low(far), [a, b]))**2)


def magnet(b=.02, last=4000):
    """What an electric field and a magnet along one line do together, next to what the electric field does alone (`split`). In a magnet the waves can only go round in rows of circles. Each row is a sea in one direction, and leans the less the wider its circles are. We add up all rows, and take off what they would do if they lay close together."""
    n = np.arange(last+1)
    wide = 1+2*b*n
    rows = b*(np.where((n == 0) | (n == last), .5, 1)/wide).sum()-math.log(wide[-1])/2+(b/wide[-1])**2/6
    return float(rows/b**2/(12*math.pi**2)*360*math.pi**2)


# --- All pairs round a nucleus ----------------------------------------------------------------------------
def soft(z, radius):
    """A nucleus with `z` protons and a soft edge, as a mix of even balls. Its pull on an electron, and the balls: how wide, and how much is in each."""
    lo, hi = .5*radius, 1.6*radius
    x, w = np.polynomial.legendre.leggauss(200)
    for _ in range(60):
        c = (lo+hi)/2
        r, k = (x+1)/2*(c+25*SKIN), w/2*(c+25*SKIN)/(1+np.exp(((x+1)/2*(c+25*SKIN)-c)/SKIN))
        lo, hi = (c, hi) if (k*r**4).sum()/(k*r**2).sum() < radius**2 else (lo, c)
    x, w = np.polynomial.legendre.leggauss(16)
    x = min(9., c/SKIN*.999)*x
    wide, much = (c+SKIN*x)/FM, w*np.exp(-abs(x))/(1+np.exp(-abs(x)))**2*(c+SKIN*x)**3
    return balls(z, wide, much/much.sum())


def balls(z, wide, much):
    def pull(r):
        r = np.asarray(r, float)
        return -z*ALPHA*sum(k*np.where(r > a, 1/r, (3-(r/a)**2)/(2*a)) for a, k in zip(wide, much))
    pull.z, pull.wide, pull.much = z, wide, much
    return pull


def follow(r, pull, turn, energy):
    """Follow Dirac's waves outwards from the centre and inwards from far away. For each `r`: the small part next to the large one, for both, and how much the large part has grown since the step before. The steps are exact where the pull is even, and good to the fourth order where it isn't (Wilhelm Magnus)."""
    shape, c, k = np.broadcast(turn, energy).shape, math.sqrt(3)/6, math.sqrt(3)/12
    out, back = np.empty((2, len(r))+shape, complex), np.empty((2, len(r))+shape, complex)
    h = np.diff(r)
    first, second = r[:-1]+h*(.5-c), r[:-1]+h*(.5+c)
    v1, v2 = pull(first), pull(second)

    def step(i, way):
        d, (x, y), (v, u) = way*h[i], (first[i], second[i])[::way], (v1[i], v2[i])[::way]
        a, b, e = -turn/x, energy-v+1, v+1-energy
        p, q, s = -turn/y, energy-u+1, u+1-energy
        A, B, E = d/2*(a+p)+k*d*d*(q*e-b*s), d/2*(b+q)+2*k*d*d*(p*b-a*q), d/2*(e+s)+2*k*d*d*(s*a-e*p)
        w = np.sqrt(A*A+B*E+0j)
        big, tame = w.real > 300, np.where(w.real > 300, 300, w)
        t = np.where(abs(w) < 1e-9, 1, np.tanh(tame)/np.where(w == 0, 1, w))
        return A*t, B*t, E*t, np.where(big, w-math.log(2), np.log(np.cosh(tame)))
    v0, vn, end = pull(r[:1])[0], pull(r[-1:])[0], turn/r[-1]
    out[0, 0], out[1, 0] = np.where(turn < 0, (v0+1-energy)*r[0]/(1-2*np.minimum(turn, 0)), (1+2*turn)/((energy-v0+1)*r[0])), 0
    back[0, -1], back[1, -1] = (end-np.sqrt(1-(energy-vn)**2+end**2+0j))/(energy-vn+1), 0
    for j, (put, way) in enumerate(((out, 1), (back, -1))):
        for i in range(len(r)-1)[::way]:
            a, b = (i, i+1)[::way]
            p, q, s, grown = step(i, way)
            down = 1+p+q*put[0, a]
            put[0, b], put[1, b] = (s+(1-p)*put[0, a])/down, grown+np.log(down)
    return out, back


def upright(count=60, last=1e5):
    """Where to add up along the line of energies that are all imaginary. That line parts the full places from the empty ones."""
    x, w = np.polynomial.legendre.leggauss(count)
    t = (x+1)/2*math.asinh(last)
    return np.sinh(t), w/2*math.asinh(last)*np.cosh(t)


def counted(pull, middle=0.):
    """How much charge the full sea has at each R (e per unit of length), for each of TURNS, with nothing taken off. The energies that part full from empty places go through `middle`."""
    w, much = upright()
    turn = np.array([s*k for k in TURNS for s in (-1., 1.)])[:, None]
    (u, _), (v, _) = follow(R, pull, turn, middle+1j*w[None])
    return ((((1+u*v)/(u-v)).real*much).sum(-1)*2/math.pi*abs(turn[:, 0])).reshape(len(R), -1, 2).sum(-1)


def gathered(pull, middle=0., small=.02):
    """How much charge the pairs have moved to each R beyond what is in proportion, for each of TURNS. For the part in proportion we make the nucleus very weak."""
    weak = [counted(lambda r: s*small*pull(r)) for s in (1, -1)]
    return counted(pull, middle)-(weak[0]-weak[1])/2/small-(counted(lambda r: 0*r, middle) if middle else 0)


def total(rows):
    """All turns together. The ones that we didn't follow fall off like the fifth power."""
    k = np.arange(TURNS[-1]+1, 200)
    return rows.sum(-1)+rows[:, -1]*((TURNS[-1]/k)**5.).sum()


def weights(r):
    d = np.diff(r)
    return (np.r_[d, 0]+np.r_[0, d])/2


def lift(charge):
    """What a cloud with so much charge at each R does to the energy of a muon or an electron there"""
    c = charge*weights(R)
    return -ALPHA*((np.cumsum(c)-c/2)/R+np.cumsum((c/R)[::-1])[::-1]-c/R/2)


def proportion(pull, r=R, count=60, inner=24):
    """The same for the part in proportion: Edwin Uehling's sum over all pairs, for each ball of the nucleus"""
    x, w = np.polynomial.legendre.leggauss(count)
    y, w = 6*(x+1), 6*w
    t = np.cosh(y)
    w = w*np.sinh(y)**2*(1/t**3+1/(2*t**5))
    s, k = np.polynomial.legendre.leggauss(inner)
    k0, out = lambda q: np.exp(-q[..., None]*t)@w, np.zeros(len(r))
    for a, much in zip(pull.wide, pull.much):
        cut = np.minimum(r, a)
        for lo, hi in ((0*r, cut), (cut, 0*r+a)):
            q = lo[:, None]+(s+1)/2*(hi-lo)[:, None]
            out += much*3/(4*math.pi*a**3)*(k*(hi-lo)[:, None]/2*q*(k0(2*abs(r[:, None]-q))-k0(2*(r[:, None]+q)))).sum(-1)
    return -2*pull.z*ALPHA**2/(3*r)*out


@lru_cache
def nucleus(name):
    """Its pull, what the pairs do in proportion, and beyond that. A number stands for a nucleus with so many protons that may not exist."""
    pull = soft(*METALS[name][::2]) if name in METALS else balls(name, [1.2*(2.5*name)**(1/3)/FM], [1.])
    return pull, proportion(pull), total(gathered(pull, MIDDLE.get(name, 0.)))


# --- Orbits -----------------------------------------------------------------------------------------------
@lru_cache
def places(heavy):
    """Where we look at an orbit, in units of its own hbar/mc. To a muon the nucleus is wide, and to an electron it is tiny."""
    return np.geomspace(.01, 700, 1500) if heavy > 1 else np.geomspace(1e-4, 60, 1500)


def bare(n, turn, z, heavy=1.):
    """The energy of an orbit round a point with z charges, less the weight (Arnold Sommerfeld's formula)"""
    g = math.sqrt(turn**2-(z*ALPHA)**2)
    return heavy*((1+(z*ALPHA/(n-abs(turn)+g))**2)**-.5-1)


def level(pull, turn, guess, heavy=1., near=.02):
    """The orbit without a knot that has so much turning: its energy, less the weight, and how likely it is at each of `places`. `heavy` is the weight, and all is worked out in units that belong to it. Waves from the centre and from far away have to meet with the same slope, and only one energy near `guess` lets them."""
    r, guess = places(heavy), guess/heavy
    by, turn = lambda x: pull(x/heavy)/heavy, np.array([[float(turn)]])
    where = int(np.argmin(abs(by(r)-2*guess))) if guess > -.4 else int(np.argmin(abs(r-.4)))
    lo, hi = guess-near*abs(guess), min(guess+near*abs(guess), -1e-9)
    for _ in range(4):
        tries = np.linspace(lo, hi, 25)
        out, back = follow(r, by, turn, 1+tries[None])
        gap = (out[0, where, 0]-back[0, where, 0]).real
        k = np.nonzero(np.diff(np.sign(gap)))[0]
        if not len(k):
            raise ArithmeticError(f"no such orbit near {guess}")
        lo, hi = tries[k[0]], tries[k[0]+1]
    a, b = gap[k[0]], gap[k[0]+1]
    energy = lo-(hi-lo)*a/(b-a)
    out, back = follow(r, by, turn, np.array([[1+energy]]))
    size = np.r_[np.cumsum(out[1, :where+1, 0, 0].real), np.zeros(len(r)-where-1)]
    size[where+1:] = size[where]-np.cumsum(back[1, where:-1, 0, 0].real)
    small = np.r_[out[0, :where+1, 0, 0], back[0, where+1:, 0, 0]].real
    dense = np.exp(2*(size-size.max()))*(1+small**2)
    return float(energy*heavy), dense/(dense*weights(r)).sum()


def felt(what, dense, heavy=1.):
    """What an orbit feels of something that depends on the distance only"""
    r = places(heavy)
    return float((np.interp(np.log(r/heavy), np.log(R), what)*dense*weights(r)).sum())


def line(name, which):
    """The parts of the energy (eV) that a muon lets go when it falls to the next orbit: round a point, because the nucleus is wide, and what the pairs do in proportion and beyond"""
    z, weight, _ = METALS[name]
    heavy = MUON/(1+MUON/(weight*UNIT))
    pull, even, more = nucleus(name)
    rise, out = lift(more), []
    for n, turn in ENDS[which]:
        e = bare(n, turn, z, heavy)
        wide, _ = level(pull, turn, e, heavy)
        full, dense = level(lambda r: pull(r)+np.interp(np.log(r), np.log(R), even), turn, wide, heavy)
        out.append([e, wide-e, full-wide, felt(rise, dense, heavy)])
    return [(a-b)*EV for a, b in zip(*out)]


def electron(name="U"):
    """The same parts for the innermost electron of an atom that has lost all others"""
    pull, even, more = nucleus(name)
    e = bare(1, -1, METALS[name][0])
    wide, dense = level(pull, -1, e)
    return [q*EV for q in (e, wide-e, felt(even, dense), felt(lift(more), dense))]


def dive(last=169):
    """The energy of the innermost place for an electron, with its weight, as the nucleus grows. At -1 it meets the sea."""
    rows = []
    for z in list(range(60, 150, 10))+list(range(150, last+1)):
        pull = balls(z, [1.2*(2.5*z)**(1/3)/FM], [1.])
        # Go on along the curve through the last three
        guess = bare(1, -1, z) if len(rows) < 3 else sum(q[1]*math.prod((z-o[0])/(q[0]-o[0]) for o in rows[-3:] if o is not q) for q in rows[-3:])-1
        energy, _ = level(pull, -1, guess, near=.06)
        rows.append([z, 1+energy])
    return rows


def meets(rows):
    """How many protons it takes until the innermost place is as low as the sea"""
    (z, e), (_, f) = rows[-1], rows[-2]
    return z+(e+1)/(f-e)


def shares(rows):
    """What the pairs did in each reading, next to what they would do in proportion: what was read, how sure it is, and what our sum says. For `rows` see `line`."""
    out = []
    for (_, _, rest, reads), (name, _, point, wide, even, more) in zip(READ, rows):
        out += [[METALS[name][0], (e*VOLT-point-wide-rest)/even, off/even, 1+more/even] for e, off in reads]
    return out


def mean(rows):
    """All these readings together: what was read, how sure that is if they have nothing in common, and what our sum says"""
    w = np.array([q[2]**-2. for q in rows])
    return [float((w*[q[1] for q in rows]).sum()/w.sum()), float(w.sum()**-.5), float((w*[q[3] for q in rows]).sum()/w.sum())]


SET = dict(pm=PM, alpha=ALPHA, ev=EV, critical=EV/(PM*1e-12), metals={k: list(v) for k, v in METALS.items()}, read=[[a, b, c, [list(q) for q in d]] for a, b, c, d in READ], volt=VOLT, middle=list(MIDDLE.items()))


def make():
    say = lambda *a: print(*a, flush=True)
    parts, chance = split(), [[f, torn(f), math.exp(-math.pi/f)] for f in FIELDS]
    say("beyond in proportion", parts, sum(parts), "magnet with a field", magnet(), "torn out", chance)
    clouds = {}
    for z in SHOW:
        _, even, more = nucleus(z)
        grown = np.cumsum(more*weights(R))
        clouds[str(z)] = [np.interp(np.log(SEE), np.log(R), q).tolist() for q in (np.gradient(even, R)*R*R/ALPHA, grown)]
        say(z, "protons: beyond in proportion at most", grown.min(), "in all", grown[-1])
    lines = [[name, which, *line(name, which)] for name, which, _, _ in READ]
    for q in lines:
        say(*q)
    read = shares(lines)
    alone, rows = electron(), dive()
    say("all readings", mean(read), "heavy metals", mean([q for q in read if q[0] > 60]))
    say("uranium", alone, "the sea is reached at", meets(rows), "protons")
    return tidy(dict(set=SET, split=parts, torn=chance, magnet=magnet(), see=list(SEE), clouds=clouds, lines=lines, shares=read, mean=mean(read), heavy=mean([q for q in read if q[0] > 60]), uranium=alone, dive=rows, meets=meets(rows)), 7)


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    try:
        inspect(data)
    except (AttributeError, IndexError, KeyError, TypeError) as error:
        raise ValueError(f"The results on many charges at once are damaged: something is missing ({error!r})") from error


def inspect(data):
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results on many charges at once are damaged: {why}")

    def number(x, least=-math.inf, most=math.inf):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and least <= x <= most

    def like(x, y, off=1e-3):
        return number(x) and abs(x-y) <= off*abs(y)
    need(isinstance(data, dict) and set(data) == {"set", "split", "torn", "magnet", "see", "clouds", "lines", "shares", "mean", "heavy", "uranium", "dive", "meets"}, "something is missing")
    need(data["set"] == json.loads(json.dumps(tidy(SET, 7))), "they were made in another world")
    need(len(data["split"]) == 2 and like(data["split"][0], -2/7) and like(data["split"][1], 9/7) and like(data["magnet"], 5), "an even field does something else")
    need([q[0] for q in data["torn"]] == list(FIELDS) and all(len(q) == 3 and like(q[1], math.exp(-math.pi/q[0]), 2e-3) and like(q[2], math.exp(-math.pi/q[0])) for q in data["torn"]), "pairs are torn out more or less often than they should")
    need(len(data["see"]) == len(SEE) and all(map(like, data["see"], SEE)) and list(data["clouds"]) == [str(z) for z in SHOW], "a cloud is missing")
    for z, q in data["clouds"].items():
        need(len(q) == 2 and all(len(row) == len(SEE) and all(map(number, row)) for row in q), "a cloud has holes")
        need(max(q[0]) > 0 > min(q[1]) and abs(q[1][-1]) < .01*abs(min(q[1])) and max(q[1]) < .01*abs(min(q[1])), "a cloud leaves a charge behind")
    most = [abs(min(q[1])) for q in data["clouds"].values()]
    need(all(8*a*(y/x)**3/10 < b for (x, a), (y, b) in zip(zip(SHOW, most), zip(SHOW[1:], most[1:]))), "more charges don't make the pairs lean further")
    need([q[:2] for q in data["lines"]] == [list(q[:2]) for q in READ] and all(len(q) == 6 and all(map(number, q[2:])) for q in data["lines"]), "a line is missing")
    for name, which, point, wide, even, more in data["lines"]:
        z, weight, _ = METALS[name]
        (a, b), (c, d) = ENDS[which]
        heavy = MUON/(1+MUON/(weight*UNIT))
        need(like(point, (bare(a, b, z, heavy)-bare(c, d, z, heavy))*EV, 1e-6) and -150 < wide < 0 < even < 2500 and -.025*even < more < -.005*even, "a line is damaged")
    need(len(data["shares"]) == 14 and all(len(q) == 4 and all(map(lambda x, y: like(x, y, 1e-4), q, r)) for q, r in zip(data["shares"], shares(data["lines"]))), "a reading is damaged")
    for name, rows in (("mean", data["shares"]), ("heavy", [q for q in data["shares"] if q[0] > 60])):
        need(len(data[name]) == 3 and all(map(lambda x, y: like(x, y, 1e-3), data[name], mean(rows))), "the readings together are damaged")
    read, off, ours = data["heavy"]
    need((1-read)/off > 4 and abs(read-ours)/off < 2, "the readings don't bear out what the lab says")
    need(len(data["uranium"]) == 4 and all(map(lambda x, y: number(x, y-.3, y+.3), data["uranium"], (-132279.93, 198.5, -93.6, 5.))), "uranium is damaged")
    z, e = zip(*data["dive"])
    need(z == (*range(60, 150, 10), *range(150, 170)) and all(map(number, e)) and all(a > b > -1 for a, b in zip(e, e[1:])) and number(data["meets"], 169, 171) and like(data["meets"], meets(data["dive"])), "the orbit that sinks is damaged")


if __name__ == "__main__":
    data = make()
    check(json.loads(json.dumps(data)))
    OUT.write_text(json.dumps(data, separators=(",", ":"))+"\n", encoding="utf-8", newline="\n")
    print("written", OUT.stat().st_size, file=sys.stderr)
