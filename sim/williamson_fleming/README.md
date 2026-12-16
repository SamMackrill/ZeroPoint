# Williamson–Fleming Simulation (Phases 1, 2 and 2b–2d)

Offline Python (`numpy` + `torch` CPU + zero-dependency OpenCL GPU via `ctypes` + stdlib `unittest`) simulation suite investigating whether local dipole interactions in Ray Fleming's zero-point aether model can generate or sustain the toroidal double-loop energy flow of Williamson & van der Mark (1997, `B16`), alongside a linear vacuum comparison against Williamson (2015, `B17`).

When an OpenCL GPU is available (e.g., AMD Radeon RX 7900 GRE), the 3D Yee–Lorentz solvers (`solver_3d.py`, `trapped_states.py`, `pair_ensemble.py`) automatically run fused OpenCL kernels in FP32/FP64 with zero external dependencies and fall back transparently to CPU if none is present. Override device selection with `WF_DEVICE=auto|gpu|cpu`.

See the full specification, review notes (`R1–R18`, `S1–S12`), and settled decisions in [docs/planned-experiments/williamson-fleming-plan.html](../../docs/planned-experiments/williamson-fleming-plan.html).

## Modules

### GPU Acceleration
- `gpu_backend.py` — Zero-dependency `ctypes` OpenCL 2.0 runtime with automatic best-GPU discovery, in-process FP32/FP64 kernel caching, and `WF_DEVICE=auto|gpu|cpu` fallback.
- `gpu_solver3d.py`, `gpu_trap.py`, `gpu_ensemble.py` — Fused 3D Yee–Lorentz, softening, absorber, energy-reduction, probe-gathering, and renewal kernels for Phases 2, 2b/2c, and 2d.

