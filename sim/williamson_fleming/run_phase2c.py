"""Phase 2c: a central charge as a control, then same-sense coupling between neighbouring pairs.

Run from the repository root:

    python -m sim.williamson_fleming.run_phase2c            # simulate, then write JSON and HTML
    python -m sim.williamson_fleming.run_phase2c --report   # rebuild the HTML from the saved JSON

Stage 1 is a search of short runs. Stage 2 picks the strongest candidates from it automatically
(energy kept times turns per period) and follows them for longer, on two grids.
Each worker uses one thread: several threads per worker are far slower on grids this small.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
import sys
from pathlib import Path
import time

import torch

from sim.williamson_fleming.gpu_backend import recommended_workers
from sim.williamson_fleming.trapped_states import TrapConfig, fmt, run_trap

OUT_DIR = Path(__file__).resolve().parent / "output"
SEEDS = ("vortex1", "vortex2", "dipole1", "vortex_mix", "double_loop")
SOFT = dict(zeta=0.85, share=0.2, f0=0.7)
LINEAR = ("Linear control", dict(zeta=0.0, amplitude=1.0, f_seed=0.67))

CHARGE_MEDIA = [
    LINEAR,
    ("Softening, A = 1", dict(**SOFT, amplitude=1.0, f_seed=0.6)),
    ("Softening, A = 3", dict(**SOFT, amplitude=3.0, f_seed=0.45)),
    ("Softening, A = 8", dict(**SOFT, amplitude=8.0, f_seed=0.28)),
    ("Softening, faster dipoles", dict(zeta=0.85, amplitude=3.0, f_seed=0.9, f0=1.5)),
    ("Softening, ζ = 0.97", dict(zeta=0.97, amplitude=1.0, f_seed=0.4)),
    ("Stiffening ×4, A = 1.5", dict(zeta=-3.0, amplitude=1.5, f_seed=1.0)),
]
CHARGES = (0.0, 0.1, 0.3, 0.6)  # radius at which the settled pairs open to Ps

COUPLING_MEDIA = [
    LINEAR,
    ("Softening, A = 3", dict(**SOFT, amplitude=3.0, f_seed=0.45)),
    ("Softening, A = 8", dict(**SOFT, amplitude=8.0, f_seed=0.28)),
    ("Softening, A = 20", dict(**SOFT, amplitude=20.0, f_seed=0.27)),
    ("Softening, faster dipoles", dict(zeta=0.85, amplitude=8.0, f_seed=0.5, f0=1.5)),
    ("Softening, ζ = 0.97", dict(zeta=0.97, amplitude=8.0, f_seed=0.2)),
    ("Stiffening ×4, A = 3", dict(zeta=-3.0, amplitude=3.0, f_seed=1.2)),
]
COUPLINGS = (0.0, 0.03, 0.1, 0.3, 1.0, 3.0)  # pair-to-pair speed in units of c

BOTH_MEDIA = CHARGE_MEDIA[1:4]
BOTH_CHARGE = 0.6
BOTH_COUPLINGS = (0.03, 0.1, 0.3)

LONG = dict(hold=12.0, periods=20.0, snapshots_per_T0=4.0)
PICKS_PER_STAGE = 3


def _seed_args(seed: str) -> dict:
    return dict(seed="double_loop", size=3.0, core=0.6) if seed == "double_loop" else dict(seed=seed)


def build_scan() -> list[tuple[str, str, dict]]:
    """(stage, medium label, TrapConfig arguments) for the short search runs."""
    jobs = []
    for label, medium in CHARGE_MEDIA:
        for q in CHARGES:
            jobs += [("charge", label, dict(**_seed_args(s), charge=q, periods=10.0, **medium)) for s in SEEDS]
    for label, medium in COUPLING_MEDIA:
        for c in COUPLINGS:
            jobs += [("coupling", label, dict(**_seed_args(s), coupling=c, periods=10.0, **medium)) for s in SEEDS]
    for label, medium in BOTH_MEDIA:
        for c in BOTH_COUPLINGS:
            jobs += [("both", label, dict(**_seed_args(s), charge=BOTH_CHARGE, coupling=c, periods=10.0, **medium)) for s in SEEDS]
    return jobs


def scoreable(cfg: dict) -> bool:
    """False where the core's energy can't be scored: round a charge, with zeta above 8/9.

    The single-pair potential is then not convex at the openings a charge produces, so the local
    energy of a departure can be negative, and the settled state need not be stable.
    """
    return cfg["charge"] == 0.0 or cfg["zeta"] <= 8.0 / 9.0


def score(r: dict) -> float:
    """Energy kept times circulation, capped at the double loop's 2 turns."""
    if r.get("turns_per_own_period") is None:  # the core energy went negative, so the ratios mean nothing
        return 0.0
    return r["core_energy_end"] * min(abs(r["turns_per_own_period"]), 2.0)


