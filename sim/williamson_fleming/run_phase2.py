"""Phase 2 3D Williamson-Fleming experiment suite and HTML report generator.

Runs the full 3D matrix defined in docs/planned-experiments/williamson-fleming-plan.html
and the six settled review decisions:
  - Group 0: Ranada (2,1) divergence-free knotted-light benchmark (vacuum vs nonlinear dipole)
  - Group 1: Test A — spontaneous formation from compact neutral curl pulses (+ symmetry controls)
  - Group 2: Test A2 — head-on circular photon collisions (B16 s7 / B17 Fig 2, same vs opposite helicity)
  - Group 3: Test B — persistence of supplied double-loop seeds (k=+1, 0, +2; plan vs dipole media;
             none vs em_induced vs r2_conserve; 1-turn ring negative control)
  - Group 4: Linear 3D B17 vacuum comparison (D4(F6 + Pi) = 0)
  - Group 5: Mesh convergence check (N = 36 vs 48 vs 60)
  - Optional automatic extension: if any nonlinear run retains >=35% propagating interior energy
    at t = 2.5 T0, automatically runs a 5.0-period persistence + 1% local kick follow-up.

Outputs:
  sim/williamson_fleming/output/phase2_results.json
  sim/williamson_fleming/output/phase2_report.html
"""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
import html
import json
import math
import os
from pathlib import Path
import time
import numpy as np
import torch

from sim.williamson_fleming.gpu_backend import has_gpu_device, recommended_workers
from sim.williamson_fleming.solver_3d import PI, Sim3DConfig, run_3d_simulation

OUT_DIR = Path(__file__).resolve().parent / "output"


def _downsample_2d(frames: list[list[list[float]]], target_n: int = 36) -> list[list[list[float]]]:
    """Downsample 2D midplane slices for compact self-contained HTML embedding."""
    if not frames:
        return frames
    arr = np.asarray(frames, dtype=np.float32)
    n_orig = arr.shape[1]
    if n_orig <= target_n:
        return np.round(arr, 4).tolist()
    idx = np.linspace(0, n_orig - 1, target_n).round().astype(int)
    sub = arr[:, idx, :][:, :, idx]
    return np.round(sub, 4).tolist()


