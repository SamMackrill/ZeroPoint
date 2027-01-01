# Does a longer-range pull lower the ring?

In [Can the aether ring?](chime.md) all pairs pulled on each other equally, regardless of wavelength. With the heaviest known fermion at 172.52 GeV, that simplest sum put the ringing energy at 345.0 GeV — 2.76 times above the particle measured at 125.1 GeV. Meanwhile, [Why does an electron have weight?](weight.md) showed that a short-range pull cannot produce a light electron without extreme fine-tuning, and pointed to a longer-range pull like electricity.

Here we add a longer-range pull (with coupling fraction `c = α / α_c`, where `α_c = π/3` is the critical edge) to the short-range pull and ask two separate questions:

1. Does a longer-range pull bring the scalar resonance down to **125.1 GeV**?
2. Does it relieve the fine-tuning needed to give an electron its **0.511 MeV** mass?

**Neither problem is solved.** With the lab's running electric strength (`strength.py`), the scalar resonance drops only from **345.0 GeV to 319.6 GeV** at the Planck cutoff, and the fine-tuning required for an electron shifts only from **1.81 × 10⁻⁴³ to 1.98 × 10⁻⁴³**. Even at the critical long-range edge (`c = 1`, more than 70 times stronger than electricity), the curvature estimate stops at **204.0 GeV** — still 1.63 times too high.

Run it with `python -m sim.williamson_fleming.reach`. Results are archived in `output/reach.json` and checked by `tests/test_reach.py`.

## The equations

We solve the ladder Dyson–Schwinger equation in logarithmic momentum `t = log(p / M)` (`x = (p / M)²`), where a trial fermion mass `M` fixes the unit of momentum. Writing the self-energy as `b(t) = h(t) + c(t) a(t) / 4`, with `Σ(M²) = M`:

- `dh/dt = −(c / 2) g`, `da/dt = 2 (g − a)`, where `g = b / (1 + b² / x)`.
- The short-range coupling needed to support `M` at cutoff `Λ` is `G = h / a`.
- The critical coupling `G_c` for the same long-range law is tracked simultaneously via the linearised (massless) ratio `r_lin = 1 / G_c`, which equals `4 / (1 + √(1 − c))²` for constant `c`. Because subtracting `G` and `G_c` directly loses all precision for an electron at the Planck cutoff (`10⁻⁴³`), we integrate the separation `gap = r_lin − a / h` directly and compute the relative excess `(G − G_c) / G_c = gap · h / a`.
- The scalar resonance energy uses Michio Hashimoto's zero-momentum curvature formula ([hep-th/9805035](https://arxiv.org/abs/hep-th/9805035), eq. 17), integrated by parts:
  `M_H = 2 M √((h / v) · num / den)`, where `v = ∂h / ∂Σ(0)`.

As a benchmark, Hashimoto's leading high-energy power estimate (eq. 20) gives `M_H / M = √(2 (1 + (Λ/M)^(-2 p)))` with `p = c / (1 + √(1 − c))`, approaching `√2 ≈ 1.414` (~244 GeV for `M = 172.52 GeV`) as `Λ / M → ∞` for any constant `0 < c ≤ 1`. The full finite-cutoff curvature integral (`solve`) falls further at large `c`, reaching 204.0 GeV at `c = 1` and the Planck cutoff.

## Results

All resonance energies are for `M = 172.52 GeV`. All fine-tuning excesses `(G − G_c) / G_c` are for an electron (`0.511 MeV`).

| Long-range pull (`c = α / α_c`) | Ring at 1 TeV | Ring at 10⁶ GeV | Ring at Planck cutoff | Electron excess at 1 TeV | Electron excess at Planck |
|---|---:|---:|---:|---:|---:|
| Local only (`c = 0`) | 345.04 GeV | 345.04 GeV | 345.04 GeV | 7.57 × 10⁻¹² | 1.81 × 10⁻⁴³ |
| Running electric (`strength.py`) | 344.05 GeV | 339.77 GeV | 319.61 GeV | 7.63 × 10⁻¹² | 1.98 × 10⁻⁴³ |
| Constant `c = 0.10` | 332.17 GeV | 292.19 GeV | 246.65 GeV | 1.14 × 10⁻¹¹ | 3.61 × 10⁻⁴² |
| Constant `c = 0.25` | 314.04 GeV | 256.27 GeV | 242.99 GeV | 5.51 × 10⁻¹¹ | 7.56 × 10⁻³⁹ |
| Constant `c = 0.50` | 286.63 GeV | 238.50 GeV | 237.46 GeV | 2.85 × 10⁻⁹ | 5.07 × 10⁻³² |
| Constant `c = 0.75` | 262.10 GeV | 227.92 GeV | 227.87 GeV | 7.19 × 10⁻⁷ | 5.89 × 10⁻²³ |
| Constant `c = 0.90` | 248.35 GeV | 218.78 GeV | 218.71 GeV | 9.89 × 10⁻⁵ | 6.62 × 10⁻¹⁵ |
| Constant `c = 0.99` | 240.29 GeV | 209.41 GeV | 207.80 GeV | 2.09 × 10⁻² | 1.19 × 10⁻⁵ |
| Critical edge (`c = 1.00`) | 239.40 GeV | 207.84 GeV | 204.00 GeV | 1.42 × 10⁻¹ | 3.91 × 10⁻² |

For the electric pull, `c` equals `0.00746` at `172.52 GeV` and rises to `0.01342` at the Planck cutoff (`1.22 × 10¹⁹ GeV`) using the pair-count running from `strength.py`. Freezing `c` at its 172.52 GeV value gives `322.93 GeV` at the Planck cutoff, showing that running accounts for only 3.3 GeV of the drop.

Compare these numbers with the measured particle mass: **125.11 ± 0.11 GeV** (ATLAS) and **125.08 ± 0.12 GeV** (CMS). Nothing on the subcritical branch comes close.

## What this rules out, and its limits

- **The mass is still an input.** Choosing `M` determines the contact coupling `G` required to sustain it; the model does not predict `M`. At realistic electric strength, producing an electron still demands tuning `G` above `G_c` to two parts in 10⁴³. Only an unknown long-range pull right at the critical edge (`c → 1`) relaxes that tuning.
- **The resonance stays far above 125.1 GeV.** A longer-range pull moves the ring in the right direction, as expected, but stops at 319.6 GeV for electricity and 204.0 GeV at the critical edge.
- **Approximations.** This uses the ladder approximation and Hashimoto's Euclidean zero-momentum curvature formula (eq. 17) rather than a full time-like pole calculation. The running electric table extrapolates `strength.py`'s pair-count rates up to the Planck scale.

## Checks

`tests/test_reach.py` verifies:

- Exact agreement with the local limit (`M_H = 2 M`, `G_c = 1`, and the analytic excess `log(1 + s) / (s − log(1 + s))` to `2 × 10⁻⁶`).
- Agreement with Hashimoto's leading-power integral (eqs. 18–20) to six digits.
- Independent verification against a direct trapezoidal integration of the original integral equation with finite-difference vertex derivatives (no tangent ODE and no integration by parts), matching `solve` within `0.01 GeV` for `electric`, `c = 0.2`, and `c = 1.0`.
- Step-size and infrared-cutoff refinement (`step = 0.01`, `infrared = -12`, `intervals = 4096`), stable to `10⁻⁷` in `M_H` and `2 × 10⁻⁶` in `excess`.
