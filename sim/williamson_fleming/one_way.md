# Does a bare charge set the pairs round it turning one way?

Fleming's electron is a small charge with nothing turning inside it. Its spin belongs to the pairs round it. They form pointing at random,
swing towards the charge, vanish and are replaced. Two neighbours turning opposite ways bring like charges closer, which costs energy, so "quantum dipoles
undergoing polarization in a spherical field must preferentially rotate in one direction" (*Particle Spin*, p. 3; also *Electron Properties*, p. 3).

`one_way.py` lets pairs try this. They don't agree on a direction, and a shared turning that is already there fades.

## The model

| From Fleming, in words | Formula used here (this lab's) |
|---|---|
| Pairs are "continually being produced in somewhat random orientations and then they annihilate and get replaced" (*Electron Properties*, p. 3) | Each pair lasts a set time, or that time on average. The next one starts at a random angle, at rest |
| A charge polarizes them | A turning force −sin a, where a is the angle from the charge's direction |
| The van der Waals torque resists turning, and neighbours find it easier to turn the same way | A drag g (W − da/dt), where W is how fast the neighbours turn |
| Like charges "naturally repel" | The electric force between two charges on each pair and those on its neighbours |

All pairs turn in one plane through the charge. Forces are compared with the charge's own pull, and a pair's inertia is 1, so one full swing about the
charge's direction takes 2π units of time.

## Neighbours can't keep each other going

Let every pair be dragged by neighbours that turn at W. For the turning to feed itself, a pair must on average turn at least as fast as W. It never does:

| Drag ÷ pull | Pairs last 0.5 | 1 | 2 | 3 | 5 | 10 |
|---|---:|---:|---:|---:|---:|---:|
| 0.1 | 2.5% | 4.8% | 8.5% | 9.7% | 8.3% | 1.2% |
| 1 | 21% | 37% | 54% | 56% | 42% | 20% |
| 5 | 63% | 80% | 89% | 91% | 89% | 75% |
| 20 | 90% | 95% | 97% | 98% | 98% | 98% |

The table gives the average turning over a pair's life as a share of W, for slow turning. Fast turning gets closer to 100%, but not there either. When the drag swamps the inertia there is an exact answer: the share is
tanh(x)/x with x = pull × life / (2 × drag). That is always below 1. Stronger drag gets closer to 100% but never reaches it.

**What if a new pair forms already turning like its neighbours?** Fleming writes that spinning zeptons "induce replacement zeptons to spin" (*The Zero-Point Universe*, ch. 6).
Suppose a new pair points at random but starts at its neighbours' rate:

| Drag ÷ pull | Pairs last 0.5 | 1 | 2 | 3 | 5 | 10 |
|---|---:|---:|---:|---:|---:|---:|
| 0.1 | 99.9% | 99.2% | 89.4% | 65.3% | 24.3% | 11.7% |
| 1 | 99.96% | 99.4% | 94.2% | 82.0% | 53.7% | 26.2% |
| 5 | 99.98% | 99.8% | 99.1% | 97.7% | 93.3% | 77.3% |
| 20 | 99.996% | 99.98% | 99.92% | 99.8% | 99.5% | 98.0% |

If pairs live briefly, a turning that is already there now lasts a long time. But it still never grows, so it can't start from nothing.

In both tables every pair feels the average of all the others. That should be the easiest case for agreeing, since no pair has only a few neighbours to follow.

## Like charges don't pick a side

Swap the two ends of a pair and every electric force on it reverses. So the force at angle a + π is the opposite of the force at a, whatever the neighbours are doing.
New pairs point at random. When drag swamps the inertia, this means they turn by nothing on average, in any steady field:

- Let φ take a pair's starting angle to its final one. The swap turns φ into its own inverse.
- So the average turn under φ equals the average turn under its inverse.
- But for a smooth one-to-one map of a circle, those two averages are equal and opposite. So both are zero.

The runs agree. If the neighbours push hard enough, all the pairs lean to one side by themselves, head to tail round the ring. In 15 cases with pairs 0.1 to 0.8 spacings long
the net turning was zero to rounding, apart from one that hadn't quite settled (6 parts in 10⁸). With inertia the proof doesn't hold, so we also ran a ring:

## What is left is chance

A ring of pairs, each with inertia, feels only its two neighbours. Net turning is the average over the ring, and each figure is its typical size over time. Pairs last 2 units on average and are half a spacing long.

| Drag | Push of like charges | 64 pairs | 256 | 1,024 | 4,096 |
|---:|---:|---:|---:|---:|---:|
| 0 | 0 | 0.100 | 0.049 | 0.024 | 0.012 |
| 1 | 0 | 0.090 | 0.044 | 0.021 | 0.011 |
| 5 | 0 | 0.094 | 0.046 | 0.023 | 0.011 |
| 1 | 3 | 0.136 | 0.068 | 0.034 | 0.016 |

Four times the pairs, half the net turning. That is what chance gives. A preferred direction would leave a figure that stops falling.

## What if a new pair carries on?

In the same chapter a new zepton takes the old one's place "conserving angular momentum by continuing the rotation". So here a new pair copies the one it replaces, not its neighbours. We started 65,536 pairs all turning one way, with
drag 1 and lives of 0.3:

| A new pair | Net turning after 10 | 50 | 100 |
|---|---:|---:|---:|
| Points at random, at rest | 0% | 0% | 0% |
| Points at random, keeps the old one's turning | 88% | 50% | 26% |
| Carries on just as the old one was | swings either way, by up to 55% | | |

- With a random direction, the charge pulls each new pair a different way, and the shared turning fades.
- If it carries on exactly, the pairs act as permanent ones. They swing about the charge's direction, first one way and then the other.

## So

In this model turning can be handed on, and it lasts longest if pairs live briefly. But a charge doesn't start it. It would have to come from somewhere else, such as the event that made
the electron. The light held round a charge in the [pairs-only study](full_aether.md) does turn one way, but we put it there.

## Limits

- The forces are this lab's reading of Fleming's words. A torque that favours the *same* direction more strongly than it resists a *different* rate isn't tried.
- The pairs sit in a flat ring, or feel the average of all the others. A full sphere isn't run.
- Every pair is alike, and pairs don't make a magnetic field here.
- Fleming needs each pair to turn only "a fraction of a degree". The first table covers that: short lives with a strong drag come close to 100%, but stay below it.

## Reproduce

```sh
python -m sim.williamson_fleming.one_way
python -m sim.williamson_fleming.vortex_lab --ball-only
python -m unittest sim.williamson_fleming.tests.test_one_way
```
