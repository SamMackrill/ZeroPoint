"""Capture live Yee states and build a portable, offline Williamson–Fleming lab."""
from __future__ import annotations

import argparse
import base64
from dataclasses import asdict, fields, replace
import gzip
import json
from pathlib import Path

import numpy as np
import torch

from sim.williamson_fleming import alike, along, apart, atom, beat, belt, both, casimir, chime, current, double_loop, drag, drop, fall, flash, glass, gradual, hedgehog, inertia, keep, kinds, knots, lean, letting_go, loop, loose, meet, mixed_pairs, moment, move_films, nuclei, one_way, own_light, passing, polarise, push3d, reach, same, shadow, slits, slow_light, slow_pairs, spin, strength, swap, topple, twins, twist, two_atoms, wall, weight, whole, whole_pairs, wind
from sim.williamson_fleming.run_phase2d import STATE
from sim.williamson_fleming.trapped_states import TrapConfig, run_trap

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"
SIDE = 24
TARGET = 5.3
RADII = np.arange(21, 70, 3) / 100


def archive(name, trade=(), check=None, recorded=True):
    """A packed result, ready to sit inside a script. A damaged file, or one with no runs, stops the build.

    `trade` lists the (law, alignment) pairs the lab looks up in the table of top speeds and longest steps. `check` is
    given the results and raises ValueError if the lab can't use them. Set `recorded` to False for results without runs."""
    text = (OUT / name).read_text(encoding="utf-8").strip()
    data = json.loads(text)
    runs = data.get("runs")
    if recorded and (not runs or not all(isinstance(r, dict) for r in runs.values())):
        raise ValueError(f"{name} holds no runs")
    rows = data.get("trade") or []
    if trade and (sorted(tuple(r[:2]) for r in rows) != sorted(trade) or any(len(r) != 4 for r in rows)):
        raise ValueError(f"{name} needs one full row of top speed and longest step for each law and alignment")
    if check:
        check(data)
    return text.replace("<", r"\u003c")


def runs():
    base = replace(TrapConfig(**STATE), periods=80., continuum_peak=True)
    for size in (0.12, 0.16):
        for matched in (True, False):
            for thick in (True, False):
                # Widen the cubic loss ramp without moving its onset or the probes.
                yield replace(base, size=size, match_maxwell=matched, n=56 if thick else 40,
                              box=3.36 if thick else 2.4, absorber=0.93 if thick else 0.45)


