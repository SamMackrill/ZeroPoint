# What if a charge is a twist in the pairs?

In [Is magnetism spinning pairs?](current.md) Fleming's pairs point at a charge. They turn when it goes by, but they turn the same way for plus and minus, and a compass can tell the two apart. So here we try another idea of what a charge is. A charge is a place round which the pairs make one whole turn. Go once round a plus, and the pairs that you meet turn anticlockwise by a whole turn. Round a minus they turn clockwise.

**In a flat world this one idea gives light, charges in whole numbers that push and pull each other, and magnetism that turns the pairs the right way for plus and for minus. Moving charges part more slowly, just as Einstein says. Two strong beams of light that cross make new charges, always as many plus as minus. But in real space such a twist runs along a line and not round a point, so it can't be an electron as it stands.**

Run it with `python -m sim.williamson_fleming.twist`. The lab's "Charge as a twist" tab works live by the same rule, with its own solver (`twist_world.js`).

## What we assume

Pairs stay in their places and only turn. No pair points at anything. Each only wants to stand as its neighbours do, and is slow to get going. At each place we keep an average over many pairs, ψ. Its direction is the way that they stand, and its length says how well they agree. In the middle of a twist they can't agree at all, and ψ is 0 there. The rule is

    ∂²ψ/∂t² = ∇²ψ + (1 − |ψ|²)ψ

The first part makes pairs stand as their neighbours do, and the second makes them agree. There is nothing in it about charges, or about how they push and pull. Light goes one unit of length in each unit of time, and the middle of a twist is about one unit wide.

The lines in the lab run where all pairs stand the same way. They start at each plus and end at each minus, as Faraday's field lines do. The electric field is how much the pairs differ from place to place, and the magnetic field is how fast they turn.

## Pull and push

We held a plus and a minus apart and let the pairs settle. In a flat world the pull should go down as 1 over the distance:

| Moved apart from … to | That takes this much energy | If the pull goes as 1/distance |
|---:|---:|---:|
| 9.5 to 14.8 | 2.53 | 2.81 |
| 14.8 to 23.3 | 2.81 | 2.85 |
| 23.3 to 31.5 | 1.84 | 1.89 |
| 31.5 to 39.6 | 1.37 | 1.44 |

That is within 10%. Two alike push each other away.

## Charges that nobody pushes

A charge that moves goes on by itself. This is how fast it still goes after a while:

| We start it at, next to light | It then goes at |
|---:|---:|
| 10% | 9.9% |
| 30% | 29.7% |
| 50% | 49.5% |
| 70% | 69.3% |
| 90% | 85.0% |

What little it loses at the top comes from our grid: with steps half as wide, 90% stays 89.6%.

## Charges that are pushed

Far-off plates push a charge that starts at rest. How fast it goes, next to light:

| How strong the plates are | after 5 | 10 | 20 | 30 | 40 | 50 | 60 | 70 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.03 | 15% | 24% | 37% | 48% | 57% | 67% | 75% | 79% |
| 0.06 | 28% | 43% | 63% | 74% | 80% | 85% | 87% | 89% |
| 0.12 | 49% | 69% | 85% | 88% | 88% | 90% | 92% | 93% |

It gains less and less. The most we got was 93% of light speed. We put in no speed limit for charges.

## Slow clocks

Two alike that sit side by side push each other away. If both go along together, they take longer to part:

| Both go at, next to light | Time to get from 6 to 24 apart, next to when they are at rest | Einstein's sum |
|---:|---:|---:|
| 0% | 1.00 | 1.00 |
| 30% | 1.06 | 1.05 |
| 60% | 1.31 | 1.25 |
| 80% | 1.72 | 1.67 |

That is what Einstein says of anything that moves. You can also say that the two currents pull each other, as wires do, and that this makes up for some of the push. Here both are the same thing, and both come from the pairs. The rule looks the same to anyone who moves steadily, so this had to come out. [The aether wind](wind.md) has more on that.

## Is magnetism spinning pairs?

Fleming says that "the magnetic field is zeptons rotating in response to charge motion" (*The Zero-Point Universe*, p. 60). We let a charge go by at 30% of light speed, and looked at how fast the pairs round it turn, in radians for each unit of time. Anticlockwise is plus. A compass goes by the usual formula for the magnetic field of a moving charge in a flat world.

