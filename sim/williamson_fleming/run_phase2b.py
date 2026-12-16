"""Phase 2b: repair the test, search for trapped states, and tie renewal to the wave.

Run from the repository root:

    python -m sim.williamson_fleming.run_phase2b            # simulate, then write JSON and HTML
    python -m sim.williamson_fleming.run_phase2b --report   # rebuild the HTML from the saved JSON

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
from sim.williamson_fleming.seed_gate import loop_limit
from sim.williamson_fleming.trapped_states import TrapConfig, fmt, run_trap

OUT_DIR = Path(__file__).resolve().parent / "output"
SEEDS = ("vortex0", "vortex1", "vortex2", "dipole0", "dipole1", "vortex_mix", "dipole_mix")

SOFT = dict(zeta=0.85, share=0.2, f0=0.7)
MEDIA = [
    ("Linear control", dict(zeta=0.0, amplitude=1.0, f_seed=0.67)),
    ("Softening, A = 3", dict(**SOFT, amplitude=3.0, f_seed=0.45)),
    ("Softening, A = 8", dict(**SOFT, amplitude=8.0, f_seed=0.28)),
    ("Softening, A = 20", dict(**SOFT, amplitude=20.0, f_seed=0.27)),
    ("Softening, faster dipoles", dict(zeta=0.85, amplitude=8.0, f_seed=0.5, f0=1.5)),
    ("Softening, s = 0.5", dict(zeta=0.85, amplitude=8.0, f_seed=0.28, share=0.5)),
    ("Softening, ζ = 0.97", dict(zeta=0.97, amplitude=8.0, f_seed=0.2)),
    ("Stiffening ×4, A = 1.5", dict(zeta=-3.0, amplitude=1.5, f_seed=1.0)),
    ("Stiffening ×4, A = 3", dict(zeta=-3.0, amplitude=3.0, f_seed=1.2)),
    ("Stiffening ×11, A = 1.5", dict(zeta=-10.0, amplitude=1.5, f_seed=1.3)),
    ("Stiffening ×4, s = 0.05", dict(zeta=-3.0, amplitude=3.0, f_seed=1.2, share=0.05)),
    ("Stiffening ×11, s = 0.05", dict(zeta=-10.0, amplitude=3.0, f_seed=2.0, share=0.05)),
]
CAVITY = [
    ("Cavity control, linear", dict(zeta=0.0, amplitude=1.0, f_seed=1.2)),
    ("Cavity, stiffening ×4, f = 0.9", dict(zeta=-3.0, amplitude=3.0, f_seed=0.9)),
    ("Cavity, stiffening ×4, f = 1.2", dict(zeta=-3.0, amplitude=3.0, f_seed=1.2)),
    ("Cavity, stiffening ×11, f = 1.4", dict(zeta=-10.0, amplitude=3.0, f_seed=1.4)),
    ("Cavity, stiffening ×11, s = 0.05", dict(zeta=-10.0, amplitude=3.0, f_seed=2.2, share=0.05)),
]
BEST = dict(**SOFT, amplitude=20.0, f_seed=0.27)
HALF_CYCLE = 1.0 / (2.0 * 0.22)  # of the A = 20 rotating state, measured in the scan


def build_jobs() -> list[tuple[str, str, dict]]:
    """(stage, label, TrapConfig arguments)."""
    jobs = []
    for label, medium in MEDIA:
        jobs += [("scan", label, dict(seed=s, periods=10.0, **medium)) for s in SEEDS]
        jobs.append(("scan", label, dict(seed="double_loop", size=3.0, core=0.6, periods=10.0, **medium)))
    for label, medium in CAVITY:
        for seed in ("vortex0", "vortex1", "vortex2", "dipole1"):
            for size in (0.3, 0.5):
                jobs.append(("cavity", label, dict(seed=seed, size=size, box=4.2, absorber=0.6, n=52, core=1.0, periods=10.0, dressed=True, **medium)))
    long = dict(hold=12.0, periods=20.0, snapshots_per_T0=4.0)
    jobs += [
        ("long", "One rotating vortex", dict(seed="vortex1", **BEST, **long)),
        ("long", "One rotating vortex, finer grid", dict(seed="vortex1", **BEST, **long, n=56)),
        ("long", "One rotating vortex, finest grid", dict(seed="vortex1", **BEST, **long, n=72)),
        ("long", "One rotating vortex, larger box", dict(seed="vortex1", **BEST, **long, n=56, box=3.36)),
        ("long", "Two-lobed rotating vortex", dict(seed="vortex2", **BEST, **long)),
        ("long", "Half-and-half mixture", dict(seed="vortex_mix", **BEST, **long)),
        ("long", "Double loop carried by dipoles", dict(seed="double_loop", size=4.0, core=0.7, n=72, box=2.88, **BEST, **long)),
        ("long", "Linear control", dict(seed="vortex1", zeta=0.0, amplitude=1.0, f_seed=0.67, **long)),
    ]
    renew = dict(seed="vortex1", periods=20.0, half_cycle=HALF_CYCLE, **BEST)
    jobs.append(("renewal", "none", dict(**renew)))
    for direction in ("carry", "induced"):
        for err in (0.0, 0.005, 0.01, 0.02, 0.05, 0.1, 0.3, 1.0):
            jobs.append(("renewal", direction, dict(**renew, direction=direction, timing_error=err)))
    jobs += [("renewal", d, dict(**renew, direction=d)) for d in ("random", "counter")]
    return jobs


def _work(job: tuple[str, str, dict]) -> dict[str, object]:
    torch.set_num_threads(1)
    stage, label, kw = job
    return {"stage": stage, "label": label, **run_trap(TrapConfig(**kw))}


def simulate(workers: int) -> dict[str, object]:
    t0 = time.perf_counter()
    limits = [loop_limit(box=b, n=n) for b, n in ((6.0, 30), (6.0, 48), (8.0, 64))]
    jobs = build_jobs()
    results: list[dict[str, object] | None] = [None] * len(jobs)
    with ProcessPoolExecutor(workers) as pool:
        # Longest first, so that the big grids do not finish alone.
        order = sorted(range(len(jobs)), key=lambda i: -jobs[i][2].get("n", 40) ** 4 * (jobs[i][2].get("periods", 12) + jobs[i][2].get("hold", 0)))
        futures = {pool.submit(_work, jobs[i]): i for i in order}
        for k, fut in enumerate(as_completed(futures), 1):
            i = futures[fut]
            r = results[i] = fut.result()
            c = r["config"]
            print(f"[{k:3d}/{len(jobs)}] {r['stage']:8s}{r['label'][:34]:35s}{c['seed']:12s} core {r['core_energy_end']:.2f}  f {r['f_own']:.2f}  "
                  f"turns {fmt(r['turns_per_own_period'], '+.3f')}  OJ/U {fmt(r['Omega_Jz_over_U'], '+.2f')}  EM {fmt(r['em_share'], '.2f')}  ({r['elapsed_s']:.0f}s)", flush=True)
    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "elapsed_seconds": round(time.perf_counter() - t0, 1), "workers": workers, "loop_limit": limits, "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2b: trapped states and phase-locked renewal")
    parser.add_argument("--workers", type=int, default=recommended_workers(max(1, (os.cpu_count() or 4) - 2), gpu_workers=3))
    parser.add_argument("--report", action="store_true", help="only rebuild the HTML report")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # labels contain Greek letters; a redirected Windows console would refuse them
    path = OUT_DIR / "phase2b_results.json"
    if not args.report:
        data = simulate(args.workers)
        path.write_text(json.dumps(data, indent=1), encoding="utf-8")
    from sim.williamson_fleming.report_phase2b import build_report

    phase2 = json.loads((OUT_DIR / "phase2_results.json").read_text(encoding="utf-8"))
    html_path = OUT_DIR / "phase2b_report.html"
    html_path.write_text(build_report(json.loads(path.read_text(encoding="utf-8")), phase2), encoding="utf-8")
    print(f"Wrote {path}\nWrote {html_path}")


if __name__ == "__main__":
    main()
