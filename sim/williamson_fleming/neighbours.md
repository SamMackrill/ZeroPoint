# Can a conservative torque keep the vortex circulating?

The proposed mechanism has two separate tests. Do neighbouring dipoles keep
rotating in a common direction? Does appreciable energy actually travel round
the axis? The [offline lab](output/vortex_lab.html) compares these questions in
**Neighbours**. **3D tracers** follows energy in the same simulations.

**None of the tested runs established a sustained double loop.** The cell-based spring at strength
0.08 holds energy in the core for longer, but the apparent confinement depends
strongly on how a dipole is represented on the grid. Energy can stay in local
oscillations while barely moving around the axis.

In the lab, start with **Open pairs · 0.08** on the 56³ grid. Move the
time slider from the first to the last window. Compare **Grids** and
**Shells**, then choose **Open edges · matched energy**. To inspect actual
polarisation and energy motion, return to **Open pairs · 0.08**, open
**Late tracers** and switch between **Energy paths** and **Dipoles**.

## What happened

The 86-run sweep used the same launch energy and a common no-bond control.
The strongest circulation and the greatest retention occurred at different
settings. The flow column is the mean over 240–320 T₀, in thousandths of a
turn per T₀ weighted by the fraction of energy left in the core. Positive
follows the initial rotation.

| 56³ at 320 T₀ | Core | Whole box | Signed flow × 1,000 |
| --- | ---: | ---: | ---: |
| No bonds | 41.88% | 42.03% | −0.866 |
| Open pairs, 0.02 | 35.98% | 36.18% | +0.402 |
| Open pairs, 0.08 | 55.45% | 56.91% | −0.070 |
| Orientation, 0.045 | 34.42% | 34.61% | +0.131 |
| Orientation, 0.20 | 34.38% | 79.55% | −0.029 |

**Circulation.** Open pairs at 0.02 won on 56³, but its score in the same
window on 88³ was −0.458 in these units. At 560–640 T₀ on 88³ it retained
18.80% at the endpoint and averaged +0.00026 turns per measured cycle.
Reassigning every local current to point forward at its observed speed
would give 0.08235 turns, about 4.1% of the two-turn target. At 0.08 on
120³ the analogous figures were +0.00021 and 0.01370 turns. Among the
60 detailed checks, the largest absolute late net rate was 0.00300
turns per cycle, for a balanced launch with no bonds. The largest gross
rate was 0.11477, for Orientation at 0.045 with 10% gradient variance.

### Does retention converge?

Each entry below is the share of release energy left inside the original
core at 640 T₀. Open pairs and Open edges use strength 0.08. The last
column adjusts the Open edges strength to match the initial bond energy
of Open pairs. All columns start with the same total energy.

| Fixed box | No bonds | Open pairs | Open edges | Matched edges |
| --- | ---: | ---: | ---: | ---: |
| 56³ | 28.16% | 53.24% | 5.79% | 6.95% |
| 72³ | 26.21% | 43.65% | 5.01% | 5.29% |
| 88³ | 24.59% | 45.78% | 8.36% | 8.28% |
| 104³ | 24.19% | 45.17% | 10.82% | — |
| 120³ | 23.75% | 44.24% | 12.53% | — |

Open pairs passes the one-percentage-point retention screen on the last
two refinements, changing by 0.61 and 0.92 points. Open edges still changes
by 2.46 and 1.71 points. The two estimates differ by **31.71 points on
120³**. The apparent plateau for Open pairs alone cannot establish a
common continuum result.

On 56³, halving the time step gives 53.35% for Open pairs and 5.78% for
Open edges. Repeating the original step with 64-bit arithmetic gives
52.70% and 5.72%. In the wider box at the original spacing the two
values are 49.16% and 5.77%. The cell model still shows sensitivity
to the boundary. The large difference between the models persists
under all three checks.

**Storage.** A high whole-box total can hide a spreading pulse. At 640 T₀,
Orientation at 0.20 on 88³ still had 86.92% inside the box and only 13.22%
inside the core. For Open pairs at 0.08 on 120³, the corresponding values
were 53.56% and 44.24%. The core lost another 0.43 percentage points in
the final window. The electromagnetic field averaged 4.46% of core energy
in that window and the bonds contributed 2.29%. The remaining 93.25% was
in local dipole motion and potential energy.

