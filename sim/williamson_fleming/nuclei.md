# Could protons be knots in the pairs?

Fleming draws the proton as a shell with an open structure that short waves can pass through, and takes the force that holds nuclei together for Casimir's push (Chapter 25). In [Could light hold a nucleus together?](casimir.md) we found that this push is about strong enough only if protons were mirrors. Here we try something else. In [Two whole turns](belt.md) and [Knots of pairs](knots.md) we saw that pairs which hold on to their neighbours can be tied so that nothing can comb them out. Tony Skyrme took such knots for protons and neutrons in 1961. We tie them in Fleming's pairs and look at what they do.

**One knot can be as heavy and as big as a proton, and it can keep the whole of a proton's spin, since it needs to turn less than half as fast as a pair swings by itself. Several join into hollow shells: two make a ring, four a cube. Two knots pull at each other if one is turned half round, up to about as far as real protons and neutrons do, and push when they get close. A knot and its mirror image wipe each other out. But the knots have no electric charge, they hold on to each other more than ten times too tightly, and we put in two of the rules by hand.**

Run it with `python -m sim.williamson_fleming.nuclei`. It takes about an hour and a half. The lab's "Protons as knots" tab works live by the same rule, with its own solver (`nuclei_world.js`).

## What we assume

Pairs stay in their places and can be turned any way. In [Knots of pairs](knots.md) all that counted was which way a pair points. Here it also counts how far it is turned about its own rod, as in [Two whole turns](belt.md). Three things cost energy:

- **Neighbours that are turned differently.** That is all there is to light, too.
- **A field**: where the pairs change in two directions at once. This is as in [Knots of pairs](knots.md). Without it a knot shrinks, and slips through between the pairs.
- **Being turned at all.** Each pair would rather not be. We call how strongly it is held the hold, as in [A ring that turns](keep.md). A pair by itself then swings to and fro at a rate that is set by the hold alone.

A knot is tied like this. Turn each pair about the line that runs from it to one place. Far away, don't turn it at all. Turn it more the nearer it is, and by one whole turn right at that place. If you walk through the middle of the knot, the pairs that you pass go right round twice, always the same way.

## One knot

A round knot can be worked out by an equation for one number at each distance from the middle, without a grid. We set the scale like this:

- One knot weighs as much as a proton, 938 MeV.
- A pair by itself swings as fast as a pion's wave. The pion is the lightest thing that nuclei pull at each other with.
- The hold is 0.7, so that the knot comes out as big as a proton. Its radius is 0.85 fm, and a real proton's is 0.84. So this isn't a finding: we chose the hold for it.

One unit of length is then 1.00 fm, and one unit of time 3.3 × 10⁻²⁴ seconds.

## Can it keep a proton's spin?

For half of Planck's constant over 2π a knot has to turn once in 21 units of time. A pair by itself swings once in 9. So the knot is slower, at 43% of that rate, and no wave can carry its spin away. That part we didn't choose. In [A ring that turns](keep.md) we asked the same about an electron, and there a ring could keep a sixth of the spin at most in the two cases that we tried.

(We take the knot for something that simply turns, with just that much spin. Quantum mechanics gives such a knot more energy of turning, as if it had √3 times as much spin. Even then it would turn at 74% of the rate that a pair swings at.)

We set one knot turning at three paces and watched it for 16 units of time, and once more without a hold. This is how much of the spin was still within 3 units of the middle:

| A pair by itself swings | We set the knot turning | Spin left after 5 | After 10 | After 16 |
|---|---|---:|---:|---:|
| once in 9 | once in 21 | 99% | 100% | 100% |
| once in 9 | once in 9 | 93% | 94% | 95% |
| once in 9 | once in 5 | 80% | 78% | 76% |
| not at all | once in 21 | 90% | 78% | 81% |

The first row is a proton's pace.

## Several knots

We tied one to eight knots into one, and let them settle. The energy is what a grid without gaps would give, worked out from the two finest of our three grids. It is in units of the least that one knot could have without a hold.

