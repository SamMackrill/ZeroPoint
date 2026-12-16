"""Phase 2d: several pairs per cell, each with its own fixed lifetime, at staggered stages.

Do pairs fall into step with the wave by themselves? Run from the repository root:

    python -m sim.williamson_fleming.run_phase2d            # simulate, then write JSON and HTML
    python -m sim.williamson_fleming.run_phase2d --report   # rebuild the HTML from the saved JSON

All runs use Phase 2b's best trapped state (a rotating vortex in a softening aether) for 20 periods.
Each worker uses one thread: several threads per worker are far slower on grids this small.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import time

import torch

from sim.williamson_fleming.gpu_backend import recommended_workers
from sim.williamson_fleming.run_phase2b import BEST, HALF_CYCLE
from sim.williamson_fleming.trapped_states import TrapConfig, run_trap

OUT_DIR = Path(__file__).resolve().parent / "output"
STATE = dict(seed="vortex1", **BEST, periods=20.0, half_cycle=HALF_CYCLE)
PAIRS = (1, 2, 4, 8)
LIFETIMES = (0.5, 1.0, 2.0)          # in half-cycles of the state; Fleming's pair lives one half-turn
WINDOWS = (0.01, 0.03, 0.1, 0.3)     # largest |sin(phase)| at which a gated pair may end


def build_jobs() -> list[tuple[str, dict]]:
    jobs = [("none", dict(pairs=1)), ("none", dict(pairs=4))]
    for death in ("gate", "closure"):
        for k in PAIRS:
            jobs += [(death, dict(pairs=k, lifetime=r * HALF_CYCLE, death=death)) for r in LIFETIMES]
    jobs += [("window", dict(pairs=4, lifetime=HALF_CYCLE, death="gate", death_window=w)) for w in WINDOWS]
    jobs += [("vanish", dict(pairs=k, lifetime=HALF_CYCLE, death="vanish")) for k in (1, 4)]
    jobs += [("grid", dict(pairs=4, n=56, **kw)) for kw in (dict(), dict(lifetime=HALF_CYCLE, death="gate"), dict(lifetime=HALF_CYCLE, death="closure"))]
    return [(stage, {**STATE, **kw}) for stage, kw in jobs]


def _work(job: tuple[str, dict]) -> dict[str, object]:
    torch.set_num_threads(1)
    stage, kw = job
    return {"stage": stage, **run_trap(TrapConfig(**kw))}


def simulate(workers: int) -> dict[str, object]:
    t0 = time.perf_counter()
    jobs = build_jobs()
    results: list[dict | None] = [None] * len(jobs)
    cost = lambda kw: kw.get("n", 40) ** 4 * kw.get("pairs", 1)
    with ProcessPoolExecutor(workers) as pool:
        futures = {pool.submit(_work, jobs[i]): i for i in sorted(range(len(jobs)), key=lambda i: -cost(jobs[i][1]))}
        for k, fut in enumerate(as_completed(futures), 1):
            i = futures[fut]
            r = results[i] = fut.result()
            c = r["config"]
            print(f"[{k:2d}/{len(jobs)}] {r['stage']:8s} K {c['pairs']}  life {c['lifetime'] / HALF_CYCLE:.1f}  window {c['death_window']:.2f}  n {c['n']}  "
                  f"core {r['core_energy_end']:.3f}  phase {r.get('death_phase') or 0:.3f}  deaths {r.get('pair_deaths', 0):,}  ({r['elapsed_s']:.0f}s)", flush=True)
    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "elapsed_seconds": round(time.perf_counter() - t0, 1), "workers": workers, "half_cycle": HALF_CYCLE, "results": results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 2d: many pairs per cell")
    parser.add_argument("--workers", type=int, default=recommended_workers(max(1, (os.cpu_count() or 4) - 2), gpu_workers=3))
    parser.add_argument("--report", action="store_true", help="only rebuild the HTML report")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    path = OUT_DIR / "phase2d_results.json"
    if not args.report:
        path.write_text(json.dumps(simulate(args.workers), indent=1), encoding="utf-8")
    from sim.williamson_fleming.report_phase2d import build_report

    phase2b = json.loads((OUT_DIR / "phase2b_results.json").read_text(encoding="utf-8"))
    html_path = OUT_DIR / "phase2d_report.html"
    html_path.write_text(build_report(json.loads(path.read_text(encoding="utf-8")), phase2b), encoding="utf-8")
    print(f"Wrote {path}\nWrote {html_path}")


if __name__ == "__main__":
    main()
