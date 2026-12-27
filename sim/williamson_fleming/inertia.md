# What keeps a charge going?

In every earlier run we chose where a charge went. Here nobody does. The charge has no mass, and no memory of how fast it was going. It sits still, and every so often it is handed on to a new place.
Where that is depends only on how the pairs round it pull. That turns out to be enough for it to speed up when pushed, to carry on when let go, and to gain less and less as it nears light speed.

This is the flat world of `flat_light.py`, so a charge is a rod seen end on. Lengths are in λ₀ and times in T₀, so light speed is 1. Run it with `python -m sim.williamson_fleming.inertia`.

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
the same sum gives 4/3 of the field's energy. That is an old puzzle about the electron, and this page doesn't solve it.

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
because the far part of the field hasn't heard yet. How hard a rod of charge is to move has no answer that doesn't depend on the size of the box. A ball of charge in ordinary space would have one.

## What this doesn't show

- It doesn't give the electron's mass. The size and strength of the charge are ours, and so is the box.
- It doesn't say why jumps should come evenly, or what makes one happen.
- We also pushed charges that hold light. Whether the light adds to their inertia isn't settled. The answer changed with how hard we pushed, because some light leaks away on the journey, so we leave it out here.
- Nothing here lets pairs go when they are turned too far, as in [letting_go.md](letting_go.md).
