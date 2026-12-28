# Can Williamson's double loop hold itself together as a knot?

In 1867 William Thomson, later Lord Kelvin, thought that atoms are knotted rings in the aether. In 1997 John Williamson and Martin van der Mark drew the electron as light that goes round a loop twice before it closes. We let such light go among Fleming's pairs, and [it leaked away](double_loop.md). Here we make the loop out of the pairs themselves.

**It holds. All pairs that point one way lie on a closed loop, and any two such loops are linked like a chain. If it costs energy to make a field, the ring keeps its size. In the double loop most ways of pointing lie on one loop that goes round twice, as in Williamson's drawing. Shake it, and it comes back, unless that tears the pairs. Two single rings, one above the other, join into one. But it has no charge, so it isn't an electron. And a ring with two twists is linked as often and costs less.**

Run it with `python -m sim.williamson_fleming.knots`. It takes about a quarter of an hour. The lab's "Knots of pairs" tab works live by the same rule, with its own solver (`knots_world.js`).

## What we assume

Pairs stay in their places and only turn. Far away they all point up. The energy is in two parts:

- in neighbours that don't point the same way;
- in small squares of the grid, if the four pairs round one take in much of the sky. In [Charge in real space](hedgehog.md) that is the electric field through the square, if no wheels make up for it.

There are no charges and no wheels. The second part is what keeps a knot from shrinking: squeeze it, and its field gets stronger. How much it counts next to the first sets the unit of length, and nothing else. For energies we use the unit of others who have worked on this, which is 32π²√2.

To find where a knot comes to rest, we let the pairs swing, and stop them all whenever the energy begins to rise. How heavy a pair is when it turns makes no difference to where it ends up, so we chose what is quick. That means that we can say where a knot settles, but not how long it takes.

## What is knotted

Take all the pairs that point one way, say east. They lie on a closed loop. So do those that point west, and the two loops are linked. It is so for any two ways of pointing, and always as often. It can only change if pairs next to each other come to point opposite ways.

| Knot | Its energy | On a finer grid | Others got | Next to one ring | Any two loops are linked |
|---|---:|---:|---:|---:|---:|
| One ring | 1.231 | 1.236 | 1.20 | 1.00 | 1 |
| Williamson's double loop | 2.271 | 2.282 | 2.22 | 1.85 | 2 |
| A ring with two twists | 1.995 | 2.003 | 1.97 | 1.62 | 2 |
| A ring with three twists | 2.809 | 2.815 | 2.75 | 2.28 | 3 |
| A trefoil | 5.351 | 5.364 | 5.24 | 4.34 | 7 |

What others got is from Paul Sutcliffe's work of 2007. He thinks that his energies are about 1% too low. Ours are a little too high, since the box squeezes the knot: in a box 16 wide and not 11, one ring has 1.222 and not 1.231. For the double loop he only says that it costs about 13% more than the ring with two twists. We get 14%.

In the double loop, pairs that lean over by up to 140° from upright lie on one loop that goes round twice. Those that lean over further lie on two loops, one above the other. In the trefoil, pairs that lean over by 60° or more lie on one loop, tied in a trefoil. The others lie on two.

The double loop costs 8% less than two single rings far apart, so it can't fall in two by itself. But it isn't the cheapest way to be linked twice. It is like a ball in a hollow on a hillside: it could go lower, but first it would have to go up.

## Shaken

We turned the pairs of a double loop at random, in patches about 1 wide, and let them settle again. Its energy at rest is 2.271.

| How hard | Try | Energy just after, next to the energy at rest | Charges then | Energy at the end | Charges at the end | Linked |
|---:|---:|---:|---:|---:|---:|---:|
| 0.3 | 1 | 1.8 | 2 | 0.750 | 2 | 0.00 |
| 0.3 | 2 | 1.7 | 0 | 2.271 | 0 | 1.98 |
| 0.3 | 3 | 1.6 | 0 | 2.271 | 0 | 1.98 |
| 0.3 | 4 | 1.3 | 0 | 2.271 | 0 | 1.98 |
| 0.3 | 5 | 1.5 | 0 | 2.271 | 0 | 1.98 |
| 0.3 | 6 | 1.4 | 0 | 2.271 | 0 | 1.98 |
| 0.4 | 1 | 2.6 | 4 | 0.837 | 2 | 0.00 |
| 0.4 | 2 | 2.9 | 2 | 0.806 | 2 | 0.00 |
| 0.4 | 3 | 2.3 | 2 | 0.785 | 2 | 0.00 |
| 0.4 | 4 | 1.6 | 0 | 2.271 | 0 | 1.98 |
| 0.4 | 5 | 2.9 | 0 | 2.269 | 0 | 1.98 |
| 0.4 | 6 | 2.4 | 2 | 1.848 | 2 | 0.93 |
| 0.5 | 1 | 2.0 | 2 | 0.951 | 2 | 0.00 |
| 0.5 | 2 | 4.5 | 8 | 2.887 | 8 | 0.02 |
| 0.5 | 3 | 4.3 | 8 | 2.931 | 8 | 0.01 |
| 0.5 | 4 | 2.3 | 0 | 2.271 | 0 | 1.98 |
| 0.5 | 5 | 4.8 | 10 | 5.278 | 12 | 0.61 |
| 0.5 | 6 | 4.3 | 8 | 3.945 | 8 | 0.65 |

