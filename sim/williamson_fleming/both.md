# Can one thing have both a charge and an electron's spin?

In [Charge in real space](hedgehog.md) a charge is a place that all pairs point away from. It has no spin. In [A ring that turns](keep.md) and [Knots of pairs](knots.md) we had things that turn, but none of them has a charge. Here we look for both in one thing.

**We found one. In the middle of a charge the pairs can't agree which way to point, so a wave can hide there. We let one in that counts how far the pairs have turned. It stays, and it turns on and on. If you walk round the charge and keep facing it, the wave has gone through only half a swing after one round, so you have to go round twice before it fits together again. That is what Williamson and van der Mark wanted of the light in their electron. One quantum of this wave has a spin of ½ħ, as an electron does. Take the charge away, and the same wave has no spin at all.**

**It has a size that we didn't put in: with an electron's charge and weight it is 2.0 to 2.2 pm in radius, whichever rules we tried, and Fleming expects 1.2 to 1.6. It is a magnet as well. With our usual rules it is about three times too strong a one. The harder the rules hold the wave, the weaker it gets, and for one choice it is about right. But nothing tells us to make that choice, and nothing yet tells us what it should weigh. And with so weak a charge it is lopsided: the charge sits about 3 pm off the middle of the wave, which nobody has ever seen in a real electron.**

Run it with `python -m sim.williamson_fleming.both`. It takes about 45 minutes on three processor cores. The lab's "Charge and spin in one" tab works live by the same rules, with its own solver (`both_world.js`).

## What we assume

All that we assumed for [Charge in real space](hedgehog.md): pairs stay in their places and only turn, there is a wheel between each two neighbours, and the energy says how much they mind when they don't agree. On top of that there are four new things.

- **A wave that counts turns.** At each place it is four numbers, as for the ball that pairs hold on to in [Two whole turns](belt.md). Turn the pairs once round, and all four change sign. Turn them twice, and they are as they were. The wheels turn it too, by half of what they turn a pair. We take it for a second way in which the same pairs can move: how far they have turned, and not only which way they point. That reading is ours.
- **It costs energy where pairs agree.** So it hides where they don't, in the middle of the charge. We put that rule in. Without it nothing would hold the wave.
- **It comes in quanta, and there is one.** Our sums are smooth, and so they allow any amount of turning. We took Planck's constant as given and chose the amount that one quantum has.
- **How strong the charge is, and how much the whole thing weighs.** We chose both to be an electron's.

Two numbers are left in the rules. One says how firmly pairs want to agree, and one how much the wave minds pairs that do. We tried several values of each. See below what depends on them and what doesn't.

## Why it takes two rounds

The pairs all point away from the charge. Walk round it once and keep facing it, and you turn once round. So do the pairs that you pass. The wave counts turns by halves, so it seems to you to turn by half as much, and after one round it is upside down.

We checked that in our numbers. Four places lie a quarter of a round apart, 2.5 grid steps from the middle. How the wave there looks to someone who faces the charge, next to the first place:

| Rounds | 0 | ¼ | ½ | ¾ | 1 | 2 |
|---|---:|---:|---:|---:|---:|---:|
| How far it stands upright | 1.00 | 0.71 | 0.00 | −0.71 | −1.00 | 1.00 |

Williamson and van der Mark drew light that goes round twice before it closes on itself, and they took it that it does. Here it can't do otherwise as long as there is a charge in the middle. But it isn't quite the same picture. In theirs a wave of light runs along a loop. In ours a wave stands still round a charge while the pairs in it turn in step.

## Where the spin comes from

There are two ways to add it up. One is how much the pairs in the wave turn. The other is the energy that runs round and round: at each place, how much runs, times how far it is from the middle line. If the charge is there, the two agree. We ran a small one in full space, once with its charge and once without:

|  | How much the pairs turn, in ħ | What runs round makes, in ħ |
|---|---:|---:|
| With its charge | 0.49 | 0.47 |
| Without it | 0.49 | 0.000 |

So the turning alone makes no spin that anyone outside could feel. It takes the charge as well.

