# Light held where the pairs carry the whole field

Here there is no separate field of empty space (bare share s = 0), no pivot and no softening.
Fleming's aether has none of these either. Earlier traps in this suite all needed at least one.

**Findings**

- A charge holds weak light round itself for at least 400 T₀, about 1,060 turns of the light. The pairs stay put.
- It fails when the light is strong. With the default law it broke at 28 T₀ on the finest grid at a peak tilt of 0.3 (1 = fully in line).
- It is not an electron. One quantum at the electron's rate of turning has a third of its energy and twice its spin.
  To need no more tilt than the trap can hold, its light must spread over about ten times the electron's radius.
- Strong light can hold itself together with no charge, for the 400 T₀ tested. It behaves like a photon at rest.
- That is not secure if pairs get harder to turn as fast as they get harder to line up. It then spreads or breaks.
- We could not set it moving. Shapes that do move shrink and break, or spread.
- A charge still holds its light in that case, in 3D, and holds strong light for longer.
- One electron's charge is far too weak for that job beside one quantum of light. It takes between 30 and 60 of them.
- A charge can hand its light on from place to place, but only slowly and in tiny steps. In our main case the light is mostly lost near 3.6% of c.
- Permanent pairs are a fair stand-in for pairs that come and go, but only if each new pair carries on
  the rotation of the one it replaces almost exactly.
- Pairs needn't all be alike. The charge still holds its light if their rates are mixed, as long as none is as slow as the light.
  But if they come and go quickly, a new pair must have nearly the same rate as the one it replaces.

Units: λ₀ = T₀ = c = 1 and ω₀ = 10π, so the pairs' own rate is 5 turns per T₀.

## The model

