# Can a charge in real space be nothing but the way that the pairs point?

Fleming's pairs point at a charge: minus end first at a plus, and plus end first at a minus. Here we turn that round. We put in no separate charged particle. A charge *is* a place that all the pairs round it point away from or towards.

**In real space that works, but only if there is a wheel between each two neighbouring pairs, much as James Clerk Maxwell drew them in 1861. Then the field of a charge falls to a quarter when the distance doubles. A plus and a minus pull each other, and two alike push, about as charges should. A charge that moves turns the wheels round its way as its magnetic field says. Where two strong beams of light cross, new charges come up. Without the wheels, a plus and a minus pull almost as hard from far away as from near by, and rush together. But an electron made like this would be far too big, and it would give off waves that nobody has seen.**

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

With wheels in between, only the difference between neighbours counts. Turn any one pair, and its wheels to match, and nothing has changed. So how we draw a pair is partly up to us. We chose to draw it along the electric field, as Fleming does.

Our grid is a box, and something has to happen at its edges. There we tell the wheels what they would feel in open space, given where the charges are and how fast they go. For that we use the usual formulas for the field of a charge, and we use them again for the energy of the field outside the box. So it matters whether the pull comes from the rule or from the edges. To find out, we gave some runs far more room, and in one we shut the edges, so that they told the wheels nothing. A plus and a minus let go 8 units apart then met after 16.8 units of time. With open edges, in five boxes of different sizes, they took 16.1 to 18.9. So the pull doesn't come from the edges. But times like these are only good to about a tenth, since the grid holds the charges back a little here and pushes them on a little there. In a box more than one and a half times as wide, a charge had the same energy to within 0.1%.

## Why there have to be wheels

If each pair just wants to point as its neighbours do, then a plus and a minus far apart still pull each other almost as hard as near by. (Double the distance from a charge, and the pairs differ half as much from their neighbours, but there are four times as many of them. So each shell round the charge costs the same.) This is how long the two take to meet if we let them go:

| How far apart at first | With wheels they meet after | Without wheels |
|---:|---:|---:|
| 6 | 7.0 | 1.4 |
| 8 | 18.9 | 2.1 |
| 10 | 24.5 | 2.8 |
| 12 | 38.5 | 4.2 |

Without wheels, the pairs flip over all along the way between the two. So the pattern can vanish faster than light could go from one end to the other. Nothing really goes that fast. The pairs all along the way were out of balance from the start, and each only turns where it is.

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

