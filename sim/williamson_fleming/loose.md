# Can a looser hold fix the trapped wave's magnet?

In [What polarises the aether?](polarise.md), a Dirac wave trapped in a hole of its own making put the charge in the middle and gave a radius of **1.21 pm** (within Fleming's expected 1.2–1.6 pm), but its magnetic moment was **g = 2.31** — 15% too strong. Across all 53 rules tried there (`h = 0.1` to `2`, `y = 3.6` to `20`), `g` stayed between `2.08` and `2.79`.

Here we look for weakly bound solutions of the **exact same equations** (`polarise.Still`) at smaller pair stiffness (`h = 0.005` to `0.05`), choosing the wave–pair coupling `y` solely to match the CODATA 2022 electron magnetic moment `|g| = 2 × 1.00115965218046`. The radius, binding energy, clock rate, collision echo, two-electron energy, and radial stability then follow with no further fitting.

**A weakly bound branch does exist and hits `g = 2.0023193` cleanly, but matching the magnet forces the cloud to swell to 11–15 pm — roughly ten times wider than Fleming's range.** That trade-off is backed by an exact Cauchy–Schwarz bound: no compact state on this branch can avoid it. As the pairs stiffen toward `h = 0.05`, the radius shrinks slightly to 11.2 pm, then the wave becomes unbound (`binding < 0`). Meanwhile, two opposite-spin electrons still save thousands of eV by sharing one hole, and the swollen cloud looks even less like a point in collisions.

Run it with `python -m sim.williamson_fleming.loose`. Results are archived in `output/loose.json` and checked by `tests/test_loose.py`.

## The weakly bound branch

We start `polarise.Still`'s Newton solver from an analytic Gaussian trial state (`gaussian`), then let the radial wave `(u, w)` and fields `(p, v)` relax point by point under the identical staggered-grid equations. Richardson extrapolation (`n` and `2n` cells) removes the leading `dr²` discretisation error, and secant iteration adjusts `y` until `|g − g_target| < 2 × 10⁻¹⁰`.

| Stiffness `h` | Fitted `y` | RMS radius | Radius floor | Binding | Clock slow by | Echo at 0.1 mc | Two in one hole save |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.005 | 1.2674 | 15.23 pm | 14.95 pm | +257.4 eV | 0.126% | 1.2% | 2,065 eV |
| 0.010 | 1.3384 | 14.21 pm | 13.92 pm | +212.4 eV | 0.128% | 2.1% | 2,287 eV |
| 0.015 | 1.4080 | 13.48 pm | 13.18 pm | +173.6 eV | 0.131% | 3.0% | 2,533 eV |
| 0.020 | 1.4766 | 12.93 pm | 12.62 pm | +139.2 eV | 0.133% | 4.0% | 2,805 eV |
| 0.025 | 1.5442 | 12.49 pm | 12.16 pm | +108.3 eV | 0.135% | 4.9% | 3,108 eV |
| 0.030 | 1.6112 | 12.13 pm | 11.78 pm | +80.0 eV | 0.137% | 5.8% | 3,446 eV |
| 0.035 | 1.6776 | 11.83 pm | 11.46 pm | +54.0 eV | 0.138% | 6.7% | 3,824 eV |
| 0.040 | 1.7436 | 11.58 pm | 11.19 pm | +30.0 eV | 0.140% | 7.5% | 4,246 eV |
| 0.0425 | 1.7765 | 11.46 pm | 11.07 pm | +18.6 eV | 0.141% | 7.9% | 4,474 eV |
| 0.045 | 1.8093 | 11.36 pm | 10.95 pm | +7.6 eV | 0.142% | 8.3% | 4,716 eV |
| 0.0475 | 1.8420 | 11.26 pm | 10.84 pm | −3.1 eV | 0.142% | 8.7% | 4,971 eV |
| 0.050 | 1.8747 | 11.17 pm | 10.74 pm | −13.4 eV | 0.143% | 9.1% | 5,240 eV |

Only the first 10 of the 12 points stay bound (`energy < 1`, positive binding energy). Beyond `h ≈ 0.046`, the stationary solution still exists mathematically, but weighs more than a free wave (`binding < 0`), so it costs less energy for the wave to escape.

## Why the cloud has to swell

For any stationary radial Dirac wave with lower-component norm squared `L = ∫ w² dr`, Cauchy–Schwarz bounds the RMS radius directly from `g` and `L`:

`r_rms ≥ (3 |g| ħ / 8 m c) / √(L (1 − L))`

Even at the most favourable split (`L = 0.5`), this floor is `0.58 pm`. But to bring `g` down from `2.31` to `2.0023193`, the wave has to become nearly non-relativistic, shrinking `L` to `3.8 × 10⁻⁴`–`7.3 × 10⁻⁴`. That forces the radius floor up to **10.7–15.0 pm**, and every fitted solution sits right above its floor.

The consequences for the remaining electron checks are sharp:

- **Clock rate improves dramatically:** because the hole carries very little energy, the wave's clock is slow by only **0.13%** (vs 18% in the original 1.21 pm state).
- **Scattering gets much worse:** at a gentle kick of `0.1 mc` (`51 keV/c`), the `h = 0.01` cloud gives back only **2.1%** of a point's elastic scattering rate (the squared form factor `|F(q)|²`, corresponding to ~14.5% in elastic amplitude; a real electron gives 100% up to hundreds of GeV).
- **Two opposite spins still merge:** putting spin-up and spin-down waves in the same hole lowers the energy by **2,065 to 5,240 eV** — far more than the single-wave binding energy (`212 eV` at `h = 0.01`).

## Radial stability test

To test whether a weakly bound state survives a disturbance, we took the `h = 0.01` solution (`r = 14.21 pm`), prepared it at **98%** of its fitted coupling `y`, switched immediately to **100%** of `y`, and evolved the coupled radial Dirac + scalar + Gauss-constraint equations (`Radial`) to `t = 12,000` with an outer damping layer for outgoing scalar waves.

- The cloud contracted and expanded through **two full breathing oscillations** between `13.61 pm` and `14.93 pm`, never dispersing.
- At least **99.75%** of the charge stayed inside `r = 100` throughout the run; `1.04 eV` radiated away in scalar waves.
- Total energy (including radiated scalar energy) and total charge drifted by less than `4 × 10⁻¹⁵`.
- **Convergence checks:** halving the grid spacing and time step (`spacing = 0.5, dt = 0.125`) moved the radius trace by at most `0.0061 pm`; doubling the box (`box = 1600`) moved it by at most `0.0067 pm`. An unperturbed control (`prepare = 1`) held its radius constant to `5.5 × 10⁻¹⁴ pm`.

**Important limit:** `Radial` is strictly spherically symmetric. Surviving a radial breathing pulse supports stability against symmetric disturbances, but **cannot test** whether the 14 pm cloud breaks apart under a sideways or uneven electric push (the failure mode seen in full 3D in `polarise.md`).

## Checks

`tests/test_loose.py` verifies:

- Second-order convergence of an independent radial virial identity (`4 ∫ p r u w dr = 3 − 4 ∫ w² dr`, in which the electric potential cancels) across `400`, `800`, and `1600` cells, alongside Newton residuals below `10⁻⁹`.
- Reproduction of the fitted `h = 0.01` branch on an independent mesh (`1600` cells, `box = 960`), matching `g`, radius, binding energy, and echo.
- Compliance of all 53 original `polarise.json` states and all 12 new `loose.json` states with the Cauchy–Schwarz radius floor.
- Energy/charge conservation (`< 10⁻¹⁰`), unperturbed stationarity, and pulse convergence.