| From Fleming, in words | Formula used here (this lab's) |
|---|---|
| "A small amount of charge only causes a small percentage of zeptons to orient their dipoles" (*The Zero-Point Universe*, ch. 6) | Alignment p is bounded, \|p\| < 1. The restoring field F(\|p\|) p grows as p nears 1 |
| "Quantum dipoles have inertia, so they resist rotation … The resistance to rotation is the van der Waals torque" (*Fine Structure Constant*, p. 2) and neighbours turning the same way need less energy (*Particle Spin*, p. 3) | Rotation energy \|v\|²/2g + a²\|curl v\|²/2g, with reach a = 0.06 λ₀ |
| The field is the pairs | D = p, so div p is the charge and never changes |

    dp/dt = v = curl B
    (g + C + a²C²) dB/dt = −ω₀² curl(F p),    C = curl curl,  g = ω₀²

Three alignment laws were tried: `share` (p = tanh of the field, the default), `rotor` (F = (1−p²)^−½) and
`barrier` (F = 1/(1−p²)).

**Why it traps.** The torque caps the frequency of small waves in open space at 5/√(1 + 2aω₀) = 2.289 turns
per T₀. Pairs near the charge are already largely in line, so they are stiffer and can vibrate faster. Light at 2.658 turns
per T₀ can live there and nowhere else. Half of it lies within 0.145 λ₀.

## Which resistance grows? An open question about Fleming

For Fleming, the van der Waals torque sets how far a field turns the pairs, and it resists their turning. "Resist" can mean two things here:

- Harder to line up any further, like a stiffening spring. The pairs swing **faster**. The trap relies on this, and
  it is this lab's addition.
- Harder to turn at all, like extra inertia. The pairs turn **slower**. Fleming says that more torque makes photon
  wavelengths "longer and the frequencies lower" (*The Zero-Point Universe*, ch. 23), writing there about space near large bodies.

If only the second grew, there would be no trap. If both grow, the result depends on which grows faster. The table multiplies the resistance
to turning, including the torque between neighbours, by F^β, where F is the growth of the first kind. It gives the trapped
light's frequency round a charge, in turns per T₀. The ceiling is 2.289.

| β | `share` | `rotor` | `barrier` |
|---:|---:|---:|---:|
| 0 | 2.658 | 3.023 | 4.350 |
| 0.5 | 2.535 | 2.782 | 3.621 |
| 1 | 2.422 | 2.563 | 2.983 |
| 1.5 | 2.321 | 2.365 | 2.422 |
| 2 | not trapped | not trapped | not trapped |

If the torque grows as one thing (β = 1) the trap is weaker but still there. This is the weak-light radial equation
only, for light round a charge. 3D runs below confirm it, and test light without a charge.

**Our main case is now β = 1.** Fleming writes of one torque, so we take it to resist both equally. β = 0 stays as the comparison, and the earlier runs used it.

## Does it last?

Energy is the departure from the settled charge, inside an absorbing edge. "Trapped wave" is the size of the
launched pattern, relative to the start.

| Run | Grid | Time, T₀ | Energy left | Trapped wave left |
|---|---:|---:|---:|---:|
| Weak light (tilt 0.02) | 48³ | 100 | 99.78% | 97.0% |
| The same | 64³ | 100 | 99.94% | 98.7% |
| The same | 96³ | 100 | 99.97% | 99.9% |
| The same, for longer | 64³ | 400 | 99.88% | 98.9% |
| Pushed at random, 30% of its speed | 64³ | 400 | 75.87% | 99.0% |
| The same push | 96³ | 400 | 75.67% | 99.5% |
| A different push | 64³ | 400 | 69.05% | 98.8% |
| 5× stronger | 96³ | 100 | 99.97% | 99.8% |
| 5× stronger, pushed | 64³ | 400 | 75.76% | 96.4% |
| 5× stronger, pushed | 96³ | 400 | 75.46% | 86.1% |
| 10× stronger | 64³ | 100 | 99.85% | 95.7% |
| 15× stronger | 64³ | 43 | broke | broke |
| 15× stronger | 96³ | 28 | broke | broke |
| `rotor` law | 64³ | 100 | 99.97% | 99.2% |
| `barrier` law | 64³ | 100 | 100.00% | 39.5% |
| `barrier` law | 96³ | 100 | 100.01% | 99.7% |
| `barrier` law, 5× stronger | 64³ | 100 | 85.07% | 29.5% |
| `barrier` law, 15× stronger | 64³ | 2 | broke | broke |
| Torque reach 0.03 λ₀ | 96³ | 100 | 99.96% | 99.7% |
| Two crests | 96³ | 100 | 100.00% | 100.0% |
| No charge | 64³ | 100 | 13.68% | 22.3% |
| No limit on alignment | 64³ | 100 | 13.66% | 22.3% |
| Softening pairs | 64³ | 100 | 0.57% | 0.7% |
| No neighbour torque | 64³ | 100 | 1.82% | 0.1% |
| No charge, tilt 0.5 | 64³ | 43 | broke | broke |
| No charge, tilt 0.8 | 96³ | 1 | broke | broke |

A random push loses 20–28% of the energy in the first 4 T₀, as the push itself escapes. After that the energy is nearly flat.
The 5× stronger pushed run is less settled: on 96³ its pattern was still fading, and faster, at the end.
With the stiffest law (`barrier`), light that strong loses its pattern without any push, on 64³. The weak `barrier`
pattern also drifts on 64³ but not on 96³, so that drift is a grid error.

The `share` law has finite energy at full alignment, so it does not forbid passing it. Runs that did so
stopped there and are listed as broken. They are failures of the model as well as of the trap.

## Is it an electron?

Fleming gives the electron a radius of half its Compton wavelength and 3.933 × 10¹⁹ turns a second
(*Electron and proton radii*, pp. 2–3), so ωR = c. `electron_test` scans charge size, torque reach and alignment
for traps whose crest moves at 0.8–1.25 c, and uses α to set ħ from the trap's own charge.

- One quantum needs a peak tilt of 0.94 to 68 across the 64 settings found. The light holds at 0.2 and breaks at 0.3 with the default law.
- That 0.94 is not a floor. Shrink the charge until its light is barely held, and the light spreads out and needs less tilt.
  The table uses the `barrier` law, alignment 0.95 and reach 0.04. No 3D run has tested these.
- One quantum at ωR = c carries 1/π of the electron's energy. The static field of the charge adds about 0.1%.
- The spin is 1 × energy/frequency for one crest, not ½.

| Charge size, λ₀ | Tilt for one quantum | Half radius, λ₀ | Half radius ÷ electron's radius | Frequency above the ceiling |
|---:|---:|---:|---:|---:|
| 0.009 | 0.50 | 0.35 | 5 | 0.08% |
| 0.008 | 0.3 | 0.7 | 9 | 0.03% |
| 0.007 | 0.17 | 1.1 | 15 | 0.01% |

So one quantum may fit within the tilt the trap can hold, but not at the electron's size.

The tilt figures are small-wave estimates, for the `share` and `barrier` laws only.

## Light with no charge at all

Take the charge away and weak light spreads. Strong light, meaning a field that tilts the pairs far, can hold itself together. It lines pairs up towards
their limit, which stiffens them, so its frequency rises just above the ceiling for weak waves in open space.

**The search** (`free_light.py`) keeps the first harmonic and climbs in alignment energy at fixed action. It finds a
resting state at 2.293 turns per T₀ on the coarser grid and 2.292 on the finer, against the ceiling of 2.289. The match is to 3 and 7 parts in 100,000. The climb
then slides off towards full alignment, so this is a balance point of the search and not a maximum.

**The test in time** launches it in a box 5.33 λ₀ wide for 200 T₀, about 460 turns. All runs use the `barrier` law
unless named. Radii hold half of the light and are in λ₀.

| Run | Grid | Half radius, start → end | Range | Largest tilt | Energy left |
|---|---:|---:|---:|---:|---:|
| Resting patch | 96³ | 0.30 → 0.31 | 0.27–0.40 | 0.19 | 98% |
| The same, finer grid | 128³ | 0.39 → 0.40 | 0.35–0.54 | 0.18 | 95% |
| Pushed at random, 10% of its top speed | 96³ | 0.31 → 0.31 | 0.28–0.40 | 0.19 | 95% |
| The same, finer grid | 128³ | 0.39 → 0.40 | 0.37–0.54 | 0.18 | 92% |
| 10% stronger | 96³ | 0.30 → 0.25 | 0.22–0.30 | 0.27 | 98% |
| 30% stronger | 96³ | 0.30 → 0.14 | 0.11–0.30 | 0.40 | 94% |
| 10% weaker | 96³ | 0.30 → 0.43 | 0.30–0.80 | 0.16 | 94% |
| 30% weaker | 96³ | 0.30 → 0.53 | 0.30–1.26 | 0.12 | 86% |
| Resting patch, `share` law | 96³ | 0.28 → 0.28 | 0.27–0.38 | 0.34 | 99% |
| Control: no limit on alignment | 96³ | 0.30 → 0.64 | 0.30–1.48 | 0.17 | 78% |
| The same, finer grid | 128³ | 0.39 → 0.81 | 0.39–1.42 | 0.17 | 79% |

- **It holds.** The patch swells and pulls itself back in. The same light without the limit spreads through the box.
- **It is not fragile.** A push barely changes it. Stronger light pulls in tighter. At 30% weaker it spreads much as the control does,
  so there is a least strength between 10% and 30% below the resting patch.
- **It is like a photon, not an electron.** It has no charge and one twist round its axis. Spin × frequency ÷ energy is 1.00.
  Strength can vary continuously, so nothing picks out one energy.

Limits: 200 T₀ is not for ever, and most runs were still losing energy slowly. The 30% stronger run shrinks to two cells across and is not resolved. A second solver breaks it up. The control's
later shrinking comes from waves turning back near the box edge.

**The two grids don't start from the same patch.** The search was run on each grid by itself. The one it found on the finer grid is 30% wider, with a half radius of 0.39 λ₀
and not 0.30. So the 128³ rows, here and in the tables below, show that another such patch behaves the same way. They don't show how much the grid itself matters.

## When the resistance to turning grows too

`torque_check.py` puts the open question above to light with no charge, in 3D. The resistance to turning, including the
torque between neighbours, grows as F^β. The energy and momentum follow from one expression, so nothing is added by hand.

**What to expect.** Growing resistance to turning lowers the frequency and cancels part of the trapping. Where pairs go in circles they
always turn at full tilt, and the limit is β = 0.83. Where they swing to and fro they turn fastest when least lined up, which costs less.
For the shape of the found patch the limit is **β = 1.17**. Below it, stronger light should make up for the loss, by a factor
1/√(1 − β/1.17). Above it, no strength should.

**Short runs agree** (100 T₀, 80³, `barrier`). The more is cancelled, the further the patch spreads, and strength brings it back.

| Law | Ratio β | Strength | Grid | Pushed | Half radius, start → widest | Energy left | Outcome |
|---|---:|---:|---:|---|---:|---:|---|
| `barrier` | 0 | 1× | 80³ |  | 0.31 → 0.31 | 99% | to 100 T₀ |
| `barrier` | 0.4 | 1× | 80³ |  | 0.31 → 0.68 | 94% | to 100 T₀ |
| `barrier` | 0.8 | 1× | 80³ |  | 0.30 → 0.96 | 88% | to 100 T₀ |
| `barrier` | 1 | 1× | 80³ |  | 0.30 → 1.05 | 85% | to 100 T₀ |
| `barrier` | 1.5 | 1× | 80³ |  | 0.30 → 1.17 | 80% | to 100 T₀ |
| none | – | 1× | 80³ |  | 0.31 → 1.11 | 83% | to 100 T₀ |
| `barrier` | 0.4 | 1.39× | 80³ |  | 0.30 → 0.30 | 97% | to 100 T₀ |
| `barrier` | 1 | 1.3× | 80³ |  | 0.30 → 0.99 | 87% | to 100 T₀ |
| `barrier` | 1 | 1.6× | 80³ |  | 0.30 → 0.88 | 89% | to 100 T₀ |
| `barrier` | 1 | 2× | 80³ |  | 0.30 → 0.54 | 91% | to 100 T₀ |

**Longer runs at β = 1, where both resistances grow together, are not secure.**

| Law | Ratio β | Strength | Grid | Pushed | Half radius, start → widest | Energy left | Outcome |
|---|---:|---:|---:|---|---:|---:|---|
| `barrier` | 1 | 2× | 96³ |  | 0.30 → 0.65 | 89% | to 200 T₀ |
| `barrier` | 1 | 2.2× | 96³ |  | 0.30 → 0.63 | 75% | to 200 T₀ |
| `barrier` | 1 | 2.2× | 96³ | yes | 0.30 → 0.81 | 68% | to 200 T₀ |
| `barrier` | 1 | 2.5× | 96³ |  | 0.30 → 0.33 | 99% | broke by 30 T₀ |
| `barrier` | 1 | 2.5× | 96³ | yes | 0.30 → 0.43 | 95% | broke by 35 T₀ |
| `barrier` | 1 | 2.5× | 96³ | step ⅔ | 0.30 → 0.36 | 98% | broke by 35 T₀ |
| `barrier` | 1 | 2.5× | 128³ |  | 0.38 → 0.57 | 91% | broke by 160 T₀ |
| `barrier` | 1 | 2.5× | 128³ | yes | 0.38 → 0.58 | 90% | broke by 125 T₀ |
| `barrier` | 1 | 2.8× | 128³ |  | 0.38 → 0.40 | 98% | broke by 55 T₀ |
| `share` | 1 | 3× | 96³ |  | 0.30 → 1.07 | 80% | to 400 T₀ |
| `share` | 1 | 3× | 96³ | yes | 0.30 → 1.08 | 77% | to 400 T₀ |
| `share` | 1 | 3.6× | 96³ |  | 0.30 → 0.56 | 88% | broke by 210 T₀ |
| `share` | 1 | 3.6× | 96³ | yes | 0.30 → 0.57 | 86% | broke by 190 T₀ |
| `share` | 1 | 4× | 96³ |  | 0.30 → 0.37 | 100% | broke by 30 T₀ |
| `share` | 1 | 3.6× | 128³ |  | 0.38 → 0.92 | 82% | to 400 T₀ |
| `share` | 1 | 3.6× | 128³ | yes | 0.39 → 0.92 | 80% | to 400 T₀ |
| `barrier` | 1.5 | 2.5× | 96³ |  | 0.29 → 1.49 | 66% | to 200 T₀ |
| none | – | 2.5× | 96³ |  | 0.31 → 1.48 | 78% | to 200 T₀ |

Weaker patches swell widely and leak, though less than the control. Stronger ones hold tightly for a while, then some pairs are driven to full alignment
and the model breaks. At 2.2× under `barrier` the patch lasts 200 T₀, but it swells and shrinks by turns and sheds a quarter of its energy or more. No run at β = 1 was both tight
and lasting. The row marked ⅔ takes shorter time steps, two thirds as long, and breaks 5 T₀ later. At β = 1.5 light spreads as the control does, as expected.

**The patch with β = 0, for twice as long.**

| Law | Ratio β | Strength | Grid | Pushed | Half radius, start → widest | Energy left | Outcome |
|---|---:|---:|---:|---|---:|---:|---|
| `barrier` | 0 | 1× | 96³ |  | 0.31 → 0.34 | 98% | to 400 T₀ |
| `barrier` | 0 | 1× | 96³ | yes | 0.31 → 0.34 | 95% | to 400 T₀ |
| `barrier` | 0 | 1× | 128³ |  | 0.39 → 0.50 | 94% | to 400 T₀ |
| `barrier` | 0 | 1× | 128³ | yes | 0.39 → 0.50 | 91% | to 400 T₀ |
| `share` | 0 | 1.73× | 96³ |  | 0.31 → 0.31 | 98% | to 400 T₀ |
| `barrier` | 0 | 1× | 96³ | step ½ | 0.31 → 0.34 | 98% | to 400 T₀ |
| none | – | 1× | 96³ |  | 0.31 → 1.48 | 67% | to 400 T₀ |
| none | – | 1× | 96³ | step ½ | 0.31 → 1.48 | 67% | to 400 T₀ |
| `barrier` | 0 | 1.3× | 80³ |  | 0.30 → 1.19 | 61% | to 100 T₀ |

The rows marked ½ use half the time step, and end the same way.

The 30% stronger patch broke up in this solver, though it lasted 200 T₀ in the first one. It shrinks to about two cells and is not resolved in either.

**So** light with no charge holds itself together securely only if lining up gets harder faster than turning does. Fleming's words do not settle that.
The strength factors for `share` are relative to the `barrier` patch. `share` stiffens a third as fast, so 1.73× is its equal.

Strengths count the field, and so the tilt. The solver runs on a graphics card, one job at a time. In tests of ten steps it matches
the processor to better than 1 part in a million.

**These runs were made again in December 2026,** with a new solver that loses less energy to its time steps. The first had been losing about
1% in 100 T₀. The runs in the next six sections were made again too, 263 in all. Going by the time each run took, the new solver got through the same work about five times as fast.
It gained most on light held by a still charge, about eight times, and nothing on light sent off with no charge. Most runs came out the same but for the energy lost. Where some pairs come close to full alignment they didn't, because a small difference then decides whether the pairs break:

| Run | Before | Now |
|---|---|---|
| `barrier`, β = 1, 2.2× | broke by 165 T₀ | lasts 200 T₀, with 75% of the energy left |
| The same, pushed | broke by 140 T₀ | lasts 200 T₀, with 68% left |
| `barrier`, β = 1, 2.5×, 128³ | broke by 180 T₀, or 130 pushed | broke by 160 T₀, or 125 pushed |
| `share`, β = 1, 3.6×, 96³ | broke by 240 T₀, or 210 pushed | broke by 210 T₀, or 190 pushed |
| Shapes made for 2% and 3% of c (next section) | broke by 38 and 24 T₀ | stop, spread out and last 200 T₀ |

So the times at which runs break are rough, and for a run that comes close, so is whether it breaks at all. The conclusions here don't rest on either.

## Can light that holds itself move?

In this aether, and as we read Fleming's, the pairs don't travel. They turn on the spot and pass their state on. So the question for `moving_light.py` is
whether the pattern re-forms further along. A particle has to manage that.

**Giving the resting patch momentum does not move it.** It was launched with an added wave exp(iqx), or as if already moving, which gives it a little over half the momentum of a particle at that speed. A particle with
its energy U and momentum P would go at P c²/U.

| Launch | Ratio β | Grid | A particle would move, λ₀ | It moved, λ₀ | Half radius, start → end | Energy left | Outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| Left alone | 0 | 96³ | 0.0 | 0.000 | 0.29 → 0.30 | 99% | to 60 T₀ |
| Pushed, q = 0.5 | 0 | 96³ | 2.1 | 0.000 | 0.29 → 0.37 | 99% | to 60 T₀ |
| Pushed, q = 1 | 0 | 96³ | 4.2 | 0.000 | 0.29 → 0.49 | 98% | to 60 T₀ |
| Pushed, q = 2 | 0 | 96³ | 8.4 | −0.010 | 0.29 → 1.02 | 92% | to 60 T₀ |
| Pushed, q = 4 | 0 | 96³ | 16.8 | −0.051 | 0.29 → 1.65 | 69% | to 60 T₀ |
| Pushed, q = 1, along its spin | 0 | 96³ | 4.2 | −0.005 | 0.29 → 0.51 | 98% | to 60 T₀ |
| Pushed, q = 2, along its spin | 0 | 96³ | 8.4 | −0.017 | 0.29 → 1.17 | 90% | to 60 T₀ |
| Pushed, q = 1 | 0 | 128³ | 4.2 | −0.005 | 0.39 → 0.68 | 97% | to 60 T₀ |
| Pushed, q = 1, half step | 0 | 96³ | 4.2 | 0.000 | 0.29 → 0.49 | 98% | to 60 T₀ |
| Pushed, q = 1, `share` law | 0 | 96³ | 4.2 | 0.000 | 0.29 → 0.44 | 98% | to 60 T₀ |
| Pushed, q = 1, 10% stronger | 0 | 96³ | 4.2 | −0.001 | 0.29 → 0.25 | 98% | to 60 T₀ |
| Pushed, q = 1 | 0 | 96³ | 13.9 | −0.003 | 0.29 → 0.35 | 94% | to 200 T₀ |
| Started at 5% of c | 0 | 96³ | 1.7 | −0.001 | 0.29 → 0.29 | 99% | to 60 T₀ |
| Started at 10% of c | 0 | 96³ | 3.4 | −0.002 | 0.29 → 0.29 | 99% | to 60 T₀ |
| Pushed, q = 1, 2× strength | 1 | 96³ | 4.2 | −0.010 | 0.29 → 0.80 | 95% | to 60 T₀ |

It never strays more than 0.09 λ₀ from where it began. Harder pushes spread it. As a control, weak pulses of short waves do move in the same setup:
at 0.86 and 0.63 c for wavenumbers 6 and 12, where the wave formula gives 0.86 and 0.64.

**Shapes that do move don't last.** A second search finds shapes that keep their form at a chosen speed, up to 5% of c.

| Launch | Ratio β | Grid | At its set speed, λ₀ | It moved, λ₀ | Half radius, start → end | Energy left | Outcome |
|---|---:|---:|---:|---:|---:|---:|---|
| Shape made for 1% of c | 0 | 96³ | 0.6 | 0.996 | 0.34 → 0.18 | 99% | broke by 62 T₀ |
| Shape made for 2% of c | 0 | 96³ | 4.0 | 0.890 | 0.34 → 0.40 | 67% | to 200 T₀ |
| Shape made for 3% of c | 0 | 96³ | 6.0 | 0.725 | 0.31 → 0.57 | 62% | to 200 T₀ |
| Shape made for 5% of c | 0 | 96³ | 1.0 | 1.020 | 0.33 → 0.22 | 100% | broke by 22 T₀ |
| Shape made for 5% of c | 0 | 128³ | 1.4 | 1.509 | 0.37 → 0.22 | 100% | broke by 30 T₀ |
| Shape made for 5% of c, half step | 0 | 96³ | 1.0 | 1.019 | 0.33 → 0.22 | 100% | broke by 22 T₀ |
| Shape made for 5% of c, 5% weaker | 0 | 96³ | 10.0 | 2.222 | 0.33 → 0.49 | 41% | to 200 T₀ |
| Shape made for 5% of c, further above the ceiling | 0 | 96³ | 10.0 | 0.112 | 0.18 → 0.64 | 54% | to 200 T₀ |
| Shape made for 5% of c, 2× strength | 1 | 96³ | 10.0 | 8.788 | 0.33 → 1.32 | 87% | to 200 T₀ |

- All but one set off at the chosen speed. At β = 0 they then shrink. Those made for 1% and 5% of c broke, after 22 to 62 T₀. Those made for 2% and 3% came to a
  stop within about 50 T₀ and spread out, losing a third of their energy or more. With the first solver these two broke as well, so which of the two happens is not settled.
- For the shape made for 5% of c, halving the time step changes nothing. The finer grid moves its break from 22 to 30 T₀.
- The one sought further above the ceiling fell apart within about 10 T₀.
- Starting 5% weaker keeps the shape on its way for 40 T₀, but then it collapses too.
- At β = 1 the shape moves 8.8 λ₀ in 200 T₀ but spreads to four times its size.
- Their momentum points against their motion.

**Why.** The patch sits at the top of the frequency curve, where waves carry no energy along. At rest its waves run in all directions. In the shapes that
move, at least 98% of them point within 45° of straight backwards. That is a different shape, and a push did not turn one into the other.

**So** no run gave light that both moved and stayed whole. In this model, light that holds itself does not behave as a particle.

Limits: the shapes were sought only just above the ceiling and across the spin. Above about 6% of c the shortest waves on this grid outrun
the light. The shape at β = 1 was made for β = 0 and doubled in strength. None of this tests a jump, where a new pair takes over some way off.

## Round a charge, when the resistance to turning grows too

`charge_torque.py` runs the same model round the charge. The radial equation gives the light to launch and predicts
a trap that weakens as β grows and is gone by about β = 1.75.

| β | Tilt of the light | Grid | Pushed | Time, T₀ | Energy left | Pattern left |
|---:|---:|---:|---|---:|---:|---:|
| 0 | 0.02 | 64³ |  | 100 | 99.9% | 99% |
| 0.5 | 0.02 | 64³ |  | 100 | 99.9% | 99% |
| 1 | 0.02 | 64³ |  | 100 | 98.9% | 99% |
| 1 | 0.02 | 96³ |  | 100 | 98.7% | 99% |
| 1, `barrier` | 0.02 | 64³ |  | 100 | 100.0% | 98% |
| 1.5 | 0.02 | 64³ |  | 100 | 79% | 88% |
| 1.75 | 0.02 | 64³ |  | 100 | 15% | 33% |
| 2 | 0.02 | 64³ |  | 100 | 0% | 0% |
| 1, no charge | 0.02 | 64³ |  | 100 | 13% | 20% |

**It survives equal growth (β = 1).** At β = 1.5 it leaks steadily. At 1.75 and 2 it leaves, as it does with no charge.

**It also stands a push** with 30% of the light's own speed. The push itself carries off about a quarter of the energy at the start.

| β | Tilt of the light | Grid | Pushed | Time, T₀ | Energy left | Pattern left |
|---:|---:|---:|---|---:|---:|---:|
| 1 | 0.02 | 64³ | yes | 400 | 75% | 95% |
| 1 | 0.02 | 96³ | yes | 400 | 74% | 96% |
| 1 | 0.02 | 64³ | yes | 200 | 71% | 98% |
| 1.5 | 0.02 | 64³ | yes | 400 | 35% | 63% |
| 2 | 0.02 | 64³ | yes | 100 | 4% | 0% |

**Growing resistance to turning helps with strong light.** Each pair of runs differs only in β, and in the light that fits it.

| β | Tilt of the light | Grid | Pushed | Time, T₀ | Energy left | Pattern left |
|---:|---:|---:|---|---:|---:|---:|
| 0 | 0.1 | 64³ |  | 200 | 99.9% | 99% |
| 1 | 0.1 | 64³ |  | 200 | 97.9% | 89% |
| 0 | 0.2 | 64³ |  | 200 | 99.8% | 88% |
| 1 | 0.2 | 64³ |  | 200 | 98.2% | 93% |
| 0 | 0.2 | 96³ |  | broke by 80 | – | – |
| 1 | 0.2 | 96³ |  | 200 | 97.9% | 93% |
| 0 | 0.2 | 64³ | yes | broke by 165 | – | – |
| 1 | 0.2 | 64³ | yes | 200 | 69% | 51% |
| 0 | 0.3 | 64³ |  | broke by 40 | – | – |
| 1 | 0.3 | 64³ |  | broke by 100 | – | – |
| 0 | 0.3 | 96³ |  | broke by 25 | – | – |
| 1 | 0.3 | 96³ |  | broke by 40 | – | – |

In all four pairs where a run broke, the light lasted longer at β = 1. It pays with a slightly faster leak, and at tilt 0.1 the pattern
drifts more. It still breaks at tilt 0.3, and sooner on the finer grid, so those times are not settled.


## Could an electron's own charge hold one quantum?

The charges above were chosen to line up most of the pairs near them. `quantum_charge.py` asks how big one electron's charge is. It takes
the patch of light with no charge as one quantum, so its energy over its angular rate is ħ, and α gives the charge: Q² = 4πα ε₀ħc. That charge,
or a multiple of it, goes in the middle, smeared over 0.15 λ₀. With β = 1 the patch needs twice the strength, as before.

| Electron charges | Pairs lined up, at most | Ratio β | Law | Strength | Grid | | Half radius, start → widest | Energy left | Outcome |
|---:|---:|---:|---|---:|---:|---|---:|---:|---|
| 0 | 0% | 0 | `barrier` | 1× | 96³ |  | 0.29 → 0.30 | 99% | to 200 T₀ |
| 1 | 0.15% | 0 | `barrier` | 1× | 96³ |  | 0.29 → 0.30 | 99% | to 200 T₀ |
| 1 | 0.15% | 0 | `barrier` | 1× | 96³ | pushed | 0.30 → 0.35 | 95% | to 400 T₀ |
| 30 | 4.5% | 0 | `barrier` | 1× | 96³ |  | 0.29 → 0.29 | 99% | to 200 T₀ |
| 100 | 15% | 0 | `barrier` | 1× | 96³ |  | 0.29 → 0.29 | 93% | to 200 T₀ |
| 300 | 45% | 0 | `barrier` | 1× | 96³ |  | 0.29 → 0.30 | 90% | to 200 T₀ |
| 0 | 0% | 1 | `barrier` | 2× | 96³ |  | 0.29 → 0.65 | 89% | to 200 T₀ |
| 1 | 0.3% | 1 | `barrier` | 2× | 96³ |  | 0.29 → 0.65 | 89% | to 200 T₀ |
| 30 | 9.1% | 1 | `barrier` | 2× | 96³ |  | 0.29 → 0.62 | 94% | to 200 T₀ |
| 60 | 18% | 1 | `barrier` | 2× | 96³ |  | 0.29 → 0.32 | 91% | to 200 T₀ |
| 100 | 30% | 1 | `barrier` | 2× | 96³ |  | 0.29 → 0.36 | 91% | to 200 T₀ |
| 300 | 91% | 1 | `barrier` | 2× | 96³ |  | 0.29 → 0.54 | 74% | to 200 T₀ |
| 100 | 31% | 1 | `barrier` | 2× | 96³ | pushed | 0.30 → 0.37 | 85% | to 400 T₀ |
| 0 | 0% | 1 | `barrier` | 2× | 128³ |  | 0.39 → 0.94 | 89% | to 200 T₀ |
| 100 | 30% | 1 | `barrier` | 2× | 128³ |  | 0.39 → 0.39 | 83% | to 200 T₀ |
| 100 | 30% | 1 | `barrier` | 2× | 96³ | step ½ | 0.29 → 0.36 | 91% | to 200 T₀ |
| 1 | 0.33% | 1 | `barrier` | 2.2× | 96³ |  | 0.29 → 0.61 | 76% | to 200 T₀ |
| 100 | 33% | 1 | `barrier` | 2.2× | 96³ |  | 0.29 → 0.39 | 89% | to 200 T₀ |
| 0 | 0% | 1 | `share` | 3.6× | 96³ |  | 0.29 → 0.56 | 88% | to 200 T₀ |
| 100 | 54% | 1 | `share` | 3.6× | 96³ |  | 0.29 → 0.36 | 86% | to 200 T₀ |

- **One electron's charge changes almost nothing,** whichever resistance grows. Even right beside it only about 0.3% of the pairs are lined up.
- **It takes between 30 and 60 charges** to stop light swelling at β = 1. With 60 the half radius stays between 0.26 and 0.32 λ₀. With 100 it stays tight for 400 T₀ after a push, and for 200 T₀ on the
  finer grid, at half the time step and under both laws. It also steadies the 2.2× light, which with one charge swells to 0.61 λ₀ and loses a quarter of its energy.
- **Too much charge hurts.** At 300 the light is thrown out of shape and loses a quarter of its energy.

**So** in this model an electron can't be light held in place by its own charge. The light has to hold itself, and it does so securely only
if lining up gets harder faster than turning does. Q² goes as α, so even 30 charges, which are not enough, would need α to be 900 times larger.

Limits: the charge is put in by hand and can't move. A smaller charge would line up more pairs, but only close in: one electron's
charge can line pairs up fully only within about 0.02 λ₀, too small for these grids. The half radius here counts the light's tilt and speed, without the charge's own field.

## Does held light go with its charge?

The lab's **On the move** view replays the runs in this section and the next two as films. `move_films.py` made each run again and kept the sheet of pairs the charge moves in.
Every reading agrees with the first recording to within half a percent of the largest that reading gets. The two films of four jumps stop 12 T₀ after the last one.

Fleming's electron does not slide. A pair forms beside it, the pair's positron annihilates with it, and the pair's electron is left in its place,
about a wavelength further on (*Quantum jumps*, sections 3 and 4). `handover.py` copies this. Each step adds one pair's dipole, which closes the charge
where it was and opens it at the new place. Only the field along the step changes, and the pairs stay where they are. He gives no rule for when a step
comes or which way it goes, so we set both.

**There is a speed where the loss becomes fast.** Held light turns only a little above the ceiling for waves in open space. When the charge moves, a wave can keep step
with the light and carry it off. For waves longer than 0.1 λ₀ that is first possible at 3.6% of c for the default charge at β = 1, worked out before the runs.
We call that the predicted limit. Shorter waves can keep step at any speed, so it isn't a strict one. We left them out because light this wide has almost nothing at such short waves.
Here the steps are tiny, ten or more in each T₀. Runs last 100 T₀, or 140 T₀ with a gentler start.

| Law | Ratio β | Speed, of c | Speed ÷ predicted limit | Grid | | Light still with the charge | Light's momentum × c ÷ its energy |
|---|---:|---:|---:|---:|---|---:|---:|
| `share` | 1 | 0.5% | 0.14 | 64³ |  | 98% | +0.22 |
| `share` | 1 | 1% | 0.28 | 64³ |  | 98% | +0.21 |
| `share` | 1 | 2% | 0.56 | 64³ |  | 94% | −0.19 |
| `share` | 1 | 3% | 0.84 | 64³ |  | 46% | −0.83 |
| `share` | 1 | 4% | 1.12 | 64³ |  | 17% | −0.94 |
| `share` | 1 | 6% | 1.68 | 64³ |  | 8% | −1.11 |
| `barrier`, weaker charge | 1 | 1% | 0.29 | 64³ |  | 96% | +0.11 |
| `share` | 1 | 2% | 0.56 | 64³ | gentler start | 94% | +0.01 |
| `share` | 1 | 3% | 0.84 | 64³ | gentler start | 55% | −0.74 |
| `share` | 1 | 3.5% | 0.98 | 64³ | gentler start | 33% | −0.89 |
| `share` | 1 | 4% | 1.12 | 64³ | gentler start | 22% | −1.00 |
| `share` | 1 | 2% | 0.56 | 96³ |  | 94% | −0.15 |
| `share` | 1 | 4% | 1.12 | 96³ |  | 22% | −0.98 |
| `share` | 1 | 2% | 0.56 | 64³ | half step | 94% | −0.19 |
| `share` | 1 | 3% | 0.84 | 80³ | wider box | 49% | −0.88 |
| `share` | 1 | 2% | 0.56 | 64³ | along its spin | 94% | −0.08 |
| `share` | 1 | 4% | 1.12 | 64³ | along its spin | 9% | −0.75 |
| `share` | 0 | 3% | 0.31 | 64³ |  | 96% | +0.29 |
| `share` | 0 | 6% | 0.63 | 64³ |  | 61% | −0.42 |
| `share` | 0 | 9% | 0.94 | 64³ |  | 11% | −0.93 |
| `share` | 0 | 12% | 1.25 | 64³ |  | 3% | −1.41 |
| `barrier` | 1 | 10% | 0.58 | 64³ |  | 70% | −0.56 |
| `barrier` | 1 | 15% | 0.88 | 64³ |  | 43% | −0.77 |
| `barrier` | 1 | 20% | 1.17 | 64³ |  | 25% | −1.05 |
| `share` | 1 | 3% | 0.84 | 64³ | only the half swinging about the line of motion | 46% | −0.96 |
| `share` | 1 | 3% | 0.84 | 64³ | only the half swinging about an axis across it | 46% | −0.72 |
| `share` | 1 | 4% | 1.12 | 64³ | only the half swinging about the line of motion | 25% | −1.06 |
| `share` | 1 | 4% | 1.12 | 64³ | only the half swinging about an axis across it | 9% | −0.74 |
| `share` | 1 | 1% | 0.28 | 64³ | gentler start, 5× stronger light | 97% | +0.27 |
| `share` | 1 | 2% | 0.56 | 64³ | gentler start, 5× stronger light | 95% | +0.03 |

- Up to a third of the limit, at least 96% of the light goes with the charge. At the limit and above, a third or less does.
- It is a gradual loss, not a cliff. It is plain by about 60% of the limit in two of the three settings.
- The finer grid, wider box, half step and gentler start agree, to within 1 point at 2% of c and 10 points at 3% and 4%.
- At 3% of c the loss slows once about half has gone. The formula for the waves suggests why. At the predicted limit, the wave that can just keep step carries its energy
  at exactly the charge's speed and in the same direction, so it stays alongside. We haven't checked that this is what happens at 3%, a little below the limit.
  What stays has momentum against the motion, as the free moving shapes do. We first guessed that one half of the light was safe. At 3% of c both halves lose the same.

**Long steps break it.** All of these average 1% of c, at β = 1.

| Pairs lined up by the charge | Step, λ₀ | Outcome in 100 T₀ | Most energy shaking round the charge ÷ the light's |
|---|---:|---|---:|
| 90%, `share` | 0.005 | broke by step 8 | 87× |
| 90%, `share` | 0.01 | broke by step 1 | – |
| 90%, `share` | 0.02 | broke by step 1 | – |
| 90%, `share` | 0.03 | broke by step 1 | – |
| 60%, `barrier` | 0.005 | lasted all 190 steps | 54× |
| 60%, `barrier` | 0.01 | lasted all 95 steps | 137× |
| 60%, `barrier` | 0.02 | broke by step 16 | 163× |
| 60%, `barrier` | 0.03 | broke by step 4 | 289× |
| 60%, `barrier` | 0.04 | broke by step 1 | 539× |

The new pair's dipole adds to pairs that are already lined up, and full alignment is the most any pair can do. Steps that do survive leave the pairs shaking with far more energy
than this weak light has. At 0.01 λ₀ the shaking swamps the light.

**So holding light and moving freely pull against each other.** From the equations, for a charge smeared over 0.12 λ₀, at β = 1:

| Pairs lined up by the charge | Predicted limit on speed, `share` | The same, `barrier` | Longest single step, λ₀ |
|---:|---:|---:|---:|
| 30% | 0.1% | 0.5% | 0.13 |
| 50% | 0.4% | 2.0% | 0.062 |
| 60% | 0.8% | 3.5% | 0.044 |
| 70% | 1.3% | 5.8% | 0.03 |
| 80% | 2.1% | 9.8% | 0.018 |
| 90% | 3.6% | 17.1% | 0.0092 |
| 95% | 5.1% | 20.7% | 0.0045 |

**Momentum.** Fleming puts a body's inertia down to pairs set turning by its moving *matter*, most of them inside the body. The force "cannot be electromagnetic", he says. "It must be
mattermagnetic" (*The Zero-Point Universe*, ch. 10). This model has no matter field, so it can't test that. What it has is the electric counterpart: a moving charge sets the pairs round it
turning. He calls that "something akin to inertia for electric forces" (ch. 6). The charge's own field behaves that way. Its momentum is
proportional to speed, to within 0.5% from 0.5% to 6% of c, and at steady speed its energy stays within 1% (2% under the stiffest law).
Under the default law it comes to 1.4 times the energy of the settled field ÷ c², close to the textbook 4/3 for a charge. Under the stiffest it is 1.2 times.
The light does not. At 1% of c or less its momentum is 7 to 40 times its energy × speed ÷ c². By 2% it is near zero or backwards. So it does not act like added mass.

**So** a charge can hand its light on, but only slowly and in tiny steps. Electrons can move at nearly c, so this is not how an electron holds together.

Limits: every step is sudden and evenly timed. The next section makes them gradual. An irregular handover might also do better. The light is weak. If it were one quantum, the charge would be
thousands of electron charges. One electron's charge lines up so few pairs that long steps should be easy for it, but it can't hold light. The predicted limit leaves out waves shorter than about 0.1 λ₀.

## What if the charge is handed over gradually?

In `handover.py` each new pair's dipole appears all at once. In `gradual.py` it grows from nothing over a set time, so the charge drains from one place
as it builds up at the next. The pairs still never move. This is our variation. Fleming has the electron "appear to move almost instantaneously", by about
the wavelength of the pair that forms (*Quantum jumps*, p. 2).

**A gradual step doesn't break the pairs.** In 2 T₀ the charge can go a whole λ₀, about 100 times the longest sudden step.
Steps of 0.2 and 0.3 λ₀ taken in 1 T₀ do break them.

**Keeping the light takes longer.** Halfway, each place has half the charge, so it holds the light less firmly and the light turns more slowly. Before the runs
we guessed that a step must last at least one full turn of the difference between that rate and the ceiling for waves in open space.
Light counts as held if it turns faster than that ceiling, so that it can't leave. The table gives the share still held 30 T₀ after the step, at β = 1.

| Step, λ₀ | Law | 1 T₀ | 2 T₀ | 5 T₀ | 10 T₀ | 20 T₀ | 40 T₀ | 80 T₀ | Shortest we expected, T₀ |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.05 | `share` | 98% | – | 99% | 100% | 99% | 99% | – | 8 |
| 0.1 | `share` | 92% | – | 94% | 99% | 99% | 99% | – | 10 |
| 0.2 | `share` | pairs broke | – | 85% | 88% | 95% | 99% | 99% | 18 |
| 0.3 | `share` | pairs broke | 73% | 76% | 78% | 83% | 89% | 96% | 33 |
| 0.5 | `share` | – | 37% | – | – | can't tell | – | can't tell | 65 |
| 1 | `share` | – | 0% | – | – | 2% | – | 4% | over 500, to cross |
| 0.2 | `barrier` | mixed up | 77% | 87% | 94% | – | – | – | 5 |
| 0.3 | `barrier` | – | – | 70% | 78% | – | – | – | 8 |

- Up to 0.2 λ₀ the guess is about right: given that long, 95% or more stays. At 0.3 λ₀ it is too short. Even 40 T₀ keeps only 89%.
  There, halfway, the light is shared about equally between two rates. Going by the strongest, as we first did, gave 24 T₀, but which of the two that is turned on rounding.
  So where rates have nearly equal shares we now go by the slowest.
- Under the stiffest law a 0.2 λ₀ step takes about half as long for the same share.
- **Over a whole λ₀ the charge arrives without its light.** We expected that. Halfway, light that is alike at both places and light that is opposite at the two
  turn at the same rate, to within 0.001 turns per T₀. So light would need 500 T₀ or more to cross.
- Over half a λ₀ we expected to lose most of it, because one of the light's two swings would need nearly 200 T₀ to cross. At 2 T₀, 37% is held.
  "Can't tell" means much of the light turns too close to the ceiling to call. There, a rougher estimate from half the work differs by more than 5 points.
- "Mixed up" means shaking pairs traded energy with the light. What looks held is then more than all the light there is.

**One step after another, the losses add up.** Each run covers 1 λ₀, or about 2 λ₀ at 2% and 4% of c and 3 λ₀ at 3%.

| Average speed, of c | Law | Tiny steps | 0.05 λ₀ | 0.1 λ₀ | 0.2 λ₀ |
|---:|---|---:|---:|---:|---:|
| 0.5% | `share` | 98% | – | 96% | 86% |
| 1% | `share` | 98% | 92% | 84% | 78% |
| 2% | `share` | 98% | pairs broke | 67% | – |
| 3% | `share` | can't tell | – | – | – |
| 2% | `barrier` | – | – | 86% | 56% |
| 4% | `barrier` | mixed up | – | 54% | 38% |

- At each speed, the shorter the steps the more light stays, unless the pairs break.
- The stiffest law seems to help: 86% against 67% for 0.1 λ₀ steps at 2% of c. But that 86% isn't settled. The first solver gave 80%. In a 3.75 λ₀ box the same walk ends mixed up, because
  the charge's own field shakes harder there (see "Timing matters too"). The light's own pattern ends with 80% of its first strength in that box and 77% in the 3 λ₀ one,
  so the light itself is probably much the same. The other three figures for this law haven't been checked in a wider box.
- At 3% of c the two estimates are 59% and 53%.

**Correction, 26 December 2026.** The first version of this table used a box 2 λ₀ wide for the walks at 2% of c and faster. That was too narrow. Its edge soaked up
light that was still going along with the charge, and it damped the shaking that breaks the pairs. The 2% row read 95%, 90% and 61%, the 3% row 49%, and the stiffest
law 67% and 50% at 2% and 49% at 4%. These walks now have 3 λ₀, or 3.75 λ₀ at 3% of c.

**Timing matters too.** Once a handover has disturbed it, the charge's own field rings, at 2.45 and 2.83 turns per T₀. Both are above the ceiling, so the ringing can't leave.
It is not the light, which has another pattern and turns at 2.42. Even steps every 2.5 T₀ push at every multiple of 0.4 per T₀, and 2.8 is one of them. Pushes that keep time with the
ringing should add up, as they do on a swing. So we tried even steps of other lengths in time, all at 2% of c:

| Step, λ₀ | One every, T₀ | Ringing we expected at most, ÷ the light's energy | Ringing left 30 T₀ after the last step | Light held |
|---:|---:|---:|---:|---:|
| 0.046 | 2.3 | under 0.1 | 0.02 | 97% |
| 0.0492 | 2.46 | 15 | 0.1 | 97% |
| 0.05 | 2.5 | 8 | – | pairs broke at 90 T₀ |
| 0.054 | 2.7 | under 0.1 | 0.02 | 93% |
| 0.0574 | 2.87 | 28 | – | pairs broke at 80 T₀ |
| 0.058 | 2.9 | 0.5 | 0.4 | 92% |
| 0.05 | 2.5 on average, at random | 1.3 | 1.8 | 89% |
| 0.05 | the same, another try | 4.1 | 2.8 | 79% |

- The expected values take the charge's own field in a box as wide as the walks', and let the ringing slow down while the charge is split. Nothing is tuned to fit the walks.
- They pick out the two timings that broke the pairs, 2.5 and 2.87 T₀, and come within a factor of 1.5 of the ringing seen at 2.9 T₀ and in the uneven walks.
- They are wrong about 2.46 T₀, which keeps time with the slower ringing. Hardly any built up. So keeping time with the faster ringing breaks the pairs, and keeping time with
  the slower doesn't seem to. We don't know why.
- **Correction, 26 December 2026.** We first worked this out in a box 2 λ₀ wide, and it then needed one number tuned to the walks at 2.3, 2.5, 2.7 and 2.9 T₀. In the right box it doesn't.
  The first version is the one that picked out 2.46 and 2.87 as the next timings to try.
- The same sum does fairly well under the stiffest law, where the charge rings at 2.44, 3.25 and 5.19 turns per T₀. Steps of 0.1 λ₀ every 2.5 T₀ should leave at most 0.6 times the light's
  energy, and leave 0.5. The other walks in a 3 λ₀ box leave 0.3 to 0.6 of the most expected. But it fails for the 0.1 λ₀ walk at 2% of c in the 3.75 λ₀ box: at most 0.03 expected, 0.41 seen.
  So something other than pushes adding up feeds the ringing there. We first blamed the steps keeping time with it, and that was wrong.
- The bad timings are narrow. A step every 2.9 T₀ instead of 2.87 loses only 8% of the light.
- With random timing the pairs survived both times. It doesn't always help the light, though: with 0.1 λ₀ steps 57% is held, against 67% with even ones.
  Fleming gives no rule for when a jump comes.

**Checks.** For single steps, a wider box, a finer grid, half the time step, steps along the light's spin and 120 T₀ of waiting instead of 30 each change the share by 3 points or less.
Each is set against a run alike in all else. Steps of 0.5 λ₀ are left out, as there it can't be told.
At 1% of c a wider box changes a walk by 2 points or less. At 2%, 0.1 λ₀ steps keep 61%, 67% and 67% in boxes of 2, 3 and 3.75 λ₀. Under the stiffest law that check fails, as above.
The walk with a step every 2.5 T₀ breaks 5 T₀ later with half the time step. In a 4 λ₀ box its pairs last, but it ends mixed up, so when it goes wrong depends on the box.
Long steps need wide boxes, because halfway the light spreads out. The instalments must also come often enough. Under the stiffest law, ten in each T₀ fed
the light until it had five times its energy. Twenty and fifty agree, so those runs use at least twenty.

**So** a gradual handover removes the limit on how far one step can go, but not the cost in light. Fleming's own kind of jump is quick and about a wavelength long.
Given 2 T₀ the pairs survive that, but the light stays behind. That need not count against him. His new electron is "a different electron", so it may bring its own light.
This test only asks whether the old light can be passed on. The next section tries the other.

Limits: steps all go one way, and only a few timings were tried. The light is weak, and only one charge was tried: 90% of the pairs lined up, smeared over 0.12 λ₀.

## What if the new pair brings its own light?

Fleming's new electron is "a different electron", which "must have the same energy and momentum" as the old one, "or the excess energy must be emitted
in some other way" (*Quantum jumps*, p. 2). So in `own_light.py` the new pair's electron arrives already holding light. Its positron is the same thing
with every field reversed, so it brings the opposite light and cancels what the old electron held. Fleming doesn't say either of these. They are our additions.
Both are put in by hand, so this doesn't ask where the energy comes from.

**All at once.** First the pair arrives in one go, with the whole settled field of both its halves, 1 λ₀ apart. If the new light is in step with the old, everything
simply appears further on. That is built in, and it checks the code. We then put the new light out of step.
Before the runs we expected the new light to arrive in full anyway, and the energy to rise by up to 4 sin²(π × turns out of step) times what the light began with.

| Out of step by, turns | Light with the charge 30 T₀ later | Light energy just after, × the start | 30 T₀ later | Most we expected just after |
|---:|---:|---:|---:|---:|
| 0 | 99% | 1.0 | 1.0 | 1.0 |
| 1/16 | 99% | 1.1 | 1.0 | 1.2 |
| 1/8 | 99% | 1.6 | 1.2 | 1.6 |
| 1/4 | 99% | 2.9 | 1.6 | 3.0 |
| 1/2 | 99% | 4.8 | 2.3 | 5.0 |
| 3/4 | 99% | 2.9 | 1.7 | 3.0 |

- The second column is the strength of the light's own pattern round the charge. The next table gives energy instead: all the light turning too fast to leave, ÷ the light at the start.
- The new light arrives in full whatever its timing. What suffers is the old light. It isn't cancelled, and with its charge gone it drifts off.
- A quarter of a turn out, the jump throws off about twice the energy the electron's light holds. Fleming's electron "can jump from place to place without absorbing or
  emitting photons" (*Quantum jumps*, p. 2). In this model that needs the new electron to be in step with the old.

**Over a set time.** Next the pair builds up as in the last section, with only a line of dipoles between its halves, so the rest of the field has to spread from there.
The new light builds up with it. It either turns at the rate of settled light, or falls in with the light already at its place, which turns more slowly while the charge is split.

| Step, λ₀ | Law | Time, T₀ | Old light passed on | New light, settled rate | New light that falls in step | Shaking seen after the step, ÷ the charge's own field energy |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `share` | 1 | – | pairs broke 2 to 3 T₀ after it | – | – |
| 1 | `share` | 1.5 | – | 78% | 85% | 47% |
| 1 | `share` | 2 | 0% | 72% | 83% | 20% |
| 1 | `share` | 3 | – | 57% | 77% | 3.1% |
| 1 | `share` | 5 | – | 33% | 71% | 0.4% |
| 1 | `share` | 10 | – | – | 63% | under 0.1% |
| 0.5 | `share` | 2 | 37% | – | 82% | 5.2% |
| 0.3 | `share` | 2 | 73% | – | 88% | 1.8% |
| 1 | `barrier` | 2 | – | – | mixed up | 15% |
| 1 | `barrier` | 5 | – | – | 38% | 0.3% |

- **Quicker is now better**, the reverse of the last section. Old light needs time to cross. New light doesn't, and a slow step leaves both places short of charge for longer.
- Quick steps cost something else. The charge's own field has to rearrange itself, and that leaves it shaking. The table's figures are for a 3 λ₀ box, whose edge soaks up
  some of it during the step. In 4 and 5 λ₀ boxes a 2 T₀ step leaves about 30%, not 20%. This light is so weak that even 20% is about 2,000 times its energy. Nearly all of the
  shaking leaves within 20 T₀. There is none if the pair arrives with its field in place, as in the first table.
- Under the stiffest law less is held: 38% over 5 T₀, against 71%.
- If the pair's positron brings no opposite light, 87% is held, not 83%. But the old light isn't cancelled, and light energy ends at 1.16 times the start.
- Half a turn out of step over 2 T₀, light energy is 3.6 times the start just after the step, and too much of it turns near the ceiling to say what is held.

**One jump after another.** Four steps of 1 λ₀, one every 5 T₀, average 20% of c. For light passed on in tiny steps the predicted limit was 3.6%.

- Steps of 2 T₀, with new light that falls in step: 84% is held at the end, against 83% after one step. The losses don't add up, because each new electron brings a full share.
- Steps all at once, each out of step by a random amount (0.51, 0.95, 0.14 and 0.95 turns): the light with the charge ends at 100% of its first strength.
  That is its pattern's strength, as in the first table. But each jump leaves some behind, and light energy reaches 4.8 times the start. If the timing really is random, a jump should throw off about twice the energy the light
  holds, on average.

**Checks.** For the 1 λ₀ step in 2 T₀, a finer grid, a wider box, half the time step and a step along the light's spin each give 82% to 84%, against 83%.
The walks use a box 5 λ₀ long. In a first try with a 3 λ₀ box, the charge came round to the light it had left at the start and picked it up again, so we threw those runs out.

**So** the limits on step length and speed came from asking old light to follow. A new electron with its own light can appear a whole wavelength away and carry on.
What replaces those limits is a matter of timing: the new light has to be in step with the old. Out by 1/16 of a turn, a jump throws off 15% of the energy the light holds.
Out by half a turn, it throws off nearly four times as much as the light holds.

Limits: the new light is made to order, always with the full pattern and strength. Nothing here says how a passing pair would come to hold light, or be in step.
A pair that arrives whole sets up its field everywhere at once, which nothing in the model could do by itself. The light is weak, and the charge isn't an electron's.

## Are permanent pairs a fair approximation?

Fleming: when a rotating zepton dies "a new one takes its place in the empty spot conserving angular momentum by
continuing the rotation" (*The Zero-Point Universe*, ch. 6). If so, renewal changes nothing. `renewal_check.py`
lets pairs die at random and spoils the handover, for 38 T₀ (about 100 turns).

| What a new pair does | Pair lifetime, T₀ | Energy left | Predicted |
|---|---:|---:|---:|
| Continues the rotation exactly | 0.00476 | 99.8% | 100.0% |
| Loses 0.001% | 0.00476 | 98.3% | 98.4% |
| Loses 0.01% | 0.00476 | 85.2% | 85.4% |
| Loses 0.01%, 64³ grid | 0.00476 | 85.3% | 85.4% |
| Loses 0.1% | 0.00476 | 20.6% | 20.7% |
| Random errors of 10% | 0.00476 | 100.2% | 100.0% |
| The same, one pair per cell | 0.00476 | 133.2% | 100.0% |
| Copies neighbours within 0.003 λ₀ | 0.00476 | 2.3% | 2.5% |
| Copies neighbours within 0.01 λ₀ | 0.00476 | 0.0% | 0.0% |
| Copies neighbours within 0.03 λ₀ | 10 | 85.3% | 85.8% |
| Starts still | 1e+03 | 99.1% | 99.3% |
| Starts still | 100 | 92.6% | 92.8% |
| Starts still | 10 | 47.5% | 47.2% |
| Starts still | 1 | 0.1% | 0.1% |

The predictions come from the share of the light's energy held as pair rotation (10%), with no fitting.

- To keep 90% of the light for 100 turns, a pair may lose only 0.007% of its rotation per handover at 79 lifetimes
  per turn, or 0.04% at 13. Those are our estimates of the lifetime, ħ/4mc² and h/4mc², against Fleming's rate of turning.
- Copying the neighbours blurs the pattern. It must be the same spot that carries on.
- Random errors that average to zero do little harm with 8 pairs per cell. With one pair per cell, 10% errors
  pumped the energy up by a third.

**What this cannot test.** Alignment is always passed on, because at s = 0 it is the field itself. A new pair that
forms pointing at random is outside this model. Nor does the model say how the handover would work.

## What if the pairs aren't all alike?

Every pair above swings at the same rate of its own, 5 turns per T₀. Fleming says "quantum fluctuation wavelengths exist in a
continuum rather than being mono-energetic" (*Physical Constants*, p. 2), hypothetically "from the size of the visible universe to
the Planck length" (*Electron Properties*, p. 5). `mixed_pairs.py` mixes the rates. His frequency is how often a pair forms and collapses. We assume
that a pair's tilt swings faster or slower along with it. He gives no shares for the mix, so the ones below are ours.

Kind j is a share w_j of the pairs, with its own rate u_j, tilt p_j and turning v_j. Neighbours of every kind still resist turning at
different rates, so that torque acts on the average turning V = Σ w_j v_j. With both resistances growing equally (β = 1):

    dv_j/dt / u_j² = −p_j − b dV/dt,    b = 1/(ω₀² y),    y = x/(1 − x),    x = (rate of the light / rate of the pairs)² when all are alike

**The light keeps its shape exactly,** whatever the mix. Only the kinds are left to work out, so this needs no 3D run. Solving for every
kind at every radius gives the same strength to within 0.1%, and the shape strays by less than 1 part in 10¹⁰.

**Pairs that last.** Rates are spread evenly either side of 5. The light starts with all pairs in step. "Strength" is the swing of the average tilt.

| Spread | Slowest pairs, turns per T₀ | Ceiling | Rate at which light is held | Strength after 100 T₀ | The same, `barrier` |
|---|---:|---:|---:|---:|---:|
| none | 5 | 2.289 | 2.422 | 100% | 100% |
| ±20% | 4 | 2.276 | 2.405 | 99% | 98% |
| ±40% | 3 | 2.220 | 2.335 | 95% | 79% |
| ±50% | 2.5 | 2.152 | 2.246 | 84% | 24% |
| ±60% | 2 | 1.969 | 1.991 | 18% | under 1% |
| ±80% | 1 | – | – | under 1% | under 1% |
| ±100% | 0 | – | – | under 1% | under 1% |

- A mix does little harm until the slowest pairs are as slow as the light: 2.42 turns per T₀ for `share`, 2.98 for `barrier`.
  Pairs that slow swing in time with the light and soak it up.
- It takes very few. Suppose a small share of the pairs has rates spread evenly from 0 to 5 and the rest have 5:

| Share of slow pairs | Energy of held light left after 400 T₀ | Ordinary light, 1 turn per T₀, loses half its energy in |
|---:|---:|---:|
| 1 in 1,000,000 | 99.7% | 360,000 wavelengths |
| 1 in 100,000 | 97% | 36,000 |
| 1 in 10,000 | 76% | 3,600 |
| 1 in 1,000 | 7% | 360 |
| 1 in 100 | none | 36 |

- The last column has nothing to do with the trap. Any light dims if some pairs share its rate. Real space is far clearer than this, so in
  this model the range can't reach down to the rate of any light that crosses space, unless those pairs give back what they take.
  Fleming's range does reach that far down, so lasting pairs with rates of their own can't be the whole story.

**Pairs that come and go.** A new pair is now usually of another kind than the one it replaces. It takes over the tilt. It can't also take over
both the old one's spin and its energy, because its rate is different. Lifetimes are ours, as above: ħ/2E is 1/4π, about 1/12, of a pair's own turn, and h/2E is half a turn. Default law:

| Spread | Pairs last, own turns | Spin taken over: light energy lost per turn | Energy of random shaking gained per turn | Energy taken over: light energy lost per turn |
|---|---:|---:|---:|---:|
| ±5% | ½ | 0.18% | 0.34% | 0.25% |
| ±5% | about 1/12 | 0.04% | 1.1% | 0.14% |
| ±10% | ½ | 0.73% | 1.4% | 1.0% |
| ±10% | about 1/12 | 0.15% | 4.4% | 0.57% |
| ±20% | ½ | 3.1% | 5.6% | 4.2% |
| ±20% | about 1/12 | 0.61% | 19% | 2.3% |
| ±50% | ½ | 32% | 43% | 38% |
| ±50% | about 1/12 | 5.1% | 186% | 16% |

- Taking over the spin is Fleming's rule. More of the light stays, but the pairs' random shaking gains energy from nowhere. Taking over the speed of turning gives the same figures.
- Taking over the energy creates none, but the light fades faster.
- So if pairs come and go this fast, either each new pair has the same rate as the one it replaces, or nearly all pairs are alike.
- Fleming's own view may allow the first. The range "does not occur due to the frequency being stamped somewhere" on a pair, but "due to the instantaneous
  variation in local energy of the quantum field" (*Electron Properties*, p. 5). A new pair in the same spot would then have the same rate while
  its surroundings stay the same. We haven't modelled a rate that changes from moment to moment.

**What this assumes.** That the torque between neighbours doesn't care what kind they are. If instead some of it acts only between pairs of one kind,
kinds can turn against each other in short waves, which carry the light off. With two kinds at 5 ± 3%, and all of that torque kept within each kind, 99% of the light's energy is left
after 400 T₀ for `share` and 4% for `barrier`. At ± 10% it is 76% and none. With β below 1 the light's shape would change with the mix, and we haven't tried that.
The light is weak, the charge stays put, and every pair lines up equally with the charge's own field.

## A flat world to try

**Try it live** in the lab works these equations out in the browser while you watch. To make that quick enough, nothing in it changes along z, so a charge is a long rod seen end on.
The light then tips the pairs along z and the charge's own field lies in the plane, so it is easy to say how much light a charge has kept. `flat_light.py` is the careful solver and
`flat_light.js` the quick one in the lab. They share only the equations, and `tests/flat-light.test.ts` holds them to each other.

| Beside a charge that lines up 90% of the pairs | Flat | 3D |
|---|---:|---:|
| Turns of the held light in each T₀ | 2.38 | 2.42 |
| Ceiling for waves in open space | 2.29 | 2.29 |
| Speed limit, share of light speed | 2.5% | 3.6% |

Two things in it are new. We have tried neither in 3D.

- **Light crosses between like charges.** Put two charges 0.6 λ₀ apart, each lining up 60% of the pairs, with light round one. At first 9% of the light is nearer the second charge. After 60 T₀ it is 49%, and 44% is still round the first.
  Nothing carries it. It fits either charge equally well, and the two are close enough for it to leak across.
- **Opposite charges let their light go when they meet.** Bring a pair that each line up 60% together from 1.2 λ₀ at 5% of light speed. They cancel at 12 T₀. By then 23% of the light is still near, and by 30 T₀ it is 6%. The rest is spreading out through open space.

**What to trust.** At 2% of light speed, the light left after 1.2 λ₀ changes by less than 2 parts in 100 with a finer grid, a shorter step or a bigger box.
With no edge to soak anything up, light at rest gains 0.6% of its energy in 50 T₀. Light of strength 0.3 or more takes half the step, because at the usual one it drifts by 3%.
Charges so close that the pairs between them are almost all lined up are least certain. In the jump, light that comes out of step leaves more energy behind than there was, and nothing here says where that would come from.

## Limits

- The charge is put in by hand and smeared over 0.12 λ₀. An equal opposite charge is spread thinly through the box.
- The three laws, the form of the torque and its reach are this lab's choices. The resistance to turning grows with tilt only in `torque_check.py`, `charge_torque.py`, `quantum_charge.py`, `handover.py`, `gradual.py`, `own_light.py` and two runs of `moving_light.py`.
- Our charges line up most of the pairs close in, usually 90% of them, because less holds light too loosely. Fleming has a charge turn only "a small percentage" of them, "and most are only
  oriented to a slight degree" (*The Zero-Point Universe*, ch. 6). He means a unit charge, and one of those can't hold light here.
- All pairs have one rate, except in `mixed_pairs.py`. Fleming's have a wide range of wavelengths.

## Reproduce

```sh
python -m sim.williamson_fleming.full_aether_runs --reuse --workers 1
python -m sim.williamson_fleming.renewal_check --reuse
python -m sim.williamson_fleming.free_light_runs --reuse
python -m sim.williamson_fleming.torque_check --reuse
python -m sim.williamson_fleming.charge_torque --reuse
python -m sim.williamson_fleming.quantum_charge --reuse
python -m sim.williamson_fleming.moving_light --reuse
python -m sim.williamson_fleming.handover --reuse
python -m sim.williamson_fleming.gradual --reuse
python -m sim.williamson_fleming.own_light --reuse
python -m sim.williamson_fleming.move_films --reuse
python -m sim.williamson_fleming.mixed_pairs
python -m sim.williamson_fleming.flat_light
python -m sim.williamson_fleming.vortex_lab --ball-only
python -m unittest sim.williamson_fleming.tests.test_full_aether sim.williamson_fleming.tests.test_renewal_check sim.williamson_fleming.tests.test_free_light sim.williamson_fleming.tests.test_torque_check sim.williamson_fleming.tests.test_charge_torque sim.williamson_fleming.tests.test_quantum_charge sim.williamson_fleming.tests.test_moving_light sim.williamson_fleming.tests.test_handover sim.williamson_fleming.tests.test_gradual sim.williamson_fleming.tests.test_own_light sim.williamson_fleming.tests.test_move_films sim.williamson_fleming.tests.test_mixed_pairs sim.williamson_fleming.tests.test_flat_light
```