From about two and a half units outwards it is as it should be, to within 1.5%. (The last column is the average of 1/distance² over a square, so it isn't quite that near the charge.) Further in, the field is weaker, because the charge isn't a point.

## What a charge weighs

We measure energy in units of what it takes to bring two alike from far away to one unit apart. A charge by itself then has an energy of 1.227, and on finer grids 1.233 and 1.235. Others have worked this out before us and got 1.238 for pairs that want to agree as much as ours do.

## Pull and push

We held two charges apart, let the rest settle, and worked out the energy. This is how much more it takes when they are further apart. A minus sign means that energy comes out.

| Moved apart from … to | Plus and minus | As charges should | Two alike | As charges should |
|---:|---:|---:|---:|---:|
| 6 to 8 | 0.068 | 0.066 | −0.036 | −0.040 |
| 8 to 10 | 0.028 | 0.026 | −0.024 | −0.024 |
| 10 to 12 | 0.018 | 0.017 | −0.016 | −0.016 |

The first column says how far apart we held them. A plus and a minus held 6 units apart pull a little closer, to 5.19, and two alike push to 6.09. The columns of what charges should do allow for that. The energies agree to within 10%. We took the energy at rest, and didn't measure the pull itself.

## Charges that nobody pushes, and one that is pushed

We led a charge up to a speed and let go. This is how fast it went after that, over five stretches of 7 units of time, next to light:

| Led up to | First | Second | Third | Fourth | Fifth |
|---:|---:|---:|---:|---:|---:|
| 20% | 16% | 21% | 21% | 21% | 21% |
| 40% | 35% | 40% | 37% | 37% | 40% |
| 60% | 48% | 50% | 54% | 52% | 52% |

Over the first stretch it is slower than the hand was. Then it goes on by itself, though not quite evenly. It may still be ringing, and the grid isn't smooth. In a much wider box, the one that we led up to 40% went on at 37% to 40%, just as here. Then far-off plates pushed a charge that started at rest:

| Grid | at time 2 | 5 | 10 | 15 | 20 | 25 | 30 | 35 | 40 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Usual | 18% | 40% | 63% | 74% | 84% | 85% | 86% | 87% | 86% |
| Finer | 24% | 45% | 66% | 81% | 86% | 89% | 89% | 90% | 90% |

It gains less and less, and levels off at 87%. On the finer grid it gets up to 93%. So part of what holds it back near light speed is our grid.

## Magnetism

We put square rings of wheels round the way of a charge, and led it through at 30% of light speed, from 10 units before to 10 after. We added up how far all the wheels of a ring turned about the way that their pairs point. By Maxwell's equations that counts two things: the charge that goes through the ring, and how much its electric field through the ring has changed. If the charge came from very far off and went very far away, that should make two whole turns, whatever the size of the ring.

| Half the width of the ring | Plus: turns | The field of a moving charge says | Minus: turns | The field of a moving charge says |
|---:|---:|---:|---:|---:|
| 1.5 | 1.66 | 1.98 | −1.66 | −1.98 |
| 3 | 1.89 | 1.91 | −1.89 | −1.91 |
| 6 | 1.68 | 1.69 | −1.68 | −1.69 |

The two bigger rings agree to within 2%. The smallest runs through the charge's own middle, where the field is weaker. A minus turns the wheels the other way. So a steady stream of charges would turn them steadily, one way for plus and the other way for minus, as a wire turns a compass. In [Is magnetism spinning pairs?](current.md) we had to put in Maxwell's equations to get this. Here we put in only the energy above, and well away from the middle of a charge the wheels near by do as Maxwell says. (What we tell the edges comes from Maxwell, though. See above.)

## Plus and minus meet

We let a plus and a minus go, 7 units apart. They meet after 17.5, and no charge is left. Nothing can get out in this run, and the energy after is within 1% of what it was before. But 7 units of time later, only 25% of it is in the part of the field that we take for light. The rest is in wheels that turn in other ways, and in pairs that agree more or less. A real electron and positron that meet at rest go wholly into light.

## Light against light

We shot one beam of light through the pairs, or two against each other. In light the wheels turn about the very way that the pairs point, so the pairs don't feel it. But a little shaking upsets that, if the field is strong enough. So we shook the wheels a little at random before we began. We took care that no magnetic field line has an end, either in the beams or in the shaking, since here nothing could make such an end. How strong the light is means its electric field, on a scale on which the field one unit from a charge would be 0.25.

| How strong | One beam: charges | Two beams: most at once | Left at the end |
|---:|---:|---:|---:|
| 0.2 | 0 | 0 plus and 0 minus | 0 |
| 0.3 | 0 | 0 plus and 0 minus | 0 |
| 0.35 | 0 | 1 plus and 1 minus | 0 |
| 0.4 | 0 | 2 plus and 2 minus | 0 |
| 0.5 | 0 | 10 plus and 10 minus | 0 |
| 0.6 | 0 | 26 plus and 26 minus | 3 |

In these runs we first saw charges at a strength of 0.35. (We looked every 0.7 units of time and counted each sign. So that one that only flickers up doesn't count, we took the smaller of the counts at two looks in a row. They needn't be the same charges both times. We didn't count at the edges. So a plus and a minus may not both be in the count, and one that is out there may be missed.) At the end, nearly all had gone from the region that we counted. How many there are depends on the beams. These have a strength of 0.5:

| Two beams | Most at once |
|---|---:|
| as in the table above | 10 plus and 10 minus |
| shaken another way at first | 9 plus and 10 minus |
| shaken a tenth as much | 4 plus and 4 minus |
| shorter waves (9 instead of 12.5) | 11 plus and 11 minus |
| shorter pulses (4.5 instead of 7) | 2 plus and 2 minus |
| narrower beams (3.5 instead of 6) | 0 plus and 0 minus |

Tanmay Vachaspati [found much the same](https://arxiv.org/abs/1607.07460) in 2016. He also got charges that stayed apart for the rest of his run, from circularly polarised waves. We haven't tried those.

## Where it falls short

- **It is far too big.** If all the energy of an electron came from this, its middle would be roughly 3.5 fm across, wider than a proton. But electrons that hit each other show no size at all, [down to about a ten-thousandth of that](https://arxiv.org/abs/hep-ph/0002172). A smaller middle would make it far too heavy.
- **It makes waves that nobody has seen**, when a plus and a minus meet.
- **Plus and minus are mirror images.** So there is no proton that is heavier than an electron.
- **We haven't looked for the electron's spin.** [Two whole turns](belt.md) shows one thing that it would need.
- **The wheels aren't Fleming's.** He took his spinning pairs from Maxwell, but not the wheels between them. What they could be in his aether, we don't know.
- **Nothing here jitters.** These are smooth sums, without the random light of the vacuum. By the rules of quantum mechanics, a charge as weak as the electron's goes with wheels that affect each other very strongly. So our smooth sums may not be reliable there.

## Whose idea is it?

In 1974 Gerard 't Hooft ("Magnetic monopoles in unified gauge theories") and Alexander Polyakov ("Particle spectrum in quantum field theory") each found that a place which everything round it points away from can hold together. Polyakov called it a hedgehog. They meant it for a magnetic charge, which nobody has ever seen. We read it the other way round: what they call the magnetic field is our electric one, and their electric field is our magnetic one. Away from charges, Maxwell's equations stay the same if we exchange the two and turn one of them round. In 1977 [Claus Montonen and David Olive](https://cds.cern.ch/record/422232/files/CM-P00061677.pdf) guessed that in one special case the two ways of reading the whole theory are both right. Ours isn't that case. None of them had Fleming's pairs in mind. To take those for what points is our own idea.