| Knots | They make | Holes | Energy for each | They save | Real nuclei save |
|---:|---|---:|---:|---:|---:|
| 1 | a ball | – | 1.348 | – | – |
| 2 | a ring | 2 | 1.292 | 4.2% | 0.1% |
| 3 | a pyramid with four corners | 4 | 1.255 | 6.9% | 0.3% |
| 4 | a cube | 6 | 1.227 | 9.0% | 0.8% |
| 5 | a cage | 8 | 1.225 | 9.1% | 0.6% |
| 6 | a cage | 10 | 1.216 | 9.8% | 0.6% |
| 7 | a cage with twenty corners | 12 | 1.204 | 10.6% | 0.6% |
| 8 | a cage | 14 | 1.208 | 10.4% | 0.8% |

- **Each further knot adds two holes to the shell.** One knot alone is a solid ball, thickest in the middle.
- **They weigh less together than apart**, as real nuclei do. But they save 12 to 35 times as much as real ones. (We compare with the lightest nuclei that have as many protons and neutrons: hydrogen 2 and 3, helium 4 and 5, lithium 6 and 7, and beryllium 8. That is what they weigh less than their protons and neutrons, in parts of a proton's mass.)
- **They make themselves.** Four single knots, each turned at random, became the cube in all 6 tries. And we shook knots of 1, 2, 4 and 7 until they had up to 8 times their energy. All 24 went back to what they were.
- **Two cubes next to each other stay two.** They weigh 0.3% more than the cage of eight, on the grid with steps of 0.2. So the two are about as good. With a stronger hold, or more knots, others found that clumps of three and four win over cages. Real beryllium 8 falls apart into two nuclei of helium.

## When do they pull?

Two knots at rest, as far apart as this, weigh so many MeV more than when they are far away from each other. A minus means that they weigh less together:

| Apart, fm | One turned half round, across the line between them | A quarter round | Both alike | Half round about the line between them |
|---:|---:|---:|---:|---:|
| 1.6 | +27 | +112 | +204 | +144 |
| 2.0 | −9 | +45 | +101 | +87 |
| 2.4 | −17 | +15 | +46 | +52 |
| 2.8 | −15 | +4 | +21 | +31 |
| 3.2 | −11 | 0 | +10 | +19 |
| 4.0 | −5 | −1 | +3 | +7 |
| 4.8 | −2 | 0 | +1 | +3 |
| 5.6 | −1 | 0 | +1 | +1 |
| 6.4 | 0 | 0 | 0 | +1 |

Here the knots keep their shapes, so close up the numbers are only rough. Let go, the ones that pull make the ring of two.

So the best place for them is about 2.4 fm apart. Nearer than that they push, and further off they pull, most of all at about 3 fm. By five the pull has nearly gone. Real protons and neutrons pull at up to about two or three fm, and push at less than about 0.7. (Fleming says that they pull from about two.) The pull is short for a reason that we know from [our first patches of trapped light](trapped_light.md): it is passed on by pairs that are turned a little, and slower than its own swing a pair hands nothing on for long. Hideki Yukawa explained the reach of the nuclear force like that in 1935, with waves of a particle that has mass.

## Two run into each other

Each knot goes at the speed in the table. The last three columns say how far the knots reach, on average: at their closest, and at the end along the way they came and sideways.

| The second one is | Speed, of light's | Their paths miss by | Closest | At the end, along | Sideways |
|---|---:|---|---:|---:|---:|
| turned half round | 20% | head on | 1.0 fm | 0.4 fm | 2.0 fm |
| turned half round | 40% | head on | 1.0 fm | 0.5 fm | 3.5 fm |
| turned alike | 40% | head on | 0.9 fm | 3.9 fm | 0.5 fm |
| turned half round | 30% | 1.6 fm | 1.1 fm | 2.7 fm | 0.8 fm |

If one is turned half round, they come out at right angles to the way they went in. While they are together they make a ring, and in a ring nobody can say which half was which. If both are turned alike, they push each other off and go back.

**A knot and its mirror image** wipe each other out, as a proton and an antiproton do. 4 units of time after we pushed them towards each other, less than a tenth of the two was left. All their energy goes off in waves.

**If a field costs nothing**, one knot shrinks, and is gone after 1.0 units of time. It slips through between the pairs.

## Could that be a proton?

- **It has no electric charge.** It has something that can't get lost and that comes in whole numbers, but that is something else. Physicists call it the baryon number. In their version, charge has to do with which way the knot turns. We haven't tried that.
- **They hold on to each other much too tightly**, as the table says. That is a known trouble with such knots.
- **We put two rules in by hand**: that a field costs energy, and that each pair would rather not be turned. We don't know what in Fleming's aether could do that.
- **The next heavier kind of proton comes out too light.** It has three times the spin. If it is our knot turning faster, it should weigh about 177 MeV more than a proton. Really it is 294.
- **We took Planck's constant as given.** Nothing here says why a proton has just that spin.
- **One knot isn't a shell.** Fleming's proton is one, with an open structure. Only two or more of our knots are like that.

What it has in common with Fleming's picture is that a proton is nothing but a pattern in the pairs, and that what holds a nucleus together is done by the pairs between. And it can go from place to place without any pair moving along: each pair only turns in its place.

## How sure are we?

- Without a hold, one knot by its equation has an energy of 1.23, as others found.
- On our three grids, with steps of 0.2, 0.15 and 0.12, one knot has 1.293, 1.317 and 1.328. What we make of the last two is 1.348, and the equation says 1.347.
- The energy in each box stayed the same to within 0.073% while knots turned or ran into each other. We only tried speeds up to 40% of light's. For much faster ones our steps are too wide.
- We added a small extra cost where two neighbours differ by a lot, so that a knot can't slip through between them. On a fine grid it doesn't matter.

## Whose idea it is

Lord Kelvin thought in 1867 that atoms are knotted rings in the aether. Tony Skyrme liked that thought. In 1961 he wrote down the rule for the energy that we use, without the hold. David Finkelstein and Julio Rubinstein showed in 1968 that such a knot comes back to how it was after two whole turns and not after one. Gregory Adkins, Chiara Nappi and Edward Witten worked out a proton from it in 1983. Conor Houghton, Nicholas Manton and Paul Sutcliffe found a simple way to write the shells down, and Richard Battye and Sutcliffe worked out many of them. With Steffen Krusch they worked out how such a knot bulges as it spins, and what that means for the scale. That it is Fleming's pairs that are turned, and that it is the same reason that traps light in our other studies, is our own idea.

## Sources

- R. Fleming, *The Zero-Point Universe*, Chapter 25
- W. Thomson (Lord Kelvin), "On vortex atoms", *Proceedings of the Royal Society of Edinburgh* 6, 94 (1867)
- H. Yukawa, "On the interaction of elementary particles", *Proceedings of the Physico-Mathematical Society of Japan* 17, 48 (1935)
- T. H. R. Skyrme, "A non-linear field theory", *Proceedings of the Royal Society A* 260, 127 (1961)
- D. Finkelstein and J. Rubinstein, "Connection between spin, statistics, and kinks", *Journal of Mathematical Physics* 9, 1762 (1968)
- G. S. Adkins, C. R. Nappi and E. Witten, "Static properties of nucleons in the Skyrme model", *Nuclear Physics B* 228, 552 (1983)
- C. J. Houghton, N. S. Manton and P. M. Sutcliffe, "Rational maps, monopoles and Skyrmions", *Nuclear Physics B* 510, 507 (1998), [arXiv:hep-th/9705151](https://arxiv.org/abs/hep-th/9705151)
- R. A. Battye and P. M. Sutcliffe, "Skyrmions, fullerenes and rational maps", *Reviews in Mathematical Physics* 14, 29 (2002), [arXiv:hep-th/0103026](https://arxiv.org/abs/hep-th/0103026)
- R. A. Battye, S. Krusch and P. M. Sutcliffe, "Spinning Skyrmions and the Skyrme parameters", *Physics Letters B* 626, 120 (2005), [arXiv:hep-th/0507279](https://arxiv.org/abs/hep-th/0507279)
- R. A. Battye and P. M. Sutcliffe, "Skyrmions with massive pions", *Physical Review C* 73, 055205 (2006), [arXiv:hep-th/0602220](https://arxiv.org/abs/hep-th/0602220)