def build_experiment_cases() -> list[dict[str, object]]:
    """Build the ordered Phase 2 3D experiment matrix."""
    # Common domain: L = 2.4 lambda0, absorber = 0.45 => interior [-0.75, 0.75]^3
    # At c = 1, any wave starting near the origin reaches the absorber at t ~ 0.5-0.8 and
    # clears the interior by t ~ 1.6-2.2; periods = 2.5 cleanly separates dispersal from retention.
    L = 2.4
    WA = 0.45
    T_MAIN = 2.5
    SNAPS = 26

    return [
        # --- Group 0: Analytic Benchmark (Ranada 2,1 knot) ---
        {
            "id": "B0_ranada_vac",
            "group": "Benchmark",
            "label": "Ranada (2,1) knot · vacuum (s=1, cpl=0)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="ranada_knot", n=48, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.0, pulse_width=0.22, amplitude=1.0,
                periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B1_ranada_nl_em",
            "group": "Benchmark",
            "label": "Ranada (2,1) knot · nonlinear dipole (s=0.5, ζ=0.5, em_induced)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="ranada_knot", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.22, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },

        # --- Group 1: Test A (Formation from neutral curl pulses + symmetry controls) ---
        {
            "id": "A0_curl_lin_s05",
            "group": "Test A",
            "label": "Test A · linear dipole control (s=0.5, ζ=0, em_induced)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a_curl", n=40, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.0, amplitude=1.0, pulse_width=0.30,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, seed=101, dtype="float32",
            ),
        },
        {
            "id": "A1_curl_nl_plan_s1",
            "group": "Test A",
            "label": "Test A · plan medium nonlinear (s=1.0, cpl=0.1, ζ=0.5, em_induced)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a_curl", n=40, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.1, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.30, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, seed=101, dtype="float32",
            ),
        },
        {
            "id": "A2_curl_nl_dip_s05",
            "group": "Test A",
            "label": "Test A · dipole medium nonlinear (s=0.5, ζ=0.5, A=2.5, em_induced)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_a_curl", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.30, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, seed=101, dtype="float32",
            ),
        },
        {
            "id": "A3_curl_strong_s05",
            "group": "Test A",
            "label": "Test A · strong dipole nonlinear (s=0.5, ζ=0.85, A=3.0, em_induced)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a_curl", n=40, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.85, Ps=1.0, amplitude=3.0,
                pulse_width=0.30, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, seed=101, dtype="float32",
            ),
        },
        {
            "id": "A4_curl_sym_mirror",
            "group": "Test A",
            "label": "Test A · mirror reflection control of A2 (z → −z)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a_curl", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.30, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS,
                seed=101, mirror_flip=True, dtype="float32",
            ),
        },
        {
            "id": "A5_curl_sym_flip",
            "group": "Test A",
            "label": "Test A · field-reversal control of A2 ((D,B,p,v) → −)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a_curl", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.30, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS,
                seed=101, field_flip=True, dtype="float32",
            ),
        },

        # --- Group 2: Test A2 (Head-on circular photon collisions, B16 s7 / B17 Fig 2) ---
        {
            "id": "A2_coll_same_vac",
            "group": "Test A2",
            "label": "Test A2 · head-on same-helicity (E ∥ B), vacuum",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_a2_collision", n=48, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.0, pulse_width=0.28, amplitude=1.0,
                same_helicity=True, periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "A2_coll_opp_vac",
            "group": "Test A2",
            "label": "Test A2 · head-on opposite-helicity, vacuum",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a2_collision", n=48, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.0, pulse_width=0.28, amplitude=1.0,
                same_helicity=False, periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "A2_coll_same_nl_s05",
            "group": "Test A2",
            "label": "Test A2 · head-on same-helicity, dipole (s=0.5, ζ=0.5, A=2.5, em_induced)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_a2_collision", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.28, same_helicity=True, rule="em_induced",
                periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "A2_coll_same_strong_s05",
            "group": "Test A2",
            "label": "Test A2 · head-on same-helicity, strong dipole (s=0.5, ζ=0.85, A=3.0, em_induced)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_a2_collision", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.85, Ps=1.0, amplitude=3.0,
                pulse_width=0.28, same_helicity=True, rule="em_induced",
                periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "A2_coll_same_plan_s1",
            "group": "Test A2",
            "label": "Test A2 · head-on same-helicity, plan medium (s=1.0, cpl=0.1, ζ=0.5, em_induced)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_a2_collision", n=40, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.1, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                pulse_width=0.28, same_helicity=True, rule="em_induced",
                periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },

        # --- Group 3: Test B (Persistence of supplied double-loop seeds) ---
        {
            "id": "B_torus_k1_vac",
            "group": "Test B",
            "label": "Test B · double loop k=+1 (Lk=−1), vacuum",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=48, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.0, amplitude=1.0, torus_k=1,
                periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k1_lin_s05",
            "group": "Test B",
            "label": "Test B · double loop k=+1, linear dipole (s=0.5, ζ=0, em_induced)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=44, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.0, amplitude=1.0, torus_k=1,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k1_nl_s05_none",
            "group": "Test B",
            "label": "Test B · double loop k=+1, nonlinear dipole, no renewal (s=0.5, ζ=0.5, A=2.5)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=48, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=1,
                rule="none", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k1_nl_s05_em",
            "group": "Test B",
            "label": "Test B · double loop k=+1, nonlinear dipole + em_induced (s=0.5, ζ=0.5, A=2.5)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=48, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=1,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k1_nl_s05_r2",
            "group": "Test B",
            "label": "Test B · double loop k=+1, nonlinear dipole + R2 conserve (s=0.5, ζ=0.5, A=2.5)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=48, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=1,
                rule="r2_conserve", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k1_strong_s05_em",
            "group": "Test B",
            "label": "Test B · double loop k=+1, strong dipole + em_induced (s=0.5, ζ=0.85, A=3.0)",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=48, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.85, Ps=1.0, amplitude=3.0, torus_k=1,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k1_nl_plan_s1",
            "group": "Test B",
            "label": "Test B · double loop k=+1, plan medium nonlinear (s=1.0, cpl=0.1, ζ=0.5, em_induced)",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=44, box_length=L, absorber_width=WA,
                share=1.0, coupling=0.1, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=1,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k0_nl_s05_em",
            "group": "Test B",
            "label": "Test B · double loop k=0 (Lk=−2, Tw≈−1), dipole + em_induced",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=40, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=0,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_torus_k2_nl_s05_em",
            "group": "Test B",
            "label": "Test B · double loop k=+2 (Lk=0, Tw≈+1), dipole + em_induced",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=40, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=2,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "B_ring_1turn_ctrl",
            "group": "Test B",
            "label": "Test B · 1-turn ring negative control, dipole + em_induced",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=40, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5,
                single_ring_control=True, rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },

        # --- Group 4: Linear 3D B17 Vacuum Comparison (D4(F6 + Pi) = 0) ---
        {
            "id": "C_b17_pivot_open",
            "group": "B17",
            "label": "B17 (2015) · linear 3D electro-pivot-magnetic D₄(F₆+Π)=0, open absorber",
            "record_midplane": True,
            "cfg": Sim3DConfig(
                experiment="b17_pivot", n=48, box_length=L, absorber_width=WA,
                b17_pivot=True, pulse_width=0.22, amplitude=1.0,
                periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },

        # --- Group 5: Mesh Convergence Check (N = 36 vs 48 vs 60) ---
        {
            "id": "Conv_B_k1_n36",
            "group": "Convergence",
            "label": "Convergence · Test B k=+1 (s=0.5, ζ=0.5, em_induced) at N = 36",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=36, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=1,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
        {
            "id": "Conv_B_k1_n60",
            "group": "Convergence",
            "label": "Convergence · Test B k=+1 (s=0.5, ζ=0.5, em_induced) at N = 60",
            "record_midplane": False,
            "cfg": Sim3DConfig(
                experiment="test_b_torus", n=60, box_length=L, absorber_width=WA,
                share=0.5, omega0=10 * PI, zeta=0.5, Ps=1.0, amplitude=2.5, torus_k=1,
                rule="em_induced", periods=T_MAIN, n_snapshots=SNAPS, dtype="float32",
            ),
        },
    ]


def _run_one_worker(task: tuple[str, str, str, bool, Sim3DConfig, int]) -> dict[str, object]:
    """Worker entry point for parallel execution with controlled PyTorch thread count."""
    cid, group, label, rec_mid, cfg, threads = task
    torch.set_num_threads(threads)
    res = run_3d_simulation(cfg, record_midplane=rec_mid)
    if rec_mid:
        res["midplane_xy"] = _downsample_2d(res["midplane_xy"], target_n=36)
        res["midplane_xz"] = _downsample_2d(res["midplane_xz"], target_n=36)
    res["id"] = cid
    res["group"] = group
    res["label"] = label
    return res


def _svg_lines_chart(
    series: list[tuple[str, str, list[tuple[float, float]], str]],
    title: str,
    y_label: str,
    y_max_override: float | None = None,
    percent: bool = True,
) -> str:
    """Build a crisp inline SVG multi-series line chart (zero external dependencies)."""
    w, h = 520, 235
    pL, pR, pT, pB = 48, 16, 30, 34
    pw, ph = w - pL - pR, h - pT - pB

    all_t = [t for _, _, pts, _ in series for t, _ in pts] or [0.0, 2.5]
    all_y = [y for _, _, pts, _ in series for _, y in pts] or [0.0, 1.0]
    t_max = max(all_t) if max(all_t) > 0 else 2.5
    y_max = y_max_override if y_max_override is not None else max(max(all_y) * 1.12, 1e-6)

    def map_pt(t: float, y: float) -> str:
        x = pL + (t / t_max) * pw
        yc = pT + ph - (min(max(y, 0.0), y_max) / y_max) * ph
        return f"{x:.1f},{yc:.1f}"

    grid = []
    for k in range(5):
        frac = k / 4.0
        yv = y_max * frac
        yc = pT + ph * (1.0 - frac)
        lbl = f"{100*yv:.0f}%" if percent else f"{yv:.2g}"
        grid.append(f'<line x1="{pL}" y1="{yc:.1f}" x2="{w-pR}" y2="{yc:.1f}" stroke="var(--rule)" stroke-dasharray="3 3"/>')
        grid.append(f'<text x="{pL-6}" y="{yc+4:.1f}" text-anchor="end" class="ax">{lbl}</text>')
    for tv in np.linspace(0.0, t_max, 6):
        xc = pL + (tv / t_max) * pw
        grid.append(f'<text x="{xc:.1f}" y="{h-10}" text-anchor="middle" class="ax">{tv:.1f} T₀</text>')

    paths = []
    legend_items = []
    for name, color, pts, dash in series:
        d_str = " ".join(map_pt(t, y) for t, y in pts)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        paths.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.1"{da} points="{d_str}"/>')
        style_sw = f"border-top:2.5px {'dashed' if dash else 'solid'} {color}"
        legend_items.append(f'<span><i class="sw" style="{style_sw}"></i>{html.escape(name)}</span>')

    svg = (
        f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(title)}">'
        f'<text x="{pL}" y="19" class="ct">{html.escape(title)}</text>'
        f'<text x="{w-pR}" y="19" text-anchor="end" class="ax">{html.escape(y_label)}</text>'
        + "".join(grid)
        + "".join(paths)
        + "</svg>"
        + f'<div class="legend">{"".join(legend_items)}</div>'
    )
    return svg


