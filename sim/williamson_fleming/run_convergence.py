"""Mesh check for the Phase 2d vortex. Run with python -m sim.williamson_fleming.run_convergence."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
import math
from pathlib import Path

import torch

from sim.williamson_fleming.run_phase2d import HALF_CYCLE, STATE
from sim.williamson_fleming.trapped_states import TrapConfig, probe_stride, run_trap

FIELDS = ("dt", "release_energy", "core_energy_end", "yee_core_end", "yee_total_end",
          "solver_total_end", "turns_per_own_period", "f_own", "purity", "pair_deaths")
TOLERANCES = {"yee_core_end": 0.01, "turns_per_own_period": 0.005}


def check_mesh(rows):
    """Check absolute changes across both final refinements, separately for each observable."""
    if len(rows) < 3 or any(a["n"] >= b["n"] for a, b in zip(rows, rows[1:])):
        raise ValueError("need at least three increasing mesh sizes")
    return {
        key: all(abs(a[key] - b[key]) <= tol for a, b in zip(rows[-3:], rows[-2:]))
        for key, tol in TOLERANCES.items()
    }


def grid_config(base: TrapConfig, n: int, spacing_n: int | None, pad_absorber: bool = False) -> TrapConfig:
    """When expanding the domain, keep both the Yee origin and the probe lattice fixed."""
    if spacing_n is None:
        if pad_absorber:
            raise ValueError("--pad-absorber requires --spacing-n")
        return replace(base, n=n)
    if spacing_n < 8 or n < spacing_n:
        raise ValueError("box study requires n >= spacing_n >= 8")
    h = base.box / spacing_n
    stride = probe_stride(h)
    if (n - spacing_n) % (2 * stride):
        raise ValueError(f"expand by multiples of {2 * stride} cells to preserve the probes")
    box = base.box * n / spacing_n
    if pad_absorber:
        if base.absorber <= 0:
            raise ValueError("--pad-absorber requires a positive absorber thickness")
        return replace(base, n=n, box=box, absorber_padding=(box - base.box) / 2)
    return replace(base, n=n, box=box)


def late_window(result):
    """Fixed-core screening metrics over the last ten measured cycles."""
    series, freq = result["yee_series"], result["f_own"]
    if freq <= 0 or series[-1]["t"] * freq < 10:
        raise ValueError("need at least ten measured cycles, try --periods 80")
    start = series[-1]["t"] - 10 / freq
    rows = [row for row in series if row["t"] >= start]
    return {
        "window_start": rows[0]["t"],
        "yee_core_start_window": rows[0]["core"],
        "yee_core_min_window": min(r["core"] for r in rows),
        "rms_start_window": rows[0]["rms"],
        "rms_drift_window": max(abs(r["rms"] / rows[0]["rms"] - 1) for r in rows),
        "yee_turns_window": sum(r["turns_per_T0"] for r in rows) / len(rows) / freq,
    }


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grids", nargs="+", type=int, default=[40, 56, 72],
                        help="Increasing grid sizes. A single --compare-starts grid skips the mesh check.")
    parser.add_argument("--periods", type=float, help="Run length in T0 (80 for --compare-starts, otherwise 20)")
    parser.add_argument("--box", type=float, default=TrapConfig.box,
                        help="Side length of the reference box (default 2.4)")
    parser.add_argument("--spacing-n", type=int,
                        help="Expand the box at the spacing of this many cells across the original domain")
    parser.add_argument("--absorber", type=float, default=TrapConfig.absorber,
                        help="Thickness of the absorbing layer on each face")
    parser.add_argument("--pad-absorber", action="store_true",
                        help="Fill extra box width with full damping, leaving the original ramp in place")
    parser.add_argument("--legacy-peak", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--compare-starts", action="store_true",
                      help="Compare rotating Maxwell fields with a field-free start at equal energy")
    parser.add_argument("--sizes", type=float, nargs="+", help="Vortex widths for --compare-starts (default 0.16 0.12)")
    mode.add_argument("--control-only", action="store_true",
                      help="Run only the no-renewal control using one equivalent pair per edge")
    parser.add_argument("--output", type=Path, help="Optional compact JSON record")
    args = parser.parse_args()
    if args.sizes and (not args.compare_starts or any(not math.isfinite(s) or s <= 0 for s in args.sizes)):
        parser.error("--sizes requires --compare-starts and positive finite widths")
    if args.periods is None:
        args.periods = 80.0 if args.compare_starts else STATE["periods"]
    if not math.isfinite(args.periods) or args.periods < 0.5:
        parser.error("run length must be finite and at least 0.5 T0")
    if not math.isfinite(args.absorber) or args.absorber < 0:
        parser.error("absorber thickness must be nonnegative and finite")
    if not math.isfinite(args.box) or args.box <= 0:
        parser.error("box size must be positive and finite")
    single = args.compare_starts and len(args.grids) == 1
    if (not single and len(args.grids) < 3) or args.grids != sorted(set(args.grids)) or min(args.grids) < 8:
        parser.error("use at least three increasing grid sizes >= 8")
    return args


def build_cases(args):
    base = replace(TrapConfig(**STATE), periods=args.periods, box=args.box, absorber=args.absorber,
                   death="closure", continuum_peak=not args.legacy_peak)
    if args.compare_starts:
        return {
            f"{label}_{size}": replace(base, size=size, match_maxwell=matched)
            for size in (args.sizes or (0.16, 0.12)) for label, matched in (("plain", False), ("matched", True))
        }
    if args.control_only:
        return {"none": base}
    return {"none": replace(base, pairs=4), "closure": replace(base, pairs=4, lifetime=HALF_CYCLE)}


def main():
    args = parse_args()
    torch.set_num_threads(1)
    data = {"absolute_tolerances": TOLERANCES, "cases": {}}
    if args.spacing_n is not None:
        data["spacing_n"] = args.spacing_n
    if args.compare_starts:
        data["initial_energy"] = 5.3  # near the continuum-normalized Phase 2d control
    for name, base in build_cases(args).items():
        rows = []
        try:
            configs = [grid_config(base, n, args.spacing_n, args.pad_absorber) for n in args.grids]
        except ValueError as exc:
            raise SystemExit(str(exc)) from exc
        if any(cfg.box / 2 - cfg.absorber - cfg.absorber_padding <= cfg.core for cfg in configs):
            raise SystemExit("keep the absorbing layer outside the measurement core")
        for cfg in configs:
            n = cfg.n
            result = run_trap(cfg, audit_energy=True, initial_energy=data.get("initial_energy"),
                              track_energy=args.compare_starts)
            row = {"n": n, **{key: result[key] for key in FIELDS if key in result}}
            if args.compare_starts:
                row.update(late_window(result))
            if args.spacing_n is not None:
                row["box"] = cfg.box
            if args.pad_absorber:
                row["absorber_padding"] = cfg.absorber_padding
            if not all(math.isfinite(value) for value in row.values()):
                raise RuntimeError(f"Non-finite result on N={n}")
            if abs(row["yee_total_end"] - row["solver_total_end"]) > 1e-5:
                raise RuntimeError(f"Energy map disagrees with solver on N={n}")
            rows.append(row)
            print(f"{name:7} N={n}  centred={row['core_energy_end']:.5f}  "
                  f"Yee={row['yee_core_end']:.5f}  turns={row['turns_per_own_period']:.5f}", flush=True)
        config = asdict(base)
        del config["n"]
        if args.spacing_n is not None:
            del config["box"]
        if args.pad_absorber:
            del config["absorber_padding"]
        checks = None if len(rows) == 1 else check_mesh(rows)
        data["cases"][name] = {"config": config, "rows": rows, "within_tolerance": checks}
        print(name, checks if checks is not None else "single grid, no mesh check", flush=True)
    if args.output:
        args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
