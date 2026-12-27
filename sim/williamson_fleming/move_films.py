"""Films of the runs in handover.py, gradual.py and own_light.py, for the lab.

    python -m sim.williamson_fleming.move_films [--reuse] [--only ...]

Each run is made again just as it was, and must agree with the recorded one to within half a percent. The film keeps
the sheet of pairs that the charge moves in, z = 0, at places 1/16 of a wavelength apart that stay where they are while
the charge goes by. There the charge's own field lies in the sheet and the light tips the pairs out of it. For every
place and time it holds

    the charge's own field, px and py, and
    the light's size and timing, a and b: the pair is tipped out of the sheet by a cos(wt) + b sin(wt),

where w is the rate at which the held light turns. a and b change slowly, so a few samples in each T0 are enough.
"""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, replace
import gzip
import json
import math

import numpy as np

from sim.williamson_fleming import free_light_runs as fr, full_aether as fa, gradual as gr, handover as ho, own_light as ow
from sim.williamson_fleming.torque_check import SOLVER

OUT = fr.ROOT/"output"/"move_films.json"
APART = 1/16            # wavelengths between the places kept
ROWS = 12               # places kept either side of the line of motion
CLOSE = 5e-3            # most that any reading may differ from the recorded run, over the largest that reading gets


def simulate(kind, c, watch):
    if kind == "handover":
        return ho.simulate(c, log=False, watch=watch)
    if kind == "gradual":
        return ho.simulate(c, log=False, moves=gr.moves(c), watch=watch)
    return ho.simulate(c, log=False, moves=ow.moves(c), bring=lambda *q: ow.Newborn(c, *q), watch=watch)


def cases():
    """{name: (which study, its run, time between frames)}"""
    out = {}
    for u in (.005, .01, .02, .03, .04, .06):
        out[f"tiny/{100*u:g}"] = "handover", f"glide/{u:g}", 1.
    for d, fade in ((.05, 5), (.1, 10), (.2, 20), (.05, 2.5), (.1, 5)):
        out[f"long/{d:g}/{100*d/fade:g}"] = "gradual", f"walk/{d:g}/{fade:g}", 1.
    out["jump/old"] = "gradual", "far/1/2", .5
    out["jump/follow"] = "own", "follow/2", .5
    for late in (0., .0625, .125, .25, .5, .75):
        out[f"jump/{late:g}"] = "own", f"whole/{late:g}", .5
    out["four/follow"] = "own", "walk/2", .5
    out["four/random"] = "own", "walk/random", .5
    return out


AFTER = {"four/follow": 12., "four/random": 12.}     # these stop sooner after the last jump than the recorded runs do
ARCHIVES = dict(handover=ho.OUT, gradual=gr.OUT, own=ow.OUT)
SOURCES = dict(handover=ho.cases, gradual=gr.cases, own=ow.cases)