J. J. Thomson worked out in 1904 that an electric charge and a magnetic pole near each other have a spin, even if both are at rest. Where their fields cross, energy runs round. Our wave makes a magnet, and the charge has an electric field, so the same goes on here. This is how the spin is shared out, by how strong the charge is next to an electron's:

| Charge, next to an electron's | In the wave | In the pairs that point away | In the crossed fields |
|---:|---:|---:|---:|
| 131 | 17% | 19% | 64% |
| 66 | 17% | 19% | 64% |
| 41 | 16% | 19% | 65% |
| 29 | 16% | 19% | 65% |
| 21 | 15% | 18% | 66% |
| 13 | 15% | 17% | 68% |
| 9.3 | 15% | 16% | 69% |
| 6.6 | 16% | 15% | 69% |
| 4.6 | 36% | 10% | 54% |
| 2.9 | 72% | 3% | 25% |
| 1.9 | 79% | 1% | 20% |
| 1.0 | 72% | 1% | 28% |

With a strong charge, most of the spin is in the crossed fields. With an electron's, most is in the wave itself. Fleming says that an electron's spin isn't in the electron but in the pairs round it, which it makes turn mostly one way. Ours bears him out in part.

## Does it last?

We put it in open space and let it go on. Time and size are in units that depend on the rules: light goes one unit of length in one unit of time, and in one unit of length pairs begin to agree again. "Jolted" means that we first pushed the wave about at random, by that part of its own strength at each place.

| Its charge | For how long | Turning left near it | Spin that runs round, left | Size at first | Size at the end | Charge left |
|---|---:|---:|---:|---:|---:|---:|
| 21 times an electron's | 150 | 100% | 100% | 0.99 | 0.98 | 100% |
| the same, jolted by 20% | 150 | 100% | 100% | 0.97 | 0.99 | 100% |
| 4.6 times an electron's | 150 | 100% | 100% | 1.81 | 1.81 | 100% |
| an electron's | 100 | 100% | 99% | 5.24 | 5.22 | 100% |
| the same, jolted by 10% | 100 | 100% | 98% | 5.25 | 5.23 | 100% |
| an electron's, with the wave held harder | 100 | 100% | 99% | 2.25 | 2.25 | 100% |

Without a jolt, the turning stays as it is to within 0.1%, and the energy, the charge and the size to within about 1%. After a jolt the wave wobbles and gives off some ripples, but it doesn't fall apart. The last one is made by the rules that give it about the right magnet (see below). It needs a finer grid, and shorter steps in time.

The spin that runs round comes out 2% to 6% lower than the turning says, since on a grid we can only tell roughly how energy runs from one place to the next.

Our boxes are only a few times as wide as the wave, and their walls let waves out. So this doesn't show that it lasts for ever, only that it lasts for many turns of its pairs.

## With an electron's charge and weight

Its size came out of the sums. It is the average distance of the wave from the middle, in picometres. Then g says how strong a magnet it is for its spin. A real electron has 2.002.

| How firmly pairs agree | How hard the wave is held | Size in pm | g | Its charge is off the middle by, in pm |
|---:|---:|---:|---:|---:|
| 1 | 3 | 2.09 | 5.9 | 3.1 |
| 2.5 | 3 | 2.04 | 5.8 | 3.2 |
| 6 | 3 | 2.00 | 5.3 | 3.2 |
| 1 | 8 | 2.12 | 3.9 | 3.2 |
| 2.5 | 8 | 2.07 | 3.3 | 3.3 |
| 6 | 8 | 2.04 | 2.1 | 3.2 |
| 1 | 20 | 2.14 | 2.8 | 3.1 |
| 2.5 | 20 | 2.09 | 2.3 | 3.2 |
| 6 | 20 | 2.06 | 0.9 | 3.2 |

The first number says how firmly pairs want to agree (h/m in the code), the second how hard the wave is held (k/m). Our usual rules have 1 and 3. So the size hardly minds what we choose, but the magnet does. With 6 and 8 it is about right, and on a finer grid it is 2.15.

