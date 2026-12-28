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

## Does it last? In 3D

All of that is for weak light round a still charge, worked out from its shape alone. `slow_pairs.py` runs the same rule in full on a grid in 3D, for light of any
strength and pairs that lie any way. Everything here has `share`, β = 1, pairs lined up by up to 90% and, unless we say so, m = 1 and light with four crests.

Once M depends on how the pairs lie, energy is only kept if the magnetic field pulls the pairs further into line, by M'|H|² with H = B/M. That isn't a further guess. It
follows from the energy above. It does next to nothing with weak light round a still charge, but matters more and more as fields get stronger.

**Weak light lasts.** Light that swings the pairs by up to 2% of full alignment was followed for 300 T₀, about 830 turns. All of its energy was still near the charge, and
it had kept 98.6% of its shape. The same light with no charge has lost half its energy in 3 T₀.

| Light round a still charge | Energy left near it after 100 T₀ |
|---|---:|
| 1 crest | 0.1% |
| 2 crests | 96.0% |
| 3 crests | 99.9% |
| 4 crests | 100.0% |
| 5 crests | 99.8% |
| 4 crests, no charge | 4.5% |

These bear out the table above: one crest gets away and two to five stay. All but the four-crest run use a coarse grid, on which the light slowly changes shape but doesn't leave.

**Stronger light breaks up.** Light that swings the pairs by 5% holds its shape for about 17 T₀, or 45 turns. Then fine ripples grow in it, going both ways round, and
two thirds of it flies off. What is left is weaker and nearly all has four crests again, and it leaves more and more slowly. At 3% the same thing happens later, and the light settles at much the same share.

| Swing | Cells in each λ₀ | A tenth of the shape lost by | Light near the charge at the end |
|---:|---:|---:|---:|
| 2% | 48 | 53 T₀ | 20% after 300 T₀ |
| 2% | 64 | not in 300 T₀ | 100% after 300 T₀ |
| 3% | 48 | 29.5 T₀ | 21% after 150 T₀ |
| 3% | 64 | 71 T₀ | 36% after 150 T₀ |
| 3% | 80 | 86 T₀ | 38% after 120 T₀ |
| 5% | 48 | 12.5 T₀ | 14% after 60 T₀ |
| 5% | 64 | 17 T₀ | 24% after 60 T₀ |
| 5% | 80 | 16.5 T₀ | 31% after 40 T₀ |
| 5%, in a box a quarter wider | 64 | 16.5 T₀ | 33% after 40 T₀ |
| 5%, tilted 45° to the grid | 64 | 16.5 T₀ | 17% after 60 T₀ |

A grid that is too coarse breaks up light of any strength too soon. At 5% the finest two agree, and so do the wider box and the tilted light. So neither the box nor the grid sets when that light
breaks up. The tilted light ends with 17% near the charge, against 24% on the same grid without the tilt, so how much would be left in open space is only rough. At 3% the time still creeps up from one grid to the next, so take 86 T₀ as rough.

**Light goes along with a moving charge.** Here the charge is handed on from pair to pair in tiny steps, ten in each T₀, as in [our earlier runs](full_aether.md). It gets up to speed
gently, over 20 T₀. The light has four crests and swings the pairs by 2%. We count the energy of the light alone, with its own magnetic field.

| Speed of the charge | How far it goes | Light still near it, with slowing | Without |
|---:|---:|---:|---:|
| 1% of c | 1 λ₀ | 96% | 100% |
| 2% | 2 λ₀ | 93% | 101% |
| 4% | 1.6 λ₀ | 79% | 99% |
| 6% | 2.4 λ₀ | 76% | 100% |
| 10% | 4 λ₀ | pairs pass full alignment | 97% |
| 20% | 8 λ₀ | pairs pass full alignment | 4% |
| 30% | 12 λ₀ | pairs pass full alignment | 0.3% |

- **Without the slowing, this light keeps up at 10% of c, but not at 20%.** It falls behind as the charge goes from about 13% to 19%. That fits the speed at which waves in open space can first keep pace with
  the light and carry it off: 14% for light with one crest, and 20 to 23% with two to five. The light we used [before](full_aether.md) was left behind above 3.6%.
- **With the slowing, some light is lost even at low speeds.** By the same reckoning, light with two crests can be carried off above 2.5%, and light with one isn't held at all. The motion turns some of the light into both.
- **A charge that slows light can't go faster than about 10% of c here.** The pairs passed full alignment when it reached 9.9%, 10.4% and 10.6% on its way to 10%, 20% and 30%. A moving charge has a magnetic
  field, and with the slowing that field pulls the pairs further into line. At 90% they have little room left. In the copy without light, some were 95 to 98% lined up by then. Real electrons go far faster,
  so this formula can't be the whole story.
