# Twisted light: free rings, and light round a charge

Open [Round a charge](output/vortex_lab.html#ball/charge) or [Free rings](output/vortex_lab.html#ball/rings)
in the lab. The [standalone page](output/trapped_light.html) has both and works offline.
This follows [the round patch of trapped light](trapped_light.md) and uses the same medium:
s = 0.5, ω₀ = 10π, ζ = 0.85, Ps = 1.

**In short.** Free rings with an extra twist are exact solutions, but unstable. All of them
broke. A central charge holds twisted light with no pivot, which is closer to Fleming's
electron. That trap is exact for very weak light and lasts at least 100 T₀ for weak light.
It is not permanent. Neither gives an electron.

## Free rings

Give the turning field of the round patch m extra turns round the axis.

```text
E = f(ρ, z) (cos a, sin a, 0)     p = −P (cos a, sin a, 0)     a = ωt + mφ
f_ρρ + f_ρ/ρ + f_zz − m² f/ρ² + ω² (s f − P) = 0
B = (−f_z cos a, −f_z sin a, K cos(a − φ))     Π = K sin(φ − a)     K = (f_ρ + m f/ρ)/ω
E × B + Π E = −f K φ̂
```

|p| is constant in time at each point, so there are no harmonics. The pivot is essential.
A ring with |m| = 1 has about 3.3 times the energy of the round patch at the same frequency.

| 10% random push | Grid | Twist halved by | Energy left at 40 T₀ |
|---|---:|---:|---:|
| m = 1, 5.70 turns per T₀ | 80³ | 11 T₀ | 97% |
| m = 1, 6.32 | 80³ / 112³ | 5 / 5 T₀ | 85% / 75% |
| m = 1, 6.89 | 80³ / 112³ | 5 / 5 T₀ | 60% / 63% |
| m = 2, 6.89 | 80³ | 5 T₀ | 49% |
| m = 1, 6.71, no push | 80³ / 112³ | 28 / 28 T₀ | 85% / 85% |

All thirteen pushed runs broke. The unpushed ring splits into two round patches. The time of
the split agrees between grids. The debris afterwards does not always.

**Why a ring cannot give ½.** Turn the pattern about the axis by an angle α. The result is the same
as a shift in time, so each unit of action N carries angular momentum (1 − m)N. That is 0 for
m = 1 and 2N for m = −1. A single-valued field needs whole m. The earlier suggestion to search this
family for ωJ/U = ½ was therefore mistaken. Equal parts of m = 0 and 1 could average to ½,
but so could any other value, so that would not explain an electron.

## Light round a charge, without the pivot

Fleming describes an electron as a bare charge with pairs polarised round it
([Electron Properties](../../docs/papers/), pp. 1–6). Fix a smeared charge at the centre and let
the pairs settle. They open radially by p₀(r), which softens them by F(p₀). Now add weak light
whose field runs along the shells.

```text
E = f(r) r̂ × ∇Y_lm     div E = 0, so no charge gathers and no pivot is needed
f'' + 2f'/r − l(l+1) f/r² + ω² [s − g/(ω² − ω₀² F(p₀))] f = 0
```

Near the charge the medium is clear. Further out it reflects. The default charge opens the
pairs to Ps at 0.3 λ₀ and holds light at 6.264 turns per T₀ for l = 1 and 6.581 for l = 2.

**The pattern goes round and the pairs do not.** With m = 1 one crest runs round the equator per
field turn. At 0.15 λ₀ that is 5.9 c. Energy moves at no more than 0.72 c and takes about 20
field turns per circuit. Fleming says "it appears like the dipoles are almost
rotating in unison" and compares this to a string of lights "when the lights are not moving at all"
(p. 5). The match is our reading. He does not derive this wave or a frequency for it.

### Three-dimensional tests

One pair per edge, double precision, pivot off, no renewal, drive or friction. Energy is the departure from the
settled state. **Wave left** is the size of p and its velocity projected on the launched
pattern, relative to its size at launch, so ripples do not count. Strength is the peak p of the light, in Ps.

| Run | Grid | Time, T₀ | Energy left | Wave left |
|---|---:|---:|---:|---:|
| Strength 0.1 | 60³ / 80³ / 120³ | 100 | 100.00% each | 100.0% each |
| Same light, no charge | 80³ | 100 | 0.00% | 0.0% |
| Charge, dipoles that never soften | 80³ | 100 | 0.00% | 0.0% |
| No twist, m = 0 | 80³ | 100 | 100.00% | 100.1% |
| Bare share 0.2, larger charge | 96³ | 100 | 99.9% | 100.0% |
| Strength 0.1, no push | 80³ | 400 | 82.5% | 59.5% |
| Strength 0.1, 30% random push | 80³ / 112³ | 400 | 65.9% / 65.7% | 46.6% / 23.1% |
| The same, another push | 80³ | 400 | 68.2% | 47.0% |
| Strength 0.05, 30% push | 80³ | 400 | 78.1% | 57.7% |
| Strength 0.3 | 80³ / 112³ | 100 | 94.2% / 97.9% | 81.6% / 81.3% |
| Strength 0.5 | 80³ / 112³ | 100 | 64.2% / 80.4% | 29.7% / 19.5% |
| Strength 1.0 | 80³ | 100 | 47.5% | 3.3% |

The trap itself is resolved and the same on all grids. The break-up is not: at late times the
wave left still depends on the grid. Stronger light goes sooner. Ripples grow to take the
wave's energy. The cause has not been traced.

With m = 2 the total wave keeps 100%, but part of it stops travelling round: 69% still
does at 100 T₀ on 80³ and 93% on 120³. A cubic grid splits the two halves of that pattern in
frequency, so this is a grid effect.

### Fleming's neighbour torque

Fleming has van der Waals torque resisting each pair's rotation. The existing same-sense spring
stands in for it, as a hypothesis. At 0.01, 0.03 and 0.1 c it does no harm to weak light: 100.0% of the wave is left
after 40 T₀ on both grids. It does not rescue strong light. At strength 0.5 the wave left at 100 T₀ is 30%
with no spring, 8% at 0.1 c and 2% at 0.3 c.

## How close is this to Fleming's aether?

| Fleming | Here |
|---|---|
| A bare charge polarises the pairs around it | Yes. The charge is put in by hand and smeared over 0.09 λ₀ |
| Pairs turn where they are | Yes |
| No pivot field | Yes, round a charge. With this softening, free rings need Williamson's |
| Neighbours resist turning | Tested as a spring. Weak light survives it |
| Pairs appear and vanish | Not included. These pairs are permanent |
| The pairs carry the whole field (s = 0) | **No.** This trap needs s > 0. Pairs that stiffen do without ([Pairs only](full_aether.md)) |
| Softening of opened pairs | An assumption of this lab. Fleming gives no such law |

The last two matter most. For light to be trapped, (ω/ω₀)² must lie between 1/s − ζ and 1/s. The least
charge that holds l = 1 light opens the pairs to Ps at the radius below, for a charge
smeared over 0.03 λ₀. It grows close to 0.1/√s, so the trap is lost as s → 0.

| Bare share s | 0.5 | 0.3 | 0.2 | 0.1 | 0.05 | 0.02 |
|---|---:|---:|---:|---:|---:|---:|
| Radius, λ₀ | 0.125 | 0.171 | 0.215 | 0.312 | 0.446 | 0.712 |

## Where to go next

1. **Ask what replaces softening at s = 0.** Pairs that stiffen when nearly fully aligned would raise the
   resonance near a charge. Light just above ω₀ could then be shut in even with s = 0. But the
   response is infinite where the light meets the local resonance, so the model needs a
   justified neighbour law before a run would mean anything. **Done:** see [Pairs only](full_aether.md).
2. **Trace the slow break-up.** Linearise about the finite wave and find which ripples grow.
3. **Add pair renewal round the charge.** Phase 2d found that only closure-timed renewal is harmless.

## Reproduce

```sh
python -m sim.williamson_fleming.ring_runs --reuse
python -m sim.williamson_fleming.vortex_lab --ball-only
python -m unittest sim.williamson_fleming.tests.test_ring_trap
```

Code: [ring_trap.py](ring_trap.py) (exact solutions), [ring_runs.py](ring_runs.py) (rings and the archive),
[shell_runs.py](shell_runs.py) (charge). The set takes about an hour on a Radeon RX 7900 GRE.
