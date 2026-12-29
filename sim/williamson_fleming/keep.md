# Can a ring of pairs go on turning, as light does in Williamson's electron?

An electron spins for ever. In 1997 John Williamson and Martin van der Mark drew it as light that goes round and round, and took its spin from that light. In [Knots of pairs](knots.md) we made such a loop out of Fleming's pairs themselves and set it turning. It gave off waves, and lost most of its spin within ten units of time. Here we ask what could stop that.

**A ring keeps its spin if each pair has a swing of its own, and the ring turns more slowly than that. Waves as slow as that can't get away. It is why light stays trapped in our first studies too. If we set the ring turning faster, it gives off waves until it is slow enough, and then it keeps the rest. But a ring can only keep a small part of an electron's spin: 10% for one hold and 16% for one twice as strong. It has no charge. Williamson's double loop falls over even so. And we put the pairs' own swing in by hand.**

Run it with `python -m sim.williamson_fleming.keep`. It takes about three quarters of an hour. The lab's "A ring that turns" tab works live by the same rule, with its own solver (`keep_world.js`).

## What we assume

All is as in [Knots of pairs](knots.md): pairs stay in their places and only turn, neighbours would rather point the same way, and a field costs energy. We add one thing. Each pair would rather point up, as a compass needle does in the Earth's field. We call how strongly it does the hold.

Push one pair aside then, and all others along with it, and they swing back and forth. How fast they swing is set by the hold alone. For a wave, neighbours don't lean alike, so it is always faster than that:

(rate of a wave)² = (rate of a pair by itself)² + (how sharply the wave bends)²

The rates here are angles per unit of time, so a rate of 0.4 is once round in 16 units. In one unit of time light goes one unit of length.

If something shakes the pairs more slowly than they swing by themselves, no wave fits. They only lean over near it, less and less further out. In [our first patches of trapped light](trapped_light.md) the light stays put for the same reason.

## Set turning

We let a ring come to rest and then set all pairs within about four units of its middle turning about the upright, all at the same pace. For a ring that looks the same as if the whole ring went round. Then we let everything swing freely. The box was 27 units wide, so that no wave could come back from its edges in the 22 units of time that we watched. This is how much of the spin was still within 3.5 units of the middle:

| A pair by itself swings | We set the ring turning | Spin left after 5 | After 10 | After 22 | It then turned |
|---|---|---:|---:|---:|---|
| not at all | once in 21 | 59% | 51% | 44% | once in 59 |
| not at all | once in 13 | 52% | 36% | 27% | once in 60 |
| not at all | once in 8 | 40% | 20% | 15% | once in 73 |
| once in 16 | once in 21 | 85% | 86% | 90% | once in 27 |
| once in 16 | once in 13 | 78% | 73% | 78% | once in 20 |
| once in 16 | once in 8 | 64% | 56% | 58% | once in 17 |

Without a hold every ring loses most of its spin, however slowly it turns. With a hold, the slowest ring keeps 90%. The other two were set turning faster than a pair swings by itself. They gave off spin until they were slower than that, and then hardly any more.

## Rings that turn steadily

We can also let a ring settle while it turns, with just as much spin as we like. Then it doesn't have to throw anything off. As in [Knots of pairs](knots.md), energies are in units of 32π²√2, and so is the spin, times one unit of time.

A pair by itself swings once in 16, a rate of 0.4:

| Spin | Energy | Rate at which it turns | Radius | The loops run round at, in light speeds |
|---:|---:|---:|---:|---:|
| 0 | 1.280 | 0.000 | 1.11 | 0.00 |
| 0.1 | 1.287 | 0.134 | 1.11 | 0.15 |
| 0.2 | 1.306 | 0.254 | 1.14 | 0.29 |
| 0.3 | 1.337 | 0.349 | 1.17 | 0.41 |
| 0.35 | 1.355 | 0.388 | 1.18 | 0.46 |
| 0.4 | 1.375 | 0.421 (too fast) | 1.20 | 0.50 |

A pair by itself swings once in 8, a rate of 0.8:

| Spin | Energy | Rate at which it turns | Radius | The loops run round at, in light speeds |
|---:|---:|---:|---:|---:|
| 0 | 1.383 | 0.000 | 0.98 | 0.00 |
| 0.2 | 1.419 | 0.355 | 1.00 | 0.36 |
| 0.4 | 1.518 | 0.620 | 1.08 | 0.67 |
| 0.5 | 1.585 | 0.714 | 1.12 | 0.80 |
| 0.6 | 1.661 | 0.788 | 1.16 | 0.91 |
| 0.65 | 1.701 | 0.819 (too fast) | 1.18 | 0.97 |

The radius is where pairs point straight down. The more spin a ring has, the faster it turns, and the bigger it gets.