def capture(cfg):
    frames, metrics = [], []
    mid = cfg.n // 2
    sl = slice(mid - SIDE // 2, mid + SIDE // 2)

    def sample(sim, u0):
        density = sim.yee_energy_density()
        f = sim.centred(region=sl)
        h = sim.h
        core = density[sim.core]
        total = float(density.sum() * h**3 / u0)
        kept = float(core.sum() * h**3 / u0)
        rms = float(np.sqrt((core * (sim.R[sim.core]**2).sum(-1)).sum() / core.sum()))
        metrics.append((sim.t, kept, total, rms))
        # Store the actual central volume, a midplane polarization slice and
        # the in-plane Poynting flux integrated through that same volume.
        vol = density[sl, sl, sl]
        pz = f["p"][:, :, SIDE//2-1:SIDE//2+1, 2].mean(2)
        flow = f["S"][..., :2].sum(2) * h
        frames.append(np.concatenate([vol.ravel(), pz.ravel(), flow.ravel()]).astype(np.float32))

    result = run_trap(cfg, initial_energy=TARGET, audit_energy=True, on_sample=sample)
    if abs(result["release_energy"]/TARGET-1) > 1e-6 or abs(metrics[-1][2]-result["solver_total_end"]) > 1e-5:
        raise RuntimeError("Energy audit failed")
    return dict(metrics=np.array(metrics), frames=np.array(frames), freq=result["f_own"],
                turns=result["turns_per_own_period"], release=result["release_energy"])


def check_cached(data, cfg, name):
    """Refuse to label a recording with settings it was not made with.

    Every setting is saved, defaults included, so a changed default is caught. A setting added since the
    recording must be at its default, which is how the older code behaved.
    """
    saved = json.loads(str(data["settings"])) if "settings" in data else None
    now = json.loads(json.dumps(asdict(cfg)))
    if saved is None or {**{f.name: f.default for f in fields(cfg)}, **saved} != now:
        raise ValueError(f"{name} was recorded with other settings. Rebuild without --reuse.")


def record(directory):
    torch.set_num_threads(1)
    directory.mkdir(parents=True, exist_ok=True)
    for i, cfg in enumerate(runs()):
        data = capture(cfg)
        np.savez(directory / f"run{i}.npz", settings=json.dumps(asdict(cfg)), **data)
        print(i, cfg.size, cfg.match_maxwell, cfg.absorber, data["frames"].shape,
              data["metrics"][-1], flush=True)



def pack_frames(frames):
    """Display bytes only. Keep measurements independent of colour quantization."""
    n3 = SIDE**3
    vol, pol, flux = np.split(frames, [n3, n3+SIDE**2], axis=1)
    # sqrt encoding retains the low-intensity halo. Signed channels use int8.
    density = np.rint(np.sqrt(np.clip(vol / 160, 0, 1)) * 80).astype(np.uint8)
    density[density < 2] = 0
    signed = [np.rint(np.clip(a / scale, -1, 1) * 127).astype(np.int8).view(np.uint8)
              for a, scale in ((pol, 32), (flux, 1.5))]
    raw = np.concatenate([density, *signed], axis=1).tobytes()
    return base64.b64encode(gzip.compress(raw, compresslevel=6, mtime=0)).decode("ascii")


def radial_measurements(frames, h, release):
    """Integrate before colour quantization. Every sphere fits inside the captured cube."""
    if RADII[-1] > SIDE * h / 2:
        raise ValueError("Measurement radius exceeds captured volume")
    xyz = (np.arange(SIDE) + 0.5 - SIDE / 2) * h
    r2 = sum(axis**2 for axis in np.meshgrid(xyz, xyz, xyz, indexing="ij")).ravel()
    density = frames[:, :SIDE**3].astype(np.float64)
    masks = (r2[:, None] < RADII**2).astype(np.float64)
    mass = density @ masks
    rms = np.sqrt((density @ (r2[:, None] * masks)) / mass)
    return np.stack([mass * h**3 / release, rms], axis=-1).transpose(1, 0, 2)


def studies():
    result = {}
    for path in sorted(OUT.glob("convergence*.json")):
        study = json.loads(path.read_text(encoding="utf-8"))
        rows = []
        for name, case in study["cases"].items():
            for r in case["rows"]:
                c = {**case["config"], **r}
                rows.append([name, c["n"], c["box"], c["absorber"], c.get("absorber_padding", 0),
                             c["periods"], c["yee_core_end"], c["turns_per_own_period"]])
        result[path.stem] = rows
    return result


def transport_data():
    from sim.williamson_fleming.launch_flux import resolve_launch
    from sim.williamson_fleming.run_neighbours import TRACE_CASES
    from sim.williamson_fleming.transport import cases

    pulse = json.loads((OUT / "launch_flux.json").read_text(encoding="utf-8"))
    planes = json.loads((OUT / "dipole_planes.json").read_text(encoding="utf-8"))
    keys = {f"transport_{key}": key for key in cases()}
    for name in ("matched", "plain"):
        keys[f"tracers_{name}"] = name + "56"
        keys[f"tracers_{name}_late"] = None
    for name in TRACE_CASES:
        # Coupled paths include their own launch-bin correction.
        keys[f"tracers_{name}"] = keys[f"tracers_{name}_late"] = None
    paths = {}
    for key, launch in keys.items():
        data = json.loads((OUT / f"{key}.json").read_text(encoding="utf-8"))
        if launch:
            resolve_launch(data["rows"], pulse[launch])
        if "paths" in data:
            plane = planes[key]
            if plane["display"] != data["display"] or plane["start"] != data["start"]:
                raise ValueError(f"Plane and tracer clocks differ for {key}")
            np.testing.assert_allclose(plane["core"], np.array(data["rows"])[::10*data["display"], 1], atol=3e-7)
            data["plane"] = plane
        paths[key] = data
    return paths


def loop_recordings(neighbours):
    """Extract one complete measured trajectory per run for the two-turn comparison."""
    clips = {}
    for name, case in neighbours["check"].items():
        w = case.get("winding")
        if not w:
            continue
        if "peak_path" not in w:
            raise ValueError(f"Missing {name} path. Rebuild the winding and pack stages.")
        path = w["peak_path"]
        if path is None:  # No resolved survivors in this run.
            continue
        cohort = w["cohorts"][path["cohort"]]
        group = cohort[path["current"]][w["steps"].index(path["steps"])]
        t, x, y, z = np.asarray(path["points"]).T
        angles = np.unwrap(np.arctan2(y, x))
        peak = np.abs(angles-angles[0]).max()/(2*np.pi)
        expected = max(g["max_excursion"] or 0 for c in w["cohorts"]
                       for flow in ("centred", "faces") for g in c[flow])
        if (len(t) != path["steps"]+1 or not np.all(np.diff(t) > 0) or
                t[0] != cohort["start"] or t[-1] != cohort["end"] or
                group["max_excursion"] != expected or not np.isclose(peak, expected, atol=1.e-12, rtol=0)):
            raise ValueError(f"Inconsistent winding replay for {name}")
        cfg = {**neighbours["base"], **case["changes"]}
        clips[name] = dict(**path, n=cfg["n"], peak=expected, markers=w["markers"],
                           resolved=group["resolved"], starts=len(w["cohorts"]),
                           retained=case["windows"][-1]["core_end"], end=cfg["periods"])
    return clips


def packed_recording(data, blobs):
    """Keep the exact JSON text, including every digit used by the exports."""
    blob = gzip.compress(data.encode("utf-8"), compresslevel=6, mtime=0)
    blobs.append(base64.b64encode(blob).decode("ascii"))
    return f"recordings[{len(blobs) - 1}]"


def offline_view(template, tag, view, script, title, filename, blobs=None, recordings=()):
    """Share the same component between the full lab and a standalone view."""
    head = template.partition("<main>")[0].replace("<title>Vortex lab", "<title>"+title)
    standalone = f'{head}<main>\n{view}</main>\n<script>\n"use strict";\n{script}</script>\n</body>\n</html>\n'
    (OUT / filename).write_text(standalone, encoding="utf-8", newline="\n")
    # Standalone experiments still start synchronously. Only the combined
    # page has a shared loader for these large collections.
    if blobs is not None:
        for data in recordings:
            script = script.replace(data, packed_recording(data, blobs), 1)
    return template.replace(f"<!--{tag}-->", view).replace(f"/*{tag}_SCRIPT*/", script)


def loop_view(template, neighbours):
    clips = loop_recordings(neighbours)
    data = json.dumps(clips, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    view = (ROOT / "loop_lab.html.in").read_text(encoding="utf-8")
    script = (ROOT / "loop_lab.js").read_text(encoding="utf-8").replace("/*LOOP_PATHS*/", data)
    return offline_view(template, "LOOP", view, script, "The 720° loop", "double_loop.html")


def collision_view(template, blobs=None):
    data = archive("collisions.json")
    paths = archive("collision_paths.json")
    view = (ROOT / "collision_lab.html.in").read_text(encoding="utf-8")
    modules = ("collision_physics.js", "collision_volume.js")
    helpers = "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1)
                      for name in modules)
    script = (ROOT / "collision_lab.js").read_text(encoding="utf-8")
    script = helpers + script.replace("/*COLLISIONS*/", data).replace("/*MARKER_PATHS*/", paths)
    return offline_view(template, "CREATION", view, script, "Pair creation", "collision_lab.html", blobs, (data,))


def pivot_view(template, blobs=None):
    """The field comparison needs no pre-existing field-lab cache."""
    view = (ROOT / "pivot_lab.html.in").read_text(encoding="utf-8")
    study = (ROOT / "pivot.md").read_text(encoding="utf-8").encode("utf-8")
    view = view.replace("{{PIVOT_STUDY}}", base64.b64encode(study).decode("ascii"))
    script = (ROOT / "pivot_lab.js").read_text(encoding="utf-8")
    script = script.replace("/*PIVOT_SPACE*/", (ROOT / "pivot_space.js").read_text(encoding="utf-8"))
    script = script.replace("/*PIVOT_WAVE*/", (ROOT / "pivot_wave.js").read_text(encoding="utf-8"))
    script = script.replace("/*PIVOT_ESCAPE*/", (ROOT / "pivot_escape.js").read_text(encoding="utf-8"))
    recordings = []
    for label, name in (("PIVOT_RUNS", "pivot.json"), ("PIVOT_TRACKS", "pivot_paths.json"),
                        ("PIVOT_RETURN", "pivot_return.json"), ("PIVOT_REFINEMENT", "pivot_refinement.json"),
                        ("PIVOT_PACKET", "pivot_wave.json"), ("PIVOT_TAIL", "pivot_escape.json")):
        data = (OUT / name).read_text(encoding="utf-8").strip().replace("<", r"\u003c")
        if label in ("PIVOT_RUNS", "PIVOT_TRACKS"):
            recordings.append(data)
        script = script.replace(f"/*{label}*/", data)
    return offline_view(template, "PIVOT", view, script, "Williamson’s pivot", "pivot_lab.html", blobs, recordings)


def ball_view(template):
    view = (ROOT / "ball_lab.html.in").read_text(encoding="utf-8")
    study = (ROOT / "trapped_light.md").read_text(encoding="utf-8").encode("utf-8")
    view = view.replace("{{BALL_STUDY}}", base64.b64encode(study).decode("ascii"))
    data = archive("self_trap.json")
    study = (ROOT / "twisted_light.md").read_text(encoding="utf-8").encode("utf-8")
    view = view.replace("{{RING_STUDY}}", base64.b64encode(study).decode("ascii"))
    rings = archive("ring_trap.json")
    study = (ROOT / "full_aether.md").read_text(encoding="utf-8").encode("utf-8")
    view = view.replace("{{PAIR_STUDY}}", base64.b64encode(study).decode("ascii"))
    pairs = archive("full_aether.json")
    torque = archive("torque_check.json")
    held = archive("charge_torque.json")
    one = archive("quantum_charge.json")
    moving = archive("moving_light.json")
    handover = archive("handover.json", [(law, a) for law in ("share", "barrier") for a in (.3, .5, .6, .7, .8, .9, .95)])
    slow = archive("gradual.json", check=gradual.check)
    own = archive("own_light.json", check=own_light.check)
    mixed = archive("mixed_pairs.json", check=mixed_pairs.check, recorded=False)
    ways = archive("one_way.json", check=one_way.check, recorded=False)
    study = (ROOT / "one_way.md").read_text(encoding="utf-8").encode("utf-8")
    view = view.replace("{{TURN_STUDY}}", base64.b64encode(study).decode("ascii"))
    films = archive("move_films.json", check=move_films.check, recorded=False)
    view = view.replace("<!--MOVE-->", (ROOT / "move_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--STORY-->", (ROOT / "story_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--LIVE-->", (ROOT / "live_view.html.in").read_text(encoding="utf-8"))
    flat = json.loads((OUT / "flat_light.json").read_text(encoding="utf-8"))
    # The live view starts its solver in a worker from this text, so that the page stays one file.
    source = "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("flat_light.js", "ball_world.js", "live_worker.js"))
    loops = archive("double_loop.json", check=double_loop.check)
    view = view.replace("<!--WILLIAMSON-->", (ROOT / "williamson_view.html.in").read_text(encoding="utf-8"))
    slowed = archive("slow_light.json", check=slow_light.check, recorded=False)
    lasting = archive("slow_pairs.json", check=slow_pairs.check)
    view = view.replace("<!--SLOW-->", (ROOT / "slow_view.html.in").read_text(encoding="utf-8"))
    made = archive("letting_go.json", check=letting_go.check, recorded=False)
    freed = archive("whole_pairs.json", check=whole_pairs.check, recorded=False)
    view = view.replace("<!--MAKE-->", (ROOT / "make_view.html.in").read_text(encoding="utf-8"))
    pushed = archive("inertia.json", check=inertia.check, recorded=False)
    round_pushed = archive("push3d.json", check=push3d.check, recorded=False)
    view = view.replace("<!--PUSH-->", (ROOT / "push_view.html.in").read_text(encoding="utf-8"))
    near = archive("atom.json", check=atom.check, recorded=False)
    view = view.replace("<!--ATOM-->", (ROOT / "atom_view.html.in").read_text(encoding="utf-8"))
    couple = archive("two_atoms.json", check=two_atoms.check, recorded=False)
    view = view.replace("<!--TWO-->", (ROOT / "two_atoms_view.html.in").read_text(encoding="utf-8"))
    through_glass = archive("glass.json", check=glass.check, recorded=False)
    falling = archive("fall.json", check=fall.check, recorded=False)
    shadows = archive("shadow.json", check=shadow.check, recorded=False)
    both_kinds = archive("kinds.json", check=kinds.check, recorded=False)
    handed_on = archive("passing.json", check=passing.check, recorded=False)
    dropped = archive("drop.json", check=drop.check, recorded=False)
    blown = archive("wind.json", check=wind.check, recorded=False)
    dragged = archive("drag.json", check=drag.check, recorded=False)
    spun = archive("spin.json", check=spin.check, recorded=False)
    pressed = archive("casimir.json", check=casimir.check, recorded=False)
    slotted = archive("slits.json", check=slits.check, recorded=False)
    twinned = archive("twins.json", check=twins.check, recorded=False)
    flowing = archive("current.json", check=current.check, recorded=False)
    turning = archive("belt.json", check=belt.check, recorded=False)
    twisted = archive("twist.json", check=twist.check, recorded=False)
    pointing = archive("hedgehog.json", check=hedgehog.check, recorded=False)
    tied = archive("knots.json", check=knots.check, recorded=False)
    whirled = archive("keep.json", check=keep.check, recorded=False)
    view = view.replace("<!--GLASS-->", (ROOT / "glass_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--FALL-->", (ROOT / "fall_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--SHADE-->", (ROOT / "shadow_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--KINDS-->", (ROOT / "kinds_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--PASS-->", (ROOT / "passing_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--DROP-->", (ROOT / "drop_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--WIND-->", (ROOT / "wind_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--DRAG-->", (ROOT / "drag_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--SPIN-->", (ROOT / "spin_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--CASIMIR-->", (ROOT / "casimir_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--SLITS-->", (ROOT / "slits_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--TWINS-->", (ROOT / "twins_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--CURRENT-->", (ROOT / "current_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--BELT-->", (ROOT / "belt_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--TWIST-->", (ROOT / "twist_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--HEDGEHOG-->", (ROOT / "hedgehog_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--KNOTS-->", (ROOT / "knots_view.html.in").read_text(encoding="utf-8"))
    view = view.replace("<!--KEEP-->", (ROOT / "keep_view.html.in").read_text(encoding="utf-8"))
    free = archive("free_light.json")
    renew = archive("renewal_check.json")
    script = (ROOT / "ball_lab.js").read_text(encoding="utf-8").replace("/*MOVE_SCRIPT*/", (ROOT / "move_view.js").read_text(encoding="utf-8"))
    script = script.replace("/*STORY_SCRIPT*/", (ROOT / "story_view.js").read_text(encoding="utf-8"))
    script = script.replace("/*LIVE_SCRIPT*/", (ROOT / "live_view.js").read_text(encoding="utf-8"))
    script = script.replace("/*WILLIAMSON_SCRIPT*/", (ROOT / "williamson_view.js").read_text(encoding="utf-8")).replace("/*LOOPS*/", loops)
    script = script.replace("/*SLOW_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8") for name in ("slow_runs.js", "slow_view.js")))
    script = script.replace("/*SLOW*/", slowed).replace("/*SLOWRUNS*/", lasting)
    script = script.replace("/*MAKE_SCRIPT*/", (ROOT / "make_view.js").read_text(encoding="utf-8")).replace("/*MAKE*/", made).replace("/*FREED*/", freed)
    script = script.replace("/*PUSH_SCRIPT*/", (ROOT / "push_view.js").read_text(encoding="utf-8")).replace("/*PUSH*/", pushed).replace("/*PUSH3D*/", round_pushed)
    script = script.replace("/*ATOM_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("atom_world.js", "atom_view.js"))).replace("/*ATOM*/", near)
    script = script.replace("/*TWO_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("two_atoms_world.js", "two_atoms_view.js"))).replace("/*TWO*/", couple)
    script = script.replace("/*GLASS_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("glass_world.js", "glass_view.js"))).replace("/*GLASS*/", through_glass)
    script = script.replace("/*FALL_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("fall_world.js", "fall_view.js"))).replace("/*FALL*/", falling)
    script = script.replace("/*SHADE_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("shadow_world.js", "shadow_view.js"))).replace("/*SHADE*/", shadows)
    script = script.replace("/*KINDS_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("kinds_world.js", "kinds_view.js"))).replace("/*KINDS*/", both_kinds)
    script = script.replace("/*PASS_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("passing_world.js", "passing_view.js"))).replace("/*PASS*/", handed_on)
    script = script.replace("/*DROP_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("drop_world.js", "drop_view.js"))).replace("/*DROP*/", dropped)
    script = script.replace("/*WIND_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("wind_world.js", "wind_view.js"))).replace("/*WIND*/", blown)
    script = script.replace("/*DRAG_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("drag_world.js", "drag_view.js"))).replace("/*DRAG*/", dragged)
    script = script.replace("/*SPIN_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("spin_world.js", "spin_view.js"))).replace("/*SPIN*/", spun)
    script = script.replace("/*CASIMIR_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("casimir_world.js", "casimir_view.js"))).replace("/*CASIMIR*/", pressed)
    script = script.replace("/*SLITS_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("slits_world.js", "slits_view.js"))).replace("/*SLITS*/", slotted)
    script = script.replace("/*TWINS_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("twins_world.js", "twins_view.js"))).replace("/*TWINS*/", twinned)
    script = script.replace("/*CURRENT_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("current_world.js", "current_view.js"))).replace("/*CURRENT*/", flowing)
    script = script.replace("/*BELT_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("belt_world.js", "belt_view.js"))).replace("/*BELT*/", turning)
    script = script.replace("/*TWIST_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("twist_world.js", "twist_view.js"))).replace("/*TWIST*/", twisted)
    script = script.replace("/*HEDGEHOG_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("hedgehog_world.js", "hedgehog_view.js"))).replace("/*HEDGEHOG*/", pointing)
    script = script.replace("/*KNOTS_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("knots_world.js", "knots_view.js"))).replace("/*KNOTS*/", tied)
    turning_ring = "".join((ROOT / name).read_text(encoding="utf-8") for name in ("keep_world.js", "keep_view.js"))
    script = script.replace("/*KEEP_SCRIPT*/", turning_ring.replace('import {KnotsWorld} from "./knots_world.js";\n', "", 1).replace("export const", "const", 1)).replace("/*KEEP*/", whirled)
    knotted = archive("nuclei.json", check=nuclei.check, recorded=False)
    view = view.replace("<!--NUCLEI-->", (ROOT / "nuclei_view.html.in").read_text(encoding="utf-8"))
    protons = "".join((ROOT / name).read_text(encoding="utf-8") for name in ("nuclei_world.js", "nuclei_view.js"))
    script = script.replace("/*NUCLEI_SCRIPT*/", protons.replace("export const", "const", 1)).replace("/*NUCLEI*/", knotted)
    joined = archive("both.json", check=both.check, recorded=False)
    view = view.replace("<!--BOTH-->", (ROOT / "both_view.html.in").read_text(encoding="utf-8"))
    one_thing = "".join((ROOT / name).read_text(encoding="utf-8") for name in ("both_world.js", "both_view.js"))
    script = script.replace("/*BOTH_SCRIPT*/", one_thing.replace("export const", "const", 1)).replace("/*BOTH*/", joined)
    pushed = archive("along.json", check=along.check, recorded=False)
    view = view.replace("<!--ALONG-->", (ROOT / "along_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*ALONG_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("along_world.js", "along_view.js"))).replace("/*ALONG*/", pushed)
    met = archive("meet.json", check=meet.check, recorded=False)
    view = view.replace("<!--MEET-->", (ROOT / "meet_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*MEET_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("meet_world.js", "meet_view.js"))).replace("/*MEET*/", met)
    rivals = archive("apart.json", check=apart.check, recorded=False)
    view = view.replace("<!--APART-->", (ROOT / "apart_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*APART_SCRIPT*/", (ROOT / "apart_view.js").read_text(encoding="utf-8")).replace("/*APART*/", rivals)
    toppled = archive("topple.json", check=topple.check, recorded=False)
    view = view.replace("<!--TOPPLE-->", (ROOT / "topple_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*TOPPLE_SCRIPT*/", (ROOT / "topple_view.js").read_text(encoding="utf-8")).replace("/*TOPPLE*/", toppled)
    fed = archive("alike.json", check=alike.check, recorded=False)
    view = view.replace("<!--ALIKE-->", (ROOT / "alike_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*ALIKE_SCRIPT*/", (ROOT / "alike_view.js").read_text(encoding="utf-8")).replace("/*ALIKE*/", fed)
    turning = archive("polarise.json", check=polarise.check, recorded=False)
    weak = archive("loose.json", check=loose.check, recorded=False)
    view = view.replace("<!--POLARISE-->", (ROOT / "polarise_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*POLARISE_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("polarise_world.js", "polarise_view.js"))).replace("/*POLARISE*/", turning).replace("/*LOOSE*/", weak)
    charges = archive("whole.json", check=whole.check, recorded=False)
    view = view.replace("<!--WHOLE-->", (ROOT / "whole_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*WHOLE_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("whole_world.js", "whole_view.js"))).replace("/*WHOLE*/", charges)
    ringed = archive("loop.json", check=loop.check, recorded=False)
    view = view.replace("<!--LOOP-->", (ROOT / "loop_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*LOOP_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("loop_world.js", "loop_view.js"))).replace("/*LOOP*/", ringed)
    trembling = archive("beat.json", check=beat.check, recorded=False)
    anomaly = archive("moment.json", check=moment.check, recorded=False)
    view = view.replace("<!--BEAT-->", (ROOT / "beat_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*BEAT_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("beat_world.js", "beat_view.js"))).replace("/*BEAT*/", trembling).replace("/*MOMENT*/", anomaly)
    springy = archive("strength.json", check=strength.check, recorded=False)
    view = view.replace("<!--STRENGTH-->", (ROOT / "strength_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*STRENGTH_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("strength_world.js", "strength_view.js"))).replace("/*STRENGTH*/", springy)
    crowded = archive("lean.json", check=lean.check, recorded=False)
    view = view.replace("<!--LEAN-->", (ROOT / "lean_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*LEAN_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("lean_world.js", "lean_view.js"))).replace("/*LEAN*/", crowded)
    heavy = archive("weight.json", check=weight.check, recorded=False)
    view = view.replace("<!--WEIGHT-->", (ROOT / "weight_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*WEIGHT_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("weight_world.js", "weight_view.js"))).replace("/*WEIGHT*/", heavy)
    stuff = archive("same.json", check=same.check, recorded=False)
    view = view.replace("<!--SAME-->", (ROOT / "same_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*SAME_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("same_world.js", "same_view.js"))).replace("/*SAME*/", stuff)
    light = archive("flash.json", check=flash.check, recorded=False)
    view = view.replace("<!--FLASH-->", (ROOT / "flash_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*FLASH_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("flash_world.js", "flash_view.js"))).replace("/*FLASH*/", light)
    turned = archive("wall.json", check=wall.check, recorded=False)
    view = view.replace("<!--WALL-->", (ROOT / "wall_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*WALL_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("wall_world.js", "wall_view.js"))).replace("/*WALL*/", turned)
    places = archive("swap.json", check=swap.check, recorded=False)
    view = view.replace("<!--SWAP-->", (ROOT / "swap_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*SWAP_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("swap_world.js", "swap_view.js"))).replace("/*SWAP*/", places)
    ringing = archive("chime.json", check=chime.check, recorded=False)
    longer = archive("reach.json", check=reach.check, recorded=False)
    view = view.replace("<!--CHIME-->", (ROOT / "chime_view.html.in").read_text(encoding="utf-8"))
    script = script.replace("/*CHIME_SCRIPT*/", "".join((ROOT / name).read_text(encoding="utf-8").replace("export const", "const", 1) for name in ("chime_world.js", "chime_view.js"))).replace("/*CHIME*/", ringing).replace("/*REACH*/", longer)
    script = script.replace("/*FLAT*/", json.dumps({k: v for k, v in flat.items() if k != "checks"}, separators=(",", ":")))
    script = script.replace("/*FLAT_SOURCE*/", json.dumps(source, ensure_ascii=False).replace("<", r"\u003c"))
    script = script.replace("/*FILMS*/", films).replace("/*BALLS*/", data).replace("/*RINGS*/", rings).replace("/*PAIRS*/", pairs).replace("/*RENEW*/", renew).replace("/*FREE*/", free).replace("/*TORQUE*/", torque).replace("/*HELD*/", held).replace("/*ONE*/", one).replace("/*MOVING*/", moving).replace("/*HANDOVER*/", handover).replace("/*GRADUAL*/", slow).replace("/*OWN*/", own).replace("/*MIXED*/", mixed).replace("/*ONEWAY*/", ways)
    return offline_view(template, "BALL", view, script, "Trapped light", "trapped_light.html")


def build(directory):
    lab = []
    for i, cfg in enumerate(runs()):
        with np.load(directory / f"run{i}.npz") as data:
            check_cached(data, cfg, f"run{i}.npz")
            radial = radial_measurements(data["frames"], cfg.box / cfg.n, float(data["release"]))
            np.testing.assert_allclose(radial[8], data["metrics"][:, [1, 3]], atol=1e-6)
            lab.append(dict(size=cfg.size, match=cfg.match_maxwell, ramp=cfg.absorber, n=cfg.n, box=cfg.box,
                            freq=float(data["freq"]), turns=float(data["turns"]), release=float(data["release"]),
                            radial=radial.round(7).tolist(), metrics=data["metrics"].round(7).tolist(),
                            blob=pack_frames(data["frames"])))
    if not all(np.allclose([r[0] for r in trial["metrics"]], [r[0] for r in lab[0]["metrics"]]) for trial in lab):
        raise RuntimeError("Comparisons require a shared clock")
    payload = json.dumps(dict(runs=lab, studies=studies(), side=SIDE, radii=RADII.tolist()),
                         separators=(",", ":"), allow_nan=False)
    template = (ROOT / "vortex_lab.html.in").read_text(encoding="utf-8")
    template = ball_view(template)
    blobs = []
    template = collision_view(template, blobs)
    template = pivot_view(template, blobs)
    recordings = json.dumps(transport_data(), separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    transport = (ROOT / "transport_lab.js").read_text(encoding="utf-8").replace("/*RECORDINGS*/", packed_recording(recordings, blobs))
    template = template.replace("<!--TRANSPORT-->", (ROOT / "transport_lab.html.in").read_text(encoding="utf-8"))
    template = template.replace("/*TRANSPORT_SCRIPT*/", transport)
    neighbours = json.loads((OUT/"neighbours.json").read_text(encoding="utf-8"))
    template = loop_view(template, neighbours)
    # Keep the path identifiers for the winding table. Only the loop view
    # needs the full-precision coordinates.
    for case in neighbours["check"].values():
        if case.get("winding", {}).get("peak_path"):
            case["winding"]["peak_path"].pop("points")
    bonds = json.dumps(neighbours, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    script = (ROOT/"neighbour_lab.js").read_text(encoding="utf-8").replace("/*NEIGHBOURS*/", bonds)
    template = template.replace("<!--NEIGHBOURS-->", (ROOT/"neighbour_lab.html.in").read_text(encoding="utf-8"))
    template = template.replace("/*NEIGHBOUR_SCRIPT*/", script)
    # Start all decompressions together, before synchronous lab setup.
    template = template.replace("/*PACKED*/", ",".join(f'readRecording("{b}")' for b in blobs))
    page = template.replace("/*DATA*/", payload.replace("<", r"\u003c"))
    (OUT / "vortex_lab.html").write_text(page, encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse", action="store_true", help="Rebuild from the previous local capture")
    views = parser.add_mutually_exclusive_group()
    views.add_argument("--loop-only", action="store_true", help="Only build the standalone double-loop view")
    views.add_argument("--collision-only", action="store_true", help="Only build the standalone collision view")
    views.add_argument("--pivot-only", action="store_true", help="Only build the standalone pivot view")
    views.add_argument("--ball-only", action="store_true", help="Only build the standalone trapped-light view")
    args = parser.parse_args()
    if args.ball_only:
        ball_view((ROOT/"vortex_lab.html.in").read_text(encoding="utf-8"))
        return
    if args.pivot_only:
        pivot_view((ROOT/"vortex_lab.html.in").read_text(encoding="utf-8"))
        return
    if args.collision_only:
        collision_view((ROOT/"vortex_lab.html.in").read_text(encoding="utf-8"))
        return
    if args.loop_only:
        loop_view((ROOT/"vortex_lab.html.in").read_text(encoding="utf-8"),
                  json.loads((OUT/"neighbours.json").read_text(encoding="utf-8")))
        return
    directory = ROOT / "__pycache__" / "lab"
    if not args.reuse:
        record(directory)
    build(directory)


if __name__ == "__main__":
    main()
