# Can Williamson's double loop hold itself together as a knot?

In 1867 William Thomson, later Lord Kelvin, thought that atoms are knotted rings in the aether. In 1997 John Williamson and Martin van der Mark drew the electron as light that goes round a loop twice before it closes. We let such light go among Fleming's pairs, and [it leaked away](double_loop.md). Here we make the loop out of the pairs themselves.

**Not for long. Pairs that point one way lie on a closed loop, or now and then on two, and the loops of any two ways are linked like a chain. If it costs energy to make a field, such a ring keeps its size, and so do rings with two or three twists and a trefoil. In the double loop, for most ways to point there is one loop that goes round twice, as in Williamson's drawing. Two single rings, one above the other, join into one. But it only stands like a pencil on its tip. Slide its upper and lower halves apart a little sideways, and it falls over into a single ring with two twists. And none of these knots has a charge, so none is an electron.**

Run it with `python -m sim.williamson_fleming.knots`. It takes about half an hour. The lab's "Knots of pairs" tab works live by the same rule, with its own solver (`knots_world.js`).

## What we assume

Pairs stay in their places and only turn. Far away they all point up. The energy is in two parts:

- in neighbours that don't point the same way;
- in small squares of the grid, if the four pairs round one take in much of the sky. In [Charge in real space](hedgehog.md) that is the electric field through the square, if no wheels make up for it.

There are no charges and no wheels. The second part is what keeps a knot from shrinking: squeeze it, and its field gets stronger. How much it counts next to the first sets the unit of length, and nothing else. For energies we use the unit of others who have worked on this, which is 32π²√2.

To find where a knot comes to rest, we let the pairs swing, and stop them all whenever they begin to swing against what drives them. So we can say where a knot settles, but not how long it takes. How heavy a pair is when it turns makes no difference to where it ends up. We chose it so that no wave goes faster than light.

In other runs we let them swing freely, by the whole equation. There energy is kept to better than 0.1%.

## What is knotted

Pick a way to point, say east. The pairs that point east lie on a closed loop, or now and then on two. So do those that point west, and the loops of the two ways are linked. It is so for any two ways to point, and always as often, if we add up all the loops. It can only change if somewhere the pairs round one small place come to point every way there is. In [Charge in real space](hedgehog.md) that is a charge. When charges come up, we say that the pairs are torn.

| Knot | Its energy | On a finer grid | Others got | Next to one ring | Loops of two ways are linked |
|---|---:|---:|---:|---:|---:|
| One ring | 1.231 | 1.236 | 1.20 | 1.00 | 1 |
| Williamson's double loop | 2.271 | 2.282 | 2.22 | 1.85 | 2 |
| A ring with two twists | 1.995 | 2.003 | 1.97 | 1.62 | 2 |
| A ring with three twists | 2.809 | 2.815 | 2.75 | 2.28 | 3 |
| A trefoil | 5.349 | 5.360 | 5.24 | 4.34 | 7 |

What others got is from Paul Sutcliffe's work of 2007. He thinks that his energies are about 1% too low. Ours are a little too high, since the box squeezes the knot: in a box 16 wide and not 11, one ring has 1.222 and not 1.231. For the double loop he only says that it costs about 13% more than the ring with two twists. We get 14%.

We followed the loops for leans from 20° to 170° from upright, six ways round for each. In the double loop, pairs that lean over by up to 130° lie on one loop that goes round twice. From 150° on they lie on two loops, one above the other. In between, near 140°, the one is just falling into two. In the trefoil, pairs that lean over by 60° or more lie on one loop, tied in a trefoil. At 40° or less they lie on two loops that aren't knotted. In between it depends on which way they lean.

The double loop costs 8% less than two single rings far apart, so it can't just fall in two. But a ring with two twists is linked as often, and costs 12% less than the double loop.

## Does it stay?

We slid the upper half of each knot 1 unit one way and its lower half as far the other way, and let it settle again.

| Knot | Energy at rest | Just after we slid it | At the end | What became of it |
|---|---:|---:|---:|---|
| One ring | 1.231 | 1.411 | 1.231 | It came back |
| Williamson's double loop | 2.271 | 2.455 | 1.995 | It fell over into a ring with two twists |
| A ring with two twists | 1.995 | 2.237 | 1.995 | It came back |
| A ring with three twists | 2.809 | 3.071 | 2.789 | It came back |
| A trefoil | 5.349 | 5.791 | 5.351 | It came back |

No charges came up in any of these runs. So the double loop can turn into the ring with two twists without any tear, and it goes down in energy all the way.

Then we slid the halves of a double loop apart by only 0.15, and let the pairs swing freely. This is how far apart its two rings were sideways, on a grid with steps of 0.3 in a box 17 wide:

