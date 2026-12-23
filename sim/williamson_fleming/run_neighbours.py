"""Phase 2f. Can reciprocal, conservative bonds sustain the launch circulation?

The short sweep is exploratory. Rank on net angular transport per unit release
energy in the last 80 T0. A diminished core must not win by a small denominator.
Compare survivors with independent late windows, a reversed launch and finer grids.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
import math
from pathlib import Path
import time

import numpy as np
import torch

from sim.williamson_fleming.solver_3d import _edges_to_centres
from sim.williamson_fleming.neighbour_bonds import native_response, response
from sim.williamson_fleming.trapped_states import TrapConfig, TrapSim, _own_frequency, match_initial_energy
from sim.williamson_fleming.transport import COLUMNS, cases, flux_parts
from sim.williamson_fleming.vortex_lab import OUT, TARGET

SPEEDS = (0., .003, .006, .01, .015, .02, .03, .045, .06, .08, .10, .15, .20, .30, .45, .60, .80, 1.)
FIELDS = COLUMNS + ("spring", "pair_turns", "spin_plus", "spin_minus", "alignment")
CACHE = Path(__file__).resolve().parent / "__pycache__" / "neighbours"


def rotation(p, v, mask):
    """Split mechanical rotation about z and correlate full spins across adjacent cells."""
    spin = np.cross(p, v)
    z = spin[..., 2][mask]
    mag = np.linalg.norm(spin, axis=-1)
    dot = norm = 0.
    for j in range(3):
        a, b = [slice(None)]*3, [slice(None)]*3
        a[j], b[j] = slice(1, None), slice(-1)
        a, b = tuple(a), tuple(b)
        inside = mask[a] & mask[b]
        dot += float((spin[a]*spin[b])[inside].sum(dtype=np.float64))
        norm += float((mag[a]*mag[b])[inside].sum(dtype=np.float64))
    return z.clip(min=0).sum(), (-z).clip(min=0).sum(), dot/max(norm, 1e-30)


def observe(sim, release, sl):
    f = sim.transport_fields(sl)
    xyz, mask = sim.R[sl, sl, sl], sim.core[sl, sl, sl]
    u = (f["em"]+f["osc"]+f["spring"])[mask].astype(np.float64)
    dV = sim.h**3
    U = float(u.sum()*dV)
    rms = math.sqrt(float((u*(xyz[mask]**2).sum(-1)).sum())/max(u.sum(), 1e-30))
    flux = f["S_em"]+f["S_pair"]
    rates = flux_parts(flux, sim.h, sim.cfg.core, xyz, mask, U, release)
    x, y, _ = xyz[mask].T
    sx, sy, _ = f["S_pair"][mask].T
    pair_turns = ((x*sy-y*sx)/np.maximum(x*x+y*y, (sim.h/2)**2)).sum()*dV / (math.tau*max(U, 1e-30))
    sp, sm, align = rotation(f["p"], f["v"], mask)
    scale = dV / (sim.g * release)
    row = (sim.t, U/release, sim.energy()/release, f["em"][mask].sum(dtype=np.float64)*dV/release, rms,
           *rates, f["spring"][mask].sum(dtype=np.float64)*dV/release, pair_turns, sp*scale, sm*scale, align)
    if not np.isfinite(row).all():
        raise RuntimeError("Non-finite sample")
    return [round(float(x), 10) for x in row]


def launch(cfg, reverse=False):
    sim = TrapSim(cfg)
    if reverse:
        # Time-reverse the quadrature, leaving p, D and all launch energies fixed.
        sim.v = [-x for x in sim.v]
        sim.B = [-x for x in sim.B]
    return sim, match_initial_energy(sim, TARGET)


def opening_acceleration(cfg):
    """Initial curvature of sum |p|², divided by twice its release value.

    At fixed release energy, a rotating state with constant total squared
    opening has sum(v² + p.a) = 0. This necessary condition is not sufficient
    for a self-consistent normal mode. Evaluate the same forces as the solver.
    """
    sim = HostSim(replace(cfg, dtype="float64"))
    match_initial_energy(sim, TARGET)
    v = sim.v
    sim._accelerate(1.)
    curvature = sum(float((u.square()+x*(w-u)).sum()) for x, u, w in zip(sim.p, v, sim.v))
    return curvature / sum(float(x.square().sum()) for x in sim.p)


class HostSim(TrapSim):
    _use_trap_gpu = False


def equal_bond_strength(cfg):
    """Change the edge coefficient so both stencils start with the same bond energy."""
    sim = HostSim(replace(cfg, dtype="float64", bond="active"))
    match_initial_energy(sim, TARGET)
    cell = response(sim.p, "active")[0].sum()
    edge = native_response(sim.p)[0].sum()
    return cfg.coupling*math.sqrt(float(cell/edge))


def balanced_frequency(cfg):
    """Bracket a zero of the release curvature below the first box resonance."""
    lo, hi = .16, .46
    a = opening_acceleration(replace(cfg, f_seed=lo))
    b = opening_acceleration(replace(cfg, f_seed=hi))
    if not a < 0 < b:
        raise ValueError("Launch balance not bracketed")
    for _ in range(30):
        mid = (lo*b-hi*a)/(b-a)
        value = opening_acceleration(replace(cfg, f_seed=mid))
        if abs(value) < 1e-6:
            return mid
        if value > 0:
            hi, b = mid, value
        else:
            lo, a = mid, value
    raise RuntimeError("Launch balance did not converge")


def profile(sim, density, release):
    """Separate radial spread from kinetic structure lost to cell interpolation."""
    radius = np.linalg.norm(sim.R, axis=-1)
    weights = density*sim.h**3/release
    v = sim.v
    k = _edges_to_centres(*(x.square() for x in v)).sum(-1).numpy()
    smooth = _edges_to_centres(*v).square().sum(-1).numpy()
    ramp = np.abs(sim.R).max(-1) >= sim.cfg.box/2-sim.cfg.absorber
    result = {"t": sim.t, "shells": np.histogram(radius, bins=[0, .15, .30, .45, .60, .75, .90, np.inf],
                                                weights=weights.astype(np.float64))[0].tolist(),
              "in_ramp": float(weights[ramp].sum(dtype=np.float64))}
    for name, mask in (("core", sim.core), ("outside", ~sim.core)):
        den = k[mask].sum(dtype=np.float64)
        result[name+"_kinetic_variance"] = float(1-smooth[mask].sum(dtype=np.float64)/max(den, 1e-30))
    return result


def run_case(cfg, reverse=False, interval=.5, detail=False):
    if interval <= 0 or not math.isclose(cfg.periods/interval, round(cfg.periods/interval)):
        raise ValueError("The sampling interval must divide the run duration")
    sim, release = launch(cfg, reverse)
    if interval < sim.dt:
        raise ValueError("Sampling interval shorter than one solver step")
    extent = math.ceil(cfg.core/sim.h) + 2
    sl = slice(cfg.n//2-extent, cfg.n//2+extent)
    rows, step, audit = [], 0, 0.
    profiles, times, probes = [], [], []
    stride = max(1, round(.02/sim.dt))
    first = max(0, round((cfg.periods-80)/sim.dt))
    if detail and sim._gpu is not None:
        sim._gpu.init_probes(sim.probe, round(min(cfg.periods, 80)/sim.dt/stride)+3)
    for i in range(round(cfg.periods/interval)+1):
        goal = round(i*interval/sim.dt)
        for k in range(step+1, goal+1):
            sim.step()
            if detail and k >= first and (k-first) % stride == 0:
                if sim._gpu is not None:
                    sim._gpu.gather_probe(len(times))
                else:
                    probes.append(torch.cat([x[sim.probe] for x in sim.p]).double().numpy())
                times.append(sim.t)
        step = goal
        row = observe(sim, release, sl)
        rows.append(row)
        if (i*interval) % 80 == 0 or i*interval == cfg.periods:
            density = sim.yee_energy_density()
            total = density.sum(dtype=np.float64)*sim.h**3/release
            audit = max(audit, abs(total-row[2]))
            if audit > 1e-5:
                raise RuntimeError("Native-energy audit failed")
            if detail:
                profiles.append(profile(sim, density, release))
    result = dict(config=asdict(cfg), reverse=reverse, dt=sim.dt, release=release,
                  interval=interval, max_energy_error=float(audit), columns=FIELDS, rows=rows)
    if detail:
        sampled = sim._gpu.read_probes(len(times)) if sim._gpu is not None else np.array(probes)
        frequency, purity = _own_frequency(np.array(times), sampled)
        result.update(profiles=profiles, frequency=frequency, purity=purity, probe_dt=stride*sim.dt)
    return result


def summary(record, window=80, end=None):
    """Averages on [end - window, end], retaining both endpoints on the nominal clock."""
    end = record["config"]["periods"] if end is None else end
    rate = 1/record["interval"]
    if not 0 < window <= end <= record["config"]["periods"]:
        raise ValueError("Window must lie inside the run")
    rows = np.asarray(record["rows"])[round((end-window)*rate):round(end*rate)+1]
    t, core, total, em, rms, out, inward, ccw, cw, spring, pair, sp, sm, align = rows.T
    basic = {"core_end": float(core[-1]), "core_loss": float(core[0]-core[-1]), "total_end": float(total[-1])}
    if core.min() < 1.e-6:
        # Ratios here describe numerical tails of dispersed states.
        return basic
    orientation = -1 if record["reverse"] else 1
    if orientation < 0:
        ccw, cw, sp, sm = cw, ccw, sm, sp
    net = ccw-cw
    q = net*core
    gross = (ccw+cw)*core
    result = dict(**basic,
                  rms_drift=np.max(abs(rms/rms[0]-1)), em_share=np.mean(em/core),
                  spring_share=np.mean(spring/core), net=net.mean(), transport=q.mean(),
                  gross=(ccw+cw).mean(), unsigned_net=np.abs(net).mean(),
                  em_transport=np.mean(q-orientation*pair*core),
                  forward=0.5*(1+q.sum()/max(gross.sum(), 1e-30)),
                  cancellation=1-abs(q).sum()/max(gross.sum(), 1e-30),
                  positive_time=(q>0).mean(), spin_forward=sp.sum()/max((sp+sm).sum(), 1e-30),
                  spin=sp.mean()-sm.mean(), alignment=align.mean())
    return {k:float(v) for k,v in result.items()}


# Fixed follow-ups. Keep the 320 T0 selection separate from the remaining 320.
# Reproduction uses these same points even if round-off changes a ranking.
LAWS = ("edge", "centred", "active", "angle", "native")
WEAK = (.0015, .002, .003, .004, .005, .006, .01, .02)
PICKS = {"control": ("edge", 0.), "angle": ("angle", .045), "strong": ("angle", .20),
         "active": ("active", .02), "retained": ("active", .08)}
BOXES = {"56": "matched56", "72": "matched72", "88": "matched88", "Wide": "expanded72"}
# Recompute with --stage balance. Fix the frequencies here to keep a mesh or
# hardware change from silently changing the launch as well.
BALANCED = {"control": .25865200, "angle": .26394782, "active": .26104434,
            "strong": .34822259, "retained": .29444519}
EQUAL_BONDS = {56: .073192978, 72: .075747254, 88: .077096821}
TRACE_CASES = {key: PICKS[key] for key in ("active", "retained", "angle", "strong")}
TRACE_CASES.update(native=("native", .08), equal=("native", EQUAL_BONDS[56]))
WINDING_CASES = tuple(prefix+str(n) for n in (56, 72, 88)
                      for prefix in ("retained", "control", "native", "active")) + ("angle56", "strong56", "equal56")


def experiments():
    """Named cases are also the stable identifiers for the offline lab."""
    base = cases()["matched56"]
    for law in LAWS:
        for speed in SPEEDS:
            if law != "edge" and not speed:
                continue
            key = "sweep" if law == "edge" else law
            yield "screen", f"{key}_{speed:g}", replace(base, periods=320., coupling=speed, bond=law), False
    for speed in WEAK:
        yield "weak", f"weak_{speed:g}", replace(base, coupling=speed), False
    for prefix, (law, speed) in PICKS.items():
        for suffix, name in BOXES.items():
            yield "check", prefix+suffix, replace(cases()[name], bond=law, coupling=speed), False
        cfg = replace(base, bond=law, coupling=speed)
        yield "check", prefix+"Balance", replace(cfg, f_seed=BALANCED[prefix]), False
        if speed:
            yield "check", prefix+"Speed", replace(base, f_seed=BALANCED[prefix]), False
        if prefix in ("angle", "active"):
            key = "reverse" if prefix == "angle" else prefix+"Reverse"
            yield "check", key, cfg, True
        if prefix != "strong":
            key = "half" if prefix == "angle" else prefix+"Half"
            yield "check", key, replace(cfg, step_fraction=.5), False
        if speed:
            for penalty in ((.01, .1, 1.) if prefix == "retained" else (.1,)):
                yield "check", prefix+f"Var{round(100*penalty)}", replace(cfg, variance_penalty=penalty), False
    yield "check", "active10", replace(base, bond="active", coupling=.1), False
    yield "check", "centred56", replace(base, bond="centred", coupling=.03), False
    for suffix, name in BOXES.items():
        yield "check", "native"+suffix, replace(cases()[name], bond="native", coupling=.08), False
    yield "check", "nativeHalf", replace(base, bond="native", coupling=.08, step_fraction=.5), False
    for key, law, strength in (("control", "edge", 0.), ("retained", "active", .08), ("native", "native", .08)):
        yield "check", key+"Double", replace(base, bond=law, coupling=strength, dtype="float64"), False
    for n, strength in EQUAL_BONDS.items():
        yield "check", "equal"+str(n), replace(base, n=n, bond="native", coupling=strength), False
    # Compare the high-retention case and both controls on two further meshes.
    for n in (104, 120):
        for prefix in ("retained", "control"):
            law, speed = PICKS[prefix]
            yield "check", prefix+str(n), replace(base, n=n, bond=law, coupling=speed), False
        yield "check", "native"+str(n), replace(base, n=n, bond="native", coupling=.08), False


def cache_path(stage, key):
    return CACHE / (("check_" if stage == "check" else "") + key+".json")


def read_case(stage, key, cfg, reverse):
    path = cache_path(stage, key)
    if not path.exists():
        raise FileNotFoundError(f"Missing {key}. Run --stage {stage} before packing.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if (TrapConfig(**data["config"]) != cfg or data["reverse"] != reverse or tuple(data["columns"]) != FIELDS
            or data["interval"] != .5 or len(data["rows"]) != 2*cfg.periods+1
            or ("profiles" in data) != (stage == "check")):
        raise ValueError(f"Stale {key} recording. Rerun without --reuse.")
    return data


def save(data, path):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, allow_nan=False, separators=(",", ":"))+"\n",
                         encoding="utf-8", newline="\n")
    temporary.replace(path)


def run_jobs(stage, only, reuse):
    jobs = [job for job in experiments() if stage in ("all", job[0]) and (not only or job[1] in only)]
    missing = set(only)-{job[1] for job in jobs}
    if missing:
        raise ValueError(f"No such cases in this stage: {sorted(missing)}")
    for section, key, cfg, reverse in jobs:
        dest = cache_path(section, key)
        if reuse and dest.exists():
            read_case(section, key, cfg, reverse)
            continue
        start = time.perf_counter()
        record = run_case(cfg, reverse, detail=section == "check")
        save(record, dest)
        score = summary(record)
        q = f"{score['transport']:.6g}" if "transport" in score else "depleted"
        print(key, f"core {score['core_end']:.5f}", f"Q {q}",
              f"{time.perf_counter()-start:.2f}s", flush=True)


def compact(record):
    """Keep exact 80 T0 summaries and 10 T0 chart data. Never average precomputed ratios."""
    end = int(record["config"]["periods"])
    out = {k: v for k, v in record.items() if k not in ("rows", "columns", "config")}
    out["initial_core_bonds"] = record["rows"][0][FIELDS.index("spring")]
    out["windows"] = [summary(record, 80, t) for t in range(80, end+1, 80)]
    if "frequency" in record:
        late = out["windows"][-1]
        if record["frequency"] > 0 and "net" in late:
            for measure, key in (("net", "turns_per_period"), ("gross", "gross_per_period"),
                                 ("unsigned_net", "unsigned_net_per_period")):
                late[key] = late[measure]/record["frequency"]
    # Instantaneous core/box energy at right endpoints, rates over the preceding bin.
    history = [[0, *record["rows"][0][1:3], None, None, None]]
    for t in range(10, end+1, 10):
        d = summary(record, 10, t)
        history.append([t, d["core_end"], d["total_end"], d.get("transport"),
                        d.get("em_transport"), d.get("spin")])
    out["history"] = [[round(x, 10) if x is not None else None for x in row] for row in history]
    return out


def closed_settings():
    basic = [*PICKS.values(), ("native", .08), *((law, 1.) for law in LAWS)]
    return [(law, speed, 0.) for law, speed in basic] + [("active", .08, .1), ("angle", .2, .1)]


def read_closed():
    data = json.loads((CACHE/"closed.json").read_text(encoding="utf-8"))
    settings = [(d["bond"], d["strength"], d["variance_penalty"]) for d in data]
    if (settings != closed_settings() or any(d["periods"] != 80. or d["interval"] != .25 or
                                             len(d["results"]) != 2 for d in data)):
        raise ValueError("Stale closed-box recording. Rerun --stage closed without --reuse.")
    return data


def closed_box_checks():
    """Energy error for the same launches with no absorber and no energy hold."""
    periods = 80.
    checks = []
    for law, strength, penalty in closed_settings():
        cfg = replace(cases()["matched56"], periods=periods, absorber=0., coupling=strength,
                      bond=law, variance_penalty=penalty)
        row = {"bond": law, "strength": strength, "variance_penalty": cfg.variance_penalty,
               "periods": periods, "interval": .25, "results": []}
        for fraction in (1., .5):
            sim, release = launch(replace(cfg, step_fraction=fraction))
            errors = []
            step = 0
            for i in range(1, round(periods/row["interval"])+1):
                goal = round(i*row["interval"]/sim.dt)
                for _ in range(goal-step):
                    sim.step()
                step = goal
                errors.append(sim.energy()/release-1.)
            row["results"].append(dict(dt=sim.dt, release=release, end=errors[-1], peak=max(map(abs, errors))))
        print(law, strength, cfg.variance_penalty, [r["peak"] for r in row["results"]], flush=True)
        checks.append(row)
    save(checks, CACHE/"closed.json")


def read_winding(key, record):
    from sim.williamson_fleming import winding as w

    path = CACHE/f"winding_{key}.json"
    result = json.loads(path.read_text(encoding="utf-8"))
    first = round(w.START/record["interval"])
    if ("peak_path" not in result or result["frequency"] != record["frequency"] or len(result["cohorts"]) != w.PHASES or
            result["steps"] != [w.STEPS, w.STEPS//2] or result["markers"] != w.NUM_MARKERS or
            result["target"] != w.TARGET_TURNS or result["tolerance"] != w.TOLERANCE or
            result["required_weight"] != w.REQUIRED_WEIGHT or
            abs(result["cohorts"][0]["core"]-record["rows"][first][1]) > 1.e-6):
        raise ValueError(f"Stale {key} winding data. Rerun --stage winding without --reuse.")
    return result


def record_winding(only, reuse):
    from sim.williamson_fleming.winding import measure

    if not set(only).issubset(WINDING_CASES):
        raise ValueError(f"One-period tests require one of {WINDING_CASES}")
    jobs = {j[1]: j for j in experiments() if j[0] == "check"}
    for key in only or WINDING_CASES:
        job = jobs[key]
        record = read_case(*job)
        dest = CACHE/f"winding_{key}.json"
        if reuse and dest.exists():
            read_winding(key, record)
            continue
        start = time.perf_counter()
        result = measure(*launch(job[2], job[3]), record["frequency"])
        save(result, dest)
        read_winding(key, record)
        peak = max(g["max_excursion"] or 0 for c in result["cohorts"] for k in ("centred", "faces") for g in c[k])
        print(key, f"peak excursion {peak:.6g} turns, {time.perf_counter()-start:.2f}s", flush=True)


def pack():
    source = asdict(cases()["matched56"])
    result = {"base": source, "speeds": SPEEDS, "picks": PICKS, "traces": TRACE_CASES,
              "closed": read_closed(), "wave": json.loads((CACHE/"wave.json").read_text(encoding="utf-8")),
              "columns": ["end", "core", "total", "transport", "em_transport", "spin"],
              "screen": {}, "weak": {}, "check": {}}
    for job in experiments():
        stage, key, cfg, _ = job
        data = read_case(*job)
        if abs(data["release"]/TARGET-1) > 1e-6 or data["max_energy_error"] > 1e-5:
            raise ValueError(f"Energy audit failed for {key}")
        changes = {k: v for k, v in asdict(cfg).items() if v != source[k]}
        result[stage][key] = dict(changes=changes, **compact(data))
        if key in WINDING_CASES:
            result[stage][key]["winding"] = read_winding(key, data)
    save(result, OUT/"neighbours.json")


def record_paths(only, reuse=False):
    from sim.williamson_fleming.launch_flux import launch as launch_rates, resolve_launch
    from sim.williamson_fleming.power_balance import PowerAudit
    from sim.williamson_fleming.trace_energy import DISPLAY, NUM_MARKERS, SAMPLES, trace

    if not set(only).issubset(TRACE_CASES):
        raise ValueError(f"Tracer runs require one of {TRACE_CASES}")
    for name in only or TRACE_CASES:
        law, speed = TRACE_CASES[name]
        cfg = replace(cases()["matched56"], periods=80., bond=law, coupling=speed)
        for start in (0, 560):
            suffix = "_late" if start else ""
            dest = OUT/f"tracers_{name}{suffix}.json"
            if reuse and dest.exists():
                r = json.loads(dest.read_text(encoding="utf-8"))
                if (r.get("bond") == law and r.get("coupling") == speed and r["start"] == start
                        and r["samples"] == SAMPLES and r["display"] == DISPLAY and r["n"] == NUM_MARKERS
                        and len(r["rows"]) == len(r.get("audit", {}).get("face_rates", [])) == 80*DISPLAY+1):
                    continue
            audit = PowerAudit()
            result = trace(cfg, start, audit=audit)
            result.update(bond=law, coupling=speed, audit=audit.result([r[0] for r in result["rows"]]))
            if not start:
                resolve_launch(result["rows"], launch_rates(cfg))
            save(result, dest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("all", "screen", "weak", "check", "balance", "closed",
                                             "paths", "planes", "winding", "wave", "pack"),
                        default="all")
    parser.add_argument("--only", nargs="+", default=[], help="Run selected case keys in a simulation stage")
    parser.add_argument("--reuse", action="store_true", help="Reuse completed runs from the local cache")
    args = parser.parse_args()
    if args.only and args.stage not in ("screen", "weak", "check", "paths", "planes", "winding"):
        parser.error("--only requires --stage screen, weak, check, paths, planes or winding")
    CACHE.mkdir(exist_ok=True, parents=True)
    OUT.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(1)
    if args.stage == "balance":
        for name, (law, speed) in PICKS.items():
            cfg = replace(cases()["matched56"], bond=law, coupling=speed)
            frequency = balanced_frequency(cfg)
            print(name, f"f_seed {frequency:.8f}", flush=True)
            if abs(frequency-BALANCED[name]) > 1.e-7:
                raise RuntimeError(f"Check stored launch frequency for {name}")
        for n, strength in EQUAL_BONDS.items():
            measured = equal_bond_strength(replace(cases()["matched56"], n=n, coupling=.08))
            print(n, f"equal bond strength {measured:.9f}", flush=True)
            if abs(measured-strength) > 1.e-8:
                raise RuntimeError(f"Check matched edge strength on grid {n}")
        return
    if args.stage in ("all", "screen", "weak", "check"):
        run_jobs(args.stage, args.only, args.reuse)
    if args.stage in ("all", "closed"):
        if args.reuse and (CACHE/"closed.json").exists():
            read_closed()
        else:
            closed_box_checks()
    if args.stage in ("all", "wave") and not (args.reuse and (CACHE/"wave.json").exists()):
        from sim.williamson_fleming import wave_check
        wave = wave_check.run(cases()["matched56"])
        save(wave, CACHE/"wave.json")
        for law, results in wave["results"].items():
            for row in results:
                print(law, row["n"], "phase", row["phase_speed"], "transport", row["energy_speed"])
    if args.stage in ("all", "winding"):
        record_winding(args.only, args.reuse)
    if args.stage in ("all", "pack"):
        pack()
    if args.stage in ("all", "paths"):
        record_paths(args.only, args.reuse)
    if args.stage in ("all", "planes"):
        from sim.williamson_fleming.dipole_view import record_planes
        record_planes(args.only, args.reuse)


if __name__ == "__main__":
    main()