def build_html_report(data: dict[str, object]) -> str:
    """Render the self-contained Phase 2 3D scientific report with interactive midplane playback."""
    results: list[dict[str, object]] = data["results"]
    by_id = {r["id"]: r for r in results}

    def pct(v: float) -> str:
        return f"{100.0 * v:.1f}%"

    # Determine honest overall scientific verdict
    non_ctrl = [r for r in results if r["group"] in ("Benchmark", "Test A", "Test A2", "Test B") and r["id"] not in ("B0_ranada_vac", "A0_curl_lin_s05", "A2_coll_same_vac", "A2_coll_opp_vac", "B_torus_k1_vac", "B_torus_k1_lin_s05", "B_ring_1turn_ctrl")]
    # The verdict uses the windowed scan. The single score from t = 0 is kept for comparison only.
    def cls_of(r: dict[str, object]) -> str:
        return str(r["detector_scan"]["classification"])

    n_double = sum(1 for r in non_ctrl if cls_of(r) == "double_loop")
    n_one = sum(1 for r in non_ctrl if cls_of(r) == "one_turn_ring")
    n_disp = sum(1 for r in non_ctrl if cls_of(r) == "dispersed")
    n_other = len(non_ctrl) - n_double - n_one - n_disp
    max_prop_end = max((r["U_prop_ratio"] for r in non_ctrl), default=0.0)
    gates = [r["seed_meta"]["seed_gate"] for r in results if "seed_gate" in r["seed_meta"]]
    n_valid = sum(1 for g in gates if g["valid_double_loop"])
    turns_seen = [abs(g["release_turns_per_T0"]) for g in gates] or [0.0]
    cells_seen = [g["cells_per_tube_width"] for g in gates] or [0.0]

    if n_double > 0:
        verdict_cls = "ok"
        verdict_title = f"DOUBLE-LOOP CANDIDATE IN {n_double} RUN{'S' if n_double != 1 else ''}"
        verdict_body = (
            f"The windowed detector classified {n_double} nonlinear run(s) as <code>double_loop</code>. "
            f"Check mesh convergence, the fluxes and the longer follow-up before treating this as a result."
        )
    else:
        verdict_cls = "warn"
        verdict_title = f"NO DOUBLE LOOP IN THE {len(non_ctrl)} NONLINEAR CASES TESTED"
        verdict_body = (
            f"No run became a double loop, in any time window. {n_disp} dispersed, {n_one} held a one-turn ring and {n_other} "
            f"kept a core together for part of the run without closing as a loop. <strong>This is not a general result about a dipole aether.</strong> "
            f"{n_valid} of the {len(gates)} supplied loops passed the plan’s entry conditions: they circulated "
            f"{min(turns_seen):.2f}–{max(turns_seen):.2f} times per period at release, not 2, and their tubes were "
            f"{min(cells_seen):.1f}–{max(cells_seen):.1f} cells wide, not 6. The plan medium (s = 1) was effectively linear at "
            f"these amplitudes. Only fast dipoles (ω₀ = 10π) were tried, and renewal used random clocks. "
            f"<a href=\"phase2b_report.html\">Phase 2b</a> repairs the test and looks for trapped states directly."
        )

    # --- Charts ---
    def ts_prop(rid: str) -> list[tuple[float, float]]:
        r = by_id.get(rid)
        if not r:
            return []
        return [(row["t"], max(row["U_prop"], 0.0)) for row in r["time_series"]]

    def ts_dark(rid: str) -> list[tuple[float, float]]:
        r = by_id.get(rid)
        if not r:
            return []
        return [(row["t"], row["U_dark"]) for row in r["time_series"]]

    def ts_int_eb(rid: str) -> list[tuple[float, float]]:
        r = by_id.get(rid)
        if not r:
            return []
        return [(row["t"], abs(row["int_EdotB"])) for row in r["time_series"]]

    chart_test_b = _svg_lines_chart(
        [
            ("Vacuum (k=+1)", "var(--muted)", ts_prop("B_torus_k1_vac"), "5 4"),
            ("Dipole linear (ζ=0)", "var(--blue)", ts_prop("B_torus_k1_lin_s05"), "3 3"),
            ("Dipole NL none (ζ=0.5)", "var(--green)", ts_prop("B_torus_k1_nl_s05_none"), "6 3"),
            ("Dipole NL em_induced (ζ=0.5)", "var(--green)", ts_prop("B_torus_k1_nl_s05_em"), ""),
            ("Dipole strong em_induced (ζ=0.85)", "var(--rust)", ts_prop("B_torus_k1_strong_s05_em"), ""),
            ("Plan medium NL (s=1.0)", "#7a53a6", ts_prop("B_torus_k1_nl_plan_s1"), "2 3"),
        ],
        "Test B (k=+1): Propagating interior energy U_prop(t) / U₀",
        "U_prop / U₀",
        y_max_override=1.05,
    )

    chart_rules = _svg_lines_chart(
        [
            ("em_induced · U_prop", "var(--green)", ts_prop("B_torus_k1_nl_s05_em"), ""),
            ("em_induced · u_dark", "var(--green)", ts_dark("B_torus_k1_nl_s05_em"), "4 3"),
            ("R2 conserve · U_prop", "var(--rust)", ts_prop("B_torus_k1_nl_s05_r2"), ""),
            ("R2 conserve · u_dark", "var(--rust)", ts_dark("B_torus_k1_nl_s05_r2"), "4 3"),
        ],
        "Renewal rule comparison on Test B (s=0.5, ζ=0.5): U_prop vs u_dark",
        "fraction of U₀",
        y_max_override=1.05,
    )

    chart_a2 = _svg_lines_chart(
        [
            ("Same-helicity vacuum", "var(--muted)", ts_int_eb("A2_coll_same_vac"), "5 4"),
            ("Opposite-helicity vacuum", "var(--blue)", ts_int_eb("A2_coll_opp_vac"), "2 3"),
            ("Same-helicity dipole (ζ=0.5)", "var(--green)", ts_int_eb("A2_coll_same_nl_s05"), ""),
            ("Same-helicity strong (ζ=0.85)", "var(--rust)", ts_int_eb("A2_coll_same_strong_s05"), ""),
        ],
        "Test A2 head-on photon collision: coherent |∫ E·B dV| vs time",
        "|∫ E·B dV|",
        percent=False,
    )

    chart_conv = _svg_lines_chart(
        [
            ("N = 36 (h = 0.067 λ₀)", "var(--muted)", ts_prop("Conv_B_k1_n36"), "5 4"),
            ("N = 48 (h = 0.050 λ₀)", "var(--blue)", ts_prop("B_torus_k1_nl_s05_em"), ""),
            ("N = 60 (h = 0.040 λ₀)", "var(--green)", ts_prop("Conv_B_k1_n60"), "3 2"),
            ("3D B17 pivot (N = 48)", "var(--rust)", ts_prop("C_b17_pivot_open"), "6 3"),
        ],
        "Mesh convergence (Test B k=+1) & 3D linear B17 dispersal",
        "U_prop / U₀",
        y_max_override=1.05,
    )

    # --- Tables ---
    def cls_badge(c: str) -> str:
        if c == "double_loop":
            return '<span class="badge ok">DOUBLE_LOOP</span>'
        tone = "muted" if c == "dispersed" else "warn"
        return f'<span class="badge {tone}">{html.escape(c.upper())}</span>'

    master_rows = []
    for r in results:
        det = r["detector"]
        u_prop_end = r["U_prop_ratio"]
        n_phi = det.get("N_phi_flux", 0.0)
        d_full = det.get("D_full")
        ce_full = det.get("CE_full")
        d_str = "—" if d_full is None or d_full != d_full else f"{d_full:.3f}"
        ce_str = "—" if ce_full is None or ce_full != ce_full else f"{ce_full:+.2f}"  # (x != x only for NaN)
        master_rows.append(
            f"<tr><td><code>{html.escape(r['id'])}</code></td>"
            f"<td>{html.escape(r['label'])}</td>"
            f"<td>{cls_badge(cls_of(r))}</td><td>{html.escape(str(det['classification']))}</td>"
            f"<td>{pct(r['U_interior_ratio'])}</td>"
            f"<td>{pct(u_prop_end)}</td>"
            f"<td>{pct(r['U_dark_ratio'])}</td>"
            f"<td>{r['r_rms_end']:.3f}</td>"
            f"<td>{n_phi:+.2f}</td>"
            f"<td>{d_str} / {ce_str}</td>"
            f"<td>{r['delta_U']:.1e}</td>"
            f"<td>{r['divD_rel_end']:.1e}</td></tr>"
        )

    # Gauss sphere & cylindrical m-mode diagnostics for flagship runs
    diag_ids = [
        "B0_ranada_vac", "B1_ranada_nl_em", "A2_curl_nl_dip_s05", "A5_curl_sym_flip",
        "A2_coll_same_nl_s05", "B_torus_k1_vac", "B_torus_k1_nl_s05_em",
        "B_torus_k1_strong_s05_em", "B_torus_k1_nl_plan_s1", "B_torus_k0_nl_s05_em",
        "B_torus_k2_nl_s05_em", "C_b17_pivot_open",
    ]
    diag_rows = []
    for rid in diag_ids:
        r = by_id.get(rid)
        if not r:
            continue
        gf = r["gauss_fluxes"]
        g_mid = gf[1] if len(gf) > 1 else (gf[0] if gf else {"radius": 0, "Q_E_s": 0, "Phi_P": 0, "Q_free_check": 0})
        ms = r["m_spectrum"]
        top_m = sorted(ms.items(), key=lambda kv: kv[1], reverse=True)[:3]
        m_txt = ", ".join(f"{k}: {100*v:.0f}%" for k, v in top_m)
        sm = r["seed_meta"]
        lk_txt = f"Lk={sm['ribbon_Lk']:+.1f}, Tw={sm['ribbon_Tw']:+.2f}, Wr={sm['ribbon_Wr']:+.2f}" if sm.get("ribbon_Lk") is not None else "—"
        diag_rows.append(
            f"<tr><td><code>{html.escape(rid)}</code></td>"
            f"<td>{lk_txt}</td>"
            f"<td>{g_mid['Q_E_s']:+.2e}</td>"
            f"<td>{g_mid['Phi_P']:+.2e}</td>"
            f"<td>{g_mid['Q_free_check']:+.2e}</td>"
            f"<td>{r['time_series'][-1]['Jz_mink']:+.2e}</td>"
            f"<td>{html.escape(m_txt)}</td></tr>"
        )

    # Symmetry & convergence table
    sym_conv_rows = []
    for rid in ["A2_curl_nl_dip_s05", "A4_curl_sym_mirror", "A5_curl_sym_flip", "Conv_B_k1_n36", "B_torus_k1_nl_s05_em", "Conv_B_k1_n60"]:
        r = by_id.get(rid)
        if not r:
            continue
        u_prop = r["U_prop_ratio"]
        gf0 = r["gauss_fluxes"][0] if r["gauss_fluxes"] else {"Q_E_s": 0.0}
        sym_conv_rows.append(
            f"<tr><td><code>{html.escape(rid)}</code></td>"
            f"<td>N={r['config']['n']} (h={r['h']:.3f})</td>"
            f"<td>{pct(r['U_interior_ratio'])}</td>"
            f"<td>{pct(u_prop)}</td>"
            f"<td>{pct(r['U_dark_ratio'])}</td>"
            f"<td>{r['r_rms_end']:.4f}</td>"
            f"<td>{gf0['Q_E_s']:+.2e}</td>"
            f"<td>{r['elapsed_s']:.1f}s</td></tr>"
        )

    # The mirror control is exact in a linear medium, but nonlinear renewal amplifies rounding: nudging the seed
    # amplitude by 1e-14 moves the end energy by about 1e-4 of U0. Say how closely A4 and A5 match A2.
    r_a2, r_a4, r_a5 = by_id.get("A2_curl_nl_dip_s05"), by_id.get("A4_curl_sym_mirror"), by_id.get("A5_curl_sym_flip")
    sym_note = ""
    if r_a2 and r_a4 and r_a5:
        d4 = abs(r_a4["U_prop_ratio"] - r_a2["U_prop_ratio"])
        d5 = abs(r_a5["U_prop_ratio"] - r_a2["U_prop_ratio"])
        sym_note = (
            f"The field-reversal control (A5) matches A2 {'exactly' if d5 == 0.0 else f'to {100 * d5:.2g} points'}. "
            f"The mirror control (A4) matches it to {100 * d4:.2g} points of U<sub>prop</sub>/U₀. The mirror is exact "
            "for the fields and the renewal clocks, and a linear medium with renewal reproduces it to rounding. "
            "In this nonlinear medium, though, the handover amplifies rounding: changing the seed amplitude by one "
            "part in 10<sup>14</sup> moves the end energy by about 10<sup>−4</sup> of U₀. So the A4 difference "
            "measures that sensitivity, not a broken symmetry."
        )

    # Dynamic numbers for Section 6 interpretation bullets
    r_em = by_id.get("B_torus_k1_nl_s05_em", {})
    r_r2 = by_id.get("B_torus_k1_nl_s05_r2", {})
    r_str = by_id.get("B_torus_k1_strong_s05_em", {})
    r_pl = by_id.get("B_torus_k1_nl_plan_s1", {})
    r_b17 = by_id.get("C_b17_pivot_open", {})
    r_a2s = by_id.get("A2_coll_same_vac", {})
    r_a2o = by_id.get("A2_coll_opp_vac", {})
    r_ext = next((r for r in results if r["group"] == "Follow-up"), None)
    em_prop = r_em.get("U_prop_ratio", 0.0)
    r2_prop = r_r2.get("U_prop_ratio", 0.0)
    str_prop = r_str.get("U_prop_ratio", 0.0)
    pl_prop = r_pl.get("U_prop_ratio", 0.0)
    ext_bullet = (
        f"<li><strong>Automatic 5.0 T₀ + 1% kick follow-up (<code>{html.escape(r_ext['id'])}</code>):</strong> "
        f"Extended run finished as <code>{html.escape(cls_of(r_ext))}</code> with "
        f"<code>U<sub>int</sub>/U₀ = {pct(r_ext['U_interior_ratio'])}</code>, "
        f"<code>U<sub>prop</sub>/U₀ = {pct(r_ext['U_prop_ratio'])}</code>, "
        f"<code>u<sub>dark</sub>/U₀ = {pct(r_ext['U_dark_ratio'])}</code>.</li>"
        if r_ext is not None
        else ""
    )

    r_lin = by_id.get("B_torus_k1_lin_s05", {})
    r_ring = by_id.get("B_ring_1turn_ctrl", {})
    lin_prop = r_lin.get("U_prop_ratio", 0.0)
    ring_prop = r_ring.get("U_prop_ratio", 0.0)
    def compare(x: float) -> str:
        return "more than" if x > em_prop + 0.005 else ("less than" if x < em_prop - 0.005 else "about the same as")

    src_id = r_ext["id"].removeprefix("Ext_").removesuffix("_5T0_kick") if r_ext is not None else None
    src = by_id.get(src_id, {}) if src_id else {}
    ext_src_txt = (
        f" Extending the run with the most propagating energy (<code>{html.escape(src_id)}</code>, <code>{pct(src.get('U_prop_ratio', 0.0))}</code> at "
        f"<code>2.5 T₀</code>) to <code>5.0 T₀</code> ends with <code>{pct(r_ext['U_prop_ratio'])}</code>."
        if r_ext is not None else ""
    )
    w_em = r_em.get("W_renew_pos_ratio", 0.0) + r_em.get("W_renew_neg_ratio", 0.0)
    w_r2 = r_r2.get("W_renew_pos_ratio", 0.0) + r_r2.get("W_renew_neg_ratio", 0.0)
    max_divD_maxwell = max((r["divD_rel_end"] for r in results if not r["config"].get("b17_pivot", False)), default=0.0)

    # Interactive midplane dataset (only cases with recorded midplanes)
    player_cases = []
    for r in results:
        if "midplane_xy" in r:
            player_cases.append({
                "id": r["id"],
                "label": r["label"],
                "defaultPlane": "xz" if r["group"] == "Test A2" else "xy",
                "times": [row["t"] for row in r["time_series"]],
                "u_int": [round(row["U_interior"], 4) for row in r["time_series"]],
                "u_dark": [round(row["U_dark"], 4) for row in r["time_series"]],
                "int_eb": [round(row["int_EdotB"], 4) for row in r["time_series"]],
                "xy": r["midplane_xy"],
                "xz": r["midplane_xz"],
            })
    player_json = json.dumps(player_cases, separators=(",", ":"))

    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Phase 2 3D Simulation Report · Williamson–Fleming Aether Model</title>