| Time | 0 | 3 | 6 | 9 | 12 | 15 | 18 | 21 | 24 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| How far apart | 0.16 | 0.07 | 0.09 | 0.15 | 0.15 | 0.21 | 0.30 | 0.41 | 0.57 |

At first it hardly moves. Then the gap grows, faster and faster, until the two rings are one. That is how a pencil on its tip falls over. It should happen on any grid if the double loop stands on a ridge, and doesn't lie in a hollow. And it does:

| Step of the grid | Width of the box | It fell over after |
|---:|---:|---:|
| 0.3 | 12 | 40 |
| 0.3 | 17 | 25 |
| 0.25 | 17 | 29 |
| 0.2 | 17 | 28 |
| 0.3 | 22 | 23 |

(In one unit of time light goes one unit of length, and the double loop is about five units wide.) A finer grid makes no great difference. A narrow box props the double loop up for a while.

In 2000 Richard Ward found the double loop by letting two rings come together, as we do below. He asked whether it lasts. He thought so, since it came back when he disturbed it at random, but wrote that "more study is needed". By our runs it doesn't last.

## Shaken

We were misled at first too. We turned the pairs of a double loop at random, in patches about 1 wide, and let them settle. Its energy at rest is 2.271. These are the first 500 steps:

| How hard | Try | Energy just after, next to the energy at rest | Most charges at any step | Energy at the end | Charges at the end | What was left |
|---:|---:|---:|---:|---:|---:|---|
| 0.3 | 1 | 1.8 | 2 | 1.392 | 2 | Charges |
| 0.3 | 2 | 1.7 | 0 | 2.271 | 0 | The double loop |
| 0.3 | 3 | 1.6 | 0 | 2.270 | 0 | The double loop |
| 0.3 | 4 | 1.3 | 0 | 2.271 | 0 | The double loop |
| 0.3 | 5 | 1.5 | 0 | 2.269 | 0 | The double loop |
| 0.3 | 6 | 1.4 | 0 | 2.271 | 0 | The double loop |
| 0.4 | 1 | 2.6 | 4 | 0.837 | 2 | Charges |
| 0.4 | 2 | 2.9 | 2 | 0.806 | 2 | Charges |
| 0.4 | 3 | 2.3 | 2 | 0.785 | 2 | Charges |
| 0.4 | 4 | 1.6 | 0 | 2.271 | 0 | The double loop |
| 0.4 | 5 | 3.0 | 2 | 2.648 | 2 | Charges, and for one way to point a loop that goes round once |
| 0.4 | 6 | 2.4 | 2 | 2.824 | 2 | Charges, and for one way to point a loop that goes round twice |
| 0.5 | 1 | 2.0 | 2 | 0.951 | 2 | Charges |
| 0.5 | 2 | 4.5 | 8 | 2.887 | 8 | Charges |
| 0.5 | 3 | 4.3 | 8 | 2.932 | 8 | Charges |
| 0.5 | 4 | 2.3 | 0 | 2.270 | 0 | The double loop |
| 0.5 | 5 | 4.8 | 12 | 5.257 | 12 | Charges |
| 0.5 | 6 | 4.3 | 8 | 4.118 | 8 | Charges |

It came back whenever no charges came up. That was so in 7 of 18 tries, and once it had 2.3 times its energy at rest. At a charge, lines of pairs that point one way can end, so the loops aren't tied any more. None of those tries ended as a double loop without charges. The charges that are left are stuck on our grid, so their number at the end means little.

But then we watched the 7 that had come back for longer. Every one of them fell over into a ring with two twists, the first after 200 more steps and the last after 600.

## Could it stand if it turned?

A top stands on its tip as long as it turns fast. In Williamson's drawing the light goes round. So we set the pairs near a double loop turning about the upright, all at once, and slid its halves apart as before. The loops then ran round the ring at about 0.7 of light speed. It didn't help. It fell over after 21 units of time, and without turning, in a box 22 wide, after 23.

The turning pairs give off waves, and those carry the spin away. This is how much of it was still within 3.5 units of the middle:

| Time | The double loop | One ring |
|---:|---:|---:|
| 0 | 100% | 100% |
| 2 | 76% | 86% |
| 4 | 49% | 61% |
| 6 | 42% | 45% |
| 8 | 37% | 41% |
| 10 | 31% | 35% |
| 15 | 26% | 29% |
| 20 | 24% | 26% |
| 22 | it has fallen over | 27% |

The box was 27 wide, so that no wave could come back from its edges before the end. One ring loses its spin in the same way, but it stays a ring. All the pairs far away point up here and are free to turn, so even slow turning makes waves. An electron keeps its spin for ever. So whatever goes round in it must not give off waves.

