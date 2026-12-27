# Can light make its own charge?

Open [Light makes charge](output/trapped_light.html#ball/make) in the lab, where it runs live. Code: `letting_go.py` for the careful runs,
`flat_light.js` for the browser. It uses the flat world of `flat_light.py`: λ₀ = T₀ = c = 1, ω₀ = 10π, a = 0.06, and nothing changes along the third direction.

**In short.** In our main equations charge can move but never appear, so a charge always had to be put in by hand. Williamson's electron has to make its own out of light.
Here a pair that is turned past a set limit comes apart, and its ends join its neighbours' ends. A strong ring of light closing in on one spot then leaves charge behind,
and the charge stays when the light has gone. There is always as much positive as negative. Longer trains of light, nearer to Williamson's steady light, leave the two in finer and finer patches, with neither to one side.

## The rule

Let p say how far, and which way, the pairs are lined up, with u for any tilt out of the flat world. After each moment of the usual motion:

    if |(p, u)| > limit:   (p, u) becomes (p, u) · limit/|(p, u)|          charge = div p

A pair turned too far is replaced by one turned by just the limit. What it gives up is passed along the line of the pair, from one end to the other. Where many
side by side give up different amounts, ends are left over. The total never changes, because every end that leaves one place arrives at the next. The pairs keep their
momentum, and lose the energy that being turned less costs.

**What is Fleming's.** He says light can set charges free. A zepton already holds an electron and a positron: "The particles are there all along"
(*The Zero-Point Universe*, p. 46). With enough energy the photon's own pair comes apart, "a simple energy transition from virtual to stable or meta-stable particles" (p. 47).
He adds that a photon needs matter nearby to take up its momentum. A ring closing in from all sides has none to lose.

**What is ours.** That a pair comes apart because it is *turned* too far, that its ends join its neighbours', and where the limit lies. His light sets free one whole electron
and one whole positron. Ours can leave any amount.

## What a ring leaves

The ring starts 1.1 λ₀ out, about 0.4 of a wave thick (wavelength 1.5 λ₀), with its field lying in the flat world. The limit is 80% of full alignment, and the light starts at 90% of
that. Charge is given as a share of the charge that lines up 90% of the pairs beside it, as elsewhere in the lab.

- **It leaves 23% of each kind.** That charge keeps the pairs near it lined up by up to 42%. Nothing changes after the light has passed.
- **It has to be strong enough.** Light that starts at 30% of the limit leaves nothing, since no pair is ever turned past it. At 40% it leaves 0.7%, at 60% 8%, and at 80% 17%.
- **The timing sets which way round it lies.** Starting the wave half a turn later swaps the two kinds exactly.
- **Light whose field goes round in circles leaves almost none** (0.3%), though more pairs let go than in the main case. Each hands its ends to the next one round the circle.
- **More rings add a little.** Sent every 6 T₀, they built the charge up to about 38% by the fifth, and three more hardly changed it.
- **A lower limit leaves less.** 21%, 19% and 16% at limits of 70%, 60% and 50%, with the light always at 90% of the limit.
- **Where the energy goes.** 54% of the ring's energy goes in letting go, and 3% stays in the field of the charge.

| Check | Charge of each kind | Lined up by it, at most |
|---|---:|---:|
| Main case, 96 × 96, steps of 0.02 T₀ | 23.5% | 42% |
| 64 × 64 | 24.3% | 44% |
| 144 × 144 | 23.5% | 43% |
| Steps half as long | 23.5% | 42% |
| Box 5 λ₀ across instead of 4 | 23.4% | 42% |
| Lined-up pairs no harder to turn (β = 0) | 23.7% | 41% |

Charge is added up after a blur of 0.05 λ₀. Without the blur, specks as small as the grid add to it. The browser works the same world out by a different method, and agrees to
about 1 part in 100 of the charge at every moment (`tests/flat-light.test.ts`).

## Could Williamson's light do this for itself?

Not by this rule, as far as we can tell. In his electron the light goes round steadily, so each pair is turned one way and, half a turn later, just as far the other way.
What it lets go the first time it takes back the second. Any rule that treats both ways alike has this property. Only the last push isn't undone. We haven't run his loop with this rule. We did send in longer trains of light, which are nearer to steady light:

| Length of the train, in waves | Let go in all | Charge left, of each kind | How far it lies to one side |
|---:|---:|---:|---:|
| 0.6 | 0.7 | 16% | 0.06 |
| 1.3 | 1.5 | 37% | 0.27 |
| 1.9 | 2.2 | 32% | 0.11 |
| 2.5 | 3.0 | 27% | 0.01 |

These rings start further out (2.8 λ₀) with shorter waves (0.75 λ₀). Each row averages two timings, a quarter turn apart. How far the charge lies to one side is the charge times the distance
between plus and minus, with the usual lone charge as the unit. It falls away steeply once the train is longer than about one wave. The charge itself doesn't: it is left in ever finer patches of
plus and minus. So steady light might leave a speckle of both kinds, but nothing like one lone charge.

It can't make an electron alone either. Plus and minus come in equal amounts, and nothing here pulls them apart or picks out one electron's worth.

## Could the charge it leaves hold light?

Only loosely. A charge holds light if pairs near it turn quicker than any wave can in open space, 2.289 times in each T₀. With the charge one strong ring leaves, the quickest weak light there
turns 2.296 times. The lone charge we usually use, lining up 90% of the pairs, reaches 2.46. This was worked out for weak light tipping the pairs out of the flat world, put there afterwards. The ring itself mostly leaves.

## Next

- A rule that favours one way of turning, or an outside push, to pull plus and minus apart.
- The same in 3D, where a ring becomes a shell of light.