def pick_long(scan: list[dict]) -> list[tuple[str, str, dict]]:
    """The best runs of each stage that actually use a charge or coupling, kept at least 20%, on two grids."""
    jobs = []
    for stage in ("charge", "coupling", "both"):
        pool = [r for r in scan if r["stage"] == stage and r["core_energy_end"] >= 0.2 and scoreable(r["config"])
                and r.get("core_energy_defined", True)
                and (r["config"]["charge"] > 0.0 or r["config"]["coupling"] > 0.0)]
        for r in sorted(pool, key=score, reverse=True)[:PICKS_PER_STAGE]:
            kw = {k: v for k, v in r["config"].items() if k not in ("periods", "hold", "snapshots_per_T0")}
            for n in (kw["n"], int(round(kw["n"] * 1.4))):
                jobs.append((f"long-{stage}", r["label"], {**kw, **LONG, "n": n}))
    # The charge cannot change a linear medium, so the strongest charge must leave it untouched.
    jobs.append(("long-control", LINEAR[0], dict(seed="vortex1", charge=0.6, **LINEAR[1], **LONG)))
    jobs.append(("long-control", LINEAR[0], dict(seed="vortex1", **LINEAR[1], **LONG)))
    return jobs


def _work(job: tuple[str, str, dict]) -> dict[str, object]:
    torch.set_num_threads(1)
    stage, label, kw = job
    return {"stage": stage, "label": label, **run_trap(TrapConfig(**kw))}


def _run(jobs: list, workers: int, tag: str) -> list[dict]:
    results: list[dict | None] = [None] * len(jobs)
    cost = lambda kw: kw.get("n", 40) ** 4 * (kw.get("periods", 12) + kw.get("hold", 0)) * max(1.0, kw.get("coupling", 0.0) / 2.2)
    with ProcessPoolExecutor(workers) as pool:
        futures = {pool.submit(_work, jobs[i]): i for i in sorted(range(len(jobs)), key=lambda i: -cost(jobs[i][2]))}
        for k, fut in enumerate(as_completed(futures), 1):
            i = futures[fut]
            r = results[i] = fut.result()
            c = r["config"]
            print(f"[{tag} {k:3d}/{len(jobs)}] {r['stage']:13s}{r['label'][:26]:27s}{c['seed']:12s} q {c['charge']:.2f} c {c['coupling']:.2f}  "
                  f"core {r['core_energy_end']:.2f}  f {r['f_own']:.2f}  turns {fmt(r['turns_per_own_period'], '+.3f')}  EM {fmt(r['em_share'], '.2f')}  ({r['elapsed_s']:.0f}s)", flush=True)
    return results


def simulate(workers: int) -> dict[str, object]:
    t0 = time.perf_counter()
    scan = _run(build_scan(), workers, "scan")
    long = _run(pick_long(scan), workers, "long")
    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "elapsed_seconds": round(time.perf_counter() - t0, 1), "workers": workers, "results": scan + long,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2c: central charge and same-sense neighbour coupling")
    parser.add_argument("--workers", type=int, default=recommended_workers(max(1, (os.cpu_count() or 4) - 2), gpu_workers=3))
    parser.add_argument("--report", action="store_true", help="only rebuild the HTML report")
    parser.add_argument("--long-only", action="store_true", help="keep the saved search, redo only the long runs")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # labels contain Greek letters; a redirected Windows console would refuse them
    path = OUT_DIR / "phase2c_results.json"
    if args.long_only:
        data = json.loads(path.read_text(encoding="utf-8"))
        scan = [r for r in data["results"] if not r["stage"].startswith("long")]
        t0 = time.perf_counter()
        data["results"] = scan + _run(pick_long(scan), args.workers, "long")
        data["long_rerun_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        data["long_rerun_seconds"] = round(time.perf_counter() - t0, 1)
        path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    elif not args.report:
        data = simulate(args.workers)
        path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    from sim.williamson_fleming.report_phase2c import build_report

    phase2b = json.loads((OUT_DIR / "phase2b_results.json").read_text(encoding="utf-8"))
    html_path = OUT_DIR / "phase2c_report.html"
    html_path.write_text(build_report(json.loads(path.read_text(encoding="utf-8")), phase2b), encoding="utf-8")
    print(f"Wrote {path}\nWrote {html_path}")


if __name__ == "__main__":
    main()
