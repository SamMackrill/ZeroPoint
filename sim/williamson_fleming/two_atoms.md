# Do two atoms pull on each other?

An atom has as much plus as minus, so two of them should take no notice of each other. Yet real ones pull. Without that, argon would never turn liquid. Fleming builds his account of every force on pulls like this one.
Here we put two of the electrons from [Why doesn't an electron fall into its nucleus?](atom.md) side by side, each held to a nucleus of its own. If the same random light goes past both, they pull on each other, as hard as quantum mechanics says.
If each has light of its own, they push each other away.

This is ordinary 3D space. Lengths are in λ₀ and times in T₀, so light speed is 1. Run it with `python -m sim.williamson_fleming.two_atoms`. The lab's "Two atoms" tab works it out live, with its own solver (`two_atoms_world.js`).

## What Fleming says, and what is ours

Fleming calls the Casimir effect "the model force", because he thinks every other force works the same way (*The Zero-Point Universe*, ch. 3). The vacuum is full of short-lived dipoles that press on matter from all sides. Between two bodies there is no room for the longest of them, so the push from outside wins.
He starts from van der Waals' forces between atoms, and he opens the chapter with Hendrik Casimir and Dirk Polder's words about how such a force changes with distance. In later papers he leans on the torque that goes with it, the van der Waals torque, and says there is little research on it.

We haven't shown his pressure. We start one step earlier: do two neutral atoms among pairs pull on each other at all, once random light goes past them?

From the earlier studies we keep the pairs, which line up only a little, and the electron. It has no mass. It jumps every 0.1 T₀, the way the pairs pull it, just far enough that the energy stays the same. The rest is ours too:

- **The random light.** Waves come from every side, with half a quantum in each on average, as in Max Planck's zero-point energy. We put that in by hand.
- **The springs.** A nucleus has as much charge as its electron, and a spring keeps the two together. We choose how stiff it is. The nuclei stay where they are.
- **Weak light.** The electrons move far less than the gap between the atoms. The pull then goes up in proportion to the quantum, so we give it in units of the quantum times light speed over λ₀².

One electron feels the other only through the pairs, and only once they have passed its jumps on (`cross` in `two_atoms.py`). We put in no force between the atoms.

## In the same light, they pull

Random light sets both electrons swaying. For waves much longer than the gap it is nearly the same at both atoms, so they sway partly in step, and each sway reaches the other atom as well. At 0.8 λ₀ the electrons lean the same way along the line between them, with a correlation of 0.26, and opposite ways across it (−0.16). Both of those pull the atoms together.

For each distance we followed at least 2,560 pairs of atoms for 819 T₀. The third column is what our electrons should come to on average, jumps and all, added up wave by wave (`jumping`).

| Gap, λ₀ | Quantum mechanics | What our jumps should give | The pull we counted |
|---:|---:|---:|---:|
| 0.8 | 0.808 | 0.794 | 0.797 ± 0.004 |
| 0.9 | 0.312 | 0.307 | 0.307 ± 0.003 |
| 1 | 0.139 | 0.137 | 0.134 ± 0.002 |
| 1.2 | 0.0351 | 0.0346 | 0.0321 ± 0.0012 |
| 1.5 | 0.0066 | 0.0065 | 0.0068 ± 0.0005 |
| 2 | 0.00076 | 0.00076 | 0.00070 ± 0.00016 |

So the pull is there, and it is as strong as quantum mechanics says. Up to 1.2 λ₀ the runs pin it down to within 4%. Because the electrons jump only every 0.1 T₀, they should pull 1 to 2% less than quantum mechanics says, and the runs fit that better. With more jumps the difference goes away.

It had to come out this way. In 1973 [Timothy Boyer](https://doi.org/10.1103/PhysRevA.7.1832) showed that half a quantum of random light in each wave gives this pull between ordinary electrons on springs. What is new is only that ours are massless and jump.

## How it falls off with distance

Fritz London worked out in 1930 why atoms pull on each other, leaving out the time that light takes. In his law the pull falls with the seventh power of the distance. In 1948 Casimir and Polder put that time in. Far apart, the pull then falls with the eighth power.
Fleming quotes them: the correction "is equal to unity for R small compared with the wave-lengths corresponding to the atomic frequencies, and is proportional to R⁻¹ for distances large compared with these wave-lengths".

Our atoms show the same change. This is the pull over what London's law gives:

| Gap, λ₀ | Pull over London's law |
|---:|---:|
| 1 | 99% |
| 2 | 69% |
| 3 | 53% |
| 5 | 36% |
| 10 | 19% |

These come from quantum mechanics (`exact`). Our own runs reach only 2 λ₀, because further out the pull is lost among the jolts. Closer than 1 λ₀ the pull is stronger than London's law, 1.2 times as strong at 0.8 λ₀, because each sway makes the other bigger.

## In light of their own, they push

Suppose each atom had random light of its own, which went past nothing else. That can't be set up with real atoms, but here we can try it (a jump every 0.05 T₀):

| Gap, λ₀ | What our jumps should give | The push we counted |
|---:|---:|---:|
| 0.8 | 2.383 | 2.398 ± 0.019 |
| 1 | 2.358 | 2.346 ± 0.007 |
| 1.5 | 0.862 | 0.865 ± 0.002 |
| 2 | 0.4502 | 0.4497 ± 0.0015 |
| 3 | 0.2092 | 0.2091 ± 0.0010 |

They push each other away, at 0.8 λ₀ about 3 times as hard as they pulled before. Each electron is jolted by its own light and gives light off, and that shines on the other. Beyond about 2 λ₀ the push falls nearly with the square of the distance, as the light of a lamp does.

There is an exception. Held more loosely (stiffness 0.4) and only 0.8 λ₀ apart, they pull even in light of their own, by 0.96 ± 0.02 (the sum gives 1.01). When two electrons that close sway opposite ways they shed hardly any light, so that sway builds up (their correlation across the line is −0.86). Across the line it pulls, and here it beats the push. By the same sum they push again from about 0.85 λ₀ on.

When the same light goes past both, each atom also takes light out of what goes on to the other, as much as it gives off. The two nearly cancel, and the pull is what is left.

## Random light can twist, too

Now each electron can only slide along a rod. The first rod points at the second atom, and we turn the second rod to different angles, 0.8 λ₀ away. Random light then twists the second rod towards the line between the atoms:

| Angle | Twist, quantum mechanics | Twist we counted | The pull we counted |
|---:|---:|---:|---:|
| 0° | 0.0000 | 0.0003 ± 0.0004 | 0.489 ± 0.003 |
| 22.5° | 0.0416 | 0.0413 ± 0.0005 | 0.398 ± 0.003 |
| 45° | 0.0535 | 0.0526 ± 0.0007 | 0.2110 ± 0.0019 |
| 67.5° | 0.0348 | 0.0336 ± 0.0007 | 0.0561 ± 0.0009 |
| 90° | 0.0000 | −0.0007 ± 0.0007 | 0 |

In the lab you can let the second rod go. It turns until it points at the first atom, though random light jogs it on the way. We make it turn slowly, as if in thick syrup, and how slowly is our choice.

This is a twist between two atoms. Fleming's van der Waals torque acts among the aether's own pairs. We haven't worked that out from random light.

## Does it depend on our choices?

| Runs | Quantum mechanics | What our jumps should give | The pull we counted |
|---|---:|---:|---:|
| 0.8 λ₀, a jump every 0.05 T₀ | 0.808 | 0.804 | 0.803 ± 0.004 |
| 0.8 λ₀, a jump every 0.02 T₀ | 0.808 | 0.807 | 0.805 ± 0.004 |
| 0.8 λ₀, held more loosely (stiffness 0.4) | 1.601 | 1.574 | 1.584 ± 0.009 |
| 0.8 λ₀, held about twice as tightly (1) | 0.271 | 0.267 | 0.270 ± 0.002 |
| 0.8 λ₀, held as tightly as its nucleus could (4.33) | 0.0226 | 0.0222 | 0.0234 ± 0.0007 |
| 0.8 λ₀, blurs 0.1 λ₀ wide | 0.714 | 0.699 | 0.694 ± 0.005 |
| 1 λ₀, blurs 0.15 λ₀ wide | 0.161 | 0.159 | 0.159 ± 0.002 |

The stiffness of the spring matters a great deal, as it should: a loosely held electron sways further. The match holds for each.

## How sure is it?

- **Against the sums.** Every run in the tables of pulls and pushes is within 2.5 standard errors of what our jumps should give.
- **Blurs, not points.** At first we took the light between the atoms to be that of two blurs, but the settled field that of two points. The difference is tiny here. But the energy was then not quite kept, and in very long runs the electrons began to jump to and fro, wilder and wilder. Now both are the blurs', and the browser's atoms were steady for 100,000 T₀. We still leave out how two blurs push on each other directly where they overlap. That would change the pull by 0.04% at 0.8 λ₀, but by a fifth if the blurs were 0.15 λ₀ wide, so we tried those only at 1 λ₀.
- **What we take off.** The random light also pushes each atom about by itself. That comes to nothing on average, but it hides the pull. So each run follows every atom by itself as well, in the same light, and takes that off. With nothing taken off, the pull at 0.8 λ₀ is 0.80 ± 0.01, against 0.797 ± 0.004.
- **Two solvers.** The one in the browser is written separately and makes its random light in another way. At 0.8 and 1 λ₀, with light of their own, and with rods at 45°, it agrees with the sums too, within a few per cent (`tests/two-atoms-world.test.ts`).

## What this doesn't show

It doesn't say where the random light comes from. It doesn't show that all forces work this way, as Fleming thinks, or that anything presses the atoms together from outside. The springs stand in for real nuclei, which hold an electron less evenly.
And we haven't tried two bare electrons. Fleming argues that they, too, attract when they are very close.
