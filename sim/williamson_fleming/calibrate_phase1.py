"""Phase 1 calibration runner and JSON/HTML report generator.

Executes the locked Phase 1 verification suite:
  A. Toroidal reference invariants (Lk, Tw, Wr) across k = +1, 0, +2, -1 (S1)
  B. 1D straight-pulse calibration (linear & circular, s = 1, s < 1, exact s = 0,
     controls vs regularised R2 vs pure-field em_induced, nonlinear zeta = 0.5)
     scored against the locked Phase 1 stop-condition gate
  C. Floquet stability spectrum for periodic kappa = 0 resets (S2)
  D. 2D cylindrical (r, z) linear runs (m = 0, 1, 2) + linear 2015 B17 comparison (S8)

Writes reproducible outputs to sim/williamson_fleming/output/:
  - phase1_calibration.json
  - phase1_report.html
"""
from __future__ import annotations

import datetime as dt_mod
from concurrent.futures import ProcessPoolExecutor
import html
import json
import math
import os
from pathlib import Path
import time

from sim.williamson_fleming.geometry import (
    build_torus_curve,
    ribbon_invariants,
    seed_frame_fields,
)
from sim.williamson_fleming.solver_1d import (
    PI,
    Sim1DConfig,
    floquet_spectral_radius,
    run_1d_pulse,
)
from sim.williamson_fleming.solver_2d_cyl import Sim2DCylConfig, run_2d_cylindrical

OUT_DIR = Path(__file__).resolve().parent / "output"


def _run_1d_worker(item: tuple[str, str, Sim1DConfig]) -> dict[str, object]:
    case_id, label, cfg = item
    return {"id": case_id, "label": label, **run_1d_pulse(cfg)}


def _run_2d_worker(item: tuple[str, Sim2DCylConfig]) -> dict[str, object]:
    label, cfg = item
    return {"label": label, **run_2d_cylindrical(cfg)}


def _run_floquet_worker(item: tuple[int, float]) -> dict[str, object]:
    m, s = item
    rho_8 = floquet_spectral_radius(share=s, omega0=8 * PI, groups=m, lifetime=0.5)
    rho_12 = floquet_spectral_radius(share=s, omega0=12 * PI, groups=m, lifetime=0.5)
    return {
        "m": m,
        "s": s,
        "rho_w0_8pi": rho_8,
        "rho_w0_12pi": rho_12,
        "unstable_8pi": rho_8 > 1.001,
        "unstable_12pi": rho_12 > 1.001,
    }


