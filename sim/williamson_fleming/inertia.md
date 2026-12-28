# What keeps a charge going?

In every earlier run we chose where a charge went. Here nobody does. The charge has no mass, and no memory of how fast it was going. It sits still, and every so often it is handed on to a new place.
Where that is depends only on how the pairs round it pull. That turns out to be enough for it to speed up when pushed, to carry on when let go, and to gain less and less as it nears light speed.

Up to "How sure is it?" this is the flat world of `flat_light.py`, so a charge is a rod seen end on. "In ordinary space" does it again in 3D, where a charge is a ball. Lengths are in λ₀ and times in T₀, so light speed is 1.
Run them with `python -m sim.williamson_fleming.inertia` and `python -m sim.williamson_fleming.push3d`.

## What Fleming says, and what is ours

Chapter 10 of *The Zero-Point Universe* (pp. 86–89 of the PDF) is about inertia:

- "As a body of matter moves through space it induces zeptons to rotate", and how many turn, or with how much energy, "is proportional to the momentum".
- "Rotating zeptons also induce matter to move. Inertia is nothing more than the principle of magnetism and inductance applied to the movement of matter."
- Force is needed to move a body because "the resistance to motion is provided by the zeptons, as they are forced to rotate when the body moves".
- "It is the zeptons that also limit the speed of matter."

In *Quantum jumps* (section 4) he says how an electron moves: "Particles do not have to move continuously but can move through a series of jumps mediated by successive annihilation-production events."
A pair forms beside the electron, its positron and the electron annihilate, and the pair's electron is left, a little way off. "The vacuum does not contribute any energy in this case", and there is "no change in the electron's energy state".
The book adds that every movement takes "billions of annihilation and production events per second" (p. 206).

Fleming has a field of the pairs that belongs to matter in mind, beside the electric one. Here there is only the electric one, so this tests his idea for a charge and its own field.

We take that as our rule: a jump leaves the energy as it was. Which way it goes, and how often, is up to us. A small jump **d** changes the energy of the pairs by −**d**·**f** plus something that grows as d², where **f** is how the pairs pull on the charge.
So there is one distance, the way it is pulled, at which the energy is just what it was before the jump. That is where the charge goes. It does this every 0.02 T₀, evenly. Two charges jump at the same moment.

## It carries on

We pull a charge that lines up 40% of the pairs beside it, evenly and for 4 T₀. It speeds up steadily to 0.079 of light speed. Then we let go, and 14 T₀ later it still goes at 0.076.
What it loses goes to the edges of our box, which soak up what reaches them. With edges that soak up nothing it keeps its speed to within 2%, and the pairs hold on to all the energy we put in, to within 0.1%.

A push that starts suddenly makes the jumps come long and short by turns, about an even path. With hard pushes every other jump even goes backwards. So every speed here is an average, over 0.2 T₀ or longer. For two charges it is over 0.1 T₀. Both are ten jumps.

When the charge is handed on, pairs beside its path have to turn to face its new place. Those turning pairs are its magnetic field. Once turning they carry on, a little past where the charge is, and that pulls it to the next place.

## How hard is it to get moving?

We can work that out beforehand from the field at rest. Suppose the whole field goes along at speed v. Then we know how fast each pair must turn, and so how much energy the turning takes. That gives the push needed for each unit of speed.

| Pairs lined up by the charge | 10% | 20% | 40% | 60% | 80% | 90% |
|---|---:|---:|---:|---:|---:|---:|
| Foretold from the field at rest | 0.0041 | 0.0164 | 0.0655 | 0.1475 | 0.2629 | 0.3336 |
| Push it took | 0.0042 | 0.0170 | 0.0679 | 0.1529 | 0.2723 | 0.3455 |
| Energy of the field at rest | 0.0040 | 0.0160 | 0.0646 | 0.1476 | 0.2692 | 0.3474 |

The push is 3–4% more than foretold, partly because the edges take some. With edges that soak up nothing it is 2.5% more for the 40% charge.