class Camera:
    """Keeps the sheet z = 0 at each sample."""

    def __init__(self, c):
        self.c, self.h, self.mid, self.frames = c, c.length/c.n, c.n//2, []
        self.skip = round(APART/self.h)
        if not math.isclose(self.skip*self.h, APART):
            raise ValueError("The places kept must fall on the grid")

    def __call__(self, i, gone, own, light, moving, w):
        n, mid, skip = self.c.n, self.mid, self.skip
        # Places that are whole multiples of APART from where the charge began, whichever way the box has gone.
        x = np.arange(n)
        x = x[(x-mid+gone) % skip == 0]
        y = mid+skip*np.arange(-ROWS, ROWS+1)
        sheet = lambda v: v[np.ix_(x, y)].numpy()
        # Each component sits half a cell along its own direction, so take the average from both sides.
        px = sheet((own[0][:, :, mid]+own[0].roll(1, 0)[:, :, mid])/2)
        py = sheet((own[1][:, :, mid]+own[1].roll(1, 1)[:, :, mid])/2)
        a, b = (sheet((v[2][:, :, mid]+v[2][:, :, mid-1])/2) for v in (light, moving))
        turned = (a+1j*b/w)*np.exp(1j*w*i*self.c.step)
        self.frames.append(((x[0]-mid+gone)//skip, i*self.c.step, px, py, turned.real, turned.imag))

    def pack(self):
        first, t, px, py, a, b = zip(*self.frames)
        light = np.array([a, b])
        top = float(np.hypot(*light).max())
        # Nothing can pass full alignment, which is 1. The light goes in as its square root, so thin light still shows.
        whole = np.concatenate([np.array([px, py]), np.sign(light)*np.sqrt(abs(light)/top)])
        # Neighbouring frames are alike, so keep the change from one to the next.
        q = np.rint(whole*127).astype(np.int8)
        q = np.concatenate([q[:, :1], np.diff(q, axis=1)], axis=1, dtype=np.int8, casting="unsafe")
        return dict(columns=q.shape[2], rows=q.shape[3], apart=APART, first=[int(x) for x in first], t=[round(x, 3) for x in t], top=top,
                    blob=base64.b64encode(gzip.compress(q.tobytes(), 9, mtime=0)).decode("ascii"))


def unpack(film):
    """(px, py, a, b) by frame, column and row."""
    q = np.frombuffer(gzip.decompress(base64.b64decode(film["blob"])), np.int8).reshape(4, len(film["t"]), film["columns"], film["rows"])
    whole = np.cumsum(q, axis=1, dtype=np.int8)/127
    return np.concatenate([whole[:2], film["top"]*whole[2:]*abs(whole[2:])])


def places(kind, c, t):
    """[[place, share of the charge there], ...] at each time."""
    moves = {i: (a, b, s, None) for i, (a, b, s, _) in (ow if kind == "own" else gr).moves(c).items()} if kind != "handover" else {}
    if kind == "handover":
        last = 0.
        for i, x in ho.places(c, round(c.periods/c.step)):
            moves[i], last = (last, x, 1., None), x
    now, out, todo = {0.: 1.}, [], sorted(moves)
    for time in t:
        while todo and todo[0] <= round(time/c.step):
            a, b, share, _ = moves[todo.pop(0)]
            now[a], now[b] = now.get(a, 0.)-share, now.get(b, 0.)+share
        now = {x: s for x, s in now.items() if abs(s) > 1e-9}
        shown = {x: s for x, s in now.items() if abs(s) > 5e-4}
        out.append([[round(x, 4), round(s, 3)] for x, s in sorted(shown.items())])
    return out


def filmed(name):
    """What to run for a film."""
    kind, source, every = cases()[name]
    c = replace(dict(SOURCES[kind]())[source], every=every)
    return replace(c, after=AFTER[name]) if name in AFTER else c


def film(name):
    kind, source, _ = cases()[name]
    c = filmed(name)
    camera = Camera(c)
    r = simulate(kind, c, camera)
    return dict(kind=kind, source=source, solver=SOLVER, config=asdict(c), f=r["f"], failed=r["failed"], seconds=r["seconds"], rows=r["rows"],
                rest=r["rest"], places=places(kind, c, [f[1] for f in camera.frames]), film=camera.pack())


def differs(r, old):
    """The most each column of the new run differs from the recorded one, over that column's largest value. A field that
    never stirs leaves only rounding behind, about 1e-13 of its energy at rest, so less than 1e-9 of that counts as none."""
    if (r["failed"] is None) != (old["failed"] is None) or r["failed"] is not None and abs(r["failed"]-old["failed"]) > .5:
        return {"broke": math.inf}
    new = {round(p[0], 3): p for p in r["rows"]}
    both = [(new[round(p[0], 3)], p) for p in old["rows"] if round(p[0], 3) in new]
    a, b = np.array(both).transpose(1, 0, 2)
    least = [1e-9*old["rest"] if k.startswith("bare") else 1e-12 for k in ho.COLUMNS]
    return dict(zip(ho.COLUMNS, (abs(a-b).max(0)/np.maximum(abs(b).max(0), least)).tolist()))


def sound(name, r):
    """Whether a kept film was made with today's settings and solver, and agrees with the run as it is recorded now."""
    kind, source, _ = cases()[name]
    old = json.loads(ARCHIVES[kind].read_text(encoding="utf-8"))["runs"][source]
    return r.get("solver") == SOLVER and r.get("config") == json.loads(json.dumps(asdict(filmed(name)))) and max(differs(r, old).values()) < CLOSE


def kept(name):
    """The film in the cache, or None if there is none that can be used."""
    r = json.loads(path(name).read_text(encoding="utf-8")) if path(name).exists() else None
    return r if r and sound(name, r) else None


def readings(r):
    """[time, light near the charge, all the light, energy shaking in the charge's own field] at each sample. The light is
    a share of what there was at the start, and the shaking a share of the energy of the field at rest."""
    t, near, energy, bare = (ho.COLUMNS.index(k) for k in ("t", "near", "energy", "bare_energy"))
    first = r["rows"][0]
    return [[round(p[t], 3), round(p[near]/first[near], 4), round((p[energy]-p[bare])/(first[energy]-first[bare]), 4), round(p[bare]/r["rest"], 7)]
            for p in r["rows"]]


def held_rates():
    """[law, share lined up, turns per T0 of the light held] for the chart of what limits the speed."""
    trade = json.loads(ho.OUT.read_text(encoding="utf-8"))["trade"]
    return [[law, a, round(fa.heavier_shape(1., law, a)[0], 6)] for law, a, *_ in trade]


def check(data):
    """Raise ValueError unless the lab can show every film, and each matches the run it is of."""
    recorded = {kind: json.loads(out.read_text(encoding="utf-8")) for kind, out in ARCHIVES.items()}
    films = data.get("films") or {}
    if set(films) != set(cases()):
        raise ValueError("move_films.json lacks a film")
    for name, (kind, source, every) in cases().items():
        r, old = films[name], recorded[kind]["runs"][source]
        frames = len(r["film"]["t"])
        if (r["kind"], r["source"]) != (kind, source) or not r["differs"] < CLOSE:
            raise ValueError(f"The film {name} isn't of the recorded run {source}")
        if not frames == len(r["places"]) == len(r["film"]["first"]) == len(r["light"]) or unpack(r["film"]).shape != (4, frames, r["film"]["columns"], 2*ROWS+1):
            raise ValueError(f"The film {name} is damaged")
        if (r["failed"] is None) != (old["failed"] is None):
            raise ValueError(f"The film {name} ends another way than the recorded run")
        shown, now = ({q[0]: q[1:] for q in rows} for rows in (r["light"], readings(old)))
        if len(both := shown.keys() & now.keys()) < 2 or max(abs(a-b) for t in both for a, b in zip(shown[t], now[t])) > 2*CLOSE*max(map(max, now.values())):
            raise ValueError(f"The film {name} doesn't match the recorded run {source} as it is now")
    if [q[:2] for q in data.get("rates") or []] != [q[:2] for q in recorded["handover"]["trade"]] or not all(gr.number(q[2]) for q in data["rates"]):
        raise ValueError("move_films.json lacks the rate of light held by some charge")


def path(name):
    return fr.CACHE/f"film_{name.replace('/', '_')}.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reuse", action="store_true")
    parser.add_argument("--only", nargs="+", help="film names or groups; does not pack")
    args = parser.parse_args()
    fr.CACHE.mkdir(parents=True, exist_ok=True)
    for name, (kind, source, _) in cases().items():
        if args.only and not any(name == x or name.startswith(x+"/") for x in args.only) or args.reuse and kept(name):
            continue
        r = film(name)
        apart = differs(r, json.loads(ARCHIVES[kind].read_text(encoding="utf-8"))["runs"][source])
        most = max(apart.values())
        r["differs"] = most if math.isfinite(most) else None        # JSON has no infinity
        if most < CLOSE:
            fr.save(path(name), r)
        else:
            path(name).unlink(missing_ok=True)
            print(f"{name} isn't kept. It differs from the recorded run by", ", ".join(f"{k} {v:.1e}" for k, v in apart.items()))
            fr.save(path(name).with_suffix(".rejected"), r)
        print(f"{name}: {len(r['film']['t'])} frames, {len(r['film']['blob'])/1e3:.0f} kB, differs by {most:.1e}, {r['seconds']:.0f} s", flush=True)
    if not args.only:
        films = {name: kept(name) for name in cases()}
        if lost := [name for name, r in films.items() if not r]:
            raise SystemExit("No usable film of "+", ".join(lost)+". Run again with --reuse to make them.")
        data = dict(rates=held_rates(), films={k: dict({q: r[q] for q in ("kind", "source", "f", "failed", "differs", "places", "film")}, light=readings(r)) for k, r in films.items()})
        check(data)
        fr.save(OUT, data)


if __name__ == "__main__":
    main()