<style>
:root {{
  color-scheme:light; --paper:#fbfcfa; --ink:#14252e; --body:#243740; --muted:#50626a;
  --rule:#cfdad6; --green:#17684f; --wash:#eff5f2; --soft:#dcefe7; --blue:#186895; --rust:#ac461e;
  --warn-bg:#fdf4e7; --warn-bd:#c87a19; --warn-ink:#8a4f08; --no-bg:#fbf0ec;
  --ui:"Segoe UI",system-ui,sans-serif; --serif:Georgia,"Times New Roman",serif; --mono:Consolas,monospace;
}}
:root[data-theme="dark"] {{
  color-scheme:dark; --paper:#101d24; --ink:#eef6f3; --body:#d7e4e5; --muted:#adc2c5;
  --rule:#395058; --green:#7edbb6; --wash:#182c34; --soft:#193b34; --blue:#84cefb; --rust:#ffac79;
  --warn-bg:#2f2516; --warn-bd:#e6a34a; --warn-ink:#e6a34a; --no-bg:#2e1c18;
}}
@media (prefers-color-scheme:dark) {{
  :root:not([data-theme="light"]) {{
    color-scheme:dark; --paper:#101d24; --ink:#eef6f3; --body:#d7e4e5; --muted:#adc2c5;
    --rule:#395058; --green:#7edbb6; --wash:#182c34; --soft:#193b34; --blue:#84cefb; --rust:#ffac79;
    --warn-bg:#2f2516; --warn-bd:#e6a34a; --warn-ink:#e6a34a; --no-bg:#2e1c18;
  }}
}}
* {{box-sizing:border-box}}
html {{background:var(--paper);color:var(--body);font:16px/1.6 var(--ui)}}
body {{margin:0;padding:1.5rem 0 4rem}}
.wrap {{width:min(1160px,94%);margin-inline:auto;display:grid;gap:1.8rem}}
.wrap > * {{min-width:0}}
header.top {{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-start;gap:1rem}}
h1,h2,h3 {{color:var(--ink);font-family:var(--serif);font-weight:400;margin:0}}
h1 {{font-size:clamp(1.85rem,3.6vw,2.65rem);line-height:1.12;margin-top:.2rem}}
h2 {{font-size:1.45rem;border-top:1px solid var(--rule);padding-top:1.3rem;margin-bottom:.6rem}}
p {{margin:.4rem 0 .8rem}}
.meta {{font:600 .78rem/1.4 var(--mono);color:var(--green);letter-spacing:.06em;text-transform:uppercase}}
button,select {{font:inherit;color:var(--ink);background:var(--wash);border:1px solid var(--rule);border-radius:6px;padding:.35rem .7rem;cursor:pointer}}
button:hover,select:hover {{border-color:var(--green)}}
button[aria-pressed="true"] {{background:var(--soft);border-color:var(--green);font-weight:600}}
.verdict {{padding:1.05rem 1.3rem;border-radius:8px;border:1px solid var(--rule);background:var(--wash)}}
.verdict.ok {{border-color:var(--green);background:var(--soft)}}
.verdict.warn {{border-color:var(--warn-bd);background:var(--warn-bg)}}
.verdict.no {{border-color:var(--rust);background:var(--no-bg)}}
.kpis {{display:grid;grid-template-columns:repeat(auto-fit,minmax(175px,1fr));gap:.8rem}}
.kpi {{background:var(--wash);border:1px solid var(--rule);border-radius:8px;padding:.75rem .95rem}}
.kpi .v {{font:600 1.4rem/1.2 var(--mono);color:var(--ink)}}
.kpi .l {{font-size:.82rem;color:var(--muted)}}
.player {{display:grid;grid-template-columns:minmax(260px,360px) minmax(0,1fr);gap:1.25rem;align-items:start;background:var(--wash);border:1px solid var(--rule);border-radius:10px;padding:1.1rem}}
.player > * {{min-width:0}}
@media (max-width:780px) {{.player {{grid-template-columns:minmax(0,1fr)}}}}
.canvas-box {{display:grid;gap:.5rem;justify-items:center}}
canvas#sliceCanvas {{width:100%;max-width:340px;aspect-ratio:1/1;border-radius:6px;border:1px solid var(--rule);image-rendering:pixelated;background:#0a151b}}
.p-controls {{display:grid;gap:.75rem;min-width:0}}
.row-ctrl {{display:flex;flex-wrap:wrap;gap:.5rem;align-items:center;min-width:0}}
.row-ctrl select {{width:100%;max-width:100%;min-width:0;flex:1 1 200px}}
.scrubber {{display:flex;align-items:center;gap:.65rem}}
.scrubber input[type=range] {{flex:1}}
.readout {{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:.5rem}}
.readout div {{background:var(--paper);border:1px solid var(--rule);border-radius:6px;padding:.45rem .65rem;font:500 .84rem/1.35 var(--mono)}}
.readout span {{display:block;font-size:.72rem;color:var(--muted);font-family:var(--ui)}}
.charts {{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr));gap:1rem}}
.chart {{border:1px solid var(--rule);border-radius:8px;padding:.75rem;background:var(--wash)}}
.chart svg {{width:100%;height:auto;display:block}}
.ax {{font:11px var(--mono);fill:var(--muted)}}
.ct {{font:600 12.5px var(--ui);fill:var(--ink)}}
.legend {{display:flex;flex-wrap:wrap;gap:.4rem 1.1rem;font-size:.8rem;color:var(--muted);margin-top:.35rem}}
.sw {{display:inline-block;width:16px;height:0;vertical-align:middle;margin-right:.35rem}}
.tscroll {{overflow-x:auto;border:1px solid var(--rule);border-radius:8px}}
table {{width:100%;border-collapse:collapse;font-size:.84rem;font-variant-numeric:tabular-nums}}
th,td {{padding:.5rem .6rem;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top;white-space:nowrap}}
td:nth-child(2) {{white-space:normal;min-width:210px}}
thead th {{background:var(--wash);color:var(--ink);font-weight:600}}
.badge {{display:inline-block;font:600 .72rem var(--mono);padding:.14rem .42rem;border-radius:4px}}
.badge.ok {{background:var(--soft);color:var(--green)}}
.badge.warn {{background:var(--warn-bg);color:var(--warn-ink)}}
.badge.muted {{background:var(--wash);color:var(--muted)}}
code {{font:.87em var(--mono)}}
.note {{font-size:.9rem;color:var(--muted)}}
</style>
</head>
<body>
<main class="wrap">
  <header class="top">
    <div>
      <div class="meta">Phase 2 · 3D Investigation · {html.escape(data['generated_utc'])} · {len(results)} runs · runtime {data['elapsed_seconds']}s</div>
      <h1>Williamson–Fleming Phase 2 3D Simulation Report</h1>
      <p>Full 3D Yee–Lorentz + collocated Yee-edge dipole renewal + linear 2015 <code>B17</code> comparison, testing whether Ray Fleming’s local zero-point dipole medium can form (Tests A &amp; A2) or sustain (Test B) Williamson &amp; van der Mark’s toroidal double-loop energy flow.</p>
    </div>
    <button id="themeBtn" type="button" aria-label="Toggle colour theme">Theme</button>
  </header>

  <section class="verdict {verdict_cls}" aria-label="Scientific verdict">
    <strong>{verdict_title}</strong>
    <p>{verdict_body}</p>
  </section>

  <section class="kpis" aria-label="Key metrics">
    <div class="kpi"><div class="v">{len(results)}</div><div class="l">3D simulations completed</div></div>
    <div class="kpi"><div class="v">{n_double}</div><div class="l">Blind double_loop hits</div></div>
    <div class="kpi"><div class="v">{pct(max_prop_end)}</div><div class="l">Max U<sub>prop</sub>/U₀ at 2.5 T₀</div></div>
    <div class="kpi"><div class="v">{max(r['delta_U'] for r in results):.1e}</div><div class="l">Worst energy residual δ<sub>U</sub></div></div>
    <div class="kpi"><div class="v">{max_divD_maxwell:.1e}</div><div class="l">Worst Maxwell ‖∇·D‖/‖D‖</div></div>
  </section>

  <section>
    <h2>1. Interactive 3D midplane energy-density playback</h2>
    <p class="note">Watch the interior energy density <code>u(x, y, 0)</code> (torus midplane) or <code>u(x, 0, z)</code> (collision axis) evolve from <code>t = 0</code> to <code>2.5 T₀</code> inside the open matched absorber (outer border masked). Use logarithmic contrast to inspect faint trailing radiation.</p>
    <div class="player">
      <div class="canvas-box">
        <canvas id="sliceCanvas" width="324" height="324" aria-label="Midplane energy density slice"></canvas>
        <div class="note" id="axisLabel">Plane: xy (z = 0), interior [−0.75, +0.75]² λ₀</div>
      </div>
      <div class="p-controls">
        <div class="row-ctrl">
          <label for="caseSel">Run:</label>
          <select id="caseSel"></select>
        </div>
        <div class="row-ctrl">
          <button id="playBtn" type="button">Pause</button>
          <button id="prevBtn" type="button" aria-label="Previous frame">◀</button>
          <button id="nextBtn" type="button" aria-label="Next frame">▶</button>
          <button id="planeXy" type="button" aria-pressed="true">xy plane</button>
          <button id="planeXz" type="button" aria-pressed="false">xz plane</button>
          <button id="logBtn" type="button" aria-pressed="true">Log scale</button>
        </div>
        <div class="scrubber">
          <label for="frameRange">Frame</label>
          <input id="frameRange" type="range" min="0" max="25" value="0">
          <span id="frameLabel" style="font:600 .82rem var(--mono)">0 / 25</span>
        </div>
        <div class="readout">
          <div><span>Time</span><strong id="rdT">0.00 T₀</strong></div>
          <div><span>U<sub>int</sub> / U₀</span><strong id="rdUint">100.0%</strong></div>
          <div><span>Dark u<sub>dark</sub> / U₀</span><strong id="rdDark">0.0%</strong></div>
          <div><span>∫ E·B dV</span><strong id="rdEB">0.000</strong></div>
        </div>
      </div>
    </div>
  </section>

  <section>
    <h2>2. Energy retention, renewal rules, head-on collision &amp; convergence</h2>
    <div class="charts">
      <div class="chart">{chart_test_b}</div>
      <div class="chart">{chart_rules}</div>
      <div class="chart">{chart_a2}</div>
      <div class="chart">{chart_conv}</div>
    </div>
  </section>

  <section>
    <h2>3. Master 3D experiment matrix (Section 6 + S10 detector, scored over sliding windows)</h2>
    <div class="tscroll" tabindex="0" role="region" aria-label="Experiment matrix">
      <table>
        <thead>
          <tr><th>ID</th><th>Experiment</th><th>Verdict, any window</th><th>From t = 0 only</th><th>U<sub>int</sub>/U₀</th><th>U<sub>prop</sub>/U₀</th><th>u<sub>dark</sub>/U₀</th><th>r<sub>rms</sub></th><th>N<sub>φ</sub><sup>flux</sup></th><th>D<sub>full</sub> / C<sub>E</sub></th><th>δ<sub>U</sub></th><th>‖∇·D‖</th></tr>
        </thead>
        <tbody>{''.join(master_rows)}</tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>4. Ribbon invariants, Gauss-sphere signed flux (r = 0.45 λ₀) &amp; cylindrical m-modes</h2>
    <p class="note">Per Decision 4 &amp; R4/S11, charge sign and angular momentum are measured without pass marks. Neutral cycling equations enforce <code>Q<sub>E</sub><sup>(s)</sup> + Φ<sub>P</sub> ≈ 0</code> on every closed surface.</p>
    <div class="tscroll" tabindex="0" role="region" aria-label="Field diagnostics">
      <table>
        <thead>
          <tr><th>ID</th><th>Ribbon (Lk, Tw, Wr)</th><th>Q<sub>E</sub><sup>(s)</sup>(0.45)</th><th>Φ<sub>P</sub>(0.45)</th><th>Q<sub>free</sub> check</th><th>J<sub>z</sub><sup>Mink</sup>(end)</th><th>Top cylindrical m-modes</th></tr>
        </thead>
        <tbody>{''.join(diag_rows)}</tbody>
      </table>
    </div>
  </section>

  <section>
    <h2>5. Symmetry controls &amp; mesh convergence (N = 36, 48, 60)</h2>
    <div class="tscroll" tabindex="0" role="region" aria-label="Symmetry and convergence">
      <table>
        <thead>
          <tr><th>ID</th><th>Grid</th><th>U<sub>int</sub>/U₀</th><th>U<sub>prop</sub>/U₀</th><th>u<sub>dark</sub>/U₀</th><th>r<sub>rms</sub></th><th>Q<sub>E</sub><sup>(s)</sup>(0.25)</th><th>Wall time</th></tr>
        </thead>
        <tbody>{''.join(sym_conv_rows)}</tbody>
      </table>
    </div>
    <p>{sym_note}</p>
  </section>

  <section>
    <h2>6. Interpretation &amp; next-stage physics (Section 9)</h2>
    <ul>
      <li><strong>Windowed detector outcome across all nonlinear 3D runs:</strong> <code>double_loop = {n_double}</code>, <code>one_turn_ring = {n_one}</code>, <code>dispersed = {n_disp}</code>, other = {n_other} (out of {len(non_ctrl)}). The first version of this report scored every run only against the instant of release. That score cannot recognise a loop that forms later, so its count of zero for Tests A and A2 carried no information. At <code>t = 2.5 T₀</code>, the flagship Test B dipole run (<code>s = 0.5, ζ = 0.5, em_induced</code>) retains <code>U<sub>prop</sub>/U₀ = {pct(em_prop)}</code> (strong <code>ζ = 0.85, A = 3.0</code>: <code>{pct(str_prop)}</code>; plan medium <code>s = 1.0</code>: <code>{pct(pl_prop)}</code>).</li>
      <li><strong>Why finite energy remains at 2.5 T₀ in s = 0.5 runs (slow light):</strong> The <em>linear</em> dipole control (<code>B_torus_k1_lin_s05</code>, <code>ζ = 0</code>) retains <code>{pct(lin_prop)}</code>, {compare(lin_prop)} the nonlinear double loop (<code>{pct(em_prop)}</code>), and the 1-turn ring negative control retains <code>{pct(ring_prop)}</code>, {compare(ring_prop)} it. So the controls keep a large share too: high-wavenumber components of the compact torus sit near the dipole resonance <code>ω₀ = 10π</code>, where light slows.{ext_src_txt}</li>
      {ext_bullet}
      <li><strong>Test A2 head-on circular-photon collision (<code>B16 §7</code> / <code>B17 Fig. 2</code>):</strong> Same-helicity packets generate coherent volume-integrated <code>|∫ E·B dV|<sub>peak</sub> = {r_a2s.get('peak_abs_int_EdotB', 0.0):.3e}</code> versus <code>{r_a2o.get('peak_abs_int_EdotB', 0.0):.3e}</code> for opposite-helicity packets, confirming the helical <code>E ∥ B</code> collision channel before assessing whether nonlinear dipole softening traps the overlap.</li>
      <li><strong>Renewal rule contrast in 3D:</strong> On Test B (<code>s = 0.5, ζ = 0.5</code>), <code>em_induced</code> ends with <code>u<sub>dark</sub>/U₀ = {pct(r_em.get('U_dark_ratio', 0.0))}</code> (<code>U<sub>prop</sub> = {pct(em_prop)}</code>), whereas regularised <code>R2</code> ends with <code>u<sub>dark</sub>/U₀ = {pct(r_r2.get('U_dark_ratio', 0.0))}</code> (<code>U<sub>prop</sub> = {pct(r2_prop)}</code>), directly quantifying 3D dark-mode trapping versus propagating wave retention. <em>Caveat:</em> both rules balance each handover against the renewing edge’s own potential. In this nonlinear medium the solver’s potential also couples neighbouring edges, so the handovers are not exactly energy-conserving: their measured net work was <code>{100 * w_em:+.2f}%</code> (em_induced) and <code>{100 * w_r2:+.2f}%</code> (R2) of the release energy. Phases 2b and 2d correct each handover so that energy is conserved exactly.</li>
      <li><strong>2015 Williamson linear comparison (<code>B17</code>):</strong> The linear reduced equations <code>D₄(F₆ + Π) = 0</code> radiate both the scalar pivot <code>Π</code> and transverse fields away in the open absorber (<code>U<sub>int</sub>/U₀ = {pct(r_b17.get('U_interior_ratio', 0.0))}</code>, <code>U<sub>Π</sub>/U₀ = {pct(r_b17.get('U_pi_end_ratio', 0.0))}</code>), matching Williamson’s own statement (<code>B17</code> pp. 8–9) that non-linear coupling is required for confinement.</li>
      <li><strong>What comes next:</strong> <a href="phase2b_report.html">Phase 2b</a> comes first, because it stays within the local dipole medium. The two further extensions documented in the plan are (i) a <strong>conservative rigid-rotor dipole law (S4)</strong> testing whether nonlinear angular-momentum exchange between rotating dipoles creates an effective magnetic pinch, and (ii) a <strong>viscoelastic / elastic restoring stress term (S6)</strong> inspired by Fleming’s and Roth’s elastic-aether analogies, explicitly tagged as an added assumption beyond local dipole induction.</li>
    </ul>
  </section>