**Sensitivity to spatial averaging.** On 120³, averaging the edge velocities
before squaring hid 2.7% of core dipole kinetic energy at release, 86.8%
at 80 T₀ and 90.8% at 640 T₀ for Open pairs at 0.08. The initial discrepancy
shrinks with refinement. The late discrepancy persists. This diagnostic is independent of the
retention calculation, which counts the original edge energies. On 56³,
the same interaction retained 53.24%. Adding 1%, 10% and 100% of the
gradient variance term described below reduced this to 42.10%, 17.62%
and 0.0065%. Open edges removes cancellation from the interaction without
adding a spring between unopened pairs. Its disagreement with Open pairs
survives matching the starting bond energy.

**Visible motion.** In the 56³ Open pairs 0.08 recording, all 64 dipoles
in the displayed plane had positive axial spin at 20 T₀. At 640 T₀ there
were 28 positive, 30 negative and six weak signals. The sign display uses
the axial component of `C p × C v` divided by the product of their lengths,
with an approximately 5% dead band. The 8 × 8 plane at z = 0.15 λ₀
illustrates a local slice. The 3D core statistics use all cells in the
measuring sphere. Among resolved, surviving 3D energy paths the median
absolute net winding fell from 0.740 turns over the first 80 T₀ to 0.013
over the last 80 T₀. Open edges at 0.08 gave 1.331 and 0.012 turns.
These are different cohorts and each window spans many dipole periods.

**Integration and power checks.** In 13 closed-box tests of 80 T₀ each,
halving the step reduced every peak sampled energy error. Across the six
principal settings it stayed below 0.0026% at the original step. At the
extreme Open edges strength of 1 the peak fell from 0.1541% to 0.0393%.
For the launch window of Orientation at 0.20, power integrated on a
sphere underestimated the core loss by 3.045 percentage points. The
independent grid-face balance reduced that discrepancy to 0.0053 points.
The lab offers both boundary estimates. The visual trajectories use the
centred current and the one-cycle test below repeats with both currents.

### A control that does converge

[A separate test](wave_check.py) launches the same smooth circularly
polarised travelling wave on both grids of field locations. It uses one
wavelength in a periodic box of side 1, unit opening, strength 0.08 and
double precision. The analytic initial data are independent of resolution.
The solver evolves freely for one period. We unwrap the measured polarisation
phase from 16 observations and use the actual elapsed time. Energy speed
is the mean forward power per unit area divided by mean energy density
at the end. The analytic phase and energy speeds are 0.449781 c and
0.120357 c respectively.

| Grid | Open pairs phase error | Energy speed error | Open edges phase error | Energy speed error |
| --- | ---: | ---: | ---: | ---: |
| 8³ | 0.990% | 5.335% | 0.818% | 4.184% |
| 16³ | 0.249% | 1.763% | 0.201% | 1.472% |
| 32³ | 0.062% | 0.465% | 0.050% | 0.392% |
| 64³ | 0.016% | 0.118% | 0.012% | 0.100% |

The finer grids reduce both relative errors by about four per doubling,
consistent with second-order convergence on this solution. The wave
remains smooth and has no envelope or absorber. It tests transport
independently of the confinement question.

For the analytic check, set `p = A (cos θ, sin θ, 0)`, `θ = kz − ωt`,
`q = A²`, `w = q/(1+q)` and `ω₀ = 2π f₀`. The restoring coefficient is
`H = ω₀² (1 − ζ + ζ/(1+q)) + c_d² k² d(q w²)/dq`. For the lower positive
frequency branch solve `ω² (s + g/(H − ω²)) = k²`. Then
`E = e p`, `e = (H − ω²)/g`, `D = p + s E` and `B = (k/ω) ẑ × E`.
The forward electromagnetic and bond currents sum to
`q k e²/ω + q c_d² w² k ω/g`. The energy density is
`q (s + k²/ω²) e²/2 + [q ω² + ω₀² ((1 − ζ) q + ζ log(1+q)) + q (c_d k w)²]/(2g)`.
The two discretisations target this same continuum law.

## What changes in the model

