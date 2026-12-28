# Can a charge in real space be nothing but the way that the pairs point?

Fleming's pairs point at a charge: minus end first at a plus, and plus end first at a minus. Here we turn that round. We put in no charge. A charge *is* a place that all the pairs round it point away from or towards.

**In real space that works, but only if there is a wheel between each two neighbouring pairs, much as James Clerk Maxwell drew them in 1861. Then the field of a charge goes down as 1 over the square of the distance. A plus and a minus pull each other, and two alike push, about as charges should. A charge that moves turns the wheels round its way as its magnetic field says. Where two strong beams of light cross, new charges come up. Without the wheels, a plus and a minus rush together from any distance. But an electron made like this would be far too big, and it would give off waves that nobody has seen.**

Run it with `python -m sim.williamson_fleming.hedgehog`. It takes about three minutes. The lab's "Charge in real space" tab works live by the same rule, with its own solver (`hedgehog_world.js`).

## What we assume

Pairs stay in their places and only turn. At each place on a grid we keep an average over many pairs. Its direction is the way that they point, and its length says how well they agree. Between each two neighbours is a wheel. It stands for a turn in space, and it turns one pair's way of pointing into what the other sees. The energy is in five parts:

- in pairs whose way of pointing changes;
- in neighbours that don't agree, *after* the wheel between them has done its work;
- in pairs at one place that don't agree with each other;
- in wheels that turn;
- in small squares of the grid, if the turns of the four wheels round one don't cancel.

Everything else follows from that. What is left over when you go round a square, about the way that the pairs there point, is the electric field through it. How fast a wheel turns about that way is the magnetic field along it.

Go all over a ball round a charge, and the pairs on it point every way there is, just once. So charges come in whole numbers, and one can go only together with one of the other sign. In the middle the pairs can't agree. How wide that middle is, is one number that we put in, and it is our unit of length. Light goes one unit of length in each unit of time.

With wheels in between, only the difference between neighbours counts. Turn any one pair, and its wheels to match, and nothing has changed. So how we draw a pair is partly up to us. We draw it along the electric field, as Fleming does.

At the edges the wheels feel what they would in open space, given where the charges are and how fast they go.

## Why there have to be wheels

If each pair just wants to point as its neighbours do, then a plus and a minus pull each other just as hard at any distance. (Double the distance from a charge, and the pairs differ half as much from their neighbours, but there are four times as many of them. So each shell round the charge costs the same.) This is how long the two take to meet if we let them go:

| How far apart at first | With wheels they meet after | Without wheels |
|---:|---:|---:|
| 6 | 7.0 | 1.4 |
| 8 | 18.9 | 2.1 |
| 10 | 24.5 | 2.8 |
| 12 | 38.5 | 4.2 |

Without wheels, the pairs flip over all along the way between the two. So the charges seem to go faster than light, though nothing really does. Each pair only turns where it is.

## The field of a charge

This is the electric field along a line from a charge at rest, through squares of the grid. The last column is what a point charge would give.

| Distance | Electric field | 1/distance² |
|---:|---:|---:|
| 0.75 | 0.519 | 1.604 |
| 1.75 | 0.269 | 0.320 |
| 2.75 | 0.130 | 0.131 |
| 3.75 | 0.072 | 0.071 |
| 4.75 | 0.045 | 0.044 |
| 5.75 | 0.030 | 0.030 |
| 6.75 | 0.022 | 0.022 |
| 7.75 | 0.017 | 0.017 |