The push for each unit of speed is also close to the energy of the field at rest, as if E = mc² held for the pairs the charge lines up. In a flat world that much follows from the shape of the field. For a ball of charge in ordinary space,
the same sum gives 4/3 of the field's energy (see "In ordinary space").

## Light speed is nearly the limit

| Push, as a share of what would do for light speed if speed grew evenly | 0.08 | 0.33 | 0.65 | 0.98 | 1.31 | 1.96 | 2.61 | 3.27 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed it reached | 0.079 | 0.301 | 0.538 | 0.694 | 0.788 | 0.882 | 0.921 | 0.940 |
| Relativity | 0.081 | 0.310 | 0.547 | 0.700 | 0.794 | 0.891 | 0.934 | 0.956 |

Nothing in the rule mentions light speed. The faster the charge goes, the more pairs it sets turning, and the harder those beside it line up. A push a fifth harder than the hardest here would turn some of them past full alignment, and the model stops there.

These speeds are averages over the 2 T₀ after the push, and the speed wavers. Light speed isn't a wall. The hardest push took the charge to 1.04 of light speed, twice, for about 1.2 T₀ each time, and it fell back. The next hardest just touched 1. We follow the hardest one for 10 T₀. After that tiny errors grow, and it swerves to one side or breaks the pairs. The limit comes from what it costs to turn the pairs, and nothing forbids a charge from going past it for a moment.

## It depends on the jumps

| Time between jumps | 0.02 | 0.1 | 0.2 | 0.3 | 0.4 | 0.44 | 0.5 | 1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed just after the push | 0.079 | 0.077 | 0.072 | 0.065 | 0.042 | 0.010 | 0.002 | 0.000 |
| Speed 14 T₀ later | 0.076 | 0.074 | 0.069 | 0.057 | 0.038 | 0.003 | 0.000 | 0.000 |

A charge can make long waits and still coast, up to about 0.4 T₀. From 0.5 T₀ it doesn't. The quickest swing a pair can make takes 0.44 T₀, which is likely to be why: if the next jump comes later than that, the quickest pairs have already swung back and no longer pull the charge on. We haven't followed the swings one by one to show it.

Two other rules make a charge stop:

- **Each jump settles where the energy is lowest.** Then nothing pulls the charge after the jump, and what was left over is lost. With jumps every 0.02 T₀ it goes 0.38 λ₀ in 20 T₀ instead of 1.41. It loses speed twice as fast if the jumps come half as often.
- **The jumps come at random**, though each still keeps the energy. The charge then overshoots by a different amount each time, and its motion turns into jitter. With jumps 0.04 T₀ apart on average it goes 0.37 λ₀.

With either rule it goes further the closer together the jumps are. We tried down to 0.00125 T₀ for the first and 0.02 T₀ for the second, with one run each, and it was still slowing down. With no jumps at all, where the first rule leads, it coasts.
So of the rules we tried, a charge coasts if its jumps keep the energy and come evenly, or if there is no wait between them.

Fleming's "billions" of events a second would be far too few for any of these rules. One T₀ is the time light takes to go one λ₀. If λ₀ is about the electron's own wavelength, a billion events a second would leave about a hundred billion T₀ between them.

## Two charges

The same rule makes charges attract and repel. There is no separate law of force between them. The pairs pull on each charge, and each pulls the pairs into line. We hold two of them still and let the hold fade over half a T₀.

- **Opposite, 0.8 λ₀ apart.** They fall together, reach about three quarters of light speed, and meet and cancel after 0.82 T₀.
- **Alike, 0.4 λ₀ apart.** They fly apart, at about two thirds of light speed.
- **Alike, but one lines up 40% and the other 20%.** The weaker one flies off faster, as a lighter body should. For about 0.1 T₀, as the hold on it fades, it goes 4% faster than light. It does the same with jumps twice as often, and with none at all. In a wider box it goes 9% faster. If the hold fades over 2 T₀ instead of half a T₀, it only gets to 0.76 of light speed.

## How sure is it?