| Pairs that are | Plus: they turn by | A compass says | Minus: they turn by | A compass says |
|---|---:|---:|---:|---:|
| 3 above | 0.105 | 0.105 | −0.105 | −0.105 |
| 6 above | 0.052 | 0.052 | −0.052 | −0.052 |
| 4 ahead and 6 above | 0.035 | 0.035 | −0.035 | −0.035 |
| 8 behind and 6 above | 0.018 | 0.018 | −0.018 | −0.018 |
| 6 below | −0.052 | −0.052 | 0.052 | 0.052 |
| 12 above | 0.025 | 0.026 | −0.025 | −0.026 |

They agree to within 4%. So if a charge is a twist, he is right, and the pairs can tell plus from minus. Each plus that goes all the way by turns the pairs above it by half a turn anticlockwise, and each minus by half a turn clockwise. So near a wire, how fast a pair turns, on average, says how many charges go by, which sign they have and which way they go. (In the lab, the pairs near a wire follow a formula for charges that go steadily.) In a flat world a wire cuts everything in two, so the field is as strong far off as near. Near a real wire it goes down with distance.

## Plus and minus meet

We put a plus and a minus 24 apart and let them go. They pull each other closer, get up to 86% of light speed, and meet after 26. Then there is no charge left. All that they had goes off as waves in the pairs, which is light: with nothing let out at the edges, the energy after is 99.5% of that before.

## Round each other

Start them 32 apart and let each go sideways at 60% of light speed, and they go round each other. But the light that this gives off takes away what keeps them apart. They meet after 66, when they have made 0.49 of a turn. A real atom lasts. There is no random light in this world to give back what is lost, as there is for [the electron in an atom](atom.md).

## Light against light

We shot one beam of light through the pairs, or two against each other. How strong the light is means how much the pairs turn from place to place, in radians for each unit of length.

| How strong | One beam: charges | Two beams: most at once | Left at the end |
|---:|---:|---:|---:|
| 0.2 | 0 | 0 plus and 0 minus | 0 |
| 0.3 | 0 | 0 plus and 0 minus | 0 |
| 0.4 | 0 | 1 plus and 1 minus | 0 |
| 0.5 | 0 | 3 plus and 3 minus | 0 |
| 0.6 | 0 | 5 plus and 5 minus | 0 |
| 0.8 | 0 | 6 plus and 6 minus | 0 |
| 1 | 0 | 7 plus and 7 minus | 0 |
| 1.3 | 0 | 12 plus and 12 minus | 0 |

Two beams make charges once they are stronger than about 0.3 to 0.4. Where they cross, the pairs are bent so hard that they lose touch, and when they find each other again there are twists between them. There are always as many plus as minus. One beam alone made none, however strong we made it. In the real world too, light has to hit something, such as other light, to make matter. Here the new charges soon meet again and go. [Strong light among pairs that point at charges](whole_pairs.md) makes equal plus and minus too, but by another route.

## Where it falls short

- **It is flat.** In real space a twist like this runs along a line, like the eye of a whirlwind. So something else would have to make a charge there. A knot that pairs can't undo is one idea. We haven't tried it here.
- **It doesn't say why.** All charges come out with the same size, but nothing sets that size next to anything else. A plus and a minus are mirror images, so there is no proton that is heavier than an electron. Nothing here comes in quanta but the charge.
- **It isn't quite Fleming's aether.** His pairs point at charges, because their ends are pushed and pulled. That was also the rule in our other labs. Here the ends play no part.
- **Each place stands for many pairs at once.** When we tried it with single pairs on a grid, the charges got stuck between the pairs.
- **We put in the middles.** How wide the middle of a twist is, and that pairs would rather agree, is part of the rule.

## Whose idea is it?

Fleming quotes Joseph Larmor, who wrote in 1894 that "electric current is represented by vorticity in the medium, and magnetic force by the velocity of the medium" (*The Zero-Point Universe*, p. 57). Here the medium only turns, and the magnetic field is how fast it turns. That twists in a flat world behave as charges do is well known: Daniel Arovas and José Freire used it for whirls in [thin films of superfluid](https://arxiv.org/abs/cond-mat/9609145). People have since [let such whirls meet in a film of cold atoms](https://arxiv.org/abs/2105.15180) and seen them vanish with a burst of sound. To take Fleming's pairs for the medium is our own idea.
