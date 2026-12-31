# Are light and an electron the same stuff?

Ray Fleming writes that light is made of pairs of an electron and a positron. "A photon can be composed of a series of bare quantum electron-positron pairs" (*Goodbye Quarks*, chapter 15). He has that from Louis de Broglie, and adds that such pairs have no mass.

John Williamson says it the other way round. For him an electron is made of light.

Can both be right? We took the simplest aether in which that can be worked out exactly: Dirac's full sea on one row of pairs. All waves run one way at the speed of light, and nothing has weight.

**There, light and an electron are turns of the same pairs. In a flash of light the pairs swing out and come back. In an electron they go right round, once. A soft whole turn makes exactly one electron and nothing else, two of them can't share a place, and nearly all of the energy of a small electron is that of light. In very cold chips this has been done, and one turn gives what we work out.**

**In full space we can't do it yet. There, light has two ways to swing, and something must keep the two halves of a pair together.**

Run it with `python -m sim.williamson_fleming.same`. That takes a few seconds. In the lab's "Light and electron" tab nearly everything is worked out live.

## What do the pairs do when light runs by?

Think of each pair as a stick with a blue and an orange end. In an empty aether all of them stand upright.

**A flash** makes them swing out and come back. Where they turn one way, there is a bit of an electron. Where they turn back, there is a bit of a positron. So plus and minus follow each other all along the flash, and in all there is no charge. Fleming draws a photon like that too: one pair after another, each turned against the one before.

**An electron** makes them go right round, once. Before and behind it they all stand upright, so far away nothing has changed. You can move the turn or make it wider, but you can't comb it out.

**Put a positron next to it**, and the sticks are turned back again. Push the two together, and less and less is left. The sticks swing out and come back, so it is a flash of light.

| Between the two, in widths | Electrons in it | Positrons in it |
|---:|---:|---:|
| 7 | 0.98 | 0.98 |
| 5.5 | 0.97 | 0.97 |
| 2 | 0.80 | 0.80 |
| 0.5 | 0.20 | 0.20 |
| 0 | 0 | 0 |

So the only difference between light and an electron is whether the sticks come back or go right round.

## Is it exactly one?

We counted the waves in the sea after a whole turn that is all alone.

| Shape of the turn | Electrons | Positrons |
|---|---:|---:|
| Soft | 1.000 | 0.000 |
| Rounder | 1.030 | 0.030 |
| With hard edges | 1.075 | 0.075 |

