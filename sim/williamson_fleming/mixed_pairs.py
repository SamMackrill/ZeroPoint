"""What if the pairs aren't all alike? Fleming's have a continuous range of wavelengths; the model gave them one rate.

    python -m sim.williamson_fleming.mixed_pairs

Kind j is a share w_j of the pairs, with a rate u_j of its own. Neighbours of every kind resist turning at different
rates, so that torque acts on the average turning V = sum w_j v_j. With both resistances growing equally (beta = 1)
and p_j, v_j the tilt and turning of kind j,

    v_j'/u_j^2 = -p_j - b V',    b = 1/(W0^2 y),    y = x/(1-x),    x = (light's rate / pairs' rate)^2 if all are alike.

The light's shape is then exactly the one it has with a single rate, so only the kinds are left to work out.
No GPU is needed.
"""
from __future__ import annotations

import cmath
import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether as fa

OUT = Path(__file__).with_name("output")/"mixed_pairs.json"
RATE = fa.W0/math.tau           # turns per T0 of the pairs when all are alike
KEEP = dict(speed=0, energy=1, spin=2)     # what a new pair takes over besides the tilt: v/u^m
SPREADS = 0., .2, .4, .5, .6, .8, 1.


def trap(law="share"):
    """(rate of the held light, y) with every pair alike."""
    f = fa.heavier_shape(1., law)[0]
    x = (f/RATE)**2
    return f, x/(1-x)


def mix(spread, kinds=400):
    """Rates spread evenly over RATE (1 +- spread), in equal shares."""
    return RATE*(1+spread*((np.arange(kinds)+.5)/kinds*2-1)), np.full(kinds, 1/kinds)


def parted(rates, life):
    """How often each kind of pair is replaced, per T0. `life` is in turns of the pair itself."""
    return rates/life


def matrix(rates, shares, y, life=None, keep="energy"):
    """d/dt of the tilts p and s = v/u^m. A pair that goes is replaced by one of a kind drawn afresh, which takes over p and s."""
    m, u, n = KEEP[keep], math.tau*rates, len(rates)
    turn, push, b = u**m, u**(2-m), 1/(fa.W0**2*y)
    swap = np.zeros((n, n))
    if life:
        often = parted(rates, life)
        swap = often[:, None]*(np.tile(shares*often/(shares*often).sum(), (n, 1))-np.eye(n))
    free = np.hstack([-np.diag(push), swap])
    V = (shares*turn)@free/(1+b*(shares*u*u).sum())
    return np.vstack([np.hstack([swap, np.diag(turn)]), free-b*np.outer(push, V)])


def fading(rates, shares, y, life, keep="energy"):
    """(turns per T0, share of the light's energy lost each turn) when pairs come and go."""
    e, V = np.linalg.eig(matrix(rates, shares, y, life, keep))
    n = len(rates)
    start = np.linalg.solve(V, np.repeat([1., 0.], n).astype(complex))
    size = abs(start*(shares@V[:n]))*(e.imag > 0)
    z = e[size.argmax()]
    f = z.imag/math.tau
    return float(f), float(-math.expm1(2*z.real/f))


def heating(rates, shares, life, keep, f):
    """Share by which the energy of pairs shaking at random grows in one turn of light at rate f."""
    m, u, n = KEEP[keep], math.tau*rates, len(rates)
    often = parted(rates, life)
    S, O = often[:, None]*(np.tile(shares*often/(shares*often).sum(), (n, 1))-np.eye(n)), np.zeros((n, n))
    A, B = np.diag(u**m), np.diag(u**(2-m))        # averages of p^2, p s and s^2
    return float(math.expm1(np.linalg.eigvals(np.block([[S, 2*A, O], [-B, S, A], [O, -2*B, S]])).real.max()/f))


def follow(rates, shares, y, periods=60., life=None, keep="energy", step=.005):
    """Strength of the light, the size of the average tilt's swing, in each T0. The page does the same sum."""
    m, u = KEEP[keep], math.tau*rates
    turn, push, b = u**m, u**(2-m), 1/(fa.W0**2*y)
    stiff = 1+b*(shares*u*u).sum()
    p, s, out = np.ones(len(u)), np.zeros(len(u)), []
    if life:        # pairs swap at the middle of the step, and all of them feel the jolt that gives the average turning
        often, e = parted(rates, life), step/2
        pool, D, jolt = shares*often/(shares*often).sum(), 1/(1+e*often), push*b/stiff
        flow = shares*turn*often*D
        A = np.array([[(pool*D).sum(), e*(pool*D*jolt).sum()], [-flow.sum(), 1-e*(flow*jolt).sum()]])
        A = np.linalg.inv(A)

    def kick(dt):
        return s-dt*push*(p-b*(shares*u*u*p).sum()/stiff)
    for _ in range(round(periods)):
        peak = 0.
        for _ in range(round(1/step)):
            s = kick(step/2)
            p = p+step*turn*s
            s = kick(step/2)
            if life:
                m1, J = A@((pool*D*s).sum(), -(flow*s).sum())
                s = 2*D*(s+e*(often*m1-jolt*J))-s
                p = 2*D*(p+e*often*(pool*D*p).sum()/(pool*D).sum())-p
            peak = max(peak, abs((shares*p).sum()))
        out.append(peak)
    return np.array(out)