- **The light doesn't keep its shape.** On the sheet we filmed, four crests soon become a mixture, mostly of two to seven, and sooner the faster the charge goes. By 30 T₀ some 40 to 50% of it goes round
  backwards at 4% and 6% of c with the slowing, and 35% at 10% without.
- **A sudden start does more harm, and feeds the light.** Set off at full speed, a charge that slows light kept 55% of it at 4% of c, and its pairs broke at once at 6%. Without the slowing, the light gained energy: 43% by
  2 λ₀ at 2% of c. Sped up gently, it gained next to none.
- In steps of 0.1 λ₀, one every 5 T₀, a charge that slows light has 45% of it left after 2 λ₀. Without the slowing it has 92%.

**Slowing light makes the charge heavier. The light it holds does not.** The table gives the momentum of the charge's own field, over its energy at rest × speed ÷ c², and then that of the light, over the
light's energy × speed ÷ c². For anything that obeys E = mc² both would be 1. For the field of a charge the old sum gives 4/3.

| Speed of the charge | Its own field, with slowing | Without | The light, with slowing | Without |
|---:|---:|---:|---:|---:|
| 1% of c | 2.51 | 1.40 | −118 | +13 |
| 2% | 2.51 | 1.40 | −91 | +3 |
| 4% | 2.48 | 1.36 | −53 | −6 |
| 6% | 2.50 | 1.37 | −31 | −8 |

These are averages from the time the charge is up to speed. Without the slowing, the light's figure swings between plus and minus tens as the light changes shape, so only its size means much. With the slowing it is
negative in every reading up to 4% of c, and in nine out of ten at 6%. The light's momentum then points backwards, and it loses energy as it speeds up: 0.9% by 1% of c and 1.7% by 2%. So it acts as if it had
a negative mass, and makes the charge a little easier to push. This light is weak, so that takes only about half a percent off. We found the same sign in [light that holds itself while it moves](full_aether.md).
A real electron's mass can't be made of light that behaves like this.

**Williamson's loop still leaks.** With a charge spread along [his path](double_loop.md) and lining pairs up by 90%, 21% of the light was near after six of its turns when the charge
didn't slow light, and only 2% when it did. With m = 2 it was 3%.

## Checks

- With m = 0 the light along the shells matches the older radial solver, and the one-crest light matches the ringing heard in 3D: 2.83 turns per T₀ for `share`,
  and 5.22 against 5.19 for `barrier`.
- The energies of five of these lights, added up on a grid in x, y and z with every curl taken there, give the same rates within 2%.
- In 3D the light turns 1 to 2% more slowly than its shape alone says. The gap shrinks with a finer grid and with a wider box.
- A finer grid changes the rates by less than 0.1%, in four cases that include the stiffest rule at 95%.
- Light close to the ceiling reaches far out. So whenever a rate comes within 2% of it, the light is worked out again in a box twice as wide.
  The m at which the charge lets go is good to about 0.01.
- In 3D the solver keeps energy to within 0.03% on a grid with no soaking edge. Leave out the pull M'|H|² and it misses by more than ten times that. With m = 0 it gives the same answer as the solver used everywhere else.
- Where pairs come close to full alignment, the graphics card's solver can fail to settle. The processor then takes over, with a slower way to find the field that always works. So where we say that pairs passed full
  alignment, they did, or the charge's next step would have pushed them past it.
- The graphics card and a plain Runge-Kutta solver agree to 2 parts in a million when both take short steps. At the longer step used here, light with a 2% swing drifts from that by 0.05% in 20 T₀.
- The light sets off just as its pattern says, to a part in ten million. Our first runs started with a field that didn't quite fit. Made again, all but one came out the same to within 2 points. In the other, Williamson's loop at m = 2, the pairs had broken within half a turn, and now they don't.

## What this doesn't show

- The 3D runs are for one rule, one alignment and one value of m, and mostly for four crests.
- None of this light has a spin of ½ħ.
- Raising only the density of pairs near a charge, or both constants together by the same factor, slows long waves too. But it lowers the highest local
  rate as well, so a charge couldn't hold light above the ceiling that way. Gemini worked this out when we asked it for other rules, and we haven't tested it.
- This doesn't bring Williamson's loop back. It turns far below the ceiling. In [our launches](double_loop.md), keeping a fifth of its light for six turns took a path on
  which light goes seven to ten times slower.
