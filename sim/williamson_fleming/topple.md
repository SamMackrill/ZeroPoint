# Does its spin last?

A real electron never stops spinning, and never spins faster or slower. The electron that we made in [Charge and spin in one](both.md) went on turning too, for as long as we looked. But that wasn't long, and we had made it to look the same all round its axis. So here we give one a knock, let it turn any way it likes, and wait more than a hundred times as long.

**A light knock does it little harm. It wobbles, but it stays upright and keeps nearly all of its spin. A hard one topples it: from then on it tumbles end over end, as a pencil does if you flick it. It still spins, but the knock has taken a quarter of its spin or more, and nothing ever gives that back.**

**A real electron can't do any of that. Its spin comes in steps, and there is no step below ½. Nothing in our rules makes such steps. We think that this one gap is behind the other two faults of our electron as well.**

Run it with `python -m sim.williamson_fleming.topple`. That takes about four hours on a graphics card. The lab's "Does its spin last?" tab shows films of these runs.

## What we did

**The electron** is the one from [Charge and spin in one](both.md), with an electron's charge and weight, and with the same rules. All pairs point away from one place, which is the charge, and a wave that counts how far the pairs have turned sits in the middle. Its spin is ½, in units of ħ. Its charge sits at one end of the wave, about 3 pm off the middle.

**The knock.** We make the wave stronger on one side and weaker on the other, and leave as much of it in all, and as much charge. That takes energy, which it gets rid of as waves within the first few hundred zeptoseconds (zs). A zeptosecond is a thousandth of a billionth of a billionth of a second. In that time light goes 0.3 pm.

**What we watch.** How much spin it has, which way that points, which way the wave is longest, where the charge seems to be if you look from far off, and what it all weighs. The energy and the spin that run off as waves are gone for good, since we let them out at the edge of the box.

## Light knocks and hard ones

| Energy of the knock, keV | What it does | Spin left after 2,700 zs |
|---:|---|---:|
| 2 | wobbles | 99% |
| 8 | wobbles | 98% |
| 17 | wobbles | 95% |
| 31 | wobbles | 90% |
| 47 | topples | 75% |
| 65 | topples | 70% |
| 100 | topples | 57% |

"Topples" means that its longest side, which had pointed along the spin, ends up across it.

After a light knock it goes on wobbling by 10° or so, for as long as we looked, but it stays upright, as a spinning top does. The harder the knock, the more spin goes off with the waves that it stirs up. Just where the limit lies, our sums can't say. Here it lies between 31 and 47 keV. On coarser grids a knock of 31 keV topples it too, so with a finer grid than ours the limit may lie higher still.

## Why does it fall over?

