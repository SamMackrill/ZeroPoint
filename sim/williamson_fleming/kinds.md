# Do two kinds of pairs push further than one?

Fleming takes gravity to be a push from the jitter of the pairs that fill space. Pushes like that fade far too fast with distance, and he knows it. So he looks to pairs of two kinds, and says that the push between them reaches as gravity does.
We worked out both forces between every two ends. Each push comes with a pull that is just as strong. Nothing is left to reach far, and in a whole sea of both kinds the push fades as fast as it does with one.

Run it with `python -m sim.williamson_fleming.kinds` (about 3 minutes). The lab's "Two kinds of pairs" tab shows it live (`kinds_world.js`).

## What Fleming says

In *The Zero-Point Universe*, every charged particle has two charges, an electric one and a matter one. Alike charges push and unlike ones pull, for both (ch. 11 and 15).

| | Electric | Matter |
|---|---|---|
| Electron | − | matter |
| Positron | + | antimatter |
| Proton | + | matter |
| Antiproton | − | antimatter |

A pair is electron-like or proton-like. So in one kind the matter end is negative, and in the other it is positive.
In chapter 17 he puts them side by side. Two of a kind can turn so that both charges cancel. One of each can't: if their electric ends pull, their matter ends push, and the other way round. "This leads to basic Coulomb repulsion, a 1/r² varying force, regardless of orientation" (p. 134). He says that this makes a pressure that fills space, that bodies disturb it, and that it "is the cause of gravity" (p. 135).

## Two pairs

Take an end of one pair and an end of the other. The electric force and the matter force between them go along the same line, and fade in the same way with distance. For one of each kind, one of the two always pushes and the other always pulls.
Fleming gives the two forces the same constants (p. 118 and 119), so they are as strong as each other. Then they cancel, for every two ends, however the pairs point and however far apart they are. **An electron-like pair and a proton-like pair don't feel each other at all.**

He counts the push and leaves out the pull. The push by itself does go down as 1/distance². But it is never by itself.

If the matter force is weaker than the electric one, part of the electric force is left. As each pair has as much plus as minus, that is a force between two dipoles. Far apart it goes down as 1/distance⁴. And if the pairs point at random, it pulls as often as it pushes, since turning one pair round turns a pull into a push. Two of a kind feel both forces, one on top of the other, and that too goes down as 1/distance⁴.

## A sea of both

Two pairs that are held still aren't jitter. So we also filled space with pairs, with the two kinds taking turns on an even grid. Each pair leans out and is pulled back as if by a spring, and

    energy = Σ ½|x|² + ½|∂x/∂t|² + ease·Σ (1 + matter·s·s') x·T·x'

- x is how far a pair leans, and T is how two dipoles act on each other.
- s is +1 for one kind and −1 for the other. A pair's matter dipole points the same way as its electric one, or the other way.
- `ease` is how easily a pair leans (0.08), and `matter` is how strong the matter force is next to the electric one.
- The pairs have the least jitter they can have: half a quantum in each way to swing.

Two round bodies each take the place of 32 pairs, as many of one kind as of the other. We worked out the energy of the whole sea with a sum over every way that it can swing, and how that energy changes with how far apart the bodies are. Lengths are in gaps between pairs, and energies in quanta of one pair's own swing. This is how much it takes to pull the bodies right apart:

| Apart | No matter force | Half as strong | As strong as the electric one | Its power of 1/distance, from here to one gap on |
|---:|---:|---:|---:|---:|
| 4 | 2.57 × 10⁻² | 1.70 × 10⁻² | 2.12 × 10⁻² | 11.2 |
| 6 | 2.37 × 10⁻⁴ | 2.27 × 10⁻⁴ | 3.11 × 10⁻⁴ | 7.6 |
| 8 | 2.25 × 10⁻⁵ | 2.57 × 10⁻⁵ | 3.74 × 10⁻⁵ | 6.7 |
| 10 | 4.70 × 10⁻⁶ | 5.68 × 10⁻⁶ | 8.48 × 10⁻⁶ | 6.4 |
| 12 | 1.41 × 10⁻⁶ | 1.76 × 10⁻⁶ | 2.66 × 10⁻⁶ | 6.2 |
| 15 | 3.46 × 10⁻⁷ | 4.39 × 10⁻⁷ | 6.70 × 10⁻⁷ | 6.0 |

The jitter does push the bodies together. But once they are well apart the energy goes down as 1/distance⁶, and so the force as 1/distance⁷. Gravity's energy goes down as 1/distance, and its force as 1/distance². From 8 to 16 gaps apart gravity's would halve. This one gets smaller by

| Matter force, next to the electric one | From 8 to 16 gaps apart |
|---:|---:|
| 0% | 97 times |
| 25% | 91 times |
| 50% | 86 times |
| 75% | 84 times |
| 100% | 82 times |

(1/distance⁶ would give 64.) So the matter force makes this energy up to 1.9 times as big at these distances, but doesn't change how it fades.
With both forces as strong as each other, each kind only feels its own kind. Then this is two seas in one place that take no notice of each other.

## Why it fades so fast

The jitter has to go there and back. A pair near one body leans, and that makes a pair near the other body lean a little, by 1/distance³. Its answer has to come back, and that is another 1/distance³. The two together make 1/distance⁶. Matter charge gives the jitter another way to go, but it is just as long.

## What does reach as far as gravity?

- **A charge that isn't cancelled.** Its force is steady and needs no answer. Pairs have as much of every charge as of its opposite. Fleming does use this for his matter force between bodies, but that one pushes things apart.
- **A shadow in a steady push.** A body twice as far away covers a quarter as much of the sky. If it cuts off a push that comes from there, the push drops as gravity does. Fleming describes something like this (p. 135 and 138 to 141): pressure is handed on from pair to pair along straight lines, and bodies stand in the way. Our sum tests where he says the pressure comes from. It doesn't test how a shadow might cross space. In [Fatio's push](shadow.md) we tried shadows in light. They last only if the bodies keep the light, and that heats them.
- **Light that is slowed.** In [Slow light and gravity](fall.md) we put in that it is slowed as 1/distance, and trapped light then falls as it should. [Speed of gravity](passing.md) shows how slowness could spread like that, if each new pair takes it over from its neighbours. How slow pairs would slow the light, neither study says. We put that in.

## Does it depend on our choices?

- **How easily pairs lean.** From 8 to 16 gaps apart the energy goes down 85 times with an ease of 0.02 and 76 times with an ease of 0.15.
- **The size of the box.** Ours is 64 pairs each way and goes on over and over. With 48 each way the numbers up to 9 gaps apart differ by no more than about 0.4%.
- **Kinds taking turns.** We also put the two kinds down at random, in smaller boxes, and took out single pairs. With both forces as strong, it took no energy at all to pull one of each kind apart, and 1.44 × 10⁻³ and 1.34 × 10⁻³, in two tries, for two of a kind at two gaps.

## What this doesn't show

- **Pairs of every size.** Fleming's zeptons come in all sizes, and ours in one. The push and the pull between one of each kind cancel for any size. But we haven't worked out the jitter of a sea with every size in it.
- **Forces that take time.** Ours act at once. For two atoms, [Casimir and Polder](https://doi.org/10.1103/PhysRev.73.360) found in 1948 that when light takes its time to cross, the energy fades even faster, as 1/distance⁷. Fleming builds on that paper.
- **Pairs that come and go.** Ours last. If a new pair starts out as its neighbours make it, [that changes little](README.md). As long as each has no charge left over, we see no way for it to reach further, but we haven't tried it.
- **That gravity isn't a push.** Only that this push, from one kind of pair on the other, can't be it.
