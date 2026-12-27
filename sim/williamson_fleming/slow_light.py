"""What if light slows near a charge, as Fleming says it does near matter?

In the rule used so far (full_aether.py) pairs get harder to line up any further as they line up. That is what lets a
charge hold light. But it also makes long waves go faster than c near the charge, by up to 2.3 times where pairs are 90% lined up.
Fleming has more torque change both the electric and the magnetic constant, so that light slows down (General relativity as
a quantum van der Waals torque effect, pp. 2-4; The Zero-Point Universe, ch. 23).

So let the magnetic constant M rise with the lining up as well. The energy is

    M |B|^2/2 + G (|v|^2 + a^2 |curl v|^2)/2g + V(p),    dp/dt = v = curl B,    dV/dp = F(|p|) p,    G = F^beta.

Long weak waves then go at sqrt(F/M) if their field points across the pairs and at sqrt((F + p F')/M) if it points along
them. The second is always the faster. The dial used here is

    M = (F + p F')^m.

m = 0 is the rule so far. At m = 1 no long wave beats c anywhere, and those that point across the pairs are slower than c. That M
should follow this formula is this lab's choice, made so that one dial goes from one case to the other.

What is worked out is weak light round one still charge, exactly, by its shape in distance from the charge. It comes in
two kinds. In one the pairs swing along the shells round the charge ("round"). In the other they also swing to and from it
("through"). Light is held if it turns faster than the ceiling, 2.289 turns per T0, since no wave far away can carry it off.
Close to the ceiling it reaches far out, so those cases are worked out again in a box twice as wide.

    python -m sim.williamson_fleming.slow_light
"""
from __future__ import annotations

import math
from pathlib import Path
import time

import numpy as np

from sim.williamson_fleming import free_light_runs as fr, full_aether as fa

OUT = Path(__file__).with_name("output")/"slow_light.json"
A, WIDTH, SPAN, POINTS = .06, .12, 1.6, 480
LAWS, BETAS, ALIGNS = ("share", "rotor", "barrier"), (1., 0.), (.6, .7, .8, .9, .95)
DIALS = tuple(round(.1*k, 1) for k in range(21))
LIGHTS = (("round", 1), ("through", 1), ("through", 2), ("through", 3), ("through", 4), ("through", 5))     # kind, and crests round the charge
SHOWN = ("share", "barrier")    # laws the lab lets you choose
CEILING = fa.band_top(A)
REACH, SHAPE = .6, 31   # the lab gets the shape of the light at this many places out to this distance


def along(p, law):
    """F + p F', what a wave feels whose field points along the pairs."""
    q = p*p
    if law == "share":
        return 1/(1-q)
    if law == "rotor":
        return (1-q)**-1.5
    if law == "barrier":
        return (1+q)/(1-q)**2
    raise ValueError(law)


def speeds(p, law, m):
    """How fast long weak waves go where the pairs are lined up by p: with their field across the pairs, and along them."""
    magnetic = along(p, law)**m
    return np.sqrt(fa.stiffness(p*p, law)/magnetic), np.sqrt(along(p, law)/magnetic)


def light(kind, law="share", beta=1., m=0., align=.9, l=1, points=POINTS, span=SPAN):
    """The fastest-turning weak light of a kind round a charge: its rate, its half radius, the distances and its shape.

    Half of the squared swing of the pairs, added up over space, lies within the half radius.

    With X = r x grad Y, "round" light has p = (u/r) X and "through" light has p = curl(u/r X). For each, the energy of
    lining up is one matrix and that of moving is another, and the rate is the highest that the two allow."""
    h = span/points
    r, edges = (np.arange(points)+1)*h, (np.arange(points+1)+.5)*h
    size = align/(fa.enclosed(r, WIDTH)/r**2).max()
    p, p_edge = (np.minimum(size*fa.enclosed(x, WIDTH)/x**2, align) for x in (r, edges))
    F = lambda p: fa.stiffness(p*p, law)
    M, G = (lambda p: along(p, law)**m), (lambda p: F(p)**beta)
    D, shell = (np.eye(points+1, points)-np.eye(points+1, points, -1))/h, l*(l+1)/r**2
    squared = lambda across, out: D.T@(across[:, None]*D)+np.diag(out*shell)
    if kind == "round":
        line_up = np.diag(F(p))
        # The magnetic field here is the one with the least energy that has the right curl.
        move = fa.W0**2*np.linalg.inv(squared(1/M(p_edge), 1/M(p)))+np.diag(G(p))+A*A*squared(G(p_edge), G(p))
    elif kind == "through":
        line_up = squared(F(p_edge), along(p, law))
        curl = squared(np.ones(points+1), np.ones(points))
        move = fa.W0**2*np.diag(M(p))+squared(G(p_edge), G(p))+A*A*curl@(G(p)[:, None]*curl)
    else:
        raise ValueError(kind)
    L = np.linalg.cholesky((move+move.T)/2)
    K = np.linalg.solve(L, np.linalg.solve(L, line_up).T)
    x, V = np.linalg.eigh((K+K.T)/2)
    u = np.linalg.solve(L.T, V[:, -1])
    swing = u*u
    if kind == "through":       # u is the magnetic field's shape, and the pairs swing as its curl
        steps = (D@u)**2
        swing = u*u*shell+(steps[1:]+steps[:-1])/2
    c = np.cumsum(swing)
    return fa.W0/math.tau*math.sqrt(x[-1]), float(np.interp(.5, c/c[-1], r)), r, u/r


