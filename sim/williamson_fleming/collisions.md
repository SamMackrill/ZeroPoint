# Test A2 · Can colliding light leave two circulating cores?

Open [Pair creation](output/collision_lab.html) or [the same experiment in the Vortex lab](output/vortex_lab.html#creation).
Both work offline. Start with **Play**. Use **Overlap** and **720° curl** to inspect
the proposed formation step. Then try **Wave overlap**, **3D tests**, **Two cores?**
and **Turns** to see how much of that picture the field model actually produces.

**Result.** Two packets leave more energy near the collision than the solo
controls in the strongly nonlinear medium. The apparent separation of the two
brightest regions changes with the measuring box. No resolved energy marker
completes even one revolution about the tested axes in either measured period.
The largest excursion at 23–24 T₀ is **12.14°**. The amount of retained energy
still varies substantially with the mesh.

## What can happen in a two-photon collision?

In linear Breit–Wheeler production, one photon from each beam supplies the
energy and momentum for γ + γ → e⁻ + e⁺. For photon energies E₁ and E₂ and
the angle θ between their directions, the energy in the centre-of-momentum
frame is

    W² = (E₁ + E₂)² − c² |p₁ + p₂|² = 2 E₁ E₂ (1 − cos θ).

The minimum W is 2 mₑc² ≈ 1.022 MeV. Two 720 keV photons supply 1.440 MeV
head-on and only 1.018 MeV at 90°. The remaining energy in the latter case
must carry the initial momentum. At the threshold the outgoing momentum in
the centre-of-momentum frame and the cross section both vanish. Above it, a
pair is possible. The photons can also pass through each other.

[Pair event](collision_physics.js) uses a selected centre-of-momentum exit
angle and opposite momenta of magnitude √[(W/2)² − (mₑc²)²] / c, then boosts
both particles into the lab frame. Its curve uses the unpolarised cross
section in [Esnault et al., Eq. 2](https://arxiv.org/pdf/2103.09099#page=3)
and the [2022 CODATA constants](https://physics.nist.gov/cuu/pdf/JPCRD2022CODATA.pdf).
This is an effective area. Predicting a yield would require the beams’ photon
distributions and overlap. The selected direction illustrates one allowed
outcome without sampling an angular distribution.

### Where the proposed vortices enter

- [Williamson and van der Mark (1997), §7](https://fondationlouisdebroglie.org/AFLB-222/MARK.TEX2.pdf#page=22)
  discuss two head-on photons of equal energy and matching helicity. A twisted
  standing wave could disperse or, in their proposal, turn into a pair.
- [Williamson (2015), Fig. 2](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=9)
  depicts opposite curls **in momentum space**.
  [Section 6](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=11) proposes
  opposite concentrations of a field called p-vot to bend the light into
  double loops. The lab pauses the event and draws this hypothesis at
  enlarged scale. Its timing and the imposed closure are illustrative.
- [Fleming (2012), *The Zero-Point Universe*, PDF pp. 45–46](../../docs/papers/Book%20-%20the-zero-point-universe.pdf#page=45)
  describes a composite photon interacting with matter that can take up
  momentum. This differs from a collision of two free photons.

These original collision runs use only dipoles and electromagnetic fields.
They disable the [optional pivot](pivot.md). Neither model includes a
charged particle source or quantum transition. The amplitude
slider in the wave exercise and packet amplitudes in the runs have no calibration
in keV. Selecting the proposed loops never seeds them in a simulation.

## Which part can linear waves explain?

**Wave overlap** adds two circular plane waves propagating along ±z. Helicity
is defined relative to each wave’s direction. In units where c = ε₀ = 1,
Bᵢ = k̂ᵢ × Eᵢ. For incident electric amplitudes 1 and r, the normalised flux
S_z/u = (1 − r²)/(1 + r²) vanishes for equal beams, for either helicity.
With matching helicity the signed E · B is uniform along z at any given
instant. With opposite helicity it alternates in space and averages to zero
over a wavelength. A zero spatial average can hide strong local alignment.

The finite vacuum packets show the same distinction. At maximum solo overlap,
the signed and unsigned integrals of E · B divided by launch energy are
0.700 and 0.723 for matching helicity, and approximately 0 and 0.516 for
opposite helicities. Yet the joint fields in vacuum agree with the linear sum
to within 4 × 10⁻⁷ in the norm below. A standing pattern and a large E · B
are therefore poor tests of trapping by themselves.

## How to isolate the interaction

[The generator](collisions.py) uses [the 3D solver](solver_3d.py) three ways
for each comparison. It evolves packet A alone, packet B alone and then both
together on the same clock. The forward packet is shared between helicity
choices. The starts are circular Gaussian packets centred at z = ±0.675 λ₀
with transverse and longitudinal widths 0.36 and 0.198 λ₀. A discrete
Helmholtz projection enforces the divergence constraints. The material starts
with its corresponding polarisation. Evolution is free after launch.

The box side is 4.32 λ₀, including a 0.81 λ₀ absorbing layer on each side.
Measurements use the fixed central cube |x|, |y|, |z| ≤ 1.08 λ₀. T₀ denotes
the incident period and λ₀ = c T₀. The main recordings use 64³ cells and
single precision. With dipoles, electric share s = 0.5, ω₀ T₀ = 10π and
γ = 0. The softening law uses ζ = 0.85 with amplitude A = 1 or 3.
The default strong case uses A = 3, zero relative phase and no renewal.

For F = E or B, form ΔF = F_AB − F_A − F_B **before** squaring. The
**Interaction** map projects the corresponding local quadratic density.
The reported field difference is

    D(t) = √[ ∫ (s |ΔE|² + |ΔB|²) dV / (2 U₀) ].

U₀ is the joint total launch energy. D is a dimensionless field amplitude.
The **solo sum** adds the two independently measured energy maps. Cross terms
in the joint energy can make it differ from the solo sum even when D = 0.

| 64³, matching helicity | Peak D | Cube at 8 T₀ | Solo sum | In dipoles |
|---|---:|---:|---:|---:|
| Vacuum | < 0.000001 | < 0.001% | < 0.001% | 0 |
| Linear dipoles | < 0.000001 | 0.019% | 0.019% | 0.013% |
| Softening, A = 1 | 0.070 | 0.065% | 0.049% | 0.047% |
| Softening, A = 3 | 0.779 | 8.668% | 7.037% | 6.258% |
| A = 3 with renewal | 0.777 | 7.598% | 7.099% | 5.428% |

All percentages use U₀. The strong phase sweep at 0°, 90°, 180° and −90°
left 8.36–9.16% for matching helicity and 9.34–9.99% for opposite helicity.
The four-group renewal control has a net energy input of 2.37% and 4.11%
respectively. The later core and path tests use the run without this input.

Native Yee edge and face energies are formed before spatial averaging. The
angular flow and field norm use simultaneous centred fields. The largest
fractional imbalance in the whole-domain audit, including the solo runs,
was 0.000101 or less after accounting for absorption and renewal work.
Energy leaving the central cube can remain elsewhere in the domain.

## Are there two cores?

**Two cores?** follows the strong zero-phase runs to 24 T₀ on 64³ and 80³.
At each sample the program searches all pairs of disjoint, grid-aligned
boxes of side 0.54 λ₀ inside the measurement cube. It maximises the energy
in the weaker member. Every disjoint pair separates along at least one axis.
Rolling sums and maxima on either side of every possible cut give the optimum
without imposing an axis of separation. The search can split a single lump.
Touching boxes are allowed, and their labels follow position, so a box can jump
between samples.

The signed rates integrate (x S_y − y S_x) / [2π (x² + y²)] around a +z axis
through each box centre and divide by its energy. At 24 T₀, matching helicity
gives opposite signs and touching boxes on both replay grids. Opposite
helicities give the same sign in both boxes and a gap. On 64³ with matching
helicity the weaker box contains 1.391% of U₀, versus 0.598% for the same
search on the summed solo maps. Changing the box width to 0.27 λ₀ opens a
0.135 λ₀ gap in that same joint energy map. The gap alone cannot count cores.

## Does energy actually go round?

[The path experiment](collision_paths.py) independently reruns four meshes
and both helicities. At 7 and 23 T₀ it locates the best two 0.54 λ₀ boxes,
freezes their centres and launches 256 energy-weighted markers in each
inscribed sphere. Each follows dx/dt = S/u with S = E × B and total energy
density u. The midpoint integrator interpolates S and u separately before
division. It samples 128 intervals per T₀ at the nearest solver steps, then
checks every second sample using the same starts.

A marker must stay in its sphere, above the low-density cutoff (10⁻⁶ of the
starting patch peak) and farther than half a cell from its axis, including
between successive positions. **Peak** means the greatest absolute displacement
in unwrapped azimuth from the starting direction, including excursions that
later reverse. It does not add backtracking to forward travel. The [winding
test](winding.py) allows 1.9 to 2.1 turns. Reaching 684° would be a first
screen. Closure would also require position and field return.

| Grid | Helicity | Cube at 8 T₀ | Cube at 24 T₀ | Weaker box at 24 T₀ | Gap at 24 T₀ (λ₀) | Peak 7–8 T₀ | Peak 23–24 T₀ |
|---|---|---:|---:|---:|---:|---:|---:|
| 48³ | Same | 5.96% | 3.49% | 1.26% | 0 | 16.08° | 6.29° |
| 48³ | Opposite | 7.11% | 3.11% | 1.11% | 0 | 11.90° | 3.18° |
| 64³ | Same | 8.67% | 3.73% | 1.39% | 0 | 18.74° | 4.74° |
| 64³ | Opposite | 9.34% | 2.56% | 0.79% | 0.405 | 36.29° | 6.26° |
| 80³ | Same | 11.78% | 4.53% | 1.41% | 0 | 20.81° | 5.27° |
| 80³ | Opposite | 15.10% | 3.52% | 0.92% | 0.324 | 40.33° | 6.03° |
| 96³ | Same | 13.69% | 5.66% | 1.46% | 0 | 21.89° | 7.19° |
| 96³ | Opposite | 17.31% | 4.84% | 1.02% | 0.225 | 27.29° | 12.14° |

In the first interval 3,303 of 4,096 markers stayed resolved. In the second,
3,881 of 4,096 did. None of those resolved paths reached the screen. Halving
the sampling frequency changed each run’s peak by less than 0.27°. The
synthetic rotating-flow test in [the tests](tests/test_collisions.py) verifies
that the same procedure can recover 720°.

### Could a tilted axis hide the motion?

The two side views show the z motion missing from the end view. They also
report the cumulative length of each displayed 3D path. Although interpolation
allows us to follow a marker through fractions of a cell, subcell features on
a magnified path do not establish subcell structure in the fields.

There is a useful check independent of the choice of axis. Consider a
stationary straight axis anywhere in the volume. Along a path segment with
distance ρ from this axis, the line element obeys ds ≥ ρ |dφ|. If the axis
stays at least h/2 away, where h is one cell width, a path turning through
1.9 revolutions must cover at least **1.9 π h**. This holds even if the path
also moves radially or along the axis. The test includes local markers that
passed too close to the original +z axis for reliable azimuth measurements.
It bounds the recorded polylines, so fast motion between samples could be
missed. A path that travels far enough could still be completely straight.

At 7–8 T₀, **none of 3,532** local paths travelled far enough. The best
ratio of measured length to the minimum for its grid was 52.32%. At
23–24 T₀, **none of 4,010** travelled far enough. The best ratio was
33.10%, with a distance of 0.0889 λ₀ against 0.2686 λ₀ on 96³. Repeating
the test with half as many samples gave maxima of 51.45% and 31.83%.

## What survives the controls?

Opposite helicity retains more energy at 8 T₀
and matching helicity retains more at 24 T₀ on all four meshes. The amount
has yet to converge. Increasing the outer box side from 4.32 to 5.4 λ₀
at fixed spacing changed the 8 T₀ result by at most 0.034 percentage points.
Refining the mesh from 80³ to 96³ at fixed box changed it by at least 1.90
percentage points. Small balance errors and agreement between sampling rates
do not resolve this sensitivity.

The test covers two one-period windows. Moving axes, a different period,
a wider structure or a core outside the central cube could evade it.
The [pivot study](pivot.md) extends this test. It fits a local period from
earlier fields and measures return on later data. It also separates
Williamson’s free pivot equations from an experimental, energy-balanced
coupling to the dipoles. Open the [Pivot field tab](output/vortex_lab.html#pivot)
for both comparisons. The original collision measurements here keep that
coupling disabled.

## Reproduce the experiment

From the project root, [build the standalone page](vortex_lab.py) from the
two tracked archives without running any simulations.

```sh
python -m sim.williamson_fleming.vortex_lab --collision-only
```

To generate the measurements afresh and rebuild both pages, use the
[simulation setup](README.md) and run

```sh
python -m sim.williamson_fleming.collisions
python -m sim.williamson_fleming.collision_paths
python -m sim.williamson_fleming.vortex_lab
python -m unittest discover -s sim/williamson_fleming/tests
```

The first command records 24 eight-period comparisons and four extensions
(70 integrations including solo controls). The second runs eight independent
24-period integrations. Both support `--reuse` to resume the same code version
and `--pack` to assemble complete local caches. For one quick control, append
`--only vacuum` to the first command. This records the two vacuum cases in
the local cache only. The full lab builder also accepts `--reuse` when its
eight earlier field recordings are cached.

- [Collision archive](output/collisions.json) contains the sample columns,
  clocks, configurations, audits, 16 short replays, eight scalar controls
  and four extensions. The volumes average 2 × 2 × 2 cells per displayed
  voxel. Projections and volume layers use a fixed square-root scale per
  recording. Brightness changes only the display.
- [Path archive](output/collision_paths.json) contains counts, centre and
  width checks and the largest resolved excursion path per box. **Export
  CSV** in the lab gives the selected data with solver timestamps. Each path
  uses local coordinates relative to its frozen centre.
- The [physics tests](../../tests/collision-physics.test.ts) check the boost,
  threshold, area, wave fields and volume sampling. The [offline browser
  tests](../../tests/browser/williamson-fleming.spec.ts) exercise the packaged
  lab including playback, controls and exports.