It came back whenever there were no charges just after we shook it. That was so in 8 of 18 tries, and once it had 2.9 times its energy at rest. A charge is a place that all pairs round it point away from or towards, and it can only come up if neighbours point in nearly opposite ways. Then the loops aren't tied any more. Sometimes one ring was left, but never the double loop. The charges that are left are stuck on our grid, so their number at the end means little.

## Two rings

We put two single rings near each other and let go. First we turned all the pairs of the second round by some angle.

| Start | Turned by | Energy at first | At the end | What came out |
|---|---:|---:|---:|---|
| One above the other, 4 apart | 0° | 2.741 | 2.269 | The double loop |
| One above the other, 4 apart | 90° | 2.589 | 2.269 | The double loop |
| One above the other, 4 apart | 180° | 2.739 | 2.269 | The double loop |
| Side by side, 6 apart | 0° | 2.835 | 2.466 | Two rings, apart |
| Side by side, 6 apart | 90° | 2.737 | 1.992 | A ring with two twists |
| Side by side, 6 apart | 180° | 2.683 | 1.992 | A ring with two twists |

So a double loop can come from two single rings, and nothing has to tear.

## If a field cost nothing

Then we let a knot settle, and took the second part of the energy away. A smaller knot is then always cheaper. One ring was gone after 2.2 units of time, and the double loop and the trefoil after 3.1. (Here a unit of time is what a small wave takes to go one unit of length.) At the very end it is smaller than the gap between two pairs, and slips through.

## Where it falls short

- **It has no charge.** As many field lines go into a knot as come out. In Williamson's drawing, the field of the light points inwards all the way round, and that makes the charge. And here nothing goes round. At rest all the pairs are still.
- **Twice is the wrong number.** An electron is itself again only after two whole turns. In Williamson and van der Mark's picture that is because the light goes round twice. For a knot, it depends on how often the loops are linked. Steffen Krusch and Martin Speight showed in 2006 that it has to be an odd number of times. So one ring would do, or a ring with three twists, but not the double loop.
- **Its size means little.** Suppose that pairs which point every way once make the field of one electron's charge, as in [Charge in real space](hedgehog.md), and that the double loop weighs as much as an electron. Then our unit of length is about 110 fm, and the ring where pairs point straight down is about 150 fm in radius. Williamson and van der Mark's loop has 193 fm. We take it for chance that the two are so near each other: theirs comes from Planck's constant, and ours from the electron's charge. And electrons that hit each other show no size at all.
- **All pairs far away point the same way.** We put that in. Fleming's pairs in empty space don't.
- **It needs a world without wheels.** In [Charge in real space](hedgehog.md) charges pull each other rightly only if there are wheels between the pairs. But wheels can make up for any difference between neighbours, and then a knot could come undone. We don't have one rule yet that does both.

## Whose idea it is

Ludvig Faddeev wrote down this rule for the energy in 1975. In 1997 he and Antti Niemi found that knots in it hold together. Since then many others have worked on them. None of them had Fleming's pairs in mind. To take those for what points is our own idea.

## Sources

- W. Thomson, "On vortex atoms", *Proceedings of the Royal Society of Edinburgh* 6, 94 (1867)
- J. H. C. Whitehead, "An expression of Hopf's invariant as an integral", *Proceedings of the National Academy of Sciences* 33, 117 (1947)
- L. Faddeev and A. J. Niemi, "Stable knot-like structures in classical field theory", *Nature* 387, 58 (1997), [arXiv:hep-th/9610193](https://arxiv.org/abs/hep-th/9610193)
- J. G. Williamson and M. B. van der Mark, "Is the electron a photon with toroidal topology?", *Annales de la Fondation Louis de Broglie* 22, 133 (1997)
- S. Krusch and J. M. Speight, "Fermionic quantization of Hopf solitons", *Communications in Mathematical Physics* 264, 391 (2006), [arXiv:hep-th/0503067](https://arxiv.org/abs/hep-th/0503067)
- P. Sutcliffe, "Knots in the Skyrme-Faddeev model", *Proceedings of the Royal Society A* 463, 3001 (2007), [arXiv:0705.1468](https://arxiv.org/abs/0705.1468)
