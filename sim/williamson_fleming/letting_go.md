# Can light make its own charge?

Open [Light makes charge](output/trapped_light.html#ball/make) in the lab, where it runs live. Code: `letting_go.py` for the careful runs,
`flat_light.js` for the browser. It uses the flat world of `flat_light.py`: λ₀ = T₀ = c = 1, ω₀ = 10π, a = 0.06, and nothing changes along the third direction.

**In short.** In our main equations charge can move but never appear, so a charge always had to be put in by hand. Williamson's electron has to make its own out of light.
Here a pair that is turned past a set limit comes apart, and its ends join its neighbours' ends. A strong ring of light closing in on one spot then leaves charge behind,
and the charge stays when the light has gone. There is always as much positive as negative. Rings that get weaker and turn over each time
wipe it away again. Strong light also breaks up a charge that is already there: one ring takes half of it out of its place. Longer trains of light, a step nearer to Williamson's steady light, leave patches of both kinds with neither to one side.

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

- **It leaves 23% of each kind.** That charge keeps the pairs near it lined up by up to 41%. Nothing changes after the light has passed.
- **It has to be strong enough.** Light that starts at 30% of the limit leaves nothing, since no pair is ever turned past it. At 40% it leaves 0.7%, at 60% 8%, and at 80% 17%.
- **The timing sets which way round it lies.** Starting the wave half a turn later swaps the two kinds exactly.
- **Light whose field goes round in circles leaves almost none** (0.3%), though more pairs let go than in the main case. Each hands its ends to the next one round the circle.
- **More rings add a little.** Sent every 6 T₀, they built the charge up to about 38% by the fifth, and three more hardly changed it.
- **A lower limit leaves less.** 21%, 19% and 16% at limits of 70%, 60% and 50%, with the light always at 90% of the limit.
- **Where the energy goes.** 54% of the ring's energy goes in letting go, and 3% stays in the field of the charge.

| Check | Charge of each kind | Lined up by it, at most |
|---|---:|---:|
| Main case, 96 × 96, steps of 0.02 T₀ | 23.5% | 41% |
| 64 × 64 | 24.3% | 43% |
| 144 × 144 | 23.5% | 42% |
| Steps half as long | 23.5% | 41% |
| Box 5 λ₀ across instead of 4 | 23.4% | 41% |
| Lined-up pairs no harder to turn (β = 0) | 23.7% | 40% |

Charge is added up after a blur of 0.05 λ₀. Without the blur, specks as small as the grid add to it. The browser works the same world out by a different method, and agrees to
about 1 point in 100 at each half T₀ we compared (`tests/flat-light.test.ts`). Between steps a few pairs sit up to half a percent past the limit, because the grid can't follow the sharpest edges.

## What light does to charge that is already there

**It breaks a charge up.** Light whose field goes round in circles leaves almost nothing in an empty world (0.3%), so it makes a clean test. We put a charge that lines up 40% of the pairs
0.6 λ₀ from the middle and sent one such ring past it. Afterwards 50% of that charge was still within 0.4 λ₀ of its place. After six rings, 17% was.

- Pairs that let go beside the charge hand their ends on round the circle. Unlike ends reach the charge and like ends turn up further along, so the patch fades and charge spreads round the light's path. Over the whole box there is as much as before.
- What is left behind is not a matter of where we draw the line. Within 0.2 to 0.5 λ₀ of its place, 50% to 53% stays.
- It works the same way for charges half as strong (51% stays) and half as strong again (48%).
- Weak light does nothing. At 30% of the limit the charge loses less than 0.1%, at 40% it loses 7%, and at 60% it loses 27%.

| Check | Still in its place after one ring |
|---|---:|
| Main case, 96 × 96, steps of 0.02 T₀ | 50.4% |
| 64 × 64 | 51.0% |
| 144 × 144 | 50.7% |
| Steps half as long | 50.2% |
| Box 5 λ₀ across instead of 4 | 50.7% |
| The wave a quarter turn earlier | 53.9% |
| The wave half a turn later | 50.4% |
| The ring sent from 2 λ₀ out, in a box 6 λ₀ across | 42.0% |

The ring from further out carries more energy, so it does more. The usual ring starts close to the charge, but only about 1% of the charge leaves its place as the ring is put in.

Fleming has something like this when a neutron decays. Half of a zepton cancels the electron inside it and the other half "is freed at some distance away" (p. 203).
There a whole charge turns up somewhere else at once. Ours goes in bits, because nothing in the rule keeps a charge in one piece.

**It can take charge away.** Rings that are all alike build charge up. Send eight more that get weaker and weaker, down to 35% of the first, each upside down to the last and 4 T₀ after it, and
the charge falls from 23% to 5%. With 6 T₀ between them it falls to 4%, and on a 64 × 64 grid to 7%. A magnet is wiped in a similar way, by a field that swings back and forth as it fades.
Turning the rings over matters. Fading rings that all point the same way left 33%. In three quick runs on a 48 × 48 grid, rings with random timings left 12% to 25%.

## Could Williamson's light do this for itself?

Probably not by this rule. In his electron the field points inwards all along the loop, all the time, and that is what looks like its charge ([his loop](double_loop.md)). Light that
starts with no charge can't have such a field. At any one place, steady light swings as far one way as the other. If its whole pattern turns over like that every half turn, each pair lets go
as much one way as the other, and nothing builds up from turn to turn. That "if" matters: pairs that have let go change what the light meets next, so the pattern has to settle first.
We haven't run his loop with this rule. We did send in longer trains of light, a step nearer to steady light:

| Length of the train, in waves | Let go in all | Charge left, of each kind | How far it lies to one side |
|---:|---:|---:|---:|
| 0.6 | 0.7 | 16% | 0.06 |
| 1.3 | 1.5 | 37% | 0.27 |
| 1.9 | 2.2 | 32% | 0.11 |
| 2.5 | 3.0 | 27% | 0.01 |

These rings start further out (2.8 λ₀) with shorter waves (0.75 λ₀). Each row comes from two timings, a quarter turn apart. How far the charge lies to one side is the charge times the distance
between plus and minus, with the usual lone charge as the unit. It swings with the timing much as a sine does, and the table gives the size of that swing. It falls away steeply once the train is longer than about one wave. The charge itself doesn't: it is left in patches of
both kinds, about a sixth of a λ₀ across. The longest train here is only two and a half waves, so this points towards steady light but doesn't reach it.

It can't make an electron alone either. Plus and minus come in equal amounts, and nothing here pulls them apart, picks out one electron's worth, or keeps a charge whole when strong light passes.

## Could the charge it leaves hold light?

Only loosely. A charge holds light if pairs near it turn quicker than any wave can in open space, 2.289 times in each T₀. With the charge one strong ring leaves, the quickest weak light there
would turn 2.295 times, with nine tenths of it within 0.9 λ₀. The lone charge we usually use, lining up 90% of the pairs, reaches 2.46. This was worked out for weak light tipping the pairs out of the flat world, put there afterwards, once the charge's own field is still. The margin is small, but it is the same to 0.001 on grids of 64, 96 and 144 and in a bigger box. The ring itself mostly leaves.

## Next

- Give the rule something that keeps a charge whole, so that it hops all at once or not at all, as Fleming's do. Can strong light and its charge then stay together?
- Let the ends of a pair that has come apart live for a while and drift opposite ways in a weak outside field before they pair up again. Do plus and minus stay apart once the field is off?
- The same in 3D, where a ring becomes a shell of light.