The charge is always one, because electrons less positrons give the number of turns. But only a soft turn makes nothing else. (Its steepness follows Lorentz's curve, 2w/(x² + w²).) The same is true for two and three whole turns. A part of a turn always brings pairs along. Leonid Levitov and others [worked that out in 2006](https://doi.org/10.1103/PhysRevLett.97.116403) for electrons in wires.

**It has been done.** In a very cold chip the electrons are a full sea too. Short pulses turn it by as much as you like. A team near Paris [did it in 2013](https://doi.org/10.1038/nature12713), and in 2019 a team in Lyon and Paris [took the result apart](https://doi.org/10.1038/s41467-019-11369-5). In their chip a strong magnet makes all electrons run one way along the edge, as in our row.

| | Read | Our sum |
|---|---:|---:|
| One turn: first electron | 0.83 ± 0.01 | 0.85 |
| One turn: second electron | 0.18 ± 0.01 | 0.17 |
| One turn: hole | 0.03 ± 0.01 | 0.03 |
| Two turns: first electron | 1 | 1.00 |
| Two turns: second electron | 0.69 ± 0.02 | 0.83 |
| Two turns: third electron | 0.24 ± 0.02 | 0.17 |
| Swing to and fro: electron | 0.26 | 0.22 |
| Swing to and fro: hole | 0.25 | 0.22 |

A hole is a wave that is missing from the sea. It takes the place of the positron here. The chip was at 0.05 kelvin, not at zero, and so a second electron shows up now and then. Without that warmth our sum gives 1 and 0.

One turn fits. A swing gives as many holes as electrons, as it should, though a little more of both than we get. After two turns the second electron was found less often than in our sum. The team's own sum gives 0.79, which is too much as well. We don't know why.

## Why can't two electrons share a place?

In [Whole charges](whole.md) we took it as given that each place in the sea holds one wave and no more. "Why is that? We don't know", we wrote. On this row we can say more.

Turning the sticks costs energy, and it goes with the square of how steeply they turn. Two whole turns in the same stretch are twice as steep, so they cost four times as much as one, not twice. So it takes extra energy to put two electrons in the same stretch. On this row that doesn't drive them apart, though. Both run at light speed, so they stay as far apart as they were.

| Between the two turns, in widths | Cost, next to two far apart: from the sticks | Counted in the sea |
|---:|---:|---:|
| 0 | 2.00 | 2.00 |
| 0.5 | 1.80 | 1.80 |
| 1 | 1.50 | 1.50 |
| 2.5 | 1.14 | 1.14 |
| 6 | 1.03 | 1.03 |

The last column knows nothing of sticks. It counts how far the waves of the sea have to go up, one to each place. Both give the same. **So "one wave in each place" and "a steeper turn costs more" are one and the same rule.** Physicists have used this for metal wires since the 1960s.

Even with both turns in one place, the two electrons are never found together.

**That was read as well.** Send two such electrons at a gate that lets half of them through, one from each side. If they came through by chance, both would leave on the same side half of the time, and the current would crackle. When they came at the same moment, [the crackle was gone](https://arxiv.org/abs/1610.04354). They always left on different sides.

Fleming guessed something like it. His bubbles in the aether push each other away, and he wrote that this is "possibly similar to the force responsible for the Pauli Exclusion Principle".

## What is the smallest flash?

Light comes in smallest portions. On our row the smallest portion of k steps lifts one wave of the sea by k steps. That leaves one electron above and one gap below. The wave can come from any of the k highest places, each as likely, so the pair can share the energy in every way. All of these at once make up one flash.

So the smallest flash is **exactly one pair**. Both halves run at light speed in the same direction, so they never part. In 77 of 100 cases they are less than half a wavelength from each other.

De Broglie had this idea in the 1930s, and Pascual Jordan showed in 1935 that it works out exactly on a line.

## How much light is there in an electron?

We can also ask it the other way round, as Williamson does. Take the sticks of an electron and subtract a turn that goes evenly along the whole row. What is left are ripples, and those are light. We counted them in the sea too, and got the same to ten digits.

| The row is longer than the electron by | Part of its energy that is light |
|---:|---:|
| 2 × | 8% |
| 10 × | 70% |
| 100 × | 97% |
| 1,000 × | 99.7% |

An electron that fills the whole row evenly has no light in it, only the bare turn. To draw it together you must add ripples, and in a small electron they have nearly all of the energy.

**So Williamson has a point: a small electron on our row is nearly all light.** But light alone never makes one. It needs a whole turn as well, and no amount of swinging to and fro adds up to that. Light can only make two whole turns at a time, one each way.

That fits what is seen. Where two flashes of light meet and turn into matter, an electron and a positron come out together. In 2021 a team in Brookhaven [picked out 6,085 such pairs](https://doi.org/10.1103/PhysRevLett.127.052302), with nothing else beside them.

## How sure are we of the numbers?

- Everything on the row is exact, apart from rounding. The lab in the browser is a second program, and both agree.
- The sum for the chip takes the length of the pulses, how often they come and how cold it was from the paper. There is nothing to adjust.
- We took two pulses to be as long as one. The paper doesn't say so outright.

## What is wrong with it?

- **Nothing has weight.** So our electron runs as fast as light and can't rest. If [the pairs hold each other tipped](weight.md), it can. In [Whole charges](whole.md) a whole turn with weight stays where it is and has a size of its own. We haven't counted the light in that one.
- **It is only a row.** In full space light can swing in two ways, up and down or left and right. A pair on a line can't do that. It was over this that de Broglie's idea came to grief.
- **What keeps a pair together?** In full space an electron and a positron can fly apart at an angle. Then they are no longer light. Fleming says that the pairs in a photon vanish and are made anew all the time. We haven't tried that.
- **Nothing turns into anything else.** On our row flashes and electrons run through each other and stay what they are. So it shows that both are the same stuff, but not how one becomes the other.
- **The dial of the pairs isn't Fleming's.** He says that pairs turn, but not that they carry a dial like this one. That is our own idea, and it is the same dial as in "Whole charges".

## What next?

What holds the pairs in a flash together in full space? And does that also give it its two ways to swing?