def response(w, lo, hi):
    """Average of u^2/(u^2-w^2) over rates spread evenly from lo to hi, carried on to decaying light."""
    def part(u):
        z = u-w
        return u+w/2*((cmath.log(z) if z.real > 0 else cmath.log(-z)-1j*math.pi)-cmath.log(u+w))
    return (part(hi)-part(lo))/(hi-lo)


def slow_pairs(y, share, f):
    """Complex rate of held light when `share` of the pairs have rates spread evenly from 0 to RATE and the rest have RATE."""
    w = complex(f)

    def off(w):
        return ((1-share)*RATE**2/(RATE**2-w*w)+share*response(w, 1e-12, RATE))*w*w/RATE**2-y
    for _ in range(100):
        d = 1e-6
        move = off(w)/((off(w+d)-off(w-d))/(2*d))
        w -= move
        if abs(move) < 1e-14:
            return w
    raise RuntimeError(f"No rate found for a share of {share}")


def dimming(share, f=1., a=.06):
    """Wavelengths in which ordinary light, with no charge near, loses half its energy to `share` slow pairs."""
    w = math.tau*f
    r = (1-share)*RATE**2/(RATE**2-f*f)+share*response(complex(f), 1e-12, RATE)
    b, c = 1/(r*w*w), 4*(a/fa.W0)**2
    k = cmath.sqrt(2/(b+cmath.sqrt(b*b-c)))
    return math.log(2)/(2*k.imag)*k.real/math.tau


def ceiling(spread, a=.06):
    """Fastest wave in open space, in turns per T0: y at 1/(2 a W0)."""
    return below(spread, 1/(2*a*fa.W0))


def below(spread, y):
    """Rate slower than every pair at which light with this y never fades. There is always one, though it may hug the slowest pair's."""
    if not spread:
        return RATE*math.sqrt(y/(1+y))
    lo, hi = RATE*(1-spread), RATE*(1+spread)
    a, b = 0., lo
    for _ in range(200):
        w = (a+b)/2
        if w in (a, b):
            break
        r = 1+w/2*math.log((hi-w)*(lo+w)/((hi+w)*(lo-w)))/(hi-lo)
        a, b = (w, b) if r*w*w/RATE**2 < y else (a, w)
    return a


def own_kind(rates, shares, own, law="share", align=.9, width=.12, a=.06, span=2., points=500, wall=1.2, rub=.6):
    """Complex rate of held light if a part `own` of the torque between neighbours acts only between pairs of one kind.

    Kinds can then turn against each other in short waves, which a rubbing layer beyond `wall` soaks up.
    """
    f, _, _, r, p = fa.heavier_shape(1., law, align, width, a, 1, span, points)
    h, n = r[1]-r[0], len(r)
    p0 = fa.enclosed(r, width)/r**2
    F = fa.stiffness((p0*align/p0.max())**2, law)
    A = np.diag(2/h**2+2/r**2)-np.diag(np.ones(n-1), 1)/h**2-np.diag(np.ones(n-1), -1)/h**2
    g = np.interp((np.arange(n+1)+.5)*h, r, F)
    D = (np.eye(n+1, n)-np.eye(n+1, n, -1))/h
    N = a*a/fa.W0**2*(D.T@(g[:, None]*D)+np.diag(F*2/r**2))
    shared = np.linalg.inv(A)+(1-own)*N
    hold = np.diag(F*(1-1j*rub*np.clip((r-wall)/(r[-1]-wall), 0, None)**2))
    u, w = (p*r).astype(complex), math.tau*f+0j
    pick = u/(u@u)
    for _ in range(40):
        S = dS = 0
        for rate, share in zip(rates, shares):
            B = np.diag(F/(math.tau*rate)**2)+own*N
            Q = np.linalg.inv(hold-w*w*B)
            S, dS = S+share*Q, dS+share*Q@(2*w*B)@Q
        x = np.linalg.solve(np.eye(n)-w*w*S@shared, (2*w*S+w*w*dS)@shared@u)
        move = 1/(pick@x)
        u, w = x*move, w+move
        if abs(move) < 1e-10*abs(w):
            return w/math.tau
    raise RuntimeError("The held light was lost")