If pairs agree more loosely still (0.4), the size is 2.16 to 2.21 pm. But then the magnet doesn't settle. Two runs whose energies were within 0.1% of each other had a g of −0.8 and of 6.5. So we say nothing about the magnet there.

Fleming puts the shell of an electron 1.2 to 1.6 pm from its middle (*The Zero-Point Universe*, p. 124-125), so we are near him. Williamson and van der Mark's loop has a radius of 0.193 pm. But electrons that are shot at each other show no size at all, [down to less than a millionth of a picometre](https://arxiv.org/abs/hep-ph/0002172). Fleming doesn't trust what is made of those experiments. We can't explain them.

This is how it depends on the strength of the charge, with the first of these rules:

| Charge, next to an electron's | Energy | How fast it turns | Size | g |
|---:|---:|---:|---:|---:|
| 131 | 15.73 | 4.55 | 0.94 | 1.9 |
| 66 | 16.41 | 4.50 | 0.94 | 2.0 |
| 41 | 17.75 | 4.40 | 0.95 | 2.1 |
| 29 | 19.91 | 4.26 | 0.96 | 2.5 |
| 21 | 24.05 | 4.02 | 0.99 | 3.1 |
| 13 | 35.35 | 3.57 | 1.09 | 5.0 |
| 9.3 | 52.16 | 3.21 | 1.23 | 8.1 |
| 6.6 | 82.5 | 2.91 | 1.46 | 13.9 |
| 4.6 | 138.2 | 2.66 | 1.81 | 19.4 |
| 2.9 | 284.6 | 2.32 | 2.45 | 18.0 |
| 1.9 | 610.2 | 2.06 | 3.37 | 11.2 |
| 1.0 | 1781 | 1.83 | 5.22 | 5.9 |

With a charge about forty times an electron's or more, the magnet is about right without any choice of ours. For weaker ones it gets up to ten times too strong, and then it comes down again. We don't know why an electron's charge is what it is, so we can't tell whether that means anything.

## Its charge sits at one end

**This is a fault of our model, and not something that we found out about electrons.** If the wave makes the charge itself, it sits in the middle ([What polarises the aether?](polarise.md)).

With a strong charge everything lies evenly round the middle. With one as weak as an electron's it doesn't. The wave then keeps the pairs from agreeing in a wide space by itself. The charge weighs less than a hundredth of the whole, and it no longer holds the wave in place. It slips to one end of that space, along the line about which the whole thing spins.

We saw it in the electric field far out, and worked out from where a small charge would make a field like that:

| Charge, next to an electron's | Size of the wave | How far off the middle its charge sits |
|---:|---:|---:|
| 6.6 | 1.46 | 0.01 |
| 4.6 | 1.81 | 0.00 |
| 2.9 | 2.45 | 0.00 |
| 1.9 | 3.37 | 3.62 |
| 1.0 | 5.22 | 7.72 |

With an electron's charge that is about 3 to 3.5 pm from the middle, whichever rules we tried (the last column of the table above). It can be either end. Runs that differ only in how they began ended up at one or the other, with the same energy. Three more began quite even and stayed so, since nothing in our sums could tell one end from the other. But they weigh 1.6% to 2.2% more, so they aren't what it settles to if it gets the chance.

**A real electron isn't like that.** People have looked for it for decades. If its charge is off to one side at all, then by less than about 4 × 10⁻²⁰ pm ([Roussy and others, 2023](https://arxiv.org/abs/2212.11841)). Ours is about 10²⁰ times as far off. So as it stands, this can't be an electron. A stronger charge would do away with it: from about three times an electron's on, it sits in the middle. Or, if it were in both ends at once, as quantum things can be, the two would cancel. Our sums don't have that, and we haven't worked out whether it would do.

## How sure are we of the numbers?

We looked for the least energy from several uneven starts, and with an electron's charge all five came to the same thing:

| Start | Energy | Size | g |
|---:|---:|---:|---:|
| 1 | 1780 | 5.23 | 6.1 |
| 2 | 1780 | 5.23 | 5.9 |
| 3 | 1780 | 5.23 | 6.1 |
| 4 | 1780 | 5.23 | 5.9 |
| 5 | 1780 | 5.23 | 5.3 |