### Phase 1 (Calibration, Geometry & 1D/2D Solvers)
- `geometry.py` — `(2σ, η)` torus reference curve, uniform arc-length sampler, minimal-rotation Bishop frame, exact Călugăreanu–White–Fuller ribbon invariants `(Lk, Tw, Wr)` for `k ∈ {+1, 0, +2, −1}`, and Rañada's `(2, 1)` divergence-free knotted null Maxwell benchmark.
- `detector.py` — Blind Section 6 + `S10` closure detector separating propagating energy from dark inter-group modes (`u_dark`), computing sub-cell shifted co-moving return distances `D(Δ)` and `C_E(Δ)`, standing-wave ratio, and azimuthal energy-flux winding `N_φ^flux`.
- `solver_1d.py` — 1D transverse Yee–Lorentz solver (linear & circular polarisation) supporting `s = 1`, explicit `s < 1`, exact `s = 0` (`D = P`) elliptic curl–curl limit (`S3`), nonlinear saturable softening `ζ > 0`, handover rules (`none`, `kappa`, regularised `r2_conserve`, pure-field spin- and dark-mode-aware `em_induced`, `neighbour_induced`; renewal needs `s > 0`, because at exact `s = 0` the constraints fix a renewing group's state), exact Noether momentum `P_can`, optical chirality retention, and Floquet stability checks.
- `solver_2d_cyl.py` — 2D axisymmetric cylindrical `(r, z)` Yee–Lorentz FDTD solver decomposed by cylindrical azimuthal mode `m` (total `J_z = L_z + S_z`), plus the linear 2015 `B17` electro-pivot-magnetic vacuum comparison (`D₄(F₆ + Π) = 0`).
- `calibrate_phase1.py` — Executes the Phase 1 calibration suite, evaluates the locked stop-condition gate, and writes `output/phase1_calibration.json` and `output/phase1_report.html`.

### Phase 2 (Full 3D Yee–Lorentz Solver & Experiment Matrix)
- `solver_3d.py` — Multi-threaded PyTorch CPU 3D Yee–Lorentz solver with collocated Yee-edge dipoles (`S12`), exact variational isotropic saturable softening, exact discrete FFT Yee Helmholtz projection (`‖∇·D‖/‖D‖ < 10⁻¹²` in `float64`), per-cell detuned renewal (`em_induced` vs `r2_conserve`), balanced edge by edge, which is not exact in a nonlinear medium (the measured renewal work is reported), exact Yee-staggered symmetry controls (`mirror_flip`, `field_flip`), 3D linear `B17` pivot comparison (`D₄(F₆ + Π) = 0`), Gauss-sphere flux integrals (`Q_E^(s)`, `Φ_P`), and cylindrical `m`-mode diagnostics.
- `run_phase2.py` — Executes the 26-run 3D matrix (Rañada `(2, 1)` benchmark, Test A neutral curl pulses + symmetry controls, Test A2 head-on circular-photon collisions, Test B supplied double loops `k = +1, 0, +2` + 1-turn ring negative control across plan & dipole media, 3D linear `B17`, and `N = 36 / 48 / 60` mesh convergence, plus automatic `5.0 T₀ + 1%` kick follow-up on high-retention candidates) and writes `output/phase2_results.json` and the interactive `output/phase2_report.html`.

### Phase 2b (Repaired test, trapped states & phase-locked renewal)
- `detector.py` → `scan_field_history` — scores sliding windows with a fixed core, so a loop that forms after release can be recognised. `analyse_field_history` alone compares everything with the first snapshot.
- `seed_gate.py` — checks a supplied loop against the plan's entry conditions, and estimates the limit on how fast light can circulate (about 0.31 turns per period for light with no wavelength shorter than λ₀; a double loop needs 2).
- `trapped_states.py` — starts the energy in the dipoles, optionally holds the total energy fixed while radiation leaves, then measures what stays. Also replaces pairs as their separation passes through zero, with an optional timing error.
- `run_phase2b.py`, `report_phase2b.py` — the 163-run suite and its report, `output/phase2b_report.html`.
- `review_phase2_checks.py` — the earlier checks that prompted Phase 2b.

**Result so far:** softening dipoles can hold energy for tens of periods, and renewal in step with the wave doesn't disturb it. The energy sits in the dipoles and circulates at most 0.08 turns per period, so no double loop has been found. This is a search, not a proof.

### Phase 2c (Central charge & same-sense neighbour coupling)
- `trapped_states.py` → `charge` places a fixed, smeared charge at the centre and lets the aether settle round it; energies and fluxes are then those of the departure from the settled state. `coupling` adds a conservative energy (c_d²/2g)|∇p|² that favours neighbouring pairs pointing the same way.
- `run_phase2c.py`, `report_phase2c.py` — a 395-run search, then long runs of the strongest candidates (picked automatically) on two grids. Report: `output/phase2c_report.html`.

**Result:** a strong central charge in a slow, softening aether holds energy round itself: a weak rotating vortex kept 60% after 10 periods, against 18% without the charge. In a linear aether the charge changes nothing, as it must. Weak same-sense coupling (0.1 c) helps some states and harms others; at 0.3 c or more every state loses its energy. Circulation stays at most 0.18 turns per period in any run that kept a tenth of its energy, and none of the 20 long runs is a double loop. Charged runs in the softest aether (ζ = 0.97) are set aside, because the pair potential isn't convex there. Rerun only the long stage with `--long-only`.

### Phase 2d (Several pairs per cell with fixed lifetimes)
- `pair_ensemble.py` — `EnsembleSim`: each Yee edge holds K pairs at random ages, each living a fixed time and then ending by one of three rules: `gate` (as soon as a successor can take its energy exactly; `death_window` also requires it to be nearly closed), `closure` (only when its ends meet) or `vanish` (on time, taking its energy).
- `run_phase2d.py`, `report_phase2d.py` — 35 runs on Phase 2b's best trapped state. Report: `output/phase2d_report.html`.

**Result:** pairs don't fall into step by themselves. Gated pairs end at almost any point in their swing and the state keeps 0.1–6.5% after 20 periods, against 64% with no renewal. Pairs that end only when their ends meet keep it untouched (63.3–63.7%) for 1–8 pairs and lifetimes of 0.5–2 half-turns. With 4 pairs per cell and a one-half-turn lifetime, of the windows tried (|sin| ≤ 0.01, 0.03, 0.1, 0.3) the widest that kept at least 90% of the no-renewal energy was 0.03, about 1% of a half-turn (58.4% against 63.7%).

### Mesh convergence follow-up

The Phase 2d vortex gives reproducible core energy at fixed time, but continues to decay.
The original reports above use cell-centred fields. Squaring after averaging can hide
energy in neighbouring edges with opposite signs. For example, with the original seed
and no renewal at 20 T₀, the centred estimate rises from 63.72% to 69.41% between
N = 40 and 72. Summing the solver's energy on those same runs gives 77.31% and 76.79%.

The follow-up uses two opt-in changes. `TrapConfig(continuum_peak=True)` normalizes
the vortex1 curl by its analytic peak, avoiding a mesh-dependent maximum of staggered
components. This reduces the 40-to-72 change in release energy from 9% to 0.83%.
`run_trap(cfg, audit_energy=True)` computes energy on Yee edges and faces before
sharing it among adjacent cells. The full map must reproduce the solver total within
0.00001 of release energy. This map currently covers uncharged, uncoupled runs.
It includes disordered pair motion. The original circulation and detector metrics
are unchanged, so energy retention alone cannot establish a circulating loop.

| Case | Core at N = 40 | N = 56 | N = 72 | Turns per own period at N = 72 |
| --- | ---: | ---: | ---: | ---: |
| No renewal, 20 T₀ | 75.96% | 75.99% | 75.92% | 0.0688 |
| Closure, 20 T₀ | 75.84% | 75.89% | 75.85% | 0.0687 |
| No renewal, 80 T₀ | 54.59% | 54.48% | 53.72% | 0.0472 |

The check allows at most one percentage point of change in core energy and 0.005
turns per own period on each of the last two refinements. These are screening
tolerances for this seed and RNG, not error bounds. Grid spacing and timestep
shrink together. Both 20 T₀ cases use four pairs per edge. The long control uses
one equivalent pair because without renewal the four trajectories are identical.

From the repository root, reproduce [the short comparison](output/convergence.json)
and [the long control](output/convergence_long.json) with

```powershell
python -m sim.williamson_fleming.run_convergence --output sim/williamson_fleming/output/convergence.json
python -m sim.williamson_fleming.run_convergence --control-only --periods 80 --output sim/williamson_fleming/output/convergence_long.json
```

Use `--legacy-peak` to isolate the effect of the energy diagnostic. A boundary
check repeated the 80 T₀ control at the N = 56 spacing with `n=72, box=2.4*72/56`
and the same absorber thickness. Retention rose from 54.48% to 55.80%, while
circulation changed from 0.04969 to 0.04929. This box effect exceeds the mesh
tolerance. Next, check `n=88, box=2.4*88/56` at that spacing before interpreting
small retention differences. To compare closure with the long control, run
`python -m sim.williamson_fleming.run_convergence --periods 80`.

## Running

```powershell
# Run all unit tests
python -m unittest discover -s sim/williamson_fleming/tests -v

# Run Phase 1 calibration and generate JSON + HTML reports
python -m sim.williamson_fleming.calibrate_phase1

# Run Phase 2 3D matrix and generate JSON + interactive HTML report (~42s on RX 7900 GRE)
python -m sim.williamson_fleming.run_phase2

# Run Phase 2b, or only rebuild its report
python -m sim.williamson_fleming.run_phase2b
python -m sim.williamson_fleming.run_phase2b --report

# Run Phase 2c, or only rebuild its report
python -m sim.williamson_fleming.run_phase2c
python -m sim.williamson_fleming.run_phase2c --report

# Run Phase 2d (~1.5 minutes on RX 7900 GRE), or only rebuild its report
python -m sim.williamson_fleming.run_phase2d
python -m sim.williamson_fleming.run_phase2d --report
```