We can't say much about faster turning. The ring would run round at light speed or more, and there our steps break down.

## Two rings

We put two single rings near each other and let go. First we turned all the pairs of the second round by some angle.

| Start | Turned by | Energy at first | At the end | What came out |
|---|---:|---:|---:|---|
| One above the other, 4 apart | 0° | 2.741 | 2.269 | The double loop |
| One above the other, 4 apart | 90° | 2.589 | 2.269 | The double loop |
| One above the other, 4 apart | 180° | 2.739 | 2.269 | The double loop |
| Side by side, 6 apart | 0° | 2.835 | 2.465 | Two rings, apart |
| Side by side, 6 apart | 90° | 2.737 | 1.992 | A ring with two twists |
| Side by side, 6 apart | 180° | 2.683 | 1.992 | A ring with two twists |

So a double loop can come from two single rings. There were no charges at any step. We stopped these runs after 700 steps, before it could fall over.

## If a field cost nothing

Then we let a knot settle, and took the second part of the energy away. A smaller knot is then always cheaper. One ring was gone after 2.2 units of time, the trefoil after 2.9 and the double loop after 3.1. (Here a unit of time is what a small wave takes to go one unit of length.) At the very end it is smaller than the gap between two pairs, and slips through.

## Where it falls short

- **The double loop doesn't last**, and it is the one that Williamson drew.
- **It has no charge.** As many field lines go into a knot as come out. In Williamson's drawing, the field of the light points inwards all the way round, and that makes the charge. And here nothing goes round for long.
- **Twice is the wrong number.** By quantum mechanics, an electron is back as it was only after two whole turns. In Williamson and van der Mark's picture that is because the light goes round twice. For a knot, it depends on how often the loops are linked. Steffen Krusch and Martin Speight showed in 2006 that it has to be an odd number of times. So it might work with one ring, or with a ring with three twists, and those do last. But it can't with the double loop.
- **It can't get its spin just by turning.** If all pairs turn at once about the upright, the loops run round, much as Williamson's light does. For an electron's spin, half of Planck's constant over 2π, the double loop would have to go round at about 6.4 times light speed, and one ring at 10 times. That is on the scale of the next point, and with the ring as it is at rest. It doesn't depend on how big the ring is. A small charged ball has the same trouble, since the electron's charge is so weak next to Planck's constant.
- **Its size means little.** Suppose that pairs which point every way once make the field of one electron's charge, as in [Charge in real space](hedgehog.md), and that the double loop weighs as much as an electron. Then our unit of length is about 110 fm, and the ring where pairs point straight down is about 150 fm in radius. Williamson and van der Mark's loop has 193 fm. We take it for chance that the two are so near each other: theirs comes from Planck's constant, and ours from the electron's charge. And electrons that hit each other show no size at all.
- **All pairs far away point the same way.** We put that in. Fleming's pairs in empty space don't.
- **It needs a world without wheels.** In [Charge in real space](hedgehog.md) charges pull each other rightly only if there are wheels between the pairs. But wheels can make up for any smooth difference between neighbours, and then a knot may well come undone. We haven't tried it. We don't have one rule yet that does both.

## Whose idea it is

Ludvig Faddeev wrote down this rule for the energy in 1975. In 1997 he and Antti Niemi found that knots in it hold together. Since then many others have worked on them. None of them had Fleming's pairs in mind. To take those for what points is our own idea.

## Sources

- W. Thomson, "On vortex atoms", *Proceedings of the Royal Society of Edinburgh* 6, 94 (1867)
- J. H. C. Whitehead, "An expression of Hopf's invariant as an integral", *Proceedings of the National Academy of Sciences* 33, 117 (1947)
- L. Faddeev and A. J. Niemi, "Stable knot-like structures in classical field theory", *Nature* 387, 58 (1997), [arXiv:hep-th/9610193](https://arxiv.org/abs/hep-th/9610193)
- J. G. Williamson and M. B. van der Mark, "Is the electron a photon with toroidal topology?", *Annales de la Fondation Louis de Broglie* 22, 133 (1997)
- R. S. Ward, "The interaction of two Hopf solitons", *Physics Letters B* 473, 291 (2000), [arXiv:hep-th/0001017](https://arxiv.org/abs/hep-th/0001017)
- S. Krusch and J. M. Speight, "Fermionic quantization of Hopf solitons", *Communications in Mathematical Physics* 264, 391 (2006), [arXiv:hep-th/0503067](https://arxiv.org/abs/hep-th/0503067)
- P. Sutcliffe, "Knots in the Skyrme-Faddeev model", *Proceedings of the Royal Society A* 463, 3001 (2007), [arXiv:0705.1468](https://arxiv.org/abs/0705.1468)
