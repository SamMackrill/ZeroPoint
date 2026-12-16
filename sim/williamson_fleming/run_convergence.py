"""Mesh check for the Phase 2d vortex. Run with python -m sim.williamson_fleming.run_convergence."""
from __future__ import annotations

import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path

import torch

from sim.williamson_fleming.run_phase2d import HALF_CYCLE, STATE
from sim.williamson_fleming.trapped_states import TrapConfig, run_trap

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grids", nargs="+", type=int, default=[40, 56, 72])
    parser.add_argument("--periods", type=float, default=STATE["periods"])
    parser.add_argument("--legacy-peak", action="store_true")
    parser.add_argument("--control-only", action="store_true",
                        help="Run only the no-renewal control using one equivalent pair per edge")
    parser.add_argument("--output", type=Path, help="Optional compact JSON record")
    args = parser.parse_args()
    if len(args.grids) < 3 or args.grids != sorted(set(args.grids)) or min(args.grids) < 8:
        parser.error("use at least three increasing grid sizes >= 8")
    torch.set_num_threads(1)
    data = {"absolute_tolerances": TOLERANCES, "cases": {}}
    cases = [("none", 0.0)]
    if not args.control_only:
        cases.append(("closure", HALF_CYCLE))
    for name, life in cases:
        base = replace(TrapConfig(**STATE), periods=args.periods, pairs=1 if args.control_only else 4,
                       lifetime=life, death="closure", continuum_peak=not args.legacy_peak)
        rows = []
        for n in args.grids:
            result = run_trap(replace(base, n=n), audit_energy=True)
            row = {"n": n, **{key: result[key] for key in FIELDS if key in result}}
            if abs(row["yee_total_end"] - row["solver_total_end"]) > 1e-5:
                raise RuntimeError(f"Energy map disagrees with solver on N={n}")
            rows.append(row)
            print(f"{name:7} N={n}  centred={row['core_energy_end']:.5f}  "
                  f"Yee={row['yee_core_end']:.5f}  turns={row['turns_per_own_period']:.5f}", flush=True)
        config = asdict(base)
        del config["n"]
        checks = check_mesh(rows)
        data["cases"][name] = {"config": config, "rows": rows, "within_tolerance": checks}
        print(name, checks, flush=True)
    if args.output:
        args.output.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
