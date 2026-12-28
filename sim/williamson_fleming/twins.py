"""Two photons made together: is this where a field faster than light is needed?

Some light sources make pairs of photons with an odd link between them. The two fly off in opposite ways, and at each end a filter splits them: a photon goes through, or it is turned aside. The filters stand at 0°, 60° or 120°,
each chosen at random while the photons fly. Quantum mechanics says that the two always do the same if the filters stand alike, and in one case out of four if they don't. Experiments bear that out, as well as their filters and counters allow.
In our model the lamp starts both central pairs turning in the same plane, one that is different for each couple.

Fleming doesn't write about such photons, as far as we have found. So the question is asked for him: can his central pairs do that, and what would his fast fields have to do?

The rules for what a photon does at a filter at the angle a, if its pair turns in the plane p:

  chance    The wave splits, and a part cos²(p − a) of its energy goes through. The centre goes with the energy, as at the two slits. Each photon does so for itself.
  nearest   It goes through if its plane is less than 45° from the filter, and not otherwise.
  cards     Each photon carries an answer for each of the three angles, and both carry the same. (`nearest` is one way to fill in the cards.)
  told      As in `chance`, but the first photon to be split sends word to the other one through the aether: "turn to the plane of my filter", or to the one across it if it was turned aside. If word comes in time, the other one
            is split as if its pair had turned there all along. If not, it does as in `chance`.

The day. Word goes at the speed V in the aether, and the Earth moves through the aether. Two places L apart that measure at the same time by their own clocks don't do so by the aether's: one is first by γβL∥/c, where L∥ is how far
apart they are along the way we go. As the Earth turns, an east-west line stands square to that way twice in a turn (which we round to 24 hours), and then no word can come in time, whatever its speed is. If we go along the Earth's axis, it
stands square to our way all day.
Real photons don't come at exactly the same time. If one is late by ρL/c by our clocks, and β∥ is how fast we go along the line, word must go at c√(1 + (1 − β²)(1 − ρ²)/(ρ + β∥)²). That is equation 2 of Daniel Salart and others (2008).

    python -m sim.williamson_fleming.twins
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from sim.williamson_fleming import full_aether_runs as fr
from sim.williamson_fleming.atom import tidy

OUT = Path(__file__).with_name("output")/"twins.json"
ANGLES = (0., 60., 120.)
CARDS = tuple(f"{k:03b}" for k in range(8))                  # 1 is through and 0 is aside, for 0°, 60° and 120°
LIGHT = 299792.458                                           # km/s
WIND, TILT = 370., -7.                                       # how fast we go through the light left over from the Big Bang, in km/s, and how far that way points from the plane of the equator, in degrees
SPREAD = 5.4e-6                                              # how well the photons came in step for Salart and others: 0.32 billionths of a second over 18 km, as a part of the time that light takes. We take ρ to be spread by that much, evenly to both sides, in a bell curve.
SPEEDS = (1e1, 1e2, 1e3, 1e4, 1e5, 1e6, 2e10)                # of word, in light speeds. The last is the least that Fleming gives for his fields.
WINDS = (30., 370., 3000.)
DAYS = (1e3, 1e4, 2e10)                                      # word at these speeds is looked for all day
PAIRS = 400000


def split(plane, angle, r):
    """Whether photons go through a filter, each by the odds that the energy of its own wave gives"""
    return r.uniform(size=len(plane)) < np.cos(np.radians(plane-angle))**2


def pairs(rule, a, b, seed=0, first=None, in_time=True, deck=CARDS):
    """What many twins do at filters at the angles a and b, given in degrees for each of them. True is through."""
    r, n = np.random.default_rng([11, seed]), len(a)
    plane = r.uniform(0, 180, n)
    if rule == "chance":
        return split(plane, a, r), split(plane, b, r)
    if rule == "nearest":
        return tuple(np.cos(2*np.radians(plane-q)) > 0 for q in (a, b))
    if rule == "cards":
        hand = np.array([[int(c) for c in card] for card in deck])[r.integers(0, len(deck), n)]
        return tuple(hand[np.arange(n), np.round(np.asarray(q)/60).astype(int)] == 1 for q in (a, b))
    if rule == "told":
        left = r.uniform(size=n) < .5 if first is None else np.broadcast_to(first, n)
        lead = split(plane, np.where(left, a, b), r)
        now = np.where(in_time, np.where(left, a, b)+np.where(lead, 0, 90), plane)
        then = split(now, np.where(left, b, a), r)
        return np.where(left, lead, then), np.where(left, then, lead)
    raise ValueError(rule)


def tally(rule, n=PAIRS, seed=0, **more):
    """How often twins do the same with filters that stand alike, and with filters that don't; how often each goes through, whatever the other filter does; and Bell's sum S"""
    r = np.random.default_rng([12, seed])
    i, j = r.integers(0, 3, n), r.integers(0, 3, n)
    x, y = pairs(rule, 60.*i, 60.*j, seed, **more)
    alike = i == j
    out = dict(same=float(np.mean((x == y)[alike])), other=float(np.mean((x == y)[~alike])), sure=[float(math.sqrt(v*(1-v)/np.sum(k))) for v, k in ((np.mean((x == y)[k]), k) for k in (alike, ~alike))],
               through=[float(np.mean(x[(i == 0) & (j == q)])) for q in range(3)])
    if rule != "cards":
        a, b = 45.*r.integers(0, 2, n), 22.5+45.*r.integers(0, 2, n)
        x, y = pairs(rule, a, b, seed+1, **more)
        e = {(p, q): float(np.mean(np.where((x == y)[(a == p) & (b == q)], 1, -1))) for p in (0., 45.) for q in (22.5, 67.5)}
        out["bell"] = e[0., 22.5]-e[0., 67.5]+e[45., 22.5]+e[45., 67.5]
    return out


def search(tries=200000, seed=5):
    """Rules made up at random, for Bell's sum and for the three angles. Both photons know the same secret, one of 12, and for each secret and filter a chance to go through, which may differ from one end to the other. How near does any come to what quantum mechanics says?"""
    r = np.random.default_rng(seed)
    best, bell, done, cards = 1., 0., 0, 0
    while done < tries:
        n = min(5000, tries-done)
        share = r.dirichlet(np.full(12, .3), n)
        # Half of the rules are certain, as those come nearest, and half go by chance
        sharp = r.uniform(size=(n, 1, 1)) < .5
        ends = [np.where(sharp, r.uniform(size=(n, 12, 4)) < .5, r.uniform(size=(n, 12, 4))) for _ in range(2)]
        e = lambda p, q: np.sum(share*(2*ends[0][:, :, p]-1)*(2*ends[1][:, :, q]-1), 1)
        for s in ((1, 1, 1, -1), (1, 1, -1, 1), (1, -1, 1, 1), (-1, 1, 1, 1)):
            bell = max(bell, float(np.max(abs(s[0]*e(0, 0)+s[1]*e(0, 1)+s[2]*e(1, 0)+s[3]*e(1, 1)))))
        # Another question, for the three angles: twins that always do the same when the filters stand alike must carry the same cards. So take the cards of one end, for both, and see how seldom they do the same if the filters don't
        card = ends[0][:, :, :3][sharp[:, 0, 0]] > .5
        w = share[sharp[:, 0, 0]]
        other = np.mean([np.sum(w*(card[:, :, p] == card[:, :, q]), 1) for p, q in ((0, 1), (0, 2), (1, 2))], 0)
        best, done, cards = min(best, float(other.min(initial=1.))), done+n, cards+len(w)
    return dict(tries=tries, cards=cards, other=best, bell=bell)