</main>
<script>
const CASES = {player_json};
const caseSel = document.getElementById('caseSel');
const canvas = document.getElementById('sliceCanvas');
const ctx = canvas.getContext('2d');
const playBtn = document.getElementById('playBtn');
const prevBtn = document.getElementById('prevBtn');
const nextBtn = document.getElementById('nextBtn');
const planeXy = document.getElementById('planeXy');
const planeXz = document.getElementById('planeXz');
const logBtn = document.getElementById('logBtn');
const frameRange = document.getElementById('frameRange');
const frameLabel = document.getElementById('frameLabel');
const axisLabel = document.getElementById('axisLabel');
const rdT = document.getElementById('rdT');
const rdUint = document.getElementById('rdUint');
const rdDark = document.getElementById('rdDark');
const rdEB = document.getElementById('rdEB');

let curCase = 0, curFrame = 0, curPlane = 'xy', logScale = true, playing = true, timer = null;

CASES.forEach((c, i) => {{
  const opt = document.createElement('option');
  opt.value = i;
  opt.textContent = c.id + ' — ' + c.label;
  caseSel.appendChild(opt);
}});

function colormap(v) {{
  // Perceptually ordered deep-teal -> emerald -> amber -> cream ramp
  const x = Math.max(0, Math.min(1, v));
  if (x < 0.35) {{
    const t = x / 0.35;
    return [Math.round(10 + 14*t), Math.round(24 + 78*t), Math.round(34 + 66*t)];
  }} else if (x < 0.72) {{
    const t = (x - 0.35) / 0.37;
    return [Math.round(24 + 195*t), Math.round(102 + 86*t), Math.round(100 - 38*t)];
  }}
  const t = (x - 0.72) / 0.28;
  return [Math.round(219 + 34*t), Math.round(188 + 60*t), Math.round(62 + 170*t)];
}}

