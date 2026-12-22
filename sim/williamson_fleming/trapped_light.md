# Can light hold itself in?

Open the [Trapped light tab](output/vortex_lab.html#ball) or the
[standalone page](output/trapped_light.html). Both work offline.

**Yes, in this lab's medium, with the pivot on and at the right frequency.**
The result is a small round patch of trapped light, a pattern in the fields
and dipoles. The electric field turns on the spot while energy flows in
closed circles. It is not a double loop and it is not an electron.

A randomly pushed patch at 6.89 turns per T₀ kept 97.58% of its launch energy on
80³ and 97.57% on 112³ after 400 T₀, about 2,750 field turns. These are the first long
nonlinear 3D runs in this suite whose late energy agrees between grids.

## Why the collision runs could not settle

The dipoles have resonance ω₀ = 10π, or 5 turns per T₀. Small waves cannot
travel through them between ω₀ and √(ω₀² + g/s), which is 5 to 7.07 turns
per T₀. Every earlier collision was launched at 1 turn per T₀. The medium is
clear there, so light always had a way out. What stayed behind was slow
ripples in the dipoles, close to the grid spacing.

This replaces the 224³ refinement as the recommended next step. That run
would resolve somewhat finer ripples without changing the cause.

## The exact patch

Take the [pivot equations with softening dipoles](pivot.md#a-testable-material-extension)
unchanged: s = 0.5, ζ = 0.85, Ps = 1. With the pivot on, each Cartesian component obeys
s ∂tt E − ΔE = −∂tt p. Try a field that turns uniformly.

```text
E = f(r) (cos ωt, sin ωt, 0)       p = −P(r) (cos ωt, sin ωt, 0)
f'' + 2f'/r + ω² (s f − P) = 0     f = P (ω² − ω₀² F(P)) / g
F(P) = 1 − ζ + ζ / (1 + P²/Ps²)
B = (−f_z cos ωt, −f_z sin ωt, f_x cos ωt + f_y sin ωt) / ω
Π = (f_y cos ωt − f_x sin ωt) / ω
```

|p| never changes at a point, so there are no harmonics to radiate. This solves the
full nonlinear equations, with one ordinary differential equation left to integrate.
Far out, P/f is the small-wave value and f decays exponentially. Near the centre strong
light softens the dipoles and s f > P, so the medium is transparent. Solutions need
1.15 < (ω/ω₀)² < 2.

The energy flow shows what the pivot does.

```text
E × B alone      f (f_x cos ωt + f_y sin ωt)/ω · (sin ωt, −cos ωt, 0)     sloshes
E × B + Π E      −(f f'/(ω r)) · (−y, x, 0)                          steady circles
```

[Williamson (2015), §6](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=11) proposes two
opposing pools of pivot. Here Π does form two equal and opposite pools that turn with the
field. That resemblance is our reading. He does not derive this solution.

| (ω/ω₀)² | Turns per T₀ | Energy | Half-energy radius, λ₀ | Mean circuit, field turns | Top flow, c | ωJ/U |
|---:|---:|---:|---:|---:|---:|---:|
| 1.30 | 5.70 | 9.441 | 0.191 | 23 | 0.54 | 0.974 |
| 1.60 | 6.32 | 0.374 | 0.132 | 13 | 0.48 | 0.959 |
| 1.80 | 6.71 | 0.105 | 0.129 | 15 | 0.38 | 0.968 |
| 1.85 | 6.80 | 0.078 | 0.133 | 18 | 0.35 | 0.973 |
| 1.90 | 6.89 | 0.058 | 0.142 | 22 | 0.30 | 0.979 |
| 1.95 | 6.98 | 0.044 | 0.165 | 32 | 0.23 | 0.987 |

The circuit is one over the energy-weighted mean turning rate. J is the conserved
angular momentum ∫ [ω P²/g + f (s f − P)/ω]. Along the family dU = ω dJ, which holds
numerically to better than one part in a thousand. The least energy of any patch is
about 0.040, near (ω/ω₀)² = 1.975.

## Three-dimensional tests

All runs use [self_trap_runs.py](self_trap_runs.py) with one dipole group, double precision
and no renewal, drive or friction. Energy uses the solver's native squared samples.
**Spin** is the dipole part ∫ (p × v)_z / g within 0.35 λ₀ of the brightest point, from cell-averaged
fields. Two-cell ripples average out of it, so it separates a turning patch from debris.

**Unpushed, (ω/ω₀)² = 1.80, 100 T₀.** Energy left was 99.99% on 60³ and 100.00% on 80³,
120³ and 160³. A half step and a wider box gave the same.

| Control on 120³ | Energy at 100 T₀ | Spin at 100 T₀ |
|---|---:|---:|
| Pivot off | 96.8% | 0% |
| Dipoles that never soften | 0.6% | 0.2% |

With the pivot off the energy stays, but the rotation has gone by 10 T₀. The remnant has a mean
wavelength of 2.1 cells on both 60³ and 80³, so it is not resolved. Without softening the light leaves.

**Pushed.** Every dipole gets a smooth random displacement and velocity, scaled to 10% of
the central dipole amplitude.

* From 1.30 to 1.75 the patches broke into ripples within 100 T₀. A second push and a
  112³ grid, tried at 1.60, 1.70 and 1.75, gave the same outcome.
* 1.80 is on the edge. On 80³ it kept 96% of its energy at 100 T₀ but broke up before
  400 T₀. On 112³ it was already breaking up at 100 T₀, with 53% of its spin left.
* 1.85 and 1.90 kept 97.1% and 97.6% of their energy and over 99% of their spin at 400 T₀. Only 1.90 has
  been repeated on 112³ for that long, with the same result.
* 1.95 was slowly draining, with 94.3% of its energy and 93% of its spin at 400 T₀.

Surviving 400 T₀ does not prove permanent stability. Patches at 1.30, 1.75 and 1.80 all
looked settled for 50 T₀ or longer first.

**Which light can be held?** The same Gaussian lump with energy 0.15 was launched at 16
frequencies. After 20 T₀ the box held 6% at 1 turn per T₀ and 14% at 2. From 3 to 4.75 it held
48–67%, mostly without rotation. From 5.25 up to 9 it held 93–99% as a turning patch. Strong
launches above the band also settle, by moving down in frequency.

**From pulses.** Circular pulses travel along z at 7.25 turns per T₀, just above the band. No patch is
inserted and the pivot starts at zero.

| Launch | Launch energy | Left at 24 T₀, 96³ | 128³ | 160³ |
|---|---:|---:|---:|---:|
| One strong pulse | 0.264 | 0.167 | 0.173 | 0.172 |
| One weak pulse | 0.030 | 0.002 | 0.002 | 0.002 |
| Two, matching spins | 0.527 | 0.310 | 0.342 | 0.348 |
| Two, opposite spins | 0.527 | 0.345 | 0.355 | 0.364 |

The strong pulse becomes one compact spinning patch moving at about 0.3 c. The weak one
carries less than the least patch energy and vanishes. Opposite pulses pass through each
other and leave two patches with opposite spin. Each pulse makes a patch on its own, so this
is not pair creation. The solver stops softening the dipoles in the absorbing layer. That turns
moving patches back at the ends of the box. The opposite-spin pair meets again after about 16 T₀,
and after that its spins differ between grids.

## What it does and does not establish

* **No double loop.** Energy near the centre needs at least 11 field turns per circuit.
  Williamson's loop needs two circuits in one turn.
* **Photon-like spin.** ωJ/U is 0.96–0.99. An electron would need ½.
* **No net charge.** The two pools of divergence cancel by symmetry.
* **No special mass.** Energies form a continuous range above the minimum.
* **An assumed medium.** Neither Fleming nor Williamson gives this softening law or its
  coupling to the pivot. The conclusions belong to that model.

## Where to go next

1. **Look for a patch with ωJ/U = ½.** Try fields with an extra turn around the axis,
   E = f(ρ, z) (cos(ωt + mφ), sin(ωt + mφ), 0). |p| is still constant there, so these are
   exact candidates too. They are ring-shaped, and closer to Williamson's torus.
2. **Vary the softening and the bare share s.** Fleming's case, where dipoles supply all of
   ε₀, is s → 0. The stop band then widens without limit. Check which conclusions survive.
3. **Give the debris a shortest length.** A weak neighbour coupling would cap the ripples
   and could let broken patches and the old collisions converge.
4. **Move the ends of the box away** so that two patches can part without meeting again.

## Reproduce

From the repository root, with NumPy and double-precision PyTorch. An OpenCL GPU is
strongly recommended. The whole set took about two hours on a Radeon RX 7900 GRE.

```sh
python -m sim.williamson_fleming.self_trap_runs --reuse
python -m sim.williamson_fleming.vortex_lab --ball-only
python -m unittest sim.williamson_fleming.tests.test_self_trap
```

`--reuse` keeps finished runs whose settings match. `--only kick/1.9` runs a few by name and
does not rebuild the archive. `--pack` rebuilds [the archive](output/self_trap.json) alone.
The tests check the patch against every field equation by finite differences.
