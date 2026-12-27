"""Works out the figures in the tables of full_aether.md from the recorded runs, so that the two can't drift apart.

    python -m sim.williamson_fleming.study_tables [--write]

It covers the tables from "When the resistance to turning grows too" to "What if the new pair brings its own light?".
Without --write it only lists the rows that no longer match. The cells that say which run a row is of are left alone.
"""
from __future__ import annotations

import json
import math
import sys

from sim.williamson_fleming import free_light_runs as fr, gradual as gr, handover as ho, own_light as ow
from sim.williamson_fleming.torque_check import SOLVER

STUDY = fr.ROOT/"full_aether.md"
FIRST, LAST = "## When the resistance to turning grows too", "**One jump after another.**"


def number(x, places=0):
    """As the lab writes it: halves go up, and a minus is a proper one. Nothing is just 0."""
    s = f"{math.floor(abs(x)*10**places+.5+1e-9)/10**places:.{places}f}"
    return "−"+s if x < 0 and float(s) else s


def percent(x, places=0):
    return number(100*x, places)+"%"


def runs(name):
    data = json.loads((fr.ROOT/"output"/f"{name}.json").read_text(encoding="utf-8"))
    if old := [k for k, r in data["runs"].items() if r.get("solver") != SOLVER]:
        raise ValueError(f"{name}.json has runs from another solver: {', '.join(old)}. Make them again first")
    return data


def outcome(r):
    return f"broke by {number(r['failed'])} T₀" if r["failed"] else f"to {number(r['rows'][-1][0])} T₀"


def patch(data, name):
    """Half radius at the start and at its widest, energy left, and how it ended."""
    r = data["runs"][name]
    half, first, last = [row[2] for row in r["rows"]], r["rows"][0], r["rows"][-1]
    return f"{number(half[0], 2)} → {number(max(half), 2)}", percent(last[1]/first[1]), outcome(r)


def moved(data, name):
    r = data["runs"][name]
    a, z = (dict(zip(data["columns"], row)) for row in (r["rows"][0], r["rows"][-1]))
    speed = r["config"]["speed"] if r["config"]["found"] else a["momentum"]/a["energy"]
    return (number(abs(speed*z["t"]), 1), number(z["x"]-a["x"], 3), f"{number(a['half'], 2)} → {number(z['half'], 2)}",
            percent(z["energy"]/a["energy"]), outcome(r))


def round_a_charge(data, name):
    r = data["runs"][name]
    if r["failed"]:
        return f"broke by {number(r['failed'])}", "–", "–"
    a, z = (dict(zip(data["columns"], row)) for row in (r["rows"][0], r["rows"][-1]))
    left = z["energy"]/a["energy"]
    return number(z["t"]), percent(left, 1 if left > .95 else 0), percent(z["wave"]/a["wave"])


def light(row):
    """Energy, less that of the charge's own field with no light. handover.py, gradual.py and own_light.py keep the same columns."""
    return row["energy"]-row["bare_energy"]


def rows(r):
    return [dict(zip(ho.COLUMNS, row)) for row in r["rows"]]


def carried(data, name):
    """Light still near the charge, and its momentum over its energy, over the last 30 T0."""
    q = rows(data["runs"][name])
    late = [x for x in q if x["t"] >= q[-1]["t"]-30]
    back = sum(x["momentum"]-x["bare_momentum"] for x in late)/sum(map(light, late))
    return percent(q[-1]["near"]/q[0]["near"]), ("+" if back > 0 else "")+number(back, 2)


def hopped(data, name):
    r = data["runs"][name]
    q = rows(r)
    most = max(x["bare_energy"] for x in q)/light(q[0])
    return f"broke by step {r['handovers']}" if r["failed"] else f"lasted all {r['handovers']} steps", number(most)+"×" if most > 1 else "–"


def held(data, name):
    """The share of the light still held, or why it can't be said."""
    if not name:
        return "–"
    r = data["runs"][name]
    if r["failed"]:
        return "pairs broke"
    q = rows(r)
    share, rough = (r[k]/light(q[0]) for k in ("held", "rough"))
    if share > 1.01*light(q[-1])/light(q[0]):
        return "mixed up"
    return "can't tell" if abs(share-rough) > .05 else percent(share)