function draw() {{
  const c = CASES[curCase];
  const frames = c[curPlane];
  if (!frames || !frames.length) return;
  const nf = frames.length;
  curFrame = ((curFrame % nf) + nf) % nf;
  frameRange.max = nf - 1;
  frameRange.value = curFrame;
  frameLabel.textContent = curFrame + ' / ' + (nf - 1);
  axisLabel.textContent = curPlane === 'xy'
    ? 'Plane: xy (z = 0), domain [−1.2, +1.2]² λ₀ (absorber masked)'
    : 'Plane: xz (y = 0, collision axis z vertical), domain [−1.2, +1.2]² λ₀';

  // Peak reference from frame 0 of this run for honest visual comparison of dispersal!
  let peak0 = 1e-9;
  const f0 = frames[0];
  for (let i = 0; i < f0.length; i++) for (let j = 0; j < f0[i].length; j++) if (f0[i][j] > peak0) peak0 = f0[i][j];

  const grid = frames[curFrame];
  const N = grid.length;
  const img = ctx.createImageData(N, N);
  for (let ix = 0; ix < N; ix++) {{
    for (let iy = 0; iy < N; iy++) {{
      const val = Math.max(0, grid[ix][iy]) / peak0;
      const norm = logScale ? Math.log10(1 + 99 * val) / 2.0 : Math.min(1, val);
      const [r, g, b] = colormap(norm);
      // Display iy vertically upward
      const py = N - 1 - iy;
      const p = (py * N + ix) * 4;
      img.data[p] = r; img.data[p+1] = g; img.data[p+2] = b; img.data[p+3] = 255;
    }}
  }}
  const off = document.createElement('canvas');
  off.width = N; off.height = N;
  off.getContext('2d').putImageData(img, 0, 0);
  ctx.imageSmoothingEnabled = false;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.drawImage(off, 0, 0, canvas.width, canvas.height);

  rdT.textContent = (c.times[curFrame] ?? 0).toFixed(2) + ' T₀';
  rdUint.textContent = ((c.u_int[curFrame] ?? 0) * 100).toFixed(1) + '%';
  rdDark.textContent = ((c.u_dark[curFrame] ?? 0) * 100).toFixed(1) + '%';
  rdEB.textContent = (c.int_eb[curFrame] ?? 0).toFixed(3);
}}