From about two and a half units outwards it is as it should be. (The last column is the average of 1/distance² over a square, so it isn't quite that near the charge.) Further in, the field is weaker, because the charge isn't a point.

## What a charge weighs

We measure energy in units of what it takes to bring two alike from far away to one unit apart. A charge by itself then has an energy of 1.227, and on finer grids 1.233 and 1.235. Others have worked this out before us and got 1.238 for pairs that want to agree as much as ours do.

## Pull and push

We held two charges apart, let the rest settle, and worked out the energy. This is how much more it takes when they are further apart. A minus sign means that energy comes out.

| Moved apart from … to | Plus and minus | As charges should | Two alike | As charges should |
|---:|---:|---:|---:|---:|
| 6 to 8 | 0.068 | 0.066 | −0.037 | −0.040 |
| 8 to 10 | 0.029 | 0.026 | −0.024 | −0.024 |
| 10 to 12 | 0.018 | 0.017 | −0.016 | −0.016 |

That is within 11%. We took the energy at rest, and didn't measure the pull itself.

## Charges that nobody pushes, and one that is pushed

We led a charge up to a speed and let go. This is how fast it went after that, over four stretches of 7 units of time, next to light:

| Led up to | First | Second | Third | Fourth |
|---:|---:|---:|---:|---:|
| 20% | 21% | 21% | 21% | 21% |
| 40% | 40% | 37% | 37% | 40% |
| 60% | 50% | 54% | 52% | 52% |

It goes on by itself, though not quite evenly. When we let go, it is still ringing. Then far-off plates pushed a charge that started at rest:

| Grid | after 2 | 5 | 9 | 12 | 16 | 23 | 30 | 37 | 44 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Usual | 17% | 42% | 59% | 69% | 76% | 86% | 85% | 87% | 87% |
| Finer | 18% | 52% | 56% | 72% | 80% | 90% | 89% | 93% | 90% |

It gains less and less, and levels off at 87%. On the finer grid it gets up to 93%. So part of what holds it back near light speed is our grid.

## Magnetism

We put square rings of wheels round the way of a charge, and led it through at 30% of light speed, from 10 units before to 10 after. We added up how far all the wheels of a ring turned about the way that their pairs point. If the charge came from very far off and went very far away, that should make two whole turns, whatever the size of the ring.

| Half the width of the ring | Plus: turns | The magnetic field says | Minus: turns | The magnetic field says |
|---:|---:|---:|---:|---:|
| 1.5 | 1.49 | 1.93 | −1.49 | −1.93 |
| 3 | 1.89 | 1.91 | −1.89 | −1.91 |
| 6 | 1.70 | 1.70 | −1.70 | −1.70 |

The two bigger rings agree to within 1%. The smallest runs through the charge's own middle, where the field is weaker. A minus turns the wheels the other way. So how fast they turn says how much charge goes through the ring in each unit of time, as a compass near a wire does. In [Is magnetism spinning pairs?](current.md) we had to put in Maxwell's equations to get this. Here they come out of the rule, well away from the middle of a charge.

## Plus and minus meet

We let a plus and a minus go, 7 units apart. They meet after 17.5, and no charge is left. Nothing can get out in this run, and the energy after is within 1% of what it was before. But only 25% of it is light. The rest is in wheels that turn in other ways, and in pairs that agree more or less. A real electron and positron that meet at rest go wholly into light.

## Light against light

We shot one beam of light through the pairs, or two against each other. In light the wheels turn about the very way that the pairs point, so the pairs don't feel it. But a little shaking upsets that, if the field is strong enough. So we shook the wheels a little at random before we began. How strong the light is means its electric field, on a scale on which the field one unit from a charge would be 0.25.

| How strong | One beam: charges | Two beams: most at once | Left at the end |
|---:|---:|---:|---:|
| 0.2 | 0 | 0 plus and 0 minus | 0 |
| 0.3 | 0 | 0 plus and 0 minus | 0 |
| 0.35 | 0 | 1 plus and 1 minus | 0 |
| 0.4 | 0 | 4 plus and 5 minus | 1 |
| 0.5 | 0 | 11 plus and 10 minus | 0 |
| 0.6 | 0 | 37 plus and 37 minus | 1 |

Two beams make charges once they are stronger than about 0.3. (We looked every 0.7 units of time, and didn't count at the edges. So a plus and a minus may not both be in the count, and one that is out there may be missed.) Nearly all of them soon meet again and go. How many there are depends on the beams. These have a strength of 0.5:

| Two beams | Most at once |
|---|---:|
| as in the table above | 11 plus and 10 minus |
| shaken another way at first | 14 plus and 14 minus |
| shaken a tenth as much | 11 plus and 11 minus |
| shorter waves (9 instead of 12.5) | 15 plus and 15 minus |
| shorter pulses (4.5 instead of 7) | 7 plus and 6 minus |
| narrower beams (3.5 instead of 6) | 0 plus and 0 minus |

Tanmay Vachaspati [found much the same](https://arxiv.org/abs/1607.07460) in 2016. He also got charges that stayed apart, from circularly polarised waves. We haven't tried those.

## Where it falls short

- **It is far too big.** If all the energy of an electron came from this, its middle would be about 3.5 fm wide, wider than a proton. But electrons that hit each other show no size at all, [down to about a ten-thousandth of that](https://arxiv.org/abs/hep-ph/0002172). A smaller middle would make it far too heavy.
- **It makes waves that nobody has seen**, when a plus and a minus meet.
- **Plus and minus are mirror images.** So there is no proton that is heavier than an electron.
- **We haven't looked for the electron's spin.** [Two whole turns](belt.md) shows one thing that it would need.
- **The wheels aren't Fleming's.** He took his spinning pairs from Maxwell, but not the wheels between them. What they could be in his aether, we don't know.
- **Nothing here jitters.** These are smooth sums, without the random light of the vacuum. By the rules of quantum mechanics, a charge as weak as the electron's would go with wheels that jitter wildly. Then our smooth sums could be far off.

## Whose idea is it?

In 1974 Gerard 't Hooft ("Magnetic monopoles in unified gauge theories") and Alexander Polyakov ("Particle spectrum in quantum field theory") each found that a place which everything round it points away from can hold together. Polyakov called it a hedgehog. They meant it for a magnetic charge, which nobody has ever seen. We read it the other way round: what they call the magnetic field is our electric one, and their electric field is our magnetic one. For Maxwell's equations that makes no difference. In 1977 [Claus Montonen and David Olive](https://cds.cern.ch/record/422232/files/CM-P00061677.pdf) guessed that in some theories the two ways of reading it are both right. None of them had Fleming's pairs in mind. To take those for what points is our own idea.