And we tried other grids. A grid step is the size in units of length:

| Charge, next to an electron's | How firmly pairs agree | How hard the wave is held | Grid step | From the middle to the wall | Energy | Size | g |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 21 | 1 | 3 | 0.50 | 20 | 23.94 | 0.96 | 3.1 |
| 21 | 1 | 3 | 0.25 | 20 | 24.09 | 1.00 | 3.1 |
| 21 | 1 | 3 | 0.35 | 14 | 24.04 | 0.99 | 3.1 |
| 4.6 | 1 | 3 | 0.50 | 20 | 137.9 | 1.81 | 19.3 |
| 1.0 | 1 | 3 | 0.26 | 20 | 1781 | 5.22 | 5.9 |
| 1.0 | 1 | 3 | 0.50 | 28 | 1780 | 5.23 | 6.1 |
| 1.0 | 1 | 3 | 0.80 | 48 | 1777 | 5.24 | 6.1 |
| 1.0 | 1 | 8 | 0.25 | 20 | 1872 | 5.05 | 3.6 |
| 1.0 | 1 | 20 | 0.35 | 20 | 1919 | 4.97 | 2.6 |
| 1.0 | 6 | 8 | 0.30 | 18 | 4040 | 2.27 | 2.2 |
| 1.0 | 6 | 8 | 0.15 | 14 | 4051 | 2.24 | 2.2 |
| 1.0 | 6 | 20 | 0.15 | 14 | 4170 | 2.20 | 0.9 |

The energies agree to within 1% and the sizes to within 5%. The magnet is harder to pin down. It can change by a tenth while the energy changes by less than a millionth. When we stopped the runs too early, we got magnets that were far too strong, or even the wrong way round. So take g to be good to about a tenth.

Without a charge a little of the wave spreads out for good. If there is a lot of it, it holds together by itself, by digging a hole of its own among the pairs. But then it and a charge weigh more apart than as one:

| Charge, next to an electron's | The wave by itself | The charge by itself | Both in one |
|---:|---:|---:|---:|
| 4.6 | 134.2 | 15.51 | 138.2 |
| 1.0 | 1776 | 15.51 | 1781 |

## Where it falls short

- **We can't say why it weighs what it does**, or why an electron's charge is as strong as it is. We put both in.
- **Its magnet is right only if we make it so.** With our usual rules it is about three times too strong.
- **It is lopsided.** Its charge sits at one end of the wave, about 3 pm off, and a real electron shows nothing of the kind.
- **It is much bigger than experiments say.**
- **We put in a new kind of wave** and a rule that holds it. Fleming has nothing like them, nor like Maxwell's wheels.
- **One quantum is something that we say, not something that comes out.** Our sums would allow any amount of turning.
- **It can lose its spin.** The spin of ½ is that of the round one that we made here. A hard knock topples it and takes some of its spin, and a real electron can't lose any ([Does its spin last?](topple.md)).
- **We haven't let two meet yet**, or asked what it does to light. What it does when we push it is in [Push it along](along.md).
- **It has a mirror image with a minus, just as heavy.** That is right for an electron and a positron, but it leaves out the proton.

## Whose idea is it?

In 1976 [Roman Jackiw and Claudio Rebbi](https://doi.org/10.1103/PhysRevLett.36.1116), and [Peter Hasenfratz and Gerard 't Hooft](https://doi.org/10.1103/PhysRevLett.36.1119), found that a wave which counts half turns gets a spin of ½ from what it sits in, although nothing with such a spin was put in. In the same year [Alfred Goldhaber](https://doi.org/10.1103/PhysRevLett.36.1122) showed that two of them must then behave as electrons do and can't be in the same state. They all meant a magnetic charge, which nobody has ever found. In 1995 [Tanmay Vachaspati](https://arxiv.org/abs/hep-ph/9509271) asked whether all known particles might be made that way, and read electric and magnetic the other way round.

We read them the other way round as well, as in [Charge in real space](hedgehog.md). To take Fleming's pairs for what points and turns, and to see Williamson's two rounds in it, is our own idea.