function selectCase(i) {{
  curCase = i;
  curFrame = 0;
  curPlane = CASES[i].defaultPlane || 'xy';
  planeXy.setAttribute('aria-pressed', String(curPlane === 'xy'));
  planeXz.setAttribute('aria-pressed', String(curPlane === 'xz'));
  draw();
}}

caseSel.addEventListener('change', () => selectCase(Number(caseSel.value)));
frameRange.addEventListener('input', () => {{ curFrame = Number(frameRange.value); draw(); }});
prevBtn.addEventListener('click', () => {{ playing = false; playBtn.textContent = 'Play'; curFrame--; draw(); }});
nextBtn.addEventListener('click', () => {{ playing = false; playBtn.textContent = 'Play'; curFrame++; draw(); }});
playBtn.addEventListener('click', () => {{ playing = !playing; playBtn.textContent = playing ? 'Pause' : 'Play'; }});
planeXy.addEventListener('click', () => {{ curPlane = 'xy'; planeXy.setAttribute('aria-pressed', 'true'); planeXz.setAttribute('aria-pressed', 'false'); draw(); }});
planeXz.addEventListener('click', () => {{ curPlane = 'xz'; planeXy.setAttribute('aria-pressed', 'false'); planeXz.setAttribute('aria-pressed', 'true'); draw(); }});
logBtn.addEventListener('click', () => {{ logScale = !logScale; logBtn.setAttribute('aria-pressed', String(logScale)); draw(); }});