# --- A day of looking for word that comes too late ---------------------------------------------------
def along(minute, wind=WIND, tilt=TILT):
    """How fast we go along an east-west line, in light speeds. The clock starts when the line points as nearly along our way as it can."""
    v = wind/LIGHT*math.cos(math.radians(tilt))*np.cos(2*math.pi*np.asarray(minute, float)/1440)
    return np.where(abs(v) < 1e-15, 0., v)                   # square is square, whatever the cosine leaves over


def needed(minute, wind=WIND, tilt=TILT, off=0.):
    """How fast word must go in the aether to come in time, in light speeds, between two places on an east-west line. `off` is ρ: by how much the one is measured later by our clocks, as a part of the time that light takes from place to place."""
    b = wind/LIGHT
    with np.errstate(divide="ignore"):
        return np.sqrt(1+(1-b*b)*(1-np.square(off))/np.square(off+along(minute, wind, tilt)))


def edge(speed, wind=WIND):
    """Word at this speed comes too late if ρ + β∥ is less than this, either way"""
    return math.inf if speed <= 1 else math.sqrt((1-(wind/LIGHT)**2)/(speed*speed-1))


def late(speed, wind=WIND, tilt=TILT):
    """For how many minutes a day word at this speed comes too late, if both are measured at exactly the same time by our clocks"""
    most, e = float(along(0., wind, tilt)), edge(speed, wind)
    return 1440. if e >= most else 4*1440/(2*math.pi)*math.asin(e/most)


def lost(speed, spread=SPREAD, wind=WIND):
    """For which part of the couples word at this speed comes too late, at the time of day when the line stands square to our way"""
    return math.erf(edge(speed, wind)/(math.sqrt(2)*spread))