def run_phase1_suite(workers: int | None = None) -> dict[str, object]:
    t0 = time.perf_counter()

    # --- A. Geometry & ribbon invariants (S1) ---
    geom_rows = []
    for beta in (0.20, 0.34, 0.50):
        c = build_torus_curve(beta=beta, wavelength=1.0, sigma=1, eta=1, n=900)
        for k in (1, 0, 2, -1):
            E, _ = seed_frame_fields(c, k=k)
            inv = ribbon_invariants(c, E)
            geom_rows.append({"beta": beta, "k": k, **inv})

    # --- B. 1D straight-pulse calibration (linear & circular, s = 1, s < 1, s = 0) ---
    # Note: R10 showed w0 = 12*pi (w0/w = 6) keeps |v_g/c - 1| <= 4.1% at s -> 0,
    # whereas w0 = 4*pi (plan pilot) has v_g = 0.80 c. We test both so the comparison is explicit.
    cases_1d = [
        # Plan medium (s = 1.0): pilot coupling 0.1 (v_g ~ 0.995c) vs coupling 0.5 (double-counted n=1.12 -> v_g=0.884c, R1/R10)
        ("s1_c01_circ_none", "Plan s=1.0, cpl=0.1, circ, no renewal (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.1, rule="none", polarisation="circular")),
        ("s1_c01_circ_r2", "Plan s=1.0, cpl=0.1, circ, R2 conserve (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.1, rule="r2_conserve", polarisation="circular")),
        ("s1_c01_circ_em", "Plan s=1.0, cpl=0.1, circ, em_induced (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.1, rule="em_induced", polarisation="circular")),
        ("s1_c01_lin_em", "Plan s=1.0, cpl=0.1, lin, em_induced (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.1, rule="em_induced", polarisation="linear")),
        ("s1_c05_lin_none", "Plan s=1.0, cpl=0.5, lin, no renewal (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="none", polarisation="linear")),
        ("s1_c05_circ_none", "Plan s=1.0, cpl=0.5, circ, no renewal (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="none", polarisation="circular")),
        ("s1_c05_circ_k0", "Plan s=1.0, cpl=0.5, circ, κ=0 control (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="kappa", kappa=0.0, polarisation="circular")),
        ("s1_c05_circ_k05", "Plan s=1.0, cpl=0.5, circ, κ=0.5 control (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="kappa", kappa=0.5, polarisation="circular")),
        ("s1_c05_circ_r2", "Plan s=1.0, cpl=0.5, circ, R2 conserve (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="r2_conserve", polarisation="circular")),
        ("s1_c05_lin_r2_pilot", "Plan s=1.0, cpl=0.5, lin, R2 conserve (w0=4π pilot)", Sim1DConfig(share=1.0, omega0=4 * PI, coupling=0.5, rule="r2_conserve", polarisation="linear")),
        ("s1_c05_lin_em", "Plan s=1.0, cpl=0.5, lin, em_induced (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="em_induced", polarisation="linear")),
        ("s1_c05_circ_em", "Plan s=1.0, cpl=0.5, circ, em_induced (w0=12π)", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="em_induced", polarisation="circular")),
        ("s1_c05_circ_em_detuned", "Plan s=1.0, cpl=0.5, circ, em_induced ±20% detuned", Sim1DConfig(share=1.0, omega0=12 * PI, coupling=0.5, rule="em_induced", polarisation="circular", detune_spread=0.20)),
        # Dipole-dominated medium (s < 1, dipoles supply 1 - s of eps0)
        ("s050_circ_none", "Dipole s=0.50, circ, no renewal (w0=12π)", Sim1DConfig(share=0.50, omega0=12 * PI, rule="none", polarisation="circular")),
        ("s050_circ_bare", "Dipole s=0.50, circ, bare p=v=0 shock (S9)", Sim1DConfig(share=0.50, omega0=12 * PI, rule="none", polarisation="circular", dressed_init=False)),
        ("s050_circ_k0", "Dipole s=0.50, circ, κ=0 control", Sim1DConfig(share=0.50, omega0=12 * PI, rule="kappa", kappa=0.0, polarisation="circular")),
        ("s050_circ_r2", "Dipole s=0.50, circ, R2 conserve", Sim1DConfig(share=0.50, omega0=12 * PI, rule="r2_conserve", polarisation="circular")),
        ("s050_lin_em", "Dipole s=0.50, lin, em_induced", Sim1DConfig(share=0.50, omega0=12 * PI, rule="em_induced", polarisation="linear")),
        ("s050_circ_em", "Dipole s=0.50, circ, em_induced", Sim1DConfig(share=0.50, omega0=12 * PI, rule="em_induced", polarisation="circular")),
        ("s050_circ_em_detuned", "Dipole s=0.50, circ, em_induced ±20% detuned", Sim1DConfig(share=0.50, omega0=12 * PI, rule="em_induced", polarisation="circular", detune_spread=0.20)),
        ("s050_circ_em_nl", "Dipole s=0.50, circ, em_induced ζ=0.5 (NL)", Sim1DConfig(share=0.50, omega0=12 * PI, zeta=0.5, rule="em_induced", polarisation="circular", periods=6.0)),
        ("s035_circ_r2", "Dipole s=0.35, circ, R2 conserve", Sim1DConfig(share=0.35, omega0=12 * PI, rule="r2_conserve", polarisation="circular")),
        ("s035_circ_em", "Dipole s=0.35, circ, em_induced", Sim1DConfig(share=0.35, omega0=12 * PI, rule="em_induced", polarisation="circular")),
        ("s020_circ_r2", "Dipole s=0.20, circ, R2 conserve", Sim1DConfig(share=0.20, omega0=12 * PI, rule="r2_conserve", polarisation="circular")),
        ("s020_circ_em", "Dipole s=0.20, circ, em_induced", Sim1DConfig(share=0.20, omega0=12 * PI, rule="em_induced", polarisation="circular")),
        ("s020_lin_em", "Dipole s=0.20, lin, em_induced", Sim1DConfig(share=0.20, omega0=12 * PI, rule="em_induced", polarisation="linear")),
        # Exact s = 0 elliptic curl-curl medium (S3, 100% dipole permittivity)
        # (No renewal at s = 0: there D = P and curl B fix a renewing group's state, so no handover can keep the field.)
        ("s0_circ_none", "Exact s=0.00 (D=P), circ, no renewal (w0=12π)", Sim1DConfig(share=0.0, omega0=12 * PI, rule="none", polarisation="circular")),
    ]

    n_workers = workers if workers is not None else max(1, min(os.cpu_count() or 4, 12))
    floquet_tasks = [(m, s) for m in (4, 8) for s in (0.80, 0.50, 0.35, 0.25, 0.20, 0.15, 0.10)]

    # --- D. 2D cylindrical (r, z) linear runs & linear B17 comparison ---
    cases_2d = [
        ("2D Vacuum torus m=0 (open absorber)", Sim2DCylConfig(m=0, share=1.0, r_max=2.0, z_half=2.0, nr=48, nz=96, absorber_width=0.55, periods=2.5, seed_type="torus_ring")),
        ("2D Vacuum torus m=1 (open absorber)", Sim2DCylConfig(m=1, share=1.0, r_max=2.0, z_half=2.0, nr=48, nz=96, absorber_width=0.55, periods=2.5, seed_type="torus_ring")),
        ("2D Vacuum torus m=2 (open absorber)", Sim2DCylConfig(m=2, share=1.0, r_max=2.0, z_half=2.0, nr=48, nz=96, absorber_width=0.55, periods=2.5, seed_type="torus_ring")),
        ("2D Dipole s=0.5 torus m=1 (open absorber)", Sim2DCylConfig(m=1, share=0.5, omega0=12 * PI, r_max=2.0, z_half=2.0, nr=44, nz=88, absorber_width=0.55, periods=2.5, seed_type="torus_ring")),
        ("2D Vacuum cavity m=1 (lossless, divD check)", Sim2DCylConfig(m=1, share=1.0, r_max=1.5, z_half=1.5, nr=36, nz=72, absorber_width=0.0, periods=1.5, seed_type="torus_ring")),
        ("2D B17 linear m=1 div-free seed (decoupling)", Sim2DCylConfig(m=1, b17_pivot=True, r_max=1.5, z_half=1.5, nr=36, nz=72, absorber_width=0.0, periods=1.2, seed_type="torus_ring")),
        ("2D B17 linear m=0 seeded Π (lossless cavity)", Sim2DCylConfig(m=0, b17_pivot=True, r_max=1.5, z_half=1.5, nr=36, nz=72, absorber_width=0.0, periods=1.2, seed_type="b17_pivot_pulse", seed_width=0.22)),
        ("2D B17 linear m=0 seeded Π (open absorber)", Sim2DCylConfig(m=0, b17_pivot=True, r_max=2.0, z_half=2.0, nr=48, nz=96, absorber_width=0.55, periods=2.5, seed_type="b17_pivot_pulse", seed_width=0.22)),
    ]

    if n_workers > 1:
        with ProcessPoolExecutor(max_workers=n_workers) as pool:
            f_1d = [pool.submit(_run_1d_worker, item) for item in cases_1d]
            f_fl = [pool.submit(_run_floquet_worker, item) for item in floquet_tasks]
            f_2d = [pool.submit(_run_2d_worker, item) for item in cases_2d]
            results_1d = [f.result() for f in f_1d]
            floquet_rows = [f.result() for f in f_fl]
            results_2d = [f.result() for f in f_2d]
    else:
        results_1d = [_run_1d_worker(item) for item in cases_1d]
        floquet_rows = [_run_floquet_worker(item) for item in floquet_tasks]
        results_2d = [_run_2d_worker(item) for item in cases_2d]

    # Overall Phase 1 gate: the pure-field em_induced handover must clear every threshold on both linear and
    # circular pulses (S2) in the plan's medium (s = 1, coupling 0.1) and in dipole media down to s = 0.20, and the
    # exact s = 0 medium must carry a pulse (it has no single-group handover; see solver_1d).
    by_id = {r["id"]: r for r in results_1d}
    gate_ids = ["s1_c01_circ_em", "s1_c01_lin_em", "s050_circ_em", "s050_lin_em", "s020_circ_em", "s020_lin_em", "s0_circ_none"]
    key_em_s1_c05 = by_id["s1_c05_circ_em"]
    gate_verdict = {
        "gate_cases": gate_ids,
        "phase1_cleared": all(by_id[k]["gate_pass"] for k in gate_ids),
        "gate_failures": [k for k in gate_ids if not by_id[k]["gate_pass"]],
        "em_induced_passing": [r["id"] for r in results_1d if r["config"]["rule"] == "em_induced" and r["gate_pass"]],
        "r2_conserve_cleared_s05": bool(by_id["s050_circ_r2"]["gate_pass"]),
        "plan_s1_cpl05_slowed_by_double_counting": bool(
            (not key_em_s1_c05["gate_checks"]["vg_within_5pct_c"])
            and key_em_s1_c05["gate_checks"]["Sx_ge_90pct"]
            and key_em_s1_c05["gate_checks"]["helicity_ge_90pct"]
        ),
    }

    return {
        "generated_utc": dt_mod.datetime.now(dt_mod.timezone.utc).isoformat(timespec="seconds"),
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "gate_thresholds": {
            "Sx_min": 0.90,
            "helicity_min": 0.90,
            "u_dark_max": 0.05,
            "vg_tol": 0.05,
            "delta_U_max": 1e-3,
        },
        "gate_verdict": gate_verdict,
        "geometry": geom_rows,
        "calibration_1d": results_1d,
        "floquet": floquet_rows,
        "cylindrical_2d": results_2d,
    }


def _svg_comparison_chart(r2_row: dict, em_row: dict, title: str) -> str:
    """Inline SVG comparing forward flux S_x and dark-mode energy u_dark over 10 periods."""
    W, H = 560, 240
    pl, pr, pt, pb = 54, 18, 30, 38
    pw, ph = W - pl - pr, H - pt - pb

    def xy(t_val: float, y_val: float) -> tuple[float, float]:
        x = pl + (t_val / 10.0) * pw
        y = pt + (1.0 - max(0.0, min(1.05, y_val))) * ph
        return x, y

    def poly(hist: list[dict], key: str, color: str, dash: str = "") -> str:
        pts = " ".join(f"{xy(h['t'], h[key])[0]:.1f},{xy(h['t'], h[key])[1]:.1f}" for h in hist if h[key] is not None)
        da = f' stroke-dasharray="{dash}"' if dash else ""
        return f'<polyline fill="none" stroke="{color}" stroke-width="2.4"{da} points="{pts}"/>'

    grid = []
    for tick in (0.0, 0.25, 0.5, 0.75, 0.90, 1.0):
        _, y = xy(0, tick)
        cls = 'stroke="var(--green)" stroke-dasharray="4 4" opacity=".55"' if tick == 0.90 else 'stroke="var(--rule)"'
        grid.append(f'<line x1="{pl}" y1="{y:.1f}" x2="{W-pr}" y2="{y:.1f}" {cls}/>')
        grid.append(f'<text x="{pl-8}" y="{y+4:.1f}" text-anchor="end" class="ax">{int(round(tick*100))}%</text>')
    for tv in (0, 2, 4, 6, 8, 10):
        x, _ = xy(tv, 0)
        grid.append(f'<text x="{x:.1f}" y="{H-12}" text-anchor="middle" class="ax">{tv}T</text>')

    lines = [
        poly(em_row["history"], "Sx_ratio", "var(--green)"),
        poly(em_row["history"], "u_dark_ratio", "var(--green)", "5 4"),
        poly(r2_row["history"], "Sx_ratio", "var(--rust)"),
        poly(r2_row["history"], "u_dark_ratio", "var(--rust)", "5 4"),
    ]
    return (
        f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(title)}">'
        f'<text x="{pl}" y="18" class="ct">{html.escape(title)}</text>'
        + "".join(grid)
        + "".join(lines)
        + "</svg>"
    )


def build_html_report(data: dict[str, object]) -> str:
    verdict = data["gate_verdict"]
    rows_1d = data["calibration_1d"]
    by_id = {r["id"]: r for r in rows_1d}
    r2_s05, em_s05 = by_id["s050_circ_r2"], by_id["s050_circ_em"]
    r2_s02, em_s02 = by_id["s020_circ_r2"], by_id["s020_circ_em"]

    def pct(v: float | None) -> str:
        return "—" if v is None or not math.isfinite(v) else f"{100.0 * v:.1f}%"

    def badge(ok: bool) -> str:
        return '<span class="pass">PASS</span>' if ok else '<span class="fail">FAIL</span>'

    tr_1d = []
    for r in rows_1d:
        tr_1d.append(
            f"<tr><td>{html.escape(r['label'])}</td>"
            f"<td>{r['config']['periods']:g} T</td>"
            f"<td>{pct(r['U_end_ratio'])}</td>"
            f"<td>{pct(r['Sx_ratio'])}</td>"
            f"<td>{pct(r['chirality_ratio'])}</td>"
            f"<td>{pct(r['u_dark_ratio'])}</td>"
            f"<td>{r['vg_measured']:.3f} c</td>"
            f"<td>{r['delta_U']:.2e}</td>"
            f"<td>{badge(r['gate_pass'])}</td></tr>"
        )

    tr_2d = []
    for r in data["cylindrical_2d"]:
        tr_2d.append(
            f"<tr><td>{html.escape(r['label'])}</td>"
            f"<td>{r['config']['m']}</td>"
            f"<td>{pct(r['U_end_ratio'])}</td>"
            f"<td>{pct(r['U_interior_ratio'])}</td>"
            f"<td>{pct(r['U_pi_end_ratio'])}</td>"
            + (f"<td>{r['b17_continuity_rel_max']:.2e} (∂<sub>t</sub>Π + ∇·E)</td></tr>" if r["config"]["b17_pivot"] and r.get("b17_continuity_rel_max") is not None
               else f"<td>{r['divD_rel_end']:.2e} (∇·D)</td></tr>")
        )

    tr_fl = []
    for r in data["floquet"]:
        flag8 = '<span class="fail">UNSTABLE</span>' if r["unstable_8pi"] else "stable"
        flag12 = '<span class="fail">UNSTABLE</span>' if r["unstable_12pi"] else "stable"
        tr_fl.append(
            f"<tr><td>{r['m']}</td><td>{r['s']:.2f}</td>"
            f"<td>{r['rho_w0_8pi']:.4f} ({flag8})</td>"
            f"<td>{r['rho_w0_12pi']:.4f} ({flag12})</td></tr>"
        )

    labels = {r["id"]: r["label"] for r in rows_1d}
    passing = [labels[k] for k in verdict["gate_cases"] if by_id[k]["gate_pass"]]
    failing = [labels[k] for k in verdict["gate_cases"] if not by_id[k]["gate_pass"]]
    listed = "".join(f"<li>{html.escape(x)}</li>" for x in passing)
    banner = (
        '<div class="verdict ok"><strong>PHASE 1 GATE CLEARED (via pure-field <code>em_induced</code>).</strong> '
        f'Every case the gate checks cleared all five thresholds:<ul>{listed}</ul>'
        'Exact s = 0 is checked without renewal: there D = P and curl B fix a renewing group’s state, so no handover can keep the field. '
        f'Regularised R2 {"also clears" if verdict["r2_conserve_cleared_s05"] else "fails"} at s = 0.50'
        + (', and the plan’s s = 1.0, coupling 0.5 setting fails |v<sub>g</sub>/c − 1| ≤ 5% even without renewal because ε₀ is double-counted (R1, R10).'
           if verdict["plan_s1_cpl05_slowed_by_double_counting"] else '.')
        + '</div>'
        if verdict["phase1_cleared"]
        else '<div class="verdict no"><strong>PHASE 1 GATE NOT CLEARED.</strong> Failing: '
        + html.escape("; ".join(failing)) + '. Inspect the metrics below before proceeding to 3D.</div>'
    )

    chart1 = _svg_comparison_chart(r2_s05, em_s05, "Circular pulse, s = 0.50 (w0 = 12π): S_x (solid) & u_dark (dashed)")
    chart2 = _svg_comparison_chart(r2_s02, em_s02, "Circular pulse, s = 0.20 (w0 = 12π): S_x (solid) & u_dark (dashed)")

    return f"""<!doctype html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Phase 1 Calibration Report · Williamson–Fleming Simulation</title>
<style>
:root {{
  color-scheme:light; --paper:#fbfcfa; --ink:#14252e; --body:#243740; --muted:#50626a;
  --rule:#cfdad6; --green:#17684f; --wash:#eff5f2; --soft:#dcefe7; --blue:#186895; --rust:#ac461e;
  --ui:"Segoe UI",system-ui,sans-serif; --serif:Georgia,"Times New Roman",serif; --mono:Consolas,monospace;
}}
@media (prefers-color-scheme:dark) {{
  :root {{
    color-scheme:dark; --paper:#101d24; --ink:#eef6f3; --body:#d7e4e5; --muted:#adc2c5;
    --rule:#395058; --green:#7edbb6; --wash:#182c34; --soft:#193b34; --blue:#84cefb; --rust:#ffac79;
  }}
}}
* {{box-sizing:border-box}}
html {{background:var(--paper);color:var(--body);font:16px/1.6 var(--ui)}}
body {{margin:0;padding:2rem 0 4rem}}
.wrap {{width:min(1100px,92%);margin-inline:auto;display:grid;gap:2rem}}
h1,h2 {{color:var(--ink);font-family:var(--serif);font-weight:400;margin:0}}
h1 {{font-size:clamp(1.9rem,4vw,2.8rem);line-height:1.1}}
h2 {{font-size:1.55rem;border-top:1px solid var(--rule);padding-top:1.4rem}}
.meta {{font:600 .8rem/1.4 var(--mono);color:var(--green);letter-spacing:.06em;text-transform:uppercase}}
.verdict {{padding:1rem 1.25rem;border-radius:8px;border:1px solid var(--rule);background:var(--wash)}}
.verdict.ok {{border-color:var(--green);background:var(--soft)}}
.verdict.no {{border-color:var(--rust)}}
.charts {{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:1rem}}
.chart {{border:1px solid var(--rule);border-radius:8px;padding:.75rem;background:var(--wash)}}
.chart svg {{width:100%;height:auto;display:block}}
.ax {{font:11px var(--mono);fill:var(--muted)}}
.ct {{font:600 13px var(--ui);fill:var(--ink)}}
.legend {{display:flex;flex-wrap:wrap;gap:.5rem 1.4rem;font-size:.82rem;color:var(--muted);margin-top:.3rem}}
.sw {{display:inline-block;width:18px;height:3px;vertical-align:middle;margin-right:.4rem}}
section {{overflow-x:auto}}
table {{width:100%;border-collapse:collapse;font-size:.88rem;font-variant-numeric:tabular-nums}}
th,td {{padding:.55rem .65rem;border-bottom:1px solid var(--rule);text-align:left;vertical-align:top}}
thead th {{background:var(--wash);color:var(--ink);font-weight:600}}
.pass {{font:600 .78rem var(--mono);color:var(--green)}}
.fail {{font:600 .78rem var(--mono);color:var(--rust)}}
code {{font:.88em var(--mono)}}
</style>
</head>
<body>
<main class="wrap">
  <div>
    <div class="meta">Phase 1 Calibration · {html.escape(data['generated_utc'])} · runtime {data['elapsed_seconds']}s</div>
    <h1>Williamson–Fleming Phase 1 Calibration Report</h1>
    <p>Tests the locked Phase 1 stop-condition gate (<code>S<sub>x</sub> ≥ 90%</code>, <code>helicity ≥ 90%</code>, <code>u<sub>dark</sub> ≤ 5%</code>, <code>|v<sub>g</sub>/c − 1| ≤ 5%</code>, <code>δ<sub>U</sub> &lt; 10<sup>−3</sup></code>) across both media (<code>s = 1</code>, <code>s &lt; 1</code>, and exact <code>s = 0</code>), plus Floquet stability and 2D cylindrical / linear <code>B17</code> runs.</p>
  </div>
  {banner}
  <div class="charts">
    <div class="chart">{chart1}<div class="legend"><span><i class="sw" style="background:var(--green)"></i>em_induced S<sub>x</sub> (dashed: u<sub>dark</sub>)</span><span><i class="sw" style="background:var(--rust)"></i>R2 conserve S<sub>x</sub> (dashed: u<sub>dark</sub>)</span></div></div>
    <div class="chart">{chart2}<div class="legend"><span><i class="sw" style="background:var(--green)"></i>em_induced S<sub>x</sub> (dashed: u<sub>dark</sub>)</span><span><i class="sw" style="background:var(--rust)"></i>R2 conserve S<sub>x</sub> (dashed: u<sub>dark</sub>)</span></div></div>
  </div>
  <section tabindex="0">
    <h2>1. Straight-pulse 1D calibration (ratios at the end of each run)</h2>
    <table>
      <thead><tr><th>Case</th><th>Run</th><th>U<sub>end</sub>/U₀</th><th>S<sub>x</sub>(end)/S<sub>x</sub>(0)</th><th>Helicity</th><th>Dark u<sub>dark</sub></th><th>v<sub>g</sub></th><th>δ<sub>U</sub></th><th>Gate</th></tr></thead>
      <tbody>{''.join(tr_1d)}</tbody>
    </table>
  </section>
  <section tabindex="0">
    <h2>2. 2D cylindrical (r, z) linear runs &amp; 2015 B17 comparison</h2>
    <table>
      <thead><tr><th>Case</th><th>m</th><th>U<sub>end</sub>/U₀</th><th>U<sub>int</sub>/U₀</th><th>U<sub>Π</sub>/U₀</th><th>Constraint residual (relative)</th></tr></thead>
      <tbody>{''.join(tr_2d)}</tbody>
    </table>
  </section>
  <section tabindex="0">
    <h2>3. Floquet parametric stability of periodic κ = 0 resets (k = 2π, τ = 0.5)</h2>
    <table>
      <thead><tr><th>Groups m</th><th>Bare share s</th><th>|λ<sub>max</sub>| (ω₀ = 8π)</th><th>|λ<sub>max</sub>| (ω₀ = 12π)</th></tr></thead>
      <tbody>{''.join(tr_fl)}</tbody>
    </table>
  </section>
</main>
</body>
</html>
"""


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    data = run_phase1_suite()

    json_path = OUT_DIR / "phase1_calibration.json"
    html_path = OUT_DIR / "phase1_report.html"
    json_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
    html_path.write_text(build_html_report(data), encoding="utf-8")

    print(f"Wrote {json_path}")
    print(f"Wrote {html_path}")
    print("Gate verdict:", data["gate_verdict"])
    print("\n1D summary:")
    for r in data["calibration_1d"]:
        ch = "  —  " if r["chirality_ratio"] is None else f"{100*r['chirality_ratio']:5.1f}%"
        st = "PASS" if r["gate_pass"] else "FAIL"
        print(
            f"  {st:4s}  {r['label']:46s}  U={100*r['U_end_ratio']:5.1f}%  "
            f"Sx={100*r['Sx_ratio']:5.1f}%  chir={ch}  dark={100*r['u_dark_ratio']:5.1f}%  "
            f"vg={r['vg_measured']:.3f}c  dU={r['delta_U']:.1e}"
        )
    print("\n2D cylindrical & B17 summary:")
    for r in data["cylindrical_2d"]:
        print(
            f"  {r['label']:46s}  m={r['config']['m']}  U_end={100*r['U_end_ratio']:5.1f}%  "
            f"U_int={100*r['U_interior_ratio']:5.1f}%  U_pi={100*r['U_pi_end_ratio']:5.1f}%  "
            f"divD={r['divD_rel_end']:.1e}"
        )


if __name__ == "__main__":
    main()