[Review S4](../../docs/planned-experiments/williamson-fleming-plan.html#s4)
points out that drag between rotors dissipates energy. [Figure 07 of the field
guide](../../docs/fleming-field-guide.html#turn) illustrates a possible preference
for like ends of neighbouring dipoles to turn together. The illustration omits
the two unlike interactions and does not supply a coupling coefficient.
Here we test a local alignment preference in the existing uncharged,
three-dimensional Yee–Lorentz medium. This is a phenomenological test. It does
not compute a microscopic Coulomb energy, add a second electromagnetic force,
or implement a sequence of counter-rotating photon pairs.

Let `p` be polarisation on the Yee edges, `v = dp/dt`, `h` the mesh spacing,
and `g = (2π f₀)² (1 − s)`. The original spring couples parallel components on
neighbouring edges. For a vector interaction we first form `A = C p` by averaging
each component over the four parallel edges of its cell. Let `B` be the
corresponding vector one cell away and `w(A) = |A|² / (1 + |A|²)`. This uses
the solver's own opening scale, Ps = 1.

For each positive-axis link the added energy density is
`c_d² Φ(A, B) / (2 g h²)`. Each link is counted once.

| Name in the lab | Cost Φ | What it tests |
| --- | --- | --- |
| Edge spring | Sum of squared differences of corresponding edge components | Original Phase 2c interaction |
| Cell spring | `‖A − B‖²` | Effect of moving the same interaction to cell centres |
| Open pairs | `w(A) w(B) ‖A − B‖²` | Suppress transfer when either neighbour closes |
| Orientation | `2 w(A) w(B) (‖A‖ ‖B‖ − A·B)` | Aligned neighbours may have different openings at zero cost |
| Open edges | Sum of `w_i w_j (p_j − p_i)²` for parallel edge components | Keep the opening dependence without cancelling alternating rows |

For **Open edges**, `w_i = q_i / (1 + q_i)`. The scalar q at each edge
is the sum of the squared component there and the two transverse squared
components averaged from their surrounding edges. This is the self-adjoint
stencil of the solver's existing dipole potential. This variant squares
**before** averaging and takes differences on the original edges. Open
pairs and Open edges approach the same energy functional on smooth fields.

The last three laws have finite forces at zero opening. Their weights and exact
functional forms are hypotheses. The strength `c_d` is a small-amplitude wave
speed in units of c for a bare edge spring. In the nonlinear variants it sets
a coefficient and the propagation speed depends on the state. A preference
for parallel orientations does not guarantee a common sense of rotation.

### Force and power

Write `a = ∂Φ/∂A / 2` and `b = ∂Φ/∂B / 2`. Forces include derivatives of
**both** activation weights. Sum the half-gradients incident on each cell
and apply the transpose C* to put them back on their original edges. The
acceleration is that result times `−c_d²/h²`. There is no forced alignment,
fixed angular velocity or preferred sign. In the orientation law the pair
torques are equal and opposite before projection to edges.
For Open edges, apply the transpose of the squared-component stencil to
the derivatives of both weights and then differentiate each squared edge
component. The current includes the work reassigned by this operation.

The energy map gives half the link energy to each endpoint. Positive power
per unit area flowing from A to B is
`c_d² (a·V_A − b·V_B) / (2 g h)`, with `V = C v`. The edge spring reduces to
`−c_d² (p_B − p_A)(v_A + v_B) / (2 g h)` on each parallel component.
[The implementation](neighbour_bonds.py) also redistributes the cell force's
work across its four incident edges, averaging both possible orders around
the face. Without this correction the total energy can agree even when the
local continuity equation fails.

The usual transport estimate adds this bond current to the centred
Poynting vector. An [independent face calculation](power_balance.py) multiplies
the electric and magnetic fields on shared edges before averaging the
products. It includes the redistribution of the softened potential between
different edge components. For arbitrary fields in an undamped box,
`du/dt + div J = 0` holds cell by cell in continuous time. Tests differentiate
the solver's energy map along the actual equations of motion and compare it
with the discrete divergence. A locally conserved current is still not unique.
The two angular estimates check sensitivity to the choice of current.

### Where a numerical trap can appear

If adjacent rows of an edge field alternate in sign, C can make the field
vanish. A cell interaction then sees no difference while the Yee energy map
still counts every edge. The lab reports the fraction of dipole kinetic energy
hidden by this averaging at each checkpoint. It is
`1 − Σ|C v|² / Σ C(|v|²)` inside the core, where the sums include all components.
This is a resolution diagnostic. The original energy has not been lost.

The variance check adds a fraction λ of the **edge spring energy minus cell
spring energy**, with its exact force and power. The difference is a sum of
nonnegative local variances of gradients and scales as h² for smooth fields.
With λ = 1, the cell spring recovers the original edge spring. In other laws,
this check changes the finite-grid equations and can open a path out through
weakly polarised regions. A large response warns of sensitivity. It does not
by itself identify how much of the original retention was physical.

## How the comparison works

Every open run uses the narrow matched vortex, width 0.12 λ₀, bare share 0.2,
dipole frequency 0.7, softening 0.85, release energy 5.3 and fixed measuring
radius 0.45 λ₀. Each run starts from a fresh field. The only damping in the
open runs is the 0.93 λ₀ boundary layer. There is no drive, energy hold, pair
renewal or imposed charge. T₀ is the suite's reference period.

1. Measure the uncoupled control and 17 nonzero strengths for each of five
   laws on the 56³ grid to 320 T₀. Compare the last 80 T₀ of that screen.
   The four strengths above 0.30 extend the initial screen. Open edges was
   added after the cell-averaging sensitivity appeared. The follow-ups
   below use fixed choices from the original four laws.
2. Follow the best signed transport among open pairs (0.02) and orientation
   (0.045), the strongest retention among open pairs (0.08) and a case with
   unusually high whole-box energy (orientation 0.20). The cell spring at 0.03,
   open pairs at 0.10 and eight weak edge springs provide additional controls.
   Follow-ups start at release and continue through 640 T₀.
3. Compare 56³, 72³ and 88³ at fixed box side 3.36 λ₀. Extend the uncoupled,
   Open pairs and Open edges 0.08 comparison through 104³ and 120³.
   The wide 72³ box has side 4.32 λ₀ and keeps the original spacing of
   0.06 λ₀. Refining at fixed
   box size also changes the stable time step. Separate checks halve that
   step, repeat in double precision, or negate the launch velocity and
   magnetic field while leaving polarisation and electric displacement fixed.
4. Check launch mismatch by solving `Σ (|v|² + p·dv/dt) = 0` at the same
   release energy. This cancels the initial curvature of the total squared
   dipole opening. It is a necessary condition for constant total squared
   opening, and is insufficient to establish a periodic mode. Each new
   launch speed also has a control with the bonds removed.
5. Match the initial bond energy as well as total release energy on the first
   three grids. Apply both bond operators to the same Open pairs launch.
   Multiply 0.08 by the square root of their unscaled energy ratio (cell
   over edge). This gives edge strengths 0.073192978, 0.075747254 and
   0.077096821. This matches the **whole-box** initial bond energy. Small
   differences remain in how the bonds straddle the measurement boundary.
   Independent single-precision CPU launches matched the two whole-box
   bond fractions within 10⁻⁸ of release energy on all three grids.
6. Close the box and measure total energy at the original and half time steps.
   These spatially periodic runs check integration error only. No confinement
   result is inferred from reflected or recirculated energy.

### What is being measured

For the two local angular directions, split the signs of
`(x S_y − y S_x) / max(x² + y², h²/4)` **before** summing over the core and
multiplying by `h³/(2π U_core)`. Denote the two nonnegative rates by A and B.
For a reversed launch the labels swap. The screening score is
`mean((A − B) U_core / U_release)`. This stops a near-empty core with a high
speed from winning. Windows touching a core fraction below 10⁻⁶ omit ratios.

- Net turns per measured cycle use `mean(A − B) / f`. The dominant dipole
  frequency f is measured over 560–640 T₀ with the suite's core probes, a Hann
  window and a zero-padded spectrum. A broad spectrum weakens the meaning of a
  single period. The archive includes the fraction of power near the peak.
- Gross turns use `mean(A + B) / f`. This is the most net flow possible by
  reassigning signs at the **recorded** magnitudes. It is not a bound on a
  different solution. The intermediate `mean(|A − B|) / f` separates opposing
  local currents from reversals of the whole pattern.
- The launch share of spin uses the positive and negative axial parts of
  `C p × C v` separately. Neighbour alignment is the mean cosine between
  adjacent three-component spins with both cells in the core, weighted by
  the product of their magnitudes. Both diagnostics can miss unresolved
  motion. A spin is an internal dipole rotation, whereas the angular current
  measures transport of energy about the fixed axis.
- Core and box fractions use the native stored energy. Positions are relative
  to the original centre. Each 80 T₀ window includes both endpoints on a
  0.5 T₀ clock, rounded to the nearest solver step. Display curves retain the
  10 T₀ snapshots. The archive stores full-window means computed before this
  reduction. Separate tracer recordings sample the fields 32 times per T₀.

### Does a marker really turn twice?

The [experiment plan](../../docs/planned-experiments/williamson-fleming-plan.html#s10)
asks for an independent winding check. The screening score is a current
integral. A persistent double loop would also require at least 80% of the
initial weight to wind twice in the same direction within ±0.1 turn in
one measured period. The separate localisation threshold is 50% retained
and less than 10% rms radius drift over ten periods.

[The one-cycle test](winding.py) seeds 256 equal-weight markers from the
core energy at each of eight starts. With measured period P, start j uses
`560 T₀ + j (2 + 1/8) P`, for j from 0 to 7. This samples different phases
over the late evolution. Clocks round to the nearest solver step. These
are repeated observations of the same run. They are statistically dependent.

The table shows the **largest absolute winding reached at any point**
by a resolved marker during one measured period. Each entry takes the
maximum over all eight starts, two currents and two time resolutions.
All entries are in turns.

| Interaction | 56³ | 72³ | 88³ |
| --- | ---: | ---: | ---: |
| No bonds | 0.113 | 0.200 | 0.284 |
| Open pairs, 0.02 | 0.205 | 0.237 | 0.201 |
| Open pairs, 0.08 | 0.046 | 0.052 | 0.050 |
| Open edges, 0.08 | 0.039 | 0.038 | 0.035 |

Three additional 56³ checks gave 0.124 turns for Orientation at 0.045,
0.084 at 0.20 and 0.051 for Open edges with matched starting bond energy.
Across the **120 starts** in all 15 cases, no resolved path reached 1.9
turns in either direction. Even treating every excluded path as a success
gave at most **17 of 256** in any start. The 128-step runs resolved 29,929
of 30,720 paths for the centred current and 29,911 for the face current.
These two counts come from the same seeds.

To see the difference, open [the 720° loop](output/double_loop.html),
select **Compare run** and choose **No bonds · 88³**. **Jump to peak**
shows the largest measured displacement, 102.1° from the start. At the
end of the same period the displacement was 101.5°. The reference has
completed 720° by then. The measured path is marker 166 at the third start
(575.909–579.653 T₀), using the face current at 128 steps per period.
For **Open pairs · 0.08 · 56³** the most any resolved marker moved around
the axis was 16.7° in the opposite direction, even though the core still
held 53.24% of release energy at 640 T₀.

Each run stores the full sequence of solver times and positions for the
marker with the largest absolute excursion. These are deliberately
extreme examples. The graph accumulates signed changes in azimuth from
those 3D coordinates. The table above and the graph both use the
unquantised paths. Playback interpolates between samples using their
actual times. The reference is the plan’s constructed torus curve, and
the simulation has no imposed toroidal guide. The two panes share a
fraction of one cycle, with independent lengths and time units.

Each marker integrates `dx/dt = J/u` using midpoint steps and trilinear
interpolation of J and u before division. Repeat with 128 and 64 steps per
period, using both the usual centred current and the average of opposite
face currents. Start all four comparisons from identical positions.
Count signed turns before any display quantisation. Exclude paths leaving
the core, falling below the density floor (10⁻⁶ of the initial local volume
peak), or passing within half a cell of the axis, including between step
endpoints. Retain all 256 markers in the denominator.

The test records how many end within tolerance in each direction, the
maximum absolute winding at any step and how many paths ever reach
1.9 turns. Counting all excluded paths as successes as well gives the
most generous possible count from these records. The threshold is 205
markers **in one start**. Passing would still require the plan's crossing,
position and signed field return checks. Synthetic rotations test both signs,
a single turn, a static field and a reversal.

### Limits of the result

The vortex runs are three-dimensional, with fixed dipole sites, one dipole
per edge and an uncharged, prepared vortex. They measure circulation about
the original z axis. A freely translating centre and a self-consistent
charged state would require additional tests. The large sensitivity to
spatial averaging makes a continuum interpretation of the late cell
oscillations unsafe. Nor does resolving the energy budget prove that the
current is unique or that a marker is a material particle.

The travelling wave provides a reusable reference for future interactions.
A physical length scale for any extra interaction should come from its
proposed mechanism. Fitting a coefficient to maximise retention on a
single grid would leave the resolution problem open.

## Reproduction

From the repository root, regenerate the studies and the standalone lab with

```powershell
python -m sim.williamson_fleming.run_neighbours
python -m sim.williamson_fleming.vortex_lab
python -m unittest discover -s sim/williamson_fleming/tests
```

The first command runs the full experiment. For one case, use
`python -m sim.williamson_fleming.run_neighbours --stage check --only active56`.
The stages are `screen`, `weak`, `check`, `closed`, `wave`, `winding`, `pack`, `paths`
and `planes`. Run `check` before `winding` for the same case. The separate
`balance` stage verifies the stored launch speeds and matched bond strengths.
Complete histories stay local under `__pycache__/neighbours/`. The `pack` stage writes
[neighbours.json](output/neighbours.json) with the common configuration,
per-case changes, profiles and summaries. The tracer runs are separate
`output/tracers_*.json` files. The [dipole plane archive](output/dipole_planes.json)
stores the signed vectors and spin from independent replays at the same
clock. The lab builder checks their core energies against the tracer runs
at every 10 T₀ checkpoint. Use `--reuse` to resume the same
version after interruption. Rerun affected cases after a solver change. The
lab generator's own `--reuse` flag reuses its eight original field captures.
The CPU and OpenCL implementations agree over short runs. Phase and weak late
signs can differ across devices and precisions in long nonlinear evolutions.
