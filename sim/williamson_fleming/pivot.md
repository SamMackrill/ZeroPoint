# Can two transverse pulses start Williamson’s pivot?

Open the [Pivot field tab](output/vortex_lab.html#pivot) or the
[standalone lab](output/pivot_lab.html). Both work offline. Start in
**Formation** with **Vacuum · no seed**, then compare **Vacuum · supplied Π**
and **Softening · high drive**. **Interaction alone** subtracts what the
two packets would have produced by travelling separately.

**The published free equations keep the pivot at zero for this launch.**
A supplied pivot changes the direction of the energy current. Coupling
the field to the lab’s nonlinear dipoles also generates a pivot from zero.
That coupling is our experiment. It introduces a physical mechanism absent
from the free equations. Neither a signed pattern nor a large current tilt
establishes a trapped electron–positron pair.

## Research handover

**Newer result.** [Trapped light](trapped_light.md) explains why these runs do not settle
and sets the recommended next steps. The 224³ test below is now optional.

Start with **Research handover** at the top of either edition. The three
buttons reopen the selected 3D path, the grid comparison and the final
energy measurements. The data come from the archives listed under
[Reproduce the experiments](#reproduce-the-experiments). The repository
path is `sim/williamson_fleming` on branch
`t3/improve-wf-simulation-convergence`, [PR #108](https://github.com/SamMackrill/ZeroPoint/pull/108).

**Main result.** With matching helicity on 192³, the cube holds
19.65% of launch energy with the pivot and 15.17% without at 24 T₀.
At 128 T₀ those figures are 3.85% and 5.61%. The initial advantage
reverses on all three finer grids. Its duration is highly sensitive
to spacing. Neither the lifetime nor the retained fraction has converged.

Three checks help distinguish the proposed mechanism from the measurements.

* [Formation](output/pivot_lab.html#pivot/formation) compares the collision with two
  independent pulses. Its early pivot signal persists as the grid gets finer.
* [Retention](output/pivot_lab.html#pivot/retention) separates dipoles from
  the fields. Compare the [free packet](output/pivot_lab.html#pivot/free)
  with the [long 3D run](output/pivot_lab.html#pivot/long) before inferring
  confinement. The late total is still sensitive to the mesh.
* [Two turns?](output/pivot_lab.html#pivot/motion) separates a turning current from a
  circulating marker. [Fitting a local period](output/pivot_lab.html#pivot/period)
  and testing the next four launch periods found no resolved double orbit.

### Where to resume

The open question is **which part of the late energy survives finer
spatial resolution**. The pivot run can hold more energy early even
when a single pulse does much the same thing. Start with the same
helicity and one pulse, each with the coupling on and off. The next
proposed grid is 224³ in the same 4.32 λ₀ box. This is a new experiment.
The second command repeats the [boundary check](#moving-the-absorber)
at the spacing of the 128³ reference.

Run from the repository root with NumPy and double-precision PyTorch.
For full runs use a double-precision OpenCL GPU with sufficient memory.

```sh
python -m sim.williamson_fleming.pivot_escape --probe-grid 224 --only 224_on_same 224_off_same 224_on_single 224_off_single --reuse
python -m sim.williamson_fleming.pivot_escape --wider-grid 128 --only 128_on_same 128_off_same --reuse
```

The commands leave the published lab and archives untouched. Under
`sim/williamson_fleming/__pycache__/pivot_escape/`, find one JSON per
run in `probe_224` or `wider_128`. Keep that directory between sessions.
`--reuse` reads completed files and restarts any unfinished run from
launch. Drop it when changing the equations. To work in smaller batches
give `--only` one run key. Without `--only` each grid runs six cases,
including the opposite helicity.

**Time budget.** With the coupling enabled, a 192³ run took about
18 minutes on the test machine (Radeon RX 7900 GRE). It takes about 63,188 steps
for 128 periods, or roughly 447 billion cell updates. The 224³ mesh
has 59% more cells. Allow extra time and memory. During a recording the
terminal reports progress every 24 periods, then the final energy audit
when the file is saved. The intermediate messages are progress reports.
An interrupted run still needs to start from its launch.
To inspect or discuss the existing data, just open the HTML. Rebuilding
the [standalone lab](#reproduce-the-experiments) needs only the six
published JSON files and the source tree, with no simulation rerun.

Read the printed rows at 24, 56 and 128 T₀ alongside **Long run**. All
energies are percentages of that run’s total launch energy. The cube and
inner cube are instantaneous. The last three columns average the preceding
period. `K_long` and `K_short` split dipole motion at λ₀/4. Compare the
224³ results against both 192³ and 160³. Subtract the single-pulse
change (on minus off) from the same-helicity change at each grid. Check
whether that difference persists in the inner cube and in the longer
wavelengths. A rise confined to short waves or to the dipoles alone
would leave the circulating-light interpretation unresolved.

## What the papers specify

[Williamson (2015), Eq. 4](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=6)
introduces a scalar P, called p-vot or pivot. We write Π to distinguish it
from the dipole polarisation **p**. Keeping the six electromagnetic
components and Π, with c = 1 and Q = 0, gives

```text
∂t Π = −div E               ∂t E = curl B − grad Π
div B = 0                   ∂t B = −curl E
u = (|E|² + |B|² + Π²)/2    S = E × B + Π E
```

The last line is [Eq. 8](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=9).
The two current terms are orthogonal, so any local Π E contribution can
tilt **S** relative to **E** × **B**. [Section 6](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=11)
proposes two opposing pools of pivot during pair formation.
[Williamson (2019), §7, Eq. 16 and Figs. 1–2](https://quicycle.com/wp-content/uploads/2020/05/LmIOP3-copy.pdf#page=9)
relates this to a twist, a turn and an overall tumble. The drawn torus is
in field and momentum space. The proposed projection into ordinary space is
spherical. We measure ordinary positions and the current along those
positions. These observables cannot reconstruct that full internal geometry.

### An exact check before simulation

Take the divergence of the electric equation and differentiate the pivot
equation. The divergence of a curl vanishes, leaving

```text
∂tt Π − ΔΠ = 0,     Π(0) = 0,     ∂t Π(0) = −div E(0) = 0.
```

With no boundary forcing the solution is identically zero, irrespective
of pulse amplitude, helicity, interference or **E** · **B**. The same
cancellation holds for the compatible differences on the periodic Yee
grid. The curl of a gradient also vanishes. A supplied Π exchanges energy
with the longitudinal electric field while the transverse waves evolve
independently. A tilted flux in a snapshot therefore need not mean that a
transverse wave has bent into a loop.

There is a stronger restriction for a freely isolated, stationary object.
In this seven-component system each component obeys the free wave equation.
For a time-periodic finite-energy solution on all of three-dimensional
space, every temporal Fourier coefficient is square-integrable in space.
Its spatial Fourier transform can have support only on the sphere
|**k**| = |ω|, or the origin for the static component. Each such set has
zero volume, so every coefficient vanishes. This argument requires a
regular, source-free field over all space. A periodic box, a singular
source, a material response or a different dynamical law changes the
problem.

### What would count as charge?

In [Williamson (2019), §7](https://quicycle.com/wp-content/uploads/2020/05/LmIOP3-copy.pdf#page=9)
the charge-like quantity involves the **rate** of change of the pivot.
For a fixed undamped volume V,

```text
Qeff(V,t) = ∫V div E d³x = −d/dt ∫V Π d³x.
```

If Π returns after one cycle, the time average of this quantity over the
cycle is zero. More generally, with total energy bounded by U, Cauchy–Schwarz
gives |mean Qeff| ≤ 2√(2 U volume(V)) / T over a duration T. This restriction
is for a fixed integration region. A moving boundary adds a flux term.

The unseeded, centred launches also have a half-turn symmetry about z.
Rotating the incoming vector fields by π is equivalent to reversing
their signs. The equations respect both operations, so
Π(−x,−y,z) = −Π(x,y,z) and the two signs have equal integrated squared
amplitudes. This is one reason to inspect **Electric divergence** as well
as **Opposite signs of Π**. In a dipole medium, electric divergence can
include polarisation. No free-charge carriers or quantum transitions
are present in this solver.

### Are the other equations a source?

[Williamson (2015), pp. 8–10](https://eprints.gla.ac.uk/110952/1/110952.pdf#page=8)
also discusses two possible force equations. The following checks are our
reading of their seven-component restriction, with the same Cartesian
derivative and spacetime algebra as Eq. 4.

* For G = Π + F, with F the electromagnetic bivector, (Π − F)G = Π² − F².
  Its scalar and pseudoscalar coefficients are Π² − |E|² + |B|² and
  ±2 **E** · **B**. Their sum of squares is 4(u² − |**S**|²).
  Where that sum is positive, G is invertible, so G(D₄G) = 0 implies
  D₄G = 0. Where it vanishes this argument gives no inverse. The
  degeneracy by itself supplies no unique conversion rule.
* Applying D₄ directly to H = GG†/2 as displayed in Eq. 8, with scalar
  u, electric bivector coefficients **S** and zero magnetic part, gives
  ∂t u + div **S** = 0, ∂t **S** = −grad u and curl **S** = 0.
  Those are additional restrictions on the current. They do not specify
  how two initially transverse waves should feed Π.

[Williamson, *A new theory of light and matter*, p. 5](https://quicycle.com/wp-content/uploads/2020/05/PoS5.pdf#page=5)
explicitly treats the seven-component equation as a possible first
extension. The paper discusses both force conditions beside Eq. 2.13.
We have tested their implications separately since the derivative and
field factors in the algebra need not commute.

The ideal head-on collision gives a useful exact example. Set Π = 0 and
let **a**(z−t) and **b**(z+t) be arbitrary transverse plane-wave profiles.
Then **E** = **a** + **b** and **B** = ẑ × (**a** − **b**). Write A and
B for the magnitudes of the two incident electric waves. Directly,

```text
u = A² + B²            S = (A² − B²) ẑ
4(u² − |S|²) = 16 A² B² .
```

This last expression is **strictly positive wherever both waves are
present**, even for complete cancellation of the net current. There the
first force condition reduces to the free equations. The second is
already satisfied by this solution, since the two intensities propagate
in opposite directions and the current has only a z component depending
on z and t. In particular, raising either amplitude supplies no threshold
for creating a pivot in these equations. This example has infinite
transverse extent. The earlier wave-equation argument also covers the
finite, divergence-free packets in the lab.

### Would the additional magnetic scalar change the result?

[Williamson, Benn and Rudolph, Eqs. 3–4](https://quicycle.com/wp-content/uploads/2024/06/WilliamsonBennMercury_QuantumSpinCoherenceInFourDerived3-Spaces_070124.pdf#page=13)
include a second, pseudoscalar component Q. The constants on the right
are set to zero for an isolated system. The first four lines of Eq. 3
leave the electric and pivot equations above unchanged and give

```text
∂t Q = −div B               ∂t B = −curl E − grad Q
∂tt Q − ΔQ = 0              ∂tt Π − ΔΠ = 0 .
```

The two divergence equations are independent because both curls have
zero divergence. Thus with both scalars zero and both input fields
transverse, neither scalar starts during overlap. The remaining four
lines of Eq. 3 involve A and T. As displayed they do not feed back into
these four equations. This is an analytic check of the isolated field
equations. The lab evolves Π and assumes Q = 0. We also check the two
discrete divergences of curls and the magnetic divergence throughout
the undamped launch in [the solver tests](tests/test_pivot.py).

We found no light-to-pivot source for these initial conditions in the
cited equations. This leaves room for a different interaction law,
additional fields or a different interpretation of internal coordinates.

## A testable material extension

The [original collision experiment](collisions.md) used the nonlinear
dipoles with no pivot. Our extension keeps their dynamics, allows Π to
respond to the divergence of **E** and applies the matching gradient to
the displacement update. In the undamped region,

```text
D = s E + p                   ∂t D = curl B − grad Π
∂t B = −curl E               ∂t Π = −div E
∂tt p = g E − g ∂V/∂p        g = (1 − s) ω₀²

V(p) = ω₀² [(1 − ζ)|p|² + ζ Ps² log(1 + |p|²/Ps²)] / (2g)
u = (s |E|² + |B|² + Π²)/2 + |∂t p|²/(2g) + V(p)
S = E × B + Π E              ∂t u + div S = 0
```

Here s = 0.5, ω₀ = 10π, Ps = 1 and there is one dipole group. No renewal,
friction or kick drives these runs. Work **E** · ∂t **p** cancels between
the field and oscillator energy balances. The extra terms combine into
−div(Π **E**). The material law changes Gauss’s constraint, since
∂t div **D** = −ΔΠ. This is a deliberate hypothesis. There is no
independent free current to enforce a second constraint div **D** = 0.
Speeds use the reference c = 1. The bare wave speed of the medium is
1/√s, so this model makes no claim to relativistic particle kinematics.

Differentiating once more gives two useful checks,

```text
s ∂tt Π − ΔΠ = div ∂t p
s ∂tt E − ΔE = −∂tt p .
```

In the linear, uniform medium a transverse oscillator launch stays
transverse. Amplitude-dependent softening can create divergence through
spatial variations of the restoring force. Even one pulse can then
generate Π. In a linear mode with pivot enabled, all three electric
polarisations have the dispersion relation
k² = ω² [s + g/(ω₀² − ω²)]. With the pivot disabled the longitudinal
oscillator instead has a flat frequency √(ω₀² + g/s). A large amount
of local oscillation can therefore coexist with very little transport.

The [3D solver](solver_3d.py) uses edge fields **E**, **D** and **p**,
face field **B** and vertex field Π. The native discrete divergence is
the negative adjoint of the gradient. The solver uses a symmetric
kick–drift–kick update and the existing variational staggered dipole
potential. The energy integrals share native squared samples among
adjacent cells. For transport, the current uses co-centred fields and
the marker velocity interpolates **S** and u before dividing. That
velocity is a continuum diagnostic on sampled data. Finite cell
averaging can suppress rapidly varying currents. The whole-domain audit
uses the actual energy removed in the absorbing layer.

## Formation controls

The A2 packets start at z = ±0.675 λ₀, approach along z, and have
Gaussian widths 0.36 λ₀ transversely and 0.198 λ₀ axially. Both carrier
phases start at zero. The fields are projected onto the discretely
divergence-free subspace. The initial dipoles follow the solver’s
usual low-frequency dressing. All runs here use double precision.
The high and low amplitudes are 3 and 1 in model units. They have no
calibration to the photon energies in the event calculator.

Each short comparison uses a central cube of side 2.16 λ₀ in a
4.32 λ₀ box unless noted. Periodic runs use no absorption. The open
controls use a 0.81 λ₀ absorbing layer on the periodic grid. Multiplying
**E** by spatially varying damping can introduce divergence even in
vacuum. We record 97 samples over two launch periods, selecting the
nearest solver step independently for each sample.

In addition to the joint run, propagate each incident packet on its own.
The forward launch is shared between helicities. Add the two solo fields
**before** squaring. For each field X, define N(X) = ∫cube X² d³x / (2 U₀)
where U₀ is the whole-domain energy at joint release. The interaction
diagnostic is N(ΔΠ), with ΔΠ = Π₁₂ − (Π₁ + Π₂). Cross terms prevent
adding it to the solo energy to recover the joint energy.

| 64³ launch | Peak N(Π) same | Peak N(Π) opposite | Peak N(ΔΠ) same | Peak N(ΔΠ) opposite |
|---|---:|---:|---:|---:|
| Free vacuum | <10⁻²⁷% | <10⁻²⁷% | <10⁻²⁷% | <10⁻²⁷% |
| Vacuum with supplied Π | 12.333% | 12.333% | <10⁻²⁷% | <10⁻²⁷% |
| Vacuum with absorbing layer | 0.0333% | 0.0326% | <10⁻²⁷% | <10⁻²⁷% |
| Uniform linear dipoles | <10⁻²⁷% | <10⁻²⁷% | <10⁻²⁷% | <10⁻²⁷% |
| Softening, low drive | 0.0977% | 0.1412% | 0.0344% | 0.0581% |
| Softening, high drive | 11.202% | 10.221% | 11.775% | 13.940% |
| High drive with absorbing layer | 11.352% | 10.344% | 11.780% | 13.948% |

In the supplied control each packet carries a signed Gaussian of peak
magnitude half its amplitude, with opposite signs for the two packets.
On the periodic grid the full-box longitudinal electric energy plus
pivot energy varied by at most 0.0065 percentage points of U₀.
The current tilted by up to 28.8° on average, weighted by its magnitude,
even though adding the two solo fields reproduced the joint pivot.

With ζ = 0.85 and high drive, same helicity, the 64³ peak was at
1.791 T₀. At that time the solo sum gave 5.134% and the squared
difference norm was 8.289%. The peak norm of the difference occurred
later. Widening the box to 6.48 λ₀ at the same spacing changed the peak
pivot fraction by 0.00053 percentage points. Halving the integration
step changed it by 0.0154 points. The time of the sampled peak is
limited by the observation cadence.

### Refining the collision

The two maxima in a row can occur at different times. These are the
periodic high-drive runs at fixed physical box size.

| Grid | Peak N(Π) same | Peak N(Π) opposite | Peak N(ΔΠ) same | Peak N(ΔΠ) opposite |
|---|---:|---:|---:|---:|
| 48³  | 11.971% | 10.444% | 12.057% | 12.548% |
| 64³  | 11.202% | 10.221% | 11.775% | 13.940% |
| 80³  | 10.811% | 10.033% | 11.436% | 12.917% |
| 96³  | 10.610% | 9.880% | 10.694% | 11.953% |
| 128³ | 10.466% | 9.893% | 10.135% | 11.307% |
| 160³ | 10.356% | 9.820% | 9.947% | 10.941% |
| 192³ | 10.308% | 9.803% | 9.747% | 10.889% |

Check the entire time series as well as the peak. At the 97 common
observation times, the maximum absolute difference in N(Π) between 160³
and 192³ was 0.060 percentage points for matching helicity and 0.080 for
opposite helicity. For N(ΔΠ) the corresponding differences were 0.200 and
0.110 points. The early response persists on refinement. This only
addresses the first two periods.

The two film planes are central slices. Each stored map uses a fixed
signed square-root scale over all frames and both views, quantised to
eight bits. The solo sum and difference have their own scales. Arrows
sample the two terms of the joint energy current. All numerical
comparisons use the original three-dimensional data.

## What remains after the collision?

**Retention** compares high-drive runs with the material pivot enabled
and disabled. Each starts with Π = 0. The two runs at a given grid and
helicity have identical initial electromagnetic and dipole fields. The
one-pulse control removes the backward packet without rescaling the
forward one. All runs have an absorbing layer. The table gives energy
inside the fixed 2.16 λ₀ cube at the solver step nearest 24 T₀, divided
by the corresponding **whole-domain launch energy**.

| Grid | Same on | Same off | Opposite on | Opposite off | One pulse on | One pulse off |
|---|---:|---:|---:|---:|---:|---:|
| 48³ | 0.2208% | 3.4878% | 0.1885% | 3.1113% | 0.1440% | 1.6966% |
| 64³ | 0.4527% | 3.7321% | 0.3823% | 2.5567% | 0.5486% | 1.9848% |
| 80³ | 1.9414% | 4.5318% | 1.6975% | 3.5230% | 1.5401% | 2.7291% |
| 96³ | 4.1225% | 5.6494% | 4.0546% | 4.8271% | 2.8831% | 3.9282% |
| 112³ | 7.1560% | 7.1803% | 7.0561% | 7.0125% | 4.8288% | 4.9877% |
| 128³ | 10.4108% | 9.1066% | 12.0768% | 9.0022% | 7.9661% | 6.5965% |
| 160³ | 16.6081% | 12.5403% | 18.1487% | 13.5186% | 13.1145% | 10.1887% |
| 192³ | 19.6517% | 15.1723% | 21.4445% | 16.0764% | 16.2500% | 12.8235% |
| 192³ half step | 19.6790% | 15.0987% | 21.4322% | 16.1888% | 16.1394% | 12.7355% |

The pivot increases retention on the finest grids and decreases it on
the coarser ones. At 192³, matching helicity, the increase is 4.4794
percentage points. The one-pulse control already gains 3.4265 points.
In **Change from the second pulse**, compare the extra retention due to
adding the backward packet. At 192³ the change is +3.4017 points with
the pivot and +2.3488 without. The difference between those changes is
+1.0529 points. At 160³ it was +1.1421 and at 128³ it was −0.0654.
The comparison includes any interference, dressing and nonlinear effects.
It does not count created particles.

At the 64³ spacing, widening the domain to 6.48 λ₀ changed same-helicity
retention with the pivot by 0.0096 points. Halving the integration step
changed it by 0.0040 points. On 192³, halving the step changed the
same-helicity pivot result by +0.0273 points and the opposite-helicity
result by −0.0124 points. The 160³ to 192³ spatial change at fixed
domain was +3.0436 points for matching helicity. The nearest solver
times were 24.000632 T₀ and 23.999620 T₀ for full and half steps.
For all six 192³ comparisons the largest absolute time-step difference
was under 0.1124 points at the final sample and under 0.1254 over the entire record.
The much smaller difference attributed to adding a second pulse is
more sensitive in relative terms. The matching-helicity contrast
changes from 1.0529 to 1.1764 points with the smaller step. For opposite
helicity it changes from 1.9416 to 1.8395 points.

The largest whole-domain imbalance across the long runs, including the
measured losses in the absorber, was below 0.005% of launch energy. A
balanced energy audit can coexist with a poor spatial approximation.

**Grid vs time step** shows when the measured retention starts to
separate. The 128³, 160³ and 192³ runs use exactly the same sample times
and integration step. Choose a tolerance and press **First crossing**
to find the first recorded absolute gap above it between 160³ and 192³.
With the pivot on, the maximum gap over the first two periods is
0.037 percentage points for matching helicity and 0.021 for opposite
helicity. Both first exceed 0.5 points at 9.000 T₀ and 1 point at
11.500 T₀. For matching helicity with the pivot off, the 0.5-point gap
appears at 7.250 T₀. These are sampled comparisons. Agreement between
two finite grids cannot by itself bound the error in the continuum limit.

### Where is the stored energy?

On the 192³ grid at the final sample, the matching-helicity pivot run
held 18.5410% of the launch energy in dipoles, 0.8756% in the electric
and magnetic fields and 0.2352% in Π. The dipoles held 94.35% of what
remained. **Fields only · compare grids** shows that the combined
electromagnetic and pivot fraction actually fell, from 1.5238% with
the pivot disabled to 1.1108% with it enabled. Opposite helicity gave
1.2123% and 0.9425% respectively. Even this combined field energy can
include a non-propagating component.

The [spatial analysis](pivot_modes.py) uses the dipole velocities because
their energy is quadratic even in the nonlinear medium. On a crop of
N cells per side use a cosine transform on the N edge midpoints along
each component and trapezoid-weighted cosine transforms on the N+1
vertices in its two other directions. These are DCT-II and DCT-I
respectively. Their squared coefficients sum to the native kinetic
energy without a periodic seam at the crop. No filtering is applied
during evolution.

Record 33 samples from 23 to 24 T₀, including both endpoints. Integrate
with trapezoid weights over the actual times. Two measures answer
different questions.

* For fixed physical wavelengths, the short band contains modes with
  |**m**| / (2 × 2.16) ≥ 4 cycles per λ₀, hence wavelength ≤ λ₀/4.
* To flag motion near the grid scale, select modes with max mᵢ ≥ 2N/3.
  At least one axial wavelength is then three cells or shorter. This
  band moves with the spacing. It overlaps the short band.

| Same helicity, pivot on | Longer than λ₀/4, % of U₀ | Up to λ₀/4, % of U₀ | ≤ 3 cells on one axis, % of kinetic |
|---|---:|---:|---:|
| 128³ | 0.2851% | 3.8137% | 57.89% |
| 160³ | 0.3027% | 6.2904% | 63.10% |
| 192³ | 0.2997% | 7.6099% | 65.64% |

At 192³, 96.21% of the dipole kinetic energy was in the short band.
The longer-wave part changed by just 0.0031 percentage points of U₀
on the last refinement. The large increase in the short band prevents
a claim of convergence of total retention. Substantial power close to
the mesh scale warrants caution about aliasing and inaccurate transport.
The spectrum alone cannot distinguish those effects from genuine slow modes.

The **Mean divergence · +x** plot uses the difference of the two endpoint
integrals of Π divided by elapsed time. In the undamped region the two
half-kicks integrate −div **E** by the trapezoid rule at every native
step. This avoids trying to resolve the rapid oscillations from just the
89 plotted energy samples. The readout also gives the instantaneous value.
Both quantities are divided by √U₀.

## Can an unbound wave look trapped?

**Free packet** isolates a mechanism that can make a retention test
misleading. The [reference calculation](pivot_wave.py) uses one spatial
dimension. A right-going longitudinal wave of the linear medium starts
with electric, pivot and dipole fields on the lower-frequency branch.
There is no incident partner, transverse circulation, softening or
external confinement. This supplied mode is a control. The collision
runs start with zero pivot. The example does not identify the modal
content of a nonlinear remnant.

The initial polarisation has a Gaussian envelope of width 0.24 λ₀.
The carrier wavelength is 0.0675 λ₀, equal to three cells at the 192³
spacing. Keep that physical wavelength fixed while refining the line.
The longer comparison uses 0.25 λ₀. Per unit transverse area, measure
the fraction of total energy between −1.08 and +1.08 λ₀. The nearest
periodic boundary lies beyond the distance a bare wave could cover
during each test.

| Short wave | Group speed / c | Centre at 24 T₀ | Inside at 24 T₀ | Centre at 128 T₀ |
|---|---:|---:|---:|---:|
| 3 cells | 0.017389 | 0.420149 λ₀ | 99.99267% | 2.240749 λ₀ |
| 6 cells | 0.019517 | 0.471304 λ₀ | 99.97825% | 2.513559 λ₀ |
| 12 cells | 0.019601 | 0.473310 λ₀ | 99.97693% | 2.524330 λ₀ |
| 24 cells | 0.019602 | 0.473347 λ₀ | 99.97692% | 2.524533 λ₀ |
| 48 cells | 0.019601 | 0.473333 λ₀ | 99.97695% | 2.524436 λ₀ |
| 96 cells | 0.019601 | 0.473325 λ₀ | 99.97696% | 2.524406 λ₀ |
| Continuum dispersion | 0.019601 | 0.473324 λ₀ | 99.97696% | 2.524394 λ₀ |

The continuum packet still has 99.977% inside the window at 24 T₀.
By 56 T₀ more than half has left. By 128 T₀ less than 0.001% remains.
The longer wave has already travelled 13.307 λ₀ by 24 T₀. A real
slow branch and additional slowing from coarse spacing both contribute.
The short packet’s final centre error falls from 0.284 λ₀ at three cells
per wave to 0.000012 λ₀ at 96. The decrease is uneven. The signed
error changes from −0.000064 λ₀ at 12 cells to +0.000140 λ₀ at 24.
The centre includes the small effect of rounding to the nearest solver step.
Group speed can be checked independently of that rounding. Its absolute
error at 48 and 96 cells is 3.42 × 10⁻⁷ c and 9.00 × 10⁻⁸ c. The
next halving of the spacing gives 2.28 × 10⁻⁸ c by the dispersion
formula. These roughly fourfold decreases are consistent with second-order
convergence for this linear control. The nonlinear 3D calculation still
needs an independent check.

### How the control works

For axial angular wavenumber k, put q = 2 sin(k h/2)/h and
f = 2 sin(ω Δt/2)/Δt. The staggered dispersion equation is

```text
(q² − s f²)(ω₀² − f²) = g f² .
```

In the continuum take q = k and f = ω. As k grows the lower branch
approaches the resonance ω₀. Its group speed dω/dk tends to zero,
even before spatial discretisation. The Yee derivative contributes
a further factor dq/dk = cos(k h/2), zero at the grid limit.

Propagate all positive-frequency Fourier components with the exact
phase of this lower branch. The conjugate components recover a real
right-going packet. Keep the half-cell phase offsets and the cosine
factor for the two synchronised half-kicks. The [tests](tests/test_pivot_wave.py)
check the reconstruction against direct time stepping in real space,
the group speed against a numerical derivative and the continuum
integrals against doubled quadrature resolution. The profile bins in
the lab share a fixed physical width at each wavelength. The energy
and centre readouts use the unbinned samples.

## What happens after 24 periods?

In **Long run**, keep the launch and medium from **Retention** and
follow them to 128 T₀. The [extended integrations](pivot_escape.py)
start from the original two pulses or the forward pulse alone. The
solver evolves without a restart or a change of law at 24 T₀. These
runs test the nonlinear collision directly. The one-dimensional control
motivates the longer time span. It cannot predict the nonlinear decay rate.

For each grid there are three launches, each with the pivot on and off.
The central 2.16 λ₀ cube and the nested 1.08 λ₀ cube stay fixed.
Measure every 2 T₀ from 24 to 128 T₀. For the maps, integrate through
the entire outer cube along y, then distribute each cell's energy by its
area of overlap with the 32 × 32 display tiles in x–z. An outlined
square marks the projection of the inner cube. Its numerical readout
excludes the material in front of and behind that cube.

One logarithmic scale applies across all maps. For a tile holding a
fraction f of the whole-domain launch energy, its eight-bit code is
`round(255 log(1+10⁷ f)/log(1+10⁷))`. The palette reaches its lightest
colour at 1% per tile. The probe reports a decoded estimate. The charts
use unquantised 3D sums. **Share of the 24 T₀ remnant** divides by the
energy in that same cube at 24 T₀. This measures the net change, since
energy can cross the cube boundary in both directions.

The table continues the [24 T₀ comparison](#what-remains-after-the-collision)
with the same whole-domain normalisation. Every extended run reproduced
its 24 T₀ energy and the previous period’s kinetic spectrum. Including
absorption, the worst whole-domain energy imbalance over the 24 fixed-box
runs was 0.00419% of launch energy or less.

| Grid | T₀ | Same on | Same off | Opposite on | Opposite off | One pulse on | One pulse off |
|---|---:|---:|---:|---:|---:|---:|---:|
| 64³ | 56 | 0.0477% | 3.5845% | 0.0420% | 2.3528% | 0.0765% | 1.6953% |
| 64³ | 128 | 0.0145% | 3.5730% | 0.0194% | 2.3370% | 0.0260% | 1.6822% |
| 128³ | 56 | 2.6630% | 4.9276% | 2.0781% | 3.5916% | 1.7091% | 2.8787% |
| 128³ | 128 | 0.3784% | 3.4929% | 0.2462% | 2.3238% | 0.2468% | 1.8406% |
| 160³ | 56 | 7.0798% | 7.1676% | 7.1104% | 5.9158% | 4.8550% | 4.6167% |
| 160³ | 128 | 1.3605% | 4.1902% | 0.8912% | 2.8751% | 0.7736% | 2.2951% |
| 192³ | 56 | 12.2658% | 10.0510% | 12.9409% | 9.4653% | 9.4750% | 7.6481% |
| 192³ | 128 | 3.8464% | 5.6116% | 2.9828% | 3.9896% | 2.3182% | 3.1900% |

Select **Pivot on − off · all grids** to see whether the initial
retention advantage lasts. For 128³, the positive difference at 24 T₀
becomes negative between the 30 and 32 T₀ samples for matching helicity,
38 and 40 for opposite helicity, and 32 and 34 for one pulse. Choose
**Reversal** to jump to the first sample with the new sign. This event
compares two runs at the same time. It does not imply a reversal of
the physical direction of the current.

At 192³ the matching-helicity crossover occurs between 88 and 90 T₀,
opposite helicity between 106 and 108, and one pulse between 94 and 96.
The cube energy declined at every sampled step for all six 192³ runs.
Over just the last 16 T₀, matching helicity lost 1.1402 percentage
points with the pivot and 0.5423 without. At 128 T₀ those runs retain
19.57% and 36.99% of their respective **24 T₀ remnants**. There is no
resolved plateau. The strong dependence of reversal time on spacing
also prevents extrapolation of a continuum lifetime.

With **Two pulses**, select **Subtract one-pulse change · all grids**.
For each time and helicity this plots

```text
(two on − two off) − (one on − one off)
```

in percentage points of each run’s launch energy. The maps continue
to show the two-pulse runs. The **Reversal** shortcut now uses this
adjusted difference. At 160³ with matching helicity the adjusted
difference changes sign between 46 and 48 T₀. The unadjusted one
changes sign between 54 and 56 T₀. At 128³ the adjusted difference
is negative at every recorded time from 24 T₀. This is a contrast
between retention fractions. It includes the change in launch and
normalisation when the second pulse is added.

On 192³ it changes from +1.0529 points at 24 T₀ to +0.3879 at
56 T₀ and −0.8934 at 128 T₀ for matching helicity, crossing between
74 and 76 T₀. Opposite helicity changes from +1.9416 to −0.1351
points, crossing between 120 and 122 T₀. Even a single pulse shows
an early retention gain and a later loss. An early positive difference
alone cannot identify a collision-specific trapping mechanism.

### Moving the absorber

Open **Does moving the absorber change retention?** under **Long run**.
This separate comparison always uses two pulses of matching helicity.
The time slider changes the sample. **Export both box sizes** gives
the complete series, including each run’s initial energy.

Use 128³ cells in a 4.32 λ₀ box and 192³ in a 6.48 λ₀ box. Both have
h = 0.03375 λ₀. The layer is still 0.81 λ₀ thick, so its inner edge
moves from 1.35 to 2.43 λ₀ from the centre. The integration step,
packet centres, amplitudes, material and measurement cubes stay fixed.
The field projection depends on the whole domain. Extending the domain
can also change the initial tails and normalisation slightly. This tests
sensitivity to box size and absorber placement together.

| Pivot | Time / T₀ | Original | Wider | Wider − original, points |
|---|---:|---:|---:|---:|
| On | 24 | 10.41080% | 10.71898% | +0.30818 |
| On | 56 | 2.66298% | 2.72062% | +0.05764 |
| On | 128 | 0.37839% | 0.34729% | −0.03110 |
| Off | 24 | 9.10661% | 9.03235% | −0.07426 |
| Off | 56 | 4.92763% | 4.91595% | −0.01168 |
| Off | 128 | 3.49286% | 3.50660% | +0.01374 |

The wider launch has 0.0774% less total energy. The largest changes in
retention are +0.3183 points at 26 T₀ with the pivot and −0.0904 at 34 T₀
without. Both boxes put the reversal in the same 30–32 T₀ interval.
The larger change between 128³ and 160³ at fixed box size therefore
deserves attention even after this boundary check.

The small final change in total energy hides a strong sensitivity in
one component. Over 127–128 T₀, with the pivot on, dipole kinetic energy
at wavelengths longer than λ₀/4 falls from 0.01962% to 0.00196% of
launch energy in the wider box. Short-wave kinetic energy changes from
0.15625% to 0.15839%. With the pivot off the two long-wave fractions
are 0.02421% and 0.02485%. Even a small amount of long-wave motion
can depend on the domain. Repeat the box check at
finer spacing before using that component as evidence of confinement.

### Separating longitudinal oscillation from transport

In addition to the spatial wavelength bands, resolve the electric field
and the dipole velocity into a gradient and a remainder. The projection
uses the native Yee edge samples, before interpolation to cell centres.
Do this at 33 samples per one-period window ending at 24, 56 and 128 T₀.
We compare ratios of time integrals so that a near-zero instantaneous
denominator cannot dominate the measurement.

Let G map a vertex potential to forward differences on edges, with the
potential zero on the cube boundary. With the native energy weights W,
the squared norm of the orthogonal projection of an edge field F is

```text
d = Gᵀ W F
‖F_gradient‖² = dᵀ (Gᵀ W G)⁻¹ d .
```

All tangential boundary differences vanish. The edges that enter d have
unit geometrical weight, so d is the negative interior divergence up to
a constant. Factors of 1/h cancel. The [implementation](pivot_modes.py)
uses the orthonormal sine basis with eigenvalues
4 Σᵢ sin²(π mᵢ / (2N)) on N cells per side. The remainder is
divergence-free at interior vertices. It can include a field imposed
through the boundary. Restricting the potentials this way measures only
the part unambiguously accounted for by gradients inside the cube.
These numbers are diagnostics, with no feedback to the simulation.

The first two percentages in the table below are instantaneous fractions
of launch energy in the outer and inner cubes at 128 T₀. The other four
use integrals over 127–128 T₀ in the outer cube. All rows use matching
helicity. The magnetic share uses electric, magnetic and pivot energy as
its denominator. The final column uses total dipole kinetic energy.

| Grid and pivot | Cube | Inner cube | Gradient / electric | Gradient / kinetic | Magnetic / fields | ≤ 3 cells / kinetic |
|---|---:|---:|---:|---:|---:|---:|
| 64³ on | 0.0145% | 0.0022% | 1.44% | 2.18% | 33.539% | 27.68% |
| 64³ off | 3.5730% | 3.0271% | 99.57% | 99.65% | 0.100% | 73.57% |
| 128³ on | 0.3784% | 0.0979% | 8.23% | 29.59% | 38.155% | 85.21% |
| 128³ off | 3.4929% | 2.8125% | 99.77% | 96.83% | 0.852% | 68.60% |
| 160³ on | 1.3605% | 0.7535% | 17.57% | 31.85% | 50.093% | 58.59% |
| 160³ off | 4.1902% | 3.3334% | 99.51% | 83.53% | 3.587% | 66.11% |
| 192³ on | 3.8464% | 2.9393% | 23.24% | 31.84% | 40.119% | 56.83% |
| 192³ off | 5.6116% | 4.5231% | 99.18% | 66.84% | 6.702% | 65.88% |

With the pivot off, over 99% of the surviving electric energy lies in
the gradient component on every grid. Longitudinal material oscillation
can store energy without a circulating light path. With the pivot on,
the magnetic share of the remaining fields is larger. At 192³, however,
94.09% of the energy still in the cube at 128 T₀ is in dipoles.
More than half of the preceding period’s kinetic energy has an axial
wavelength of at most three cells. Even the longer-than-λ₀/4 kinetic
energy changes from 0.02803% to 0.13537% of launch energy between 160³
and 192³. Its closer agreement at 24 T₀ does not persist to 128 T₀.

## What moves through 720°?

In **Two turns?**, compare the position of an energy marker with the
direction of **S**/u at that same moving point. The arrow can turn while
the marker stays almost still. The initial example is the first of the
two 128³ markers examined below. It turns +7.6° in position while its
direction turns −697.1°. Select **Rotate in 3D**, then **Play**, to see
the difference develop. The replay selects the closest resolved
direction to two turns in each view, so its prevalence must be checked
against the counts below.

The [motion experiment](pivot_paths.py) uses both helicities, with and
without the added pivot, on 48³, 64³, 80³, 96³, 112³ and 128³ grids.
All 24 runs have absorbing walls. At 0.5, 1.75, 7 and 23 T₀ the search
chooses two non-overlapping grid-aligned boxes, each 0.54 λ₀ on a side,
maximising the energy in the weaker box. The boxes can touch and can
divide a single lump. Freeze their centres for the next T₀. Release
256 energy-weighted markers in each inscribed sphere and follow the
sampled energy current with a midpoint integrator. Reject paths leaving
the sphere or falling below 10⁻⁶ of the initial local maximum energy
density. There are 49,152 starts,
of which 34,603 stay local. Nearby markers and views are correlated.

* **Position** is the signed angle about the frozen centre in each of
  three planes. Every segment has to clear the axis by more than h/2,
  where h is the cell size. We allow a final angle within 36° of ±720°.
  For any fixed straight axis with this clearance, the length of the
  measured path must be at least 1.9 π h, since ds ≥ r |dφ|. The length
  test also covers axes outside the three chosen views.
* **Direction** is the signed angle of projected **S**/u. Require
  projected speed ≥ 0.01 c, including along each chord between samples,
  and a change of less than 90° per step.
* **Twist** tracks the electric vector scaled by √(s/(2u)) and projected
  perpendicular to the 3D current. Transport the previous transverse
  vector **e** under the smallest rotation from current direction **a**
  to **b**, giving **e** − (**e**·**b**)(**a**+**b**)/(1+**a**·**b**).
  Measure the residual signed angle around **b**. The direction and
  twist must both change by less than 90° per step and the transverse
  amplitude along the transported chord must stay ≥ 0.01. A match
  requires a near-double direction turn and a twist within 36° of
  ±360°. A locked path must also keep the direction angle within 36° of
  twice the twist throughout, allowing either fixed relative sign.

These are operational tests in our 3D simulation. The [proposed
geometry](https://quicycle.com/wp-content/uploads/2020/05/LmIOP3-copy.pdf#page=9)
uses internal rotations as well. No orbit or charge is prescribed.

| View at 128 intervals per T₀ | Resolved directions | Near ±720° | Also position ±720° | Also twist ±360° |
|---|---:|---:|---:|---:|
| x–y | 6,194 | 3 | 0 | 0 |
| y–z | 6,073 | 4 | 0 | 0 |
| z–x | 6,224 | 1 | 0 | 0 |

Across 18,491 resolved projections there were eight near-double turns.
Some twists were unresolved. Reducing the cadence to 64 intervals left
one near-double turn. At full cadence, a speed cutoff of 0.001 c gave 76
and 0.05 c gave zero. A direction becomes ill-conditioned near zero
projected velocity.

The largest resolved position excursion was 305.6° across all runs,
195.4° with the extra field enabled. In the early windows some paths
were long enough in principle. At 7–8 T₀ and 23–24 T₀ none of the
10,456 and 11,390 local paths respectively travelled the required
distance even for a freely chosen fixed axis. The longest reached
98.5% and 77.4% of its minimum. This bound applies to the measured
polylines. Unresolved motion between samples is a limitation.

### Repeat the most suggestive pair without selecting new markers

For the 128³ pivot run with matching helicity, both boxes had a direction
near −720° in y–z during the same window, 1.75–2.75 T₀. These are markers
123 and 170 in the interface. The boxes touched at z = 0, with centres
at (0, 0, −0.27) and (0, 0, +0.27) λ₀. Both currents turned in the same
sense in this view. The [replay](pivot_refinement.py) fixes the two
starting positions and box centres in physical units across meshes. This
is a sensitivity check after selection, with no new search.

Each row below uses **every solver step**. The angular changes in the
direction columns admit projected speeds down to 0.1% of c so the weak
parts are visible. The speed columns give the minimum over the entire
path. Apply the usual 1% test to those columns before interpreting a turn.

| Run | Direction 1 | Min speed 1 | Position 1 | Direction 2 | Min speed 2 | Position 2 |
|---|---:|---:|---:|---:|---:|---:|
| 96³ | −704.89° | 0.288% | +2.00° | −695.24° | 0.531% | −27.04° |
| 112³ | −702.06° | 0.891% | +4.62° | −685.28° | 0.466% | −24.18° |
| 128³ | −697.09° | 1.138% | +7.58° | −687.30° | 1.174% | −21.67° |
| 128³ half step | −696.41° | 1.147% | +7.64° | −686.91° | 1.189% | −21.64° |
| 160³ | −690.84° | 1.114% | +6.45° | −687.58° | 0.468% | −22.13° |
| 192³ | −686.83° | 1.202% | +7.40° | −684.45° | 0.370% | −21.75° |

At the original 1% cutoff, only 128³ and its half-step repeat pass for
both directions. At 0.1% all six runs pass, and at 5% none pass. At 192³,
the second direction is less than half a degree inside the angular band.
At 128 intervals one pair of adjacent directions is 114° apart, so
the second marker fails the cadence check even at the looser cutoff.
The 256-interval and native measurements of that turn differ by just 0.01°.

The apparent rotation of the arrows is reproducible with sufficiently
dense sampling and a low speed cutoff. Neither measured position winds
twice. At 192³ the markers finish 0.120 and 0.110 λ₀ from their starts
after travelling 0.190 and 0.180 λ₀ in 3D. Even admitting the weak
directions, the measured twists are −546.8° and −431.7°. Neither matches
a single twist within 36°.

In the lab, **Both markers in 3D** puts the trajectories in the same
coordinates. At 192³ the markers start 0.2751 λ₀ apart and finish
0.4089 λ₀ apart. The circles bound the regions used to sample the
flow. These are two selected paths within a continuous energy distribution.
Velocity arrows have length |**S**/u| × 0.25 T₀ and indicate the
instantaneous motion. Dragging the scene changes the view alone.

**Rotate in 3D** shows the selected path in its inscribed
sphere and the tip of the unit current direction on a second sphere.
The latter removes speed variations, so inspect **Projected speed** in
the fixed-pair table as well. **3D distance from start** checks return
without choosing a projection. The fixed-pair CSV files contain both
the measured summaries at your selected cutoff and the original sampled
vectors for each selected grid and cadence.

## Could the remnant have a different clock?

The [local period experiment](pivot_return.py) makes 12 fresh 24-period
recordings on 64³, 96³ and 128³. This time the two boxes are selected
once at 16 T₀. Keep each box fixed and fit its own temporal frequency to
the **signed** field F = (√s **E**, **B**, Π) over the first four periods
of the recording window. The squared norm uses the native energy weights
including boundary shares. Use the nearest solver times to 128 samples
per T₀. At the split, the last training sample is at 19.991749 T₀ and
the first test sample is at 19.999852 T₀.

Each component at each location has its own constant, sine and cosine
coefficients. Search 0.5 to 16 cycles per T₀ in steps of 1/16, then
refine around the best frequency in steps of 1/512. This spacing specifies
the search resolution. Freeze the frequency and all coefficients
before predicting the next four periods. The plot shows a projection
onto the stronger of the two fitted oscillating patterns. The scores
use the entire field in the box.

* **Fit** is the fraction of variation explained on the training data.
* **Prediction gain** is 1 − Σ‖F − Fpred‖² / Σ‖F − Fmean,train‖² on the
  held-out data. A negative value means the training mean predicts better.
* **Return error** at delay τ is √(Σ‖F(t+τ) − F(t)‖² / Σ‖F(t)‖²).
  Use only pairs within the test interval and four-point cubic
  interpolation without extrapolation. Compare ½, 1, 2 and 4 fitted
  periods. The signed cosine also distinguishes return from sign reversal.
  The analogous dipole distance uses (ω₀ **p**, ∂t **p**)/√g. Its
  harmonic norm measures state similarity and omits the nonlinear
  potential.

| Box 1 | Fitted period / T₀ | Fit | Prediction gain | Return error after one fitted period |
|---|---:|---:|---:|---:|
| 64³ on, same | 0.1408 | 46.84% | −25.19% | 145.80% |
| 96³ on, same | 0.2314 | 28.89% | −50.96% | 83.01% |
| 128³ on, same | 0.2646 | 12.13% | −13.49% | 98.87% |
| 128³ on, opposite | 0.2867 | 9.88% | −11.39% | 102.97% |
| 64³ off, opposite | 0.1429 | 93.10% | +41.75% | 16.13% |

The last row gives the best prediction gain and is a useful control.
Its fitted frequency is close to the flat longitudinal frequency of
the linearised pivot-off medium. The signal is strong on this mesh
and its predictive performance deteriorates on refinement. Only the
64³ opposite-helicity runs have positive gain, with or without Π.
Repeating the fits at half cadence changed the selected frequencies by
at most 1/512 cycles per T₀, the gains by 0.26 percentage points and the
one-period errors by 0.14 points.

At 20, 21, 22 and 23 T₀ release 256 markers per box for the nearest
sampled duration to one fitted period. Of 24,576 starts, 24,064 stayed
local. **Zero** of those measured paths were long enough for a resolved
684° orbit about any fixed axis. The longest relative to its minimum
reached 25.2%. Halving the sampling rate gave 0 of 24,068 and a maximum
of 23.4%. Odd step counts end one sample earlier at half cadence.
This is evidence against the tested one-period motion. It leaves other
frequencies, moving axes and nonsinusoidal dynamics open.


## Reproduce the experiments

Open [the standalone lab](output/pivot_lab.html) directly in a modern
browser. Its six views, maps, paths, measurements and CSV downloads
work offline. Only the links to the papers need a connection.

From the repository root with Python, NumPy and PyTorch installed,
rebuild that page from the published archives and check the suite with

```sh
python -m sim.williamson_fleming.vortex_lab --pivot-only
python -m unittest discover -s sim/williamson_fleming/tests
```

For new recordings, the five three-dimensional studies below use double
precision. The suite selects a compatible OpenCL device automatically.
Set `WF_DEVICE=cpu` to use PyTorch on the CPU. Full recording takes hours
on a GPU. The one-dimensional reference runs on the CPU.

```sh
python -m sim.williamson_fleming.pivot
python -m sim.williamson_fleming.pivot_paths
python -m sim.williamson_fleming.pivot_return
python -m sim.williamson_fleming.pivot_refinement
python -m sim.williamson_fleming.pivot_escape
python -m sim.williamson_fleming.pivot_wave
python -m sim.williamson_fleming.vortex_lab
```

Each 3D study saves completed trials separately under its own
`__pycache__` directory. Use `--reuse` to resume a recording made with
the same code, or `--pack` to assemble its JSON from a complete cache.
Use `--only` with names from `--help` to record a subset without replacing
the published archive. For a small example,
`python -m sim.williamson_fleming.pivot --only vacuum seed` runs the
unseeded and supplied controls. The fixed-pair refinement uses the
128³ reference in the path cache or the published path archive.
The full lab builder accepts `--reuse` if the original eight field
recordings already exist under `__pycache__/lab`.

| View | Recorded data | What it measures |
|---|---|---|
| Formation | [pivot.json](output/pivot.json) | Joint and solo fields for 15 launch and numerical controls, both helicities |
| Retention, Two turns? | [pivot_paths.json](output/pivot_paths.json) | 44 collisions and 22 solo controls, with motion for 24 collisions |
| Both markers in 3D | [pivot_refinement.json](output/pivot_refinement.json) | Six repeats of the same two physical starting points |
| Local period | [pivot_return.json](output/pivot_return.json) | 12 runs with separate fit and evaluation intervals |
| Free packet | [pivot_wave.json](output/pivot_wave.json) | Two wavelengths, six grids and a continuum reference for each |
| Long run | [pivot_escape.json](output/pivot_escape.json) | 24 fixed-box runs and two wider controls to 128 T₀, including spectra and energy projections |

The archives store normalised energies as fractions. Multiply by 100 for
percentages in the lab and use differences of those percentages for
percentage points. Every row stores its actual measurement time. Use the
raw rows for comparisons. Movie quantisation affects display only.