def held(kind, law, beta, m, align, l):
    """The light if a charge holds it, or None. A box holds no light above the ceiling by itself, however wide it is."""
    out = light(kind, law, beta, m, align, l)
    if out[0] < 1.02*CEILING:
        out = light(kind, law, beta, m, align, l, points=2*POINTS, span=2*SPAN)
    return out if out[0] > 1.0002*CEILING else None


def limit(kind, law, beta, align, l=1, steps=9):
    """Roughly the m above which a charge no longer holds this light, or None if it still does at m = 4."""
    if held(kind, law, beta, 0., align, l) is None:
        return 0.
    low, high = 0., 4.
    if held(kind, law, beta, high, align, l):
        return None
    for _ in range(steps):      # raising m can only bring the rate down, so there is one place to look for
        mid = (low+high)/2
        low, high = (mid, high) if held(kind, law, beta, mid, align, l) else (low, mid)
    return (low+high)/2


def row(kind, law, beta, m, align, l):
    """[rate, half radius, shape] of the light a charge holds, or None if it holds none."""
    found = held(kind, law, beta, m, align, l)
    if found is None:
        return None
    f, half, r, shape = found
    s = np.interp(np.linspace(0, REACH, SHAPE), np.r_[0, r], np.r_[0, shape])
    return [round(f, 4), round(half, 4), [round(float(x), 2) for x in s/s[abs(s).argmax()]]]


def check(data):
    """Raise ValueError unless every kind of light is here, for every setting the lab offers, with numbers that make sense."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The slow-light results are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and all(isinstance(data.get(k), dict) for k in ("runs", "limits")), "a part is missing")
    need(all(isinstance(data.get(k), list) for k in ("dials", "aligns", "lined")), "a list is missing")
    need(data["dials"] == list(DIALS) and data["aligns"] == list(ALIGNS) and data.get("reach") == REACH, "they were made with other settings")
    need(number(data.get("ceiling")) and abs(data["ceiling"]-CEILING) < 1e-9, "the ceiling is wrong")
    need(len(data["lined"]) == SHAPE and all(number(x) and 0 <= x <= 1 for x in data["lined"]) and max(data["lined"]) > .9, "the charge is wrong")
    need(set(data["runs"]) == {f"{law}/{beta:g}/{align:g}/{kind}/{l}" for law in SHOWN for beta in BETAS for align in ALIGNS for kind, l in LIGHTS}, "a setting is missing")
    for name, rows in data["runs"].items():
        need(isinstance(rows, list) and len(rows) == len(DIALS), name)
        for q in rows:
            if q is None:
                continue
            need(isinstance(q, list) and len(q) == 3 and number(q[0]) and q[0] > CEILING and number(q[1]) and 0 < q[1] < 2*SPAN, name)
            need(isinstance(q[2], list) and len(q[2]) == SHAPE and all(number(x) and abs(x) <= 1 for x in q[2]) and max(map(abs, q[2])) > .9, name)
        # Raising the magnetic constant can only slow the light, so once it is let go it stays gone.
        rates = [q[0] if q else 0 for q in rows]
        need(all(a >= b for a, b in zip(rates, rates[1:])), f"{name} speeds up as the magnetic constant rises")
    need(set(data["limits"]) == {f"{law}/{beta:g}/{kind}/{l}" for law in LAWS for beta in BETAS for kind, l in LIGHTS}, "a limit is missing")
    need(all(m is None or (number(m) and 0 <= m <= 4) for m in data["limits"].values()), "a limit makes no sense")


def main():
    began, runs = time.perf_counter(), {}
    for law in SHOWN:
        for beta in BETAS:
            for align in ALIGNS:
                for kind, l in LIGHTS:
                    runs[f"{law}/{beta:g}/{align:g}/{kind}/{l}"] = [row(kind, law, beta, m, align, l) for m in DIALS]
            print(law, beta, f"{time.perf_counter()-began:.0f} s", flush=True)
    limits = {f"{law}/{beta:g}/{kind}/{l}": limit(kind, law, beta, .9, l) for law in LAWS for beta in BETAS for kind, l in LIGHTS}
    at = np.linspace(1e-3, SPAN, 1600)
    pull = fa.enclosed(at, WIDTH)/at**2
    lined = [round(float(x), 4) for x in np.interp(np.linspace(0, REACH, SHAPE), np.r_[0, at], np.r_[0, pull/pull.max()])]
    fr.save(OUT, dict(ceiling=CEILING, reach=REACH, lined=lined, aligns=ALIGNS, dials=DIALS, runs=runs, limits=limits))
    for name, m in limits.items():
        print(name, "still held at m = 4" if m is None else f"held up to about m = {m:.2f}")


if __name__ == "__main__":
    main()
