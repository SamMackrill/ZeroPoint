# Light that slows near a charge

Open [Slow light](output/trapped_light.html#ball/slow) in the lab. Code: `slow_light.py`, and `slow_pairs.py` for the runs in 3D. It uses the medium of
[Pairs that carry the whole field](full_aether.md): λ₀ = T₀ = c = 1, ω₀ = 10π, a = 0.06.

**In short.** Fleming says light goes slower near matter. Our rule has done the opposite, and that rule is also what lets a charge hold light. So
we let the magnetic constant rise near the charge as well, until long waves slow down. The light we had been holding then gets away, under every rule we tried.
But other light stays, whose field points to and from the charge and has two to five crests round it. So slower light and held light can go together.

## The clash

- **What Fleming says.** "The speed of light is reduced near matter" (*The Zero-Point Universe*, ch. 23). Matter adds to the van der Waals torque, the torque
  sets both the electric and the magnetic constant, and those set the speed of light (*General relativity as a quantum van der Waals torque effect*, pp. 2–4).
  He doesn't say what lined-up pairs round a charge do to the torque, or how much each constant changes.
- **What our rule does.** The more fully pairs are lined up, the harder they are to line up any further, by F(p). That lowers the electric
  constant near a charge. Where pairs are 90% lined up under `share`, long weak waves go at 1.28 c if their field points across the pairs, and at 2.29 c if it points along them.
- **Why it matters.** Those stiffer pairs are what holds light round a charge. They let it turn faster than the ceiling of 2.289
  turns per T₀, the highest rate of any weak wave in open space, so nothing can carry it off.

## The rule tried here

Let the magnetic constant M rise with the lining up too:

    energy = M |B|²/2 + G (|v|² + a² |curl v|²)/2g + V(p),    dp/dt = v = curl B,    G = F^β,    M = (F + p F')^m

Long weak waves go at √(F/M) with their field across the pairs and at √((F + p F')/M) with it along them. The second is always the
faster. So m is one dial from one case to the other:

| m | Long waves where pairs are 90% lined up (`share`) |
|---:|---|
| 0, the rule so far | 1.28 c across, 2.29 c along |
| 0.5 | 0.84 c, 1.51 c |
| 1 | 0.56 c, 1 c. No long wave beats c anywhere, however far the pairs are lined up |
| 1.5 | 0.37 c, 0.66 c |

That M should rise at all, and by this formula, is our choice. Div p is still fixed for all time and energy is still kept.

## What a charge can still hold

Weak light round one still charge comes in two kinds, and both can be worked out exactly from their shape in distance:

- **Along the shells.** The field runs along the shells round the charge. This is the light in all our earlier runs.
- **In and out.** The field points to and from the charge as well as round it, and has one or more crests going round. When k crests all go round the same way, as the lab draws them, it carries kħ about
  the axis for each quantum. We tried up to five. The charge's own field [rings](full_aether.md) as the one-crest kind after a jump.

Turns per T₀ under `share` with β = 1 and pairs lined up by up to 90%. A dash means the charge can't hold it.

| m | Along the shells | In and out, 1 crest | 2 crests | 3 | 4 | 5 |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 2.42 | 2.83 | 3.34 | 3.50 | 3.44 | 3.28 |
| 0.5 | – | 2.43 | 2.86 | 3.11 | 3.17 | 3.09 |
| 1 | – | – | 2.38 | 2.63 | 2.78 | 2.82 |
| 1.2 | – | – | – | 2.44 | 2.61 | 2.68 |
| 1.5 | – | – | – | – | 2.32 | 2.44 |

Roughly how far m can go before the charge lets go, for all the rules, at 90%:

| Rule | Along the shells | 1 crest | 2 | 3 | 4 | 5 |
|---|---:|---:|---:|---:|---:|---:|
| `share`, β = 1 | 0.34 | 0.76 | 1.12 | 1.36 | 1.54 | 1.68 |
| `share`, β = 0 | 0.77 | 1.07 | 1.37 | 1.59 | 1.75 | 1.87 |
| `rotor`, β = 1 | 0.39 | 0.82 | 1.14 | 1.33 | 1.46 | 1.57 |
| `rotor`, β = 0 | 0.82 | 1.11 | 1.38 | 1.56 | 1.68 | 1.78 |
| `barrier`, β = 1 | 0.53 | 0.90 | 1.15 | 1.29 | 1.39 | 1.45 |
| `barrier`, β = 0 | 0.97 | 1.19 | 1.43 | 1.57 | 1.68 | 1.75 |

- **The light we had been holding needs waves faster than c.** Under every rule it is gone before m = 1.
- **In-and-out light with two to five crests outlasts m = 1** under every rule at 90%, and at every alignment we tried from 60% to 95% with `share` and β = 1. Its swing is mostly
  along the pairs, where lining up is hardest. This doesn't go on for ever: with 15 crests or more the charge can't hold it at m = 1.
- Past m = 1 every long wave near the charge is slower than c, and light with three or more crests is still held.

## Checks

- With m = 0 the light along the shells matches the older radial solver, and the one-crest light matches the ringing heard in 3D: 2.83 turns per T₀ for `share`,
  and 5.22 against 5.19 for `barrier`.
- The energies of five of these lights, added up on a grid in x, y and z with every curl taken there, give the same rates within 2%.
- A finer grid changes the rates by less than 0.1%, in four cases that include the stiffest rule at 95%.
- Light close to the ceiling reaches far out. So whenever a rate comes within 2% of it, the light is worked out again in a box twice as wide.
  The m at which the charge lets go is good to about 0.01.

## What this doesn't show

- The light is weak and the charge stays still. Whether such light lasts when it is strong, or when the charge moves on, needs 3D runs with M in them.
- None of this light has a spin of ½ħ.
- Raising only the density of pairs near a charge, or both constants together by the same factor, slows long waves too. But it lowers the highest local
  rate as well, so a charge couldn't hold light above the ceiling that way. Gemini worked this out when we asked it for other rules, and we haven't tested it.
- This doesn't bring Williamson's loop back. It turns far below the ceiling. In [our launches](double_loop.md), keeping a fifth of its light for six turns took a path on
  which light goes seven to ten times slower.
