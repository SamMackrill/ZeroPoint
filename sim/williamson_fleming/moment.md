# Does the aether's polarisation supply the free wave's missing magnetism?

In [Where is Williamson's loop in a real electron?](beat.md), the free Dirac wave matches an electron's spin (`½`) and pointlike scattering, and gives `g = 2` — leaving a shortfall of **0.116%** (`a_e = |g|/2 − 1 = 0.00115965218059`, [Fan et al. 2023](https://doi.org/10.1103/PhysRevLett.130.071801)). Meanwhile, [How strong is a charge?](strength.md) already calculates how virtual pairs in the aether polarise around a charge (`strength.closer`), using electron pairs, muon/tau pairs, and measured collision counts for heavy pairs — with no quarks.

Here we plug the lab's existing space-like vacuum polarisation directly into the standard two-loop QED magnetic-moment formula, keeping the pair-polarisation piece separate from the other one- and two-loop diagrams so nothing is double-counted and what comes from `strength.py` stays distinct from what is added as an explicit QED model.

**The lab's pair counts reproduce the published heavy-matter contribution (`1.859 × 10⁻¹²` vs `1.861 ± 0.007 × 10⁻¹²`), and combining them with the rest of two-loop QED brings the free wave from 0.116% low to within 0.0000015% (`−1.475 × 10⁻⁸`) of measurement.** However, the pair polarisation itself is a tiny part of the anomaly (`8.46 × 10⁻⁸` out of `1.16 × 10⁻³`); the bulk comes from the one-loop self-field (`α / 2π`) and the non-polarisation two-loop diagrams, which are added here from QED rather than derived from Fleming's pairs.

Run it with `python -m sim.williamson_fleming.moment`. Results are archived in `output/moment.json` and checked by `tests/test_moment.py`.

## Method and inputs

- **Fine-structure constant:** `1 / α = 137.035999206` from rubidium-recoil measurements ([Morel et al. 2020](https://doi.org/10.1038/s41586-020-2964-7)), independent of the electron magnetic-moment measurement.
- **Measured anomaly:** `a_e = 0.00115965218059` ([Fan et al. 2023](https://doi.org/10.1103/PhysRevLett.130.071801)).
- **Pair-polarisation integral:** One insertion of the space-like polarisation drop `Δ(1/α)(k) = 1/α_0 − closer(k)` from `strength.py`, evaluated with 64-node Gauss–Legendre quadrature after substituting `x = 1 − t²` (`|dx| = 2 t dt`) and `k = m_e (1 − t²) / t` to resolve the endpoint:
  `a_vp = (2 α² / π) ∫_0^1 t³ Δ(1/α)(k(t)) dt` (in `moment.py`, the unscaled Gauss–Legendre weights on `[−1, 1]` already include the factor of `2` since `dz = 2 dt`).
- **No double-counting:** The standard two-loop QED coefficient is `C_2 = 197/144 + π²/12 + (3/4) ζ(3) − (π²/2) ln 2 = −0.328478965579...`, which includes the equal-mass electron vacuum-polarisation loop `C_vp,e = 119/36 − π²/3` ([Passera, hep-ph/0606174](https://arxiv.org/abs/hep-ph/0606174)). We subtract `C_vp,e` from `C_2` when reporting the remaining two-loop term (`rest`), so the electron pair term is counted once — directly from `strength.py`.

## Breakdown of `a_e = |g|/2 − 1`

| Contribution | Source | Value (`× 10⁻⁶`) | Notes |
|---|---|---:|---|
| Free Dirac wave (`beat.md`) | Free wave | `0` | `g = 2`, 0.116% below measurement |
| One-loop Schwinger term (`α / 2π`) | QED (added) | `+1,161.40973` | Overshoots measurement by `+1.758 × 10⁻⁶` |
| Electron pairs | `strength.py` | `+0.08464` | Matches exact `(119/36 − π²/3)(α/π)²` to 10 digits |
| Muon & tau pairs | `strength.py` | `+0.00000281` | `2.814 × 10⁻¹²` |
| Heavy pairs (collision counts) | `strength.py` | `+0.00000186` | `1.859 × 10⁻¹²` vs `1.861 ± 0.007 × 10⁻¹²` ([Keshavarzi et al. 2020](https://arxiv.org/abs/1911.00367)) |
| Remaining two-loop diagrams (`rest`) | QED (added) | `−1.85695` | Pulls the one-loop overshoot back down |
| **Total through two loops** | Combined | **`1,159.63743`** | |
| **Measured** | Fan et al. 2023 | **`1,159.65218`** | Remaining gap `−0.01475 × 10⁻⁶` (3-loop+ QED) |

## What this tests — and what it does not

- **Cross-check on `strength.py`:** Integrating `strength.py`'s heavy-pair counts gives `1.859 × 10⁻¹²`, inside the `1.861 ± 0.007 × 10⁻¹²` band of Keshavarzi et al. (2020). Because both calculations integrate measured `e⁺e⁻` collision data, this checks our pair-count integral rather than independently confirming Fleming's aether hypothesis.
- **Explicit QED boundary:** Pair polarisation alone adds `+0.0846 × 10⁻⁶` — less than 0.01% of the anomaly. Closing the free wave's 0.116% gap requires the one-loop self-field (`+1,161.41 × 10⁻⁶`) and the remaining two-loop QED diagrams (`−1.857 × 10⁻⁶`), which are not yet derived from Fleming's dipole pairs.
- **Not an exact match at two loops:** Stopping at two loops leaves a `−0.01475 × 10⁻⁶` deficit (`−1.475 × 10⁻⁸`), which in full QED is filled by three-loop and higher-order diagrams.

## Checks

`tests/test_moment.py` verifies:

- Agreement of `contribution("electrons") / (α/π)²` with the exact analytic equal-mass loop `119/36 − π²/3` to 10 decimal places.
- Quadrature stability (`nodes = 128, inner = 8000`) to 6 significant digits across `electron`, `other`, and `heavy`.
- Agreement of `heavy` with the published hadronic vacuum-polarisation band (`1.861 ± 0.007 × 10⁻¹²`).
- Absence of double-counting (`first + electron + rest` reproduces `α/(2π) + C_2 (α/π)²` to 9 digits) and the exact remaining two-loop gap (`−0.01475 × 10⁻⁶`).