| Run | Speed after the push | Speed 14 T₀ later | Push it took, over the push foretold |
|---|---:|---:|---:|
| The one above, 64 × 64 | 0.0787 | 0.0758 | 1.037 |
| Coarser grid, 48 × 48 | 0.0787 | 0.0758 | 1.038 |
| Finer grid, 96 × 96 | 0.0787 | 0.0759 | 1.037 |
| Half the time step | 0.0787 | 0.0758 | 1.037 |
| Half the step, jumps twice as often | 0.0788 | 0.0759 | 1.037 |
| No jumps: always where nothing pulls it | 0.0781 | 0.0757 | 1.045 |
| Nothing soaked up at the edges | 0.0796 | 0.0808 | 1.025 |
| Wider box, 6 λ₀ | 0.0633 | 0.0664 | 1.058 |
| Narrower charge, 0.08 λ₀ | 0.0937 | 0.0912 | 1.035 |
| Wider charge, 0.16 λ₀ | 0.0707 | 0.0674 | 1.038 |
| Twice as wide, 0.24 λ₀ | 0.0641 | 0.0599 | 1.038 |

The hardest push was also done on a finer grid, with half the time step, with jumps twice as often and with no jumps at all. Over 10 T₀ its top speed is 1.038 in all but the last, which gives 1.032. Finer grids give the same results for the pairs of charges. In a wider box opposite ones still meet after 0.82 T₀, and alike ones are 4% further apart after 1 T₀.

This solver and the quick one in the browser agree on how far the charge goes to within 0.3% when the jumps are even and 0.02 T₀ apart, whether or not they keep the energy, and to within 2.5% when they are 0.4 or 0.5 T₀ apart. After hard pushes they agree on the speed to within 1%. Runs with jumps at random all differ, so there we only checked that the jumps come as often as asked. In a wider box there is more field to set turning, so a charge is harder to move. It is also slower to show it,
because the far part of the field hasn't heard yet. How hard a rod of charge is to move has no answer that doesn't depend on the size of the box. A ball of charge in ordinary space does have one.

## In ordinary space

Here the charge is a ball, and it goes along a straight line. Everything is then the same all the way round that line, so the pairs need only be worked out at each distance from the line and each place along it. That makes 3D quick enough to run live in the browser (`ball_world.js`).
The rule is the same as before: no mass, no memory, and each jump leaves the energy as it was.

**It carries on here too.** Pushed for 4 T₀, a charge that lines up 40% of the pairs beside it reaches 0.078 of light speed, and 14 T₀ later it still goes at 0.079.

**What it takes to get it moving no longer depends on the box.** It took 3-5% more push than its field at rest foretells, much as in the flat world. With no walls we can do the sum on paper. For each unit of energy in the field at rest, the inertia is

- 4/3, to make the magnetic field, and
- 0.06 more, for the pairs' own turning,

which comes to 1.40. The walls of a box cut off the outer part of the field, so there the inertia is a little less, by 4% with the wall 2 λ₀ out and 2% with it 4 λ₀ out. The energy at rest loses more, so for each unit of energy it comes to 1.45 and 1.42. If E = mc² held for the field alone, it would be 1. The 4/3 is an old puzzle about the electron. The usual answer is that something must hold the charge together, and that this brings it back to 1.
Nothing does that here. We just keep the charge the same shape, however fast it goes. So this page doesn't solve the puzzle.

**Two charges pull on each other by the inverse-square law.** We put in how one charge lines up the pairs round it, but nothing about how two charges pull on each other. This is the pull between two still charges, over what the inverse-square law gives:

| Distance, λ₀ | 0.2 | 0.3 | 0.4 | 0.6 | 0.8 | 1 | 1.25 | 1.5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Two weak charges | 0.29 | 0.63 | 0.87 | 0.99 | 1.00 | 0.99 | 0.98 | 0.96 |
| Opposite, each lining up 40% | 0.30 | 0.65 | 0.88 | 0.98 | 0.99 | 0.98 | 0.98 | 0.96 |
| Alike, each lining up 40% | 0.33 | 0.68 | 0.91 | 1.02 | 1.01 | 1.00 | 0.98 | 0.96 |