There is a simple rule behind this. A little more spin costs energy, and it costs just as much as the rate at which the ring turns. For light it is the same: light of some rate carries its energy over that rate as spin, if all of it goes round the same way. So a ring could only pay for a wave that takes one bit of spin away if it turned at least as fast as the wave swings. And no wave swings more slowly than a pair by itself.

So there is a most that a ring can keep. It is where the two rates meet: a spin of 0.37 for the weak hold, and 0.62 for the strong one. The last ring in each table turns too fast. It only settled there because the walls of the box don't let waves out.

## Does it last?

We gave the ring a spin of 0.3 with the weak hold, slid its upper half 0.3 units one way and its lower half as far the other way, and let it go. We watched it for 100 units of time. It went round 5.6 times, stayed a ring, and at the end 99% of the spin that it had just after the push was still near it. This box was only 14 wide, so what little came off had nowhere to go.

## The double loop falls over all the same

In [Knots of pairs](knots.md) the double loop stands like a pencil on its tip. Turning it didn't help, but there it soon lost its spin. Now it can keep it. We gave it a spin of 0.4, so that it turned once in 21, slid its halves 0.15 units each way, and let go. This is how far apart its two rings were sideways, and how much of its spin was near it:

| Time | 0 | 8 | 16 | 24 | 32 | 40 |
|---|---:|---:|---:|---:|---:|---:|
| How far apart | 0.15 | 0.15 | 0.09 | 0.07 | 0.15 | 0.32 |
| Spin near it | 100% | 100% | 100% | 100% | 100% | 99% |

After 48 units of time the two rings had become one. We stopped it there and let it settle, and it came to rest as a single ring with two twists. It takes longer than without a hold (23 to 40 units), but it falls. So turning at this pace doesn't hold it up. We didn't try others.

## Could that be an electron?

- **It has too little spin.** Suppose that pairs which point every way once make the field of one electron's charge, as in [Charge in real space](hedgehog.md). Then an electron's spin, half of Planck's constant over 2π, is 3.86 in our units. The most that a ring can keep is 10% of that for the weak hold, and 16% for the strong one. A stronger hold allows more, but then the loops would have to run round faster than light. For the strong hold they are at 0.9 of it already.
- **Most of its energy isn't in the turning.** Only 6% of it is with the weak hold, and 17% with the strong one, at the fastest ring that keeps its spin. In Williamson's electron all of the energy is in the light that goes round.
- **It has no charge.** As many field lines go into the ring as come out of it.
- **We put the hold in by hand.** It makes all pairs far away point the same way. Fleming's pairs in empty space don't do that. We don't know yet what could give them a swing of their own. Those in our first studies have one too, but we put it in there as well, and they only turn in a flat world.

What stays is the reason. If whatever goes round in an electron is slower than the slowest wave that the aether can carry away, it can go round for ever without a push. It needs no wall round it.

## How sure are we?

- All the energy in a box stayed the same, to the four digits that we kept, in every run.
- Grids have steps of 0.2 to 0.3. The ring is a little over one unit in radius, so that is about 4 to 6 steps.
- For the rings that we set turning, we watched 22 units of time. The spin that was left still changed a little at the end.
- In the live picture the world is a ball 19 units wide. Waves die away near its edge, and the field of the pairs is only worked out near the ring. A ring that we set turning also drifts along its axis: up to about four units in the 80 that the lab runs, at the fastest setting and without a hold. So the live world goes along with it.

## Whose idea it is

Ludvig Faddeev wrote down the rule for the energy in 1975. That such knots can go on turning if there is a hold, and only up to a certain rate, was worked out by Derek Harland, Juha Jäykkä, Yakov Shnir and Martin Speight in 2013. They used a slightly different hold, and didn't look at whether the double loop falls over. That this is the same thing that traps light among Fleming's pairs, and that such a ring could be made of his pairs, is our own idea.

## Sources

- J. G. Williamson and M. B. van der Mark, "Is the electron a photon with toroidal topology?", *Annales de la Fondation Louis de Broglie* 22, 133 (1997)
- L. Faddeev and A. J. Niemi, "Stable knot-like structures in classical field theory", *Nature* 387, 58 (1997), [arXiv:hep-th/9610193](https://arxiv.org/abs/hep-th/9610193)
- R. S. Ward, "The interaction of two Hopf solitons", *Physics Letters B* 473, 291 (2000), [arXiv:hep-th/0001017](https://arxiv.org/abs/hep-th/0001017)
- D. Harland, J. Jäykkä, Y. Shnir and M. Speight, "Isospinning hopfions", *Journal of Physics A* 46, 225402 (2013), [arXiv:1301.2923](https://arxiv.org/abs/1301.2923)