def radial(rates, shares, law="share", periods=5., life=None, keep="energy", step=.0025, align=.9, width=.12, a=.06, span=1.6, points=160):
    """Every kind at every radius, with a different time step: checks that the light's shape stays put, so that `follow` tells the whole story.

    Returns the strength in each T0, and how far the shape has strayed at the end.
    """
    f, _, _, r, p = fa.heavier_shape(1., law, align, width, a, 1, span, points)
    h, n = r[1]-r[0], len(r)
    p0 = fa.enclosed(r, width)/r**2
    F = fa.stiffness((p0*align/p0.max())**2, law)
    A = np.diag(2/h**2+2/r**2)-np.diag(np.ones(n-1), 1)/h**2-np.diag(np.ones(n-1), -1)/h**2
    g = np.interp((np.arange(n+1)+.5)*h, r, F)
    D = (np.eye(n+1, n)-np.eye(n+1, n, -1))/h
    C = np.linalg.inv(A)+a*a/fa.W0**2*(D.T@(g[:, None]*D)+np.diag(F*2/r**2))
    m, u = KEEP[keep], math.tau*rates[:, None]
    turn, push, w = u**m, u**(2-m), shares[:, None]
    solve = np.linalg.inv(np.diag(F)+(w*u*u).sum()*C)      # F V' = F X - <u^2> (F p + C V'), X from pairs swapping
    shape = p*r
    if life:
        often = parted(u/math.tau, life)
        pool = w*often/(w*often).sum()

    def rate(z):
        P, s = z
        dP, ds = (often*((pool*q).sum(0)-q) for q in z) if life else (0*P, 0*s)
        V = solve@(F*((w*turn*ds).sum(0)-(w*u*u*P).sum(0)))
        return np.array([dP+turn*s, ds-push*(P+C@V/F)])
    z, out = np.array([np.tile(shape, (len(rates), 1)), np.zeros((len(rates), n))]), []
    for _ in range(round(periods)):
        peak = 0.
        for _ in range(round(1/step)):
            k1 = rate(z)
            k2 = rate(z+step/2*k1)
            k3 = rate(z+step/2*k2)
            z = z+step/6*(k1+2*k2+2*k3+rate(z+step*k3))
            total = (w*z[0]).sum(0)
            peak = max(peak, abs(total@shape)/(shape@shape))
        out.append(peak)
    return np.array(out), float(1-abs(total@shape)/math.sqrt((total@total)*(shape@shape)))


def study():
    laws = {law: trap(law) for law in ("share", "barrier")}
    lasting = []
    for law, (f, y) in laws.items():
        for d in SPREADS:
            left = follow(*mix(d, 2400 if d else 1), y, 100.)
            lasting.append((law, d, RATE*(1-d), ceiling(d), below(d, y), float(left[-10:].max())))
            print("lasting", lasting[-1], flush=True)
    f, y = laws["share"]
    slow = [(q, math.exp(400*2*math.tau*slow_pairs(y, q, f).imag), dimming(q)) for q in (1e-6, 1e-5, 1e-4, 1e-3, 1e-2)]
    print("slow", slow, flush=True)
    brief = []
    for d in (.05, .1, .2, .5):
        for life in (.5, .08):
            u, w = mix(d, 200)
            spin, energy = fading(u, w, y, life, "spin"), fading(u, w, y, life, "energy")
            brief.append((d, life, spin[1], heating(u[::2], w[::2]*2, life, "spin", spin[0]), energy[1]))
            print("brief", brief[-1], flush=True)
    apart = []
    for law in laws:
        for own in (1., .5):
            for d in (.03, .1):
                z = own_kind(RATE*np.array([1-d, 1+d]), (.5, .5), own, law)
                apart.append((law, own, d, z.real, math.exp(400*2*math.tau*z.imag)))
                print("apart", apart[-1], flush=True)
    return dict(rate=RATE, laws=laws, lasting=lasting, slow=slow, brief=brief, apart=apart)


TABLES = dict(lasting=6, slow=3, brief=5, apart=5)     # columns in each


def numbers(row, count):
    return isinstance(row, (list, tuple)) and len(row) == count and all(type(x) in (int, float) and math.isfinite(x) for x in row)


def check(data):
    """Raise ValueError unless the lab can fill its tables from this."""
    laws = data.get("laws") or {}
    for name, columns in TABLES.items():
        words = name in ("lasting", "apart")        # the first column names a law
        rows = data.get(name)
        if not rows or not all(numbers(r[words:], columns-words) and (not words or r[0] in laws) for r in rows):
            raise ValueError(f"mixed_pairs.json needs {columns} columns of numbers in every row of {name}")
    if not all(numbers(r, n) and min(r) > 0 for r, n in (([data.get("rate")], 1), *((v, 2) for v in laws.values()))):
        raise ValueError("mixed_pairs.json needs the pairs' rate, and for each law the light's rate and y")
    if {(law, d) for law, d, *_ in data["lasting"]} != {(law, d) for law in laws for d in SPREADS} or set(laws) != {"share", "barrier"}:
        raise ValueError("mixed_pairs.json needs every spread for both laws")
    if 1e-4 not in [r[0] for r in data["slow"]]:
        raise ValueError("mixed_pairs.json needs the case of one slow pair in 10,000")


def main():
    data = study()
    check(data)
    OUT.write_text(json.dumps(data)+"\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