Nearer than about 0.5 λ₀ the two balls overlap. Beyond 1 λ₀ the wall 4 λ₀ away starts to tell: with it at 3 λ₀ the last number is 0.91. Strong charges that are alike push a little harder than the law says, and opposite ones pull a little less, because the pairs between them get stiffer or give way.

Let go 0.8 λ₀ apart, opposite charges meet and cancel after 1.19 T₀. Charges that are alike fly apart.

**Light speed is nearly the limit again.**

| Push, as a share of what would do for light speed if speed grew evenly | 0.08 | 0.33 | 0.65 | 0.98 | 1.31 | 1.96 | 2.61 | 3.27 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed it reached | 0.078 | 0.310 | 0.555 | 0.721 | 0.816 | 0.892 | 0.915 | 0.924 |
| Relativity | 0.080 | 0.313 | 0.545 | 0.700 | 0.795 | 0.891 | 0.934 | 0.956 |

The hardest push takes it to 1.03 of light speed for a moment. In the bigger box below it only just gets there.

**But a fast charge doesn't keep its speed.** In a bigger box, 16 λ₀ long and with the wall 6 λ₀ out, we let charges go on for 40 T₀:

| Push | 0.33 | 0.65 | 0.98 | 1.31 | 1.96 | 3.27 | 1.96, twice as wide | 3.27, twice as wide |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Speed just after the push | 0.31 | 0.54 | 0.71 | 0.80 | 0.88 | 0.92 | 0.89 | 0.94 |
| Speed at the end | 0.30 | 0.55 | 0.69 | 0.72 | 0.75 | 0.76 | 0.89 | 0.97 |
| Fastest it went | 0.33 | 0.59 | 0.74 | 0.83 | 0.93 | 1.00 | 1.01 | 1.11 |

A charge pushed gently keeps its speed, to within the few per cent it wavers by. One pushed hard ends up at about three quarters of light speed. Pairs can't swing faster than about 2.3 times in a T₀, so short waves among them travel slower than light. A charge that goes faster than those waves stirs them up and leaves them behind as light, as a boat leaves a wake, and that takes energy.
A charge twice as wide stirs up far fewer short waves, and hadn't slowed after 40 T₀. So how fast a charge can go for good depends on how wide it is, which is ours to choose. The wide charge also went further past light speed, by 11%, while we pushed it as hard as we could.

**A charge that slows light is heavier, and can't go as fast.** If a charge slows light near it, as in [slow_light.md](slow_light.md), its own field finds it harder to keep up. "Heavier by" compares it with the same charge without the slowing.

| Pairs lined up by the charge | 20% | 40% | 60% | 80% | 90% |
|---|---:|---:|---:|---:|---:|
| Heavier by | 1.01× | 1.05× | 1.15× | 1.38× | 1.71× |
| Fastest it went | 0.93 | 0.77 | 0.47 | 0.24 | 0.10 |
| What stopped it | sheds light | sheds light | sheds light | pairs break | pairs break |

So a charge strong enough to hold light well breaks the pairs at a tenth of light speed. When we moved such a charge along ourselves, in `slow_pairs.py`, the pairs gave way at the same speed. Real electrons go at nearly light speed, so slowing by this rule can't be the whole story.

**How sure is it?** Grids of 24, 32 and 48 cells to a wavelength, half the time step, jumps twice as often and no jumps at all all give the same push and the same speeds to within 2%, for the gentlest and the hardest push. With jumps 0.4 T₀ apart it still coasts, at a quarter of the speed, and with 0.5 T₀ it stops.
The browser's solver agrees on the speeds to within 1%, or 2% if the charge slows light.

## What this doesn't show

- It doesn't give the electron's mass. The size and strength of the charge are ours, and so is the box in the flat world.
- In 3D the charge only goes along a line, and stays round. We haven't tried one that turns a corner, or that gets shorter as it speeds up, as relativity says a moving body should.
- It doesn't say why jumps should come evenly, or what makes one happen.
- We also pushed charges that hold light. Whether the light adds to their inertia isn't settled. The answer changed with how hard we pushed, because some light leaks away on the journey, so we leave it out here.
- Nothing here lets pairs go when they are turned too far, as in [letting_go.md](letting_go.md).