selectCase(0);
timer = setInterval(() => {{ if (playing) {{ curFrame++; draw(); }} }}, 260);

const themeBtn = document.getElementById('themeBtn');
themeBtn.addEventListener('click', () => {{
  const root = document.documentElement;
  const dark = getComputedStyle(root).colorScheme === 'dark';
  root.dataset.theme = dark ? 'light' : 'dark';
}});
</script>
</body>
</html>
"""


def run_phase2_suite(workers: int = 2, threads: int = 4) -> dict[str, object]:
    """Execute the full Phase 2 3D matrix and optional automatic follow-up."""
    t0 = time.perf_counter()
    cases = build_experiment_cases()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ckpt_path = OUT_DIR / "phase2_checkpoint.json"

    # Build worker tasks
    tasks = [
        (c["id"], c["group"], c["label"], bool(c["record_midplane"]), c["cfg"], threads)
        for c in cases
    ]
    order = {c["id"]: idx for idx, c in enumerate(cases)}
    results_map: dict[str, dict[str, object]] = {}

    if workers <= 1:
        for task in tasks:
            res = _run_one_worker(task)
            results_map[res["id"]] = res
            u_prop = res["U_prop_ratio"]
            print(
                f"  [{len(results_map):2d}/{len(tasks)}] {res['id']:26s} "
                f"{res['detector_scan']['classification']:15s}  Uint={100*res['U_interior_ratio']:5.1f}%  "
                f"Uprop={100*u_prop:5.1f}%  dark={100*res['U_dark_ratio']:4.1f}%  "
                f"dU={res['delta_U']:.1e}  ({res['elapsed_s']:.1f}s)",
                flush=True,
            )
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            fut_map = {ex.submit(_run_one_worker, task): task[0] for task in tasks}
            for fut in as_completed(fut_map):
                res = fut.result()
                results_map[res["id"]] = res
                u_prop = res["U_prop_ratio"]
                print(
                    f"  [{len(results_map):2d}/{len(tasks)}] {res['id']:26s} "
                    f"{res['detector_scan']['classification']:15s}  Uint={100*res['U_interior_ratio']:5.1f}%  "
                    f"Uprop={100*u_prop:5.1f}%  dark={100*res['U_dark_ratio']:4.1f}%  "
                    f"dU={res['delta_U']:.1e}  ({res['elapsed_s']:.1f}s)",
                    flush=True,
                )
                # Save lightweight progress checkpoint (excluding midplane arrays)
                slim = [{k: v for k, v in r.items() if not k.startswith("midplane_")} for r in results_map.values()]
                ckpt_path.write_text(json.dumps(slim, indent=2), encoding="utf-8")

    ordered_results = [results_map[c["id"]] for c in cases]

    # Automatic follow-up: if any nonlinear run retains >=35% propagating interior energy at t = 2.5 T0,
    # run an extended 5.0-period persistence + 1% local kick verification on the strongest candidate!
    nl_candidates = [
        r for r in ordered_results
        if r["group"] in ("Benchmark", "Test A", "Test A2", "Test B")
        and r["config"].get("zeta", 0.0) > 0.0
        and r["U_prop_ratio"] >= 0.35
    ]
    if nl_candidates:
        best = max(nl_candidates, key=lambda r: r["U_prop_ratio"])
        print(f"\n  Follow-up triggered on {best['id']} (Uprop={100*best['U_prop_ratio']:.1f}%) -> 5.0 T0 + 1% kick...", flush=True)
        cfg_d = dict(best["config"])
        cfg_d["periods"] = 5.0
        cfg_d["n_snapshots"] = 41
        cfg_d["kick_time"] = 2.5
        cfg_d["kick_fraction"] = 0.01
        ext_cfg = Sim3DConfig(**cfg_d)
        ext_res = _run_one_worker((
            f"Ext_{best['id']}_5T0_kick",
            "Follow-up",
            f"Extended 5.0 T₀ + 1% kick follow-up of {best['id']}",
            True,
            ext_cfg,
            threads,
        ))
        ordered_results.append(ext_res)
        u_prop = ext_res["U_prop_ratio"]
        print(
            f"  [EXT] {ext_res['id']:26s} {ext_res['detector_scan']['classification']:15s}  "
            f"Uint={100*ext_res['U_interior_ratio']:5.1f}%  Uprop={100*u_prop:5.1f}%  "
            f"dark={100*ext_res['U_dark_ratio']:4.1f}%  ({ext_res['elapsed_s']:.1f}s)",
            flush=True,
        )

    if ckpt_path.exists():
        ckpt_path.unlink()

    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "elapsed_seconds": round(time.perf_counter() - t0, 1),
        "workers": workers,
        "threads_per_worker": threads,
        "results": ordered_results,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 2 3D Williamson-Fleming experiments")
    default_workers = recommended_workers(cpu_default=max(1, min((os.cpu_count() or 4) - 2, 12)), gpu_workers=3)
    default_threads = 2 if has_gpu_device("float32") else 1
    parser.add_argument("--workers", type=int, default=default_workers, help=f"Parallel worker processes (default: {default_workers})")
    parser.add_argument("--threads", type=int, default=default_threads, help=f"PyTorch CPU threads per worker (default: {default_threads})")
    args = parser.parse_args()

    print(f"Starting Phase 2 3D experiment matrix (workers={args.workers}, threads={args.threads})...", flush=True)
    data = run_phase2_suite(workers=args.workers, threads=args.threads)

    json_path = OUT_DIR / "phase2_results.json"
    html_path = OUT_DIR / "phase2_report.html"
    # Save compact JSON without huge midplane arrays in main JSON (midplanes live in HTML player; keep a separate slim copy)
    json_slim = {
        **{k: v for k, v in data.items() if k != "results"},
        "results": [{k: v for k, v in r.items() if not k.startswith("midplane_")} for r in data["results"]],
    }
    json_path.write_text(json.dumps(json_slim, indent=2), encoding="utf-8")
    html_path.write_text(build_html_report(data), encoding="utf-8")
    print(f"\nWrote {json_path}")
    print(f"Wrote {html_path}")
    print(f"Total elapsed: {data['elapsed_seconds']}s across {len(data['results'])} runs.")


if __name__ == "__main__":
    main()