Because it is easier to tumble. For the same amount of spin, a thing needs the least energy if it goes round the way that it is widest. If it is upright and can get rid of energy without losing its spin, it falls over in the end. In 1958 the first American satellite, [Explorer 1](https://en.wikipedia.org/wiki/Explorer_1), did just that. It was 2 m long and 15 cm wide, and was made to spin about its length. It ended up tumbling end over end. Asteroids and comets [do the same](https://arxiv.org/abs/astro-ph/9911072).

Our electron is about a sixth longer than it is wide once it has toppled. It then weighs 0.8% less than before the knock. But between the two there is a hump, as there is for a pencil that stands on its flat end. A light knock doesn't get it over that hump.

## What is left if something takes its spin?

Then we let the pairs near the middle rub as they turn. We don't claim that the aether does so. It is only a way to take its spin and see what happens.

It gives up nearly all of it. When we stopped, it had 9% of its spin left. Its charge is the same, and its pairs turn as much as ever: the count, which our rules keep, says how much they turn, but not how they turn together. It is 1.2% lighter than at first. The less spin it has, the less it weighs, and we saw nothing that would stop it on the way down. So we think that the state with the least energy has no spin at all. But we didn't follow it all the way there.

That is new. Before, we had said that one quantum of our wave has a spin of ½. That holds for the round one. In general it can have any spin from ½ down to a twentieth of that, and we think down to nothing.

## Does it lose its spin by itself?

Not that we can tell. After a hard knock it does go on losing a little. But the finer the grid, the less it loses. To compare like with like, we looked at how fast it goes while it has between 71% and 60% of its first spin:

| Places apart, pm | Spin lost in 1,000 zs |
|---:|---:|
| 0.20 | 5.8% |
| 0.14 | 4.1% |
| 0.10 | 2.0% |

So most of that is our grid's fault, and perhaps all of it. A thing that tumbles across a grid of places rubs against it a little. On a very coarse grid, with places 0.32 pm apart, it lost nearly all of its spin within 4,000 zs. We nearly wrote that down as our result.

A little must be left on any grid. Its charge goes round about 1 pm off the middle, once in about 340 zs, and a charge that goes round gives off waves. How much spin these take, we can't say, except that it is less than our finest grid loses.

## Which other ones topple?

We gave the same knock to electrons with stronger charges:

| Charge, in electron charges | What it does | Spin left |
|---:|---|---:|
| 1.9 | topples | 81% |
| 2.9 | topples, but it hardly has a long side | 81% |
| 4.6 | shakes for a while | 96% |
| 6.6 | shakes for a while | 98% |

The stronger the charge, the tighter it holds on to its wave, and the nearer to its middle it sits. Then there is no long side to fall over on.

Other numbers for our rules don't help. We made the pairs agree with each other more firmly, or hold the wave harder, or both (`rule` in `topple.py`). All three toppled, with an electron's charge.

## Why can't a real electron do this?

**Its spin comes in steps.** In quantum mechanics, one quantum of our wave round one charge can have a spin of ½, or 1½, or 2½, but never less than ½. And light carries off a whole unit of spin at a time. So the only thing that can happen to a real electron at rest is that its spin turns over. That has been seen: in storage rings, where magnets bend their paths, electrons turn over one by one and give off light, until after minutes or hours up to 96% of them point the same way (a [polarisation](https://en.wikipedia.org/wiki/Sokolov%E2%80%93Ternov_effect) of 92%).

**It has no long side.** A thing with a spin of ½ looks equally round from all sides. That follows from the same rules.

**Ours has neither.** Our wave is a smooth thing, and can take or give away as little spin as it likes. That there is one quantum of it is something that we say, and it doesn't come out of the rules.

**What Fleming says.** He asks how particles of all sizes and weights can have the same spin. His answer is that the spin isn't in the particle. It is in the pairs round its charge, and the aether is the same everywhere. So "the quantization of spin occurs because it is a quantum field process rather than because it is some other type of physical property of particles" (*Electron Properties Explained as Quantum Field Effects*, p. 3). That would be a reason why all electrons spin alike. But we haven't found a reason in his papers why spin should go in steps, and his pairs can turn as much or as little as they like. When we left them alone with [random light](spin.md), they settled at a spin of about ħ on average, but not in steps.

We think that three of its faults come from there:

- It can lose spin, as we saw here.
- Two of them melt into one ([When two meet](meet.md)). Two quanta of the same kind that sit in one hole would have to follow Pauli's rule, and smooth waves know nothing of it.
- Its charge sits at one end ([Charge and spin in one](both.md#its-charge-sits-at-one-end)). A quantum wave could be at both ends at once, and then its charge would sit in the middle if you look from outside.

If that is right, we don't need three new rules, but one good reason for steps. Fleming's pairs come and go at random. In [Held up by random light](atom.md) such randomness did some of what quantum mechanics does: it kept an electron from falling into its nucleus. But it won't be easy. In our units one quantum is a big thing. Random light that is as strong as quantum mechanics says would shake our electron far harder than any knock here.

We have tried two things since, in [Why are all electrons alike?](alike.md): an aether that pushes at random, and one that gives to the wave and takes from it. Neither makes steps.

## How sure are we of the numbers?

- **The grid.** See above. The films and the knocks with an electron's charge use places 0.10 pm apart. For the slow rubbing it was 0.14 pm, and with stronger charges or other rules between 0.10 and 0.23 pm. Its spin also points in slowly changing directions, by up to 15° or so. That is the grid as well: the finer it is, the slower that goes.
- **The box.** We made the box a quarter smaller, with places 0.20 pm apart in both. After 8,000 zs one had 46% of its spin left in the small box, and 49% in the big one.
- **What must not change.** It keeps its count to within 1% and its charge exactly. A little of the wave gets lost at the edge of the box after a hard knock, and we make up for that in the weights.
- **The edge of the box.** It has to know what is inside, or it would hold on to the charge. So we read off the fields far out, about ten times in every 100 zs, where they seem to come from and what sort of magnet makes them. In our first version the walls were told the opposite of its magnet. We found that when we tested what they were told, and threw those runs away.
- **When the grid moves.** The charge wanders off, so the grid has to go along. We had to take care that this doesn't tear the field. There is a test for it.

## What is wrong with it?

- All that is wrong with it [there](both.md#where-it-falls-short) is wrong here too.
- **We don't know what a knock is in the real world.** Ours is just a way to disturb it. A flash of light, or another electron that goes past, would do it differently.
- **We only looked for some thousands of zeptoseconds.** That is a very short time. Anything that happens more slowly, we haven't seen.

## Sources

- M. Efroimsky, ["Relaxation of Wobbling Asteroids and Comets"](https://arxiv.org/abs/astro-ph/9911072), *Planetary and Space Science* 49, 937 (2001).
- A. A. Sokolov and I. M. Ternov, "On Polarization and Spin Effects in the Theory of Synchrotron Radiation", *Soviet Physics Doklady* 8, 1203 (1964).
- R. Jackiw and C. Rebbi, ["Spin from Isospin in a Gauge Theory"](https://doi.org/10.1103/PhysRevLett.36.1116), *Physical Review Letters* 36, 1116 (1976), for the steps.