def day(speed, wind=WIND, bins=96, n=6000, seed=3, spread=SPREAD):
    """What a test that goes on all day would find: how often twins do the same with filters that don't stand alike, in each quarter of an hour"""
    out = []
    for k in range(bins):
        r = np.random.default_rng([seed, k])
        when = 1440*(k+r.uniform(size=n))/bins
        i = r.integers(0, 3, n)
        x, y = pairs("told", 60.*i, 60.*((i+r.integers(1, 3, n)) % 3), 1000+k, in_time=needed(when, wind, off=r.normal(0, spread, n)) <= speed)
        out.append(float(np.mean(x == y)))
    return out


def build():
    rules = {k: tally(k) for k in ("chance", "nearest")}
    rules |= {"told": tally("told"), "late": tally("told", in_time=False), "cards": tally("cards"), "best": tally("cards", deck=CARDS[1:7])}
    return dict(rules=rules, deck={c: tally("cards", 60000, 7, deck=(c,)) for c in CARDS}, search=search(),
                late={f"{w:g}": [late(v, w) for v in SPEEDS] for w in WINDS}, lost=[lost(v) for v in SPEEDS], days={f"{v:g}": day(v) for v in DAYS})


def world():
    return dict(speeds=list(SPEEDS), winds=list(WINDS), wind=WIND, tilt=TILT, light=LIGHT, pairs=PAIRS, spread=SPREAD)


def pack(runs):
    return tidy(runs) | dict(set=world())


def check(data):
    """Raise ValueError unless every number the lab draws on is here, and they bear out what it says."""
    def need(ok, why):
        if not ok:
            raise ValueError(f"The results for the twins are damaged: {why}")
    number = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)
    need(isinstance(data, dict) and set(data) == {"rules", "deck", "search", "late", "lost", "days", "set"}, "something is missing")
    need(data["set"] == world(), "they were made in another world")
    need(set(data["rules"]) == {"chance", "nearest", "told", "late", "cards", "best"} and set(data["deck"]) == set(CARDS), "a rule is missing")
    for k, q in (data["rules"] | data["deck"]).items():
        need(all(number(q.get(v)) and 0 <= q[v] <= 1 for v in ("same", "other")) and len(q["sure"]) == 2 and len(q["through"]) == 3 and all(map(number, q["sure"]+q["through"])), f"{k} isn't whole")
    r = data["rules"]
    near = lambda k, v, want: abs(r[k][v]-want) < 5e-3
    need(near("chance", "same", .75) and near("chance", "other", .375) and near("late", "same", .75) and near("late", "other", .375), "photons that go by chance should agree as the sum says")
    need(near("nearest", "same", 1) and near("nearest", "other", 1/3) and near("best", "other", 1/3) and near("cards", "same", 1), "cards should get down to a third")
    need(near("told", "same", 1) and near("told", "other", .25), "twins that get word should do as real ones do")
    need(all(abs(r[k]["bell"]-v) < .02 for k, v in (("chance", math.sqrt(2)), ("nearest", 2), ("told", 2*math.sqrt(2)), ("late", math.sqrt(2)))), "Bell's sum is off")
    need(all(abs(v-.5) < 6e-3 for q in r.values() for v in q["through"]), "one end shouldn't be able to tell what the other does")
    need(all(q["same"] == 1 and q["other"] > 1/3-.01 for q in data["deck"].values()), "a card went below a third")
    s = data["search"]
    need(.3333 <= s["other"] < .3334 and 1.9 < s["bell"] <= 2+1e-9 and 0 < s["cards"] < s["tries"], "no rule without word should do better than Bell allows")
    need(set(data["late"]) == {f"{w:g}" for w in WINDS} and all(len(q) == len(SPEEDS) and all(map(number, q)) and all(a >= b for a, b in zip(q, q[1:])) and 0 <= q[-1] and q[0] == 1440 for q in data["late"].values()), "faster word should be late less often")
    need(len(data["lost"]) == len(SPEEDS) and all(map(number, data["lost"])) and data["lost"][0] == 1 and data["lost"][3] > .99 and 5e-6 < data["lost"][-1] < 1e-5, "how many couples word misses is off")
    need(set(data["days"]) == {f"{v:g}" for v in DAYS} and all(len(q) == 96 and all(number(v) and 0 <= v <= 1 for v in q) for q in data["days"].values()), "a day is missing")
    d = data["days"]
    need(max(d["1000"]) > .33 and min(d["1000"]) < .27 and max(d["10000"]) > .29 and max(d["2e+10"]) < .275, "the humps should be where word comes too late")


def main():
    data = json.loads(json.dumps(pack(build())))
    check(data)
    for k, q in data["rules"].items():
        print(k, q)
    print(data["search"])
    for w, q in data["late"].items():
        print("wind", w, dict(zip(map("{:g}".format, SPEEDS), q)))
    fr.save(OUT, data)


if __name__ == "__main__":
    main()