def ringing(data, name):
    r = data["runs"][name]
    q = rows(r)
    left = q[-1]["bare_energy"]/light(q[0])
    return "–" if r["failed"] else number(left, 2 if left < .1 else 1), held(data, name) if not r["failed"] else f"pairs broke at {number(r['failed'])} T₀"


def expected(data, name):
    most = gr.builds_up(dict(gr.cases())[name], data["ringing"])/light(rows(data["runs"][name])[0])
    return "under 0.1" if most < .1 else number(most, 0 if most > 5 else 1)


def fades(data, law, step):
    group = "stiff" if law == "barrier" else "far" if step > .4 else "one"
    name = lambda t: f"{group}/{step:g}/{t}"
    return [held(data, name(t) if name(t) in data["runs"] else "") for t in (1, 2, 5, 10, 20, 40, 80)]


def shortest(data, law, step):
    """The time a step should take, from the rates halfway: one turn of the difference from the ceiling."""
    slow, other, *_ = next(row[4:] for row in data["halfway"] if row[0] == law and row[1] == step)
    return number(1/(min(slow, other)-data["ceiling"]))


def late(data, name):
    q = rows(data["runs"][name])
    after = next(x for x in q if x["charge"] > 0)
    return percent(q[-1]["kept"]/q[0]["kept"]), number(light(after)/light(q[0]), 1), number(light(q[-1])/light(q[0]), 1)


def shaking(r):
    """The most left in the charge's own field once the step is over, over what the field holds at rest."""
    most = max(x["bare_energy"] for x in rows(r) if x["t"] >= r["config"]["before"]+r["config"]["fade"]-1e-6)/r["rest"]
    return "under 0.1%" if most < .001 else percent(most, 1 if most < .1 else 0)


def tables():
    """For each table, how many of its columns come from the recordings, counted from the right, and those cells for every row.
    None where a table isn't covered, or for a cell worked out some other way."""
    torque, moving, charge, one, hand, grad, own = map(runs, ("torque_check", "moving_light", "charge_torque", "quantum_charge", "handover", "gradual", "own_light"))
    of = lambda f, data, names: [f(data, n) for n in names.split()]
    yield of(patch, torque, "beta/0 beta/0.4 beta/0.8 beta/1 beta/1.5 nolimit strong/0.4 strong/1x1.3 strong/1x1.6 strong/1x2")
    yield of(patch, torque, "window/2 window/2.2 window/2.2push both/hold both/push both/step both/fine both/finepush both/finestrong share/3 share/3push "
             "share/3.6 share/3.6push share/4 share/fine share/finepush both/1.5 both/nolimit")
    yield of(patch, torque, "longer/hold longer/push longer/fine longer/finepush longer/share longer/step longer/nolimit longer/nolimitstep strong/0")
    yield None              # the first solver against this one
    yield of(moved, moving, "kick/0 kick/0.5 kick/1 kick/2 kick/4 kick/1along kick/2along kick/1fine kick/1step kick/1share kick/1strong kick/1long speed/0.05 speed/0.1 both/1")
    yield of(moved, moving, "found/0.01 found/0.02 found/0.03 found/0.05 found/0.05fine found/0.05step found/0.05weak found/0.05tight both/0.05")
    yield of(round_a_charge, charge, "hold/0 hold/0.5 hold/1 hold/fine hold/barrier hold/1.5 hold/1.75 hold/2 hold/bare")
    yield of(round_a_charge, charge, "push/1 push/fine push/seed2 push/1.5 push/2")
    yield of(round_a_charge, charge, "plain/0.1 strong/0.1 plain/0.2 strong/0.2 plain/0.2fine strong/0.2fine plain/0.2push strong/0.2push plain/0.3 strong/0.3 plain/0.3fine strong/0.3fine")
    yield of(patch, one, "alone/0 alone/1 alone/push alone/30 alone/100 alone/300 both/0 both/1 both/30 both/60 both/100 both/300 both/push both/finebare both/fine both/step "
             "stronger/1 stronger/100 share/0 share/100")
    yield of(carried, hand, "glide/0.005 glide/0.01 glide/0.02 glide/0.03 glide/0.04 glide/0.06 hop/0 slow/0.02 slow/0.03 slow/0.035 slow/0.04 check/fine check/fine4 check/step check/wide "
             "check/along check/along4 plain/0.03 plain/0.06 plain/0.09 plain/0.12 stiff/0.1 stiff/0.15 stiff/0.2 half/0.03x half/0.03y half/0.04x half/0.04y mass/0.01+ mass/0.02+")
    yield of(hopped, hand, "jump/0.005 jump/0.01 jump/0.02 jump/0.03 hop/0.005 hop/0.01 hop/0.02 hop/0.03 hop/0.04")
    trade = {(law, a): (top, step) for law, a, top, step in hand["trade"]}
    yield [(percent(trade["share", a][0], 1), percent(trade["barrier", a][0], 1), f"{trade['share', a][1]:.2g}") for a in (.3, .5, .6, .7, .8, .9, .95)]
    yield [(*fades(grad, law, step), shortest(grad, law, step) if step < 1 else None)
           for law, step in (("share", .05), ("share", .1), ("share", .2), ("share", .3), ("share", .5), ("share", 1.), ("barrier", .2), ("barrier", .3))]
    yield [tuple(held(grad, n) for n in names) for names in (
        ("glide/0.0005", "", "walk/0.1/20", "walk/0.2/40"), ("glide/0.001", "walk/0.05/5", "walk/0.1/10", "walk/0.2/20"), ("glide/0.002", "walk/0.05/2.5", "walk/0.1/5", ""),
        ("glide/0.003", "", "", ""), ("", "", "firm/0.1/5", "firm/0.2/10"), ("firm/0.0008/0.02", "", "firm/0.1/2.5", "firm/0.2/5"))]
    yield [(expected(grad, n), *ringing(grad, n)) for n in
           ("timed/2.3", "timed/2.46", "walk/0.05/2.5", "timed/2.7", "timed/2.87", "timed/2.9", "uneven/0.05/2.5/1", "uneven/0.05/2.5/2")]
    yield [(*late(own, f"whole/{t:g}"), number(1+4*math.sin(math.pi*t)**2, 1)) for t in (0, .0625, .125, .25, .5, .75)]
    yield [(None,)*4 if own["runs"][new or steady]["failed"] else
           (held(grad, old), held(own, steady), held(own, new), shaking(own["runs"][new or steady])) for old, steady, new in (
        ("", "steady/1", ""), ("", "steady/1.5", "follow/1.5"), ("far/1/2", "steady/2", "follow/2"), ("", "steady/3", "follow/3"), ("", "steady/5", "follow/5"), ("", "", "follow/10"),
        ("far/0.5/2", "", "short/0.5"), ("one/0.3/2", "", "short/0.3"), ("", "", "stiff/2"), ("", "", "stiff/5"))]


def compare(text):
    """The study with every cell brought up to date, and [(line, as it is, as it should be)]."""
    lines = text.split("\n")
    start, stop = (next(i for i, s in enumerate(lines) if s.startswith(q)) for q in (FIRST, LAST))
    heads = [i for i in range(start, stop) if lines[i].startswith("|--")]
    want = list(tables())
    if len(heads) != len(want):
        raise ValueError(f"The study has {len(heads)} tables where {len(want)} were expected")
    wrong = []
    for head, cells in zip(heads, want):
        if cells is None:
            continue
        end = next(i for i in range(head+1, len(lines)) if not lines[i].startswith("|"))
        if end-head-1 != len(cells):
            raise ValueError(f"The table at line {head} has {end-head-1} rows where {len(cells)} were expected")
        split = lambda i: [q.strip() for q in lines[i].strip("|").split("|")]
        was, now = [], []
        for i, new in zip(range(head+1, end), cells):
            old = split(i)
            if len(old) != len(split(head-1)):
                raise ValueError(f"Line {i+1} has {len(old)} cells where its table has {len(split(head-1))}")
            fresh = old[:len(old)-len(new)]+[a if b is None else b for a, b in zip(old[-len(new):], new)]
            was.append(old[-len(new):])
            now.append(fresh[-len(new):])
            if fresh != old:
                line = "| "+" | ".join(fresh)+" |"
                wrong.append((i+1, lines[i], line))
                lines[i] = line
        if was != now and sorted(was) == sorted(now):
            raise ValueError(f"The rows of the table at line {head} are in another order than in tables()")
    return "\n".join(lines), wrong


def main():
    text, wrong = compare(STUDY.read_text(encoding="utf-8"))
    for line, old, new in wrong:
        print(f"{line}\n  {old}\n  {new}")
    print(len(wrong), "rows differ")
    if "--write" in sys.argv:
        STUDY.write_text(text, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
