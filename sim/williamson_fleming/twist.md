# What if a charge is a twist in the pairs?

In [Is magnetism spinning pairs?](current.md) Fleming's pairs point at a charge. They turn when it goes by, but they turn the same way for plus and minus, and a compass can tell the two apart. So here we try another idea of what a charge is. A charge is a place round which the pairs make one whole turn. Go once round a plus, and the pairs that you meet turn anticlockwise by a whole turn. Round a minus they turn clockwise.

**In a flat world this one idea gives light, charges in whole numbers that push and pull each other, and magnetism that turns the pairs the right way for plus and for minus. Charges that go along together part more slowly, to within 5% of what Einstein says. Two strong beams of light that cross can make new charges, as many plus as minus. But in real space such a twist runs along a line and not round a point, so it can't be an electron as it stands.**

Run it with `python -m sim.williamson_fleming.twist`. The lab's "Charge as a twist" tab works live by the same rule, with its own solver (`twist_world.js`).

## What we assume

Pairs stay in their places and only turn. No pair points at anything. Each only wants to stand as its neighbours do, and is slow to get going. At each place we keep an average over many pairs, ψ. Its direction is the way that they stand, and its length says how well they agree. In the middle of a twist they can't agree at all, and ψ is 0 there. The rule is

    ∂²ψ/∂t² = ∇²ψ + (1 − |ψ|²)ψ

The first part makes pairs stand as their neighbours do, and the second makes them agree. There is nothing in it about charges, or about how they push and pull. The middle of a twist is about one unit wide.

Two kinds of wave can go through such pairs. In one the pairs turn together, a little more here and a little less there. It goes one unit of length in each unit of time, whatever its length, and it is the light of this world. In the other they agree a little better here and a little worse there. We put that kind in with the second part of the rule. It isn't light, and it needs more energy to get going.

The lines in the lab run where all pairs stand the same way. They start at each plus and end at each minus, as Faraday's field lines do. The electric field is how much the pairs differ from place to place, and the magnetic field is how fast they turn. (This is Maxwell's theory for a flat world, written in another way.)

At the edges we make the pairs do roughly what they would in open space. That isn't exact, and some waves come back.

## Pull and push

We held a plus and a minus apart and let the pairs settle. In a flat world the pull should go down as 1 over the distance:

| Moved apart from … to | That takes this much energy | If the pull goes as 1/distance |
|---:|---:|---:|
| 9.5 to 14.8 | 2.53 | 2.81 |
| 14.8 to 23.3 | 2.81 | 2.85 |
| 23.3 to 31.5 | 1.84 | 1.89 |
| 31.5 to 39.6 | 1.37 | 1.44 |

That is within 10%. We took the energy at rest, and didn't measure the pull itself. Two alike push each other away.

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

Far-off plates push a charge that starts at rest. This is how fast it goes, next to light, on average over the last five units of time:

| How strong the plates are | after 5 | 10 | 20 | 30 | 40 | 50 | 60 | 70 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.03 | 12% | 22% | 36% | 47% | 56% | 66% | 74% | 79% |
| 0.06 | 23% | 42% | 62% | 73% | 79% | 84% | 87% | 88% |
| 0.12 | 42% | 68% | 83% | 88% | 90% | 91% | 92% | 92% |
| 0.12, on a grid twice as fine | 42% | 69% | 85% | 91% | 93% | 94% | 95% | 96% |

It gains less and less. The most we got was 96% of light speed. The rule for the pairs says how fast light goes, but we put in nothing about how fast a charge may go.

## Slow clocks

Two alike that sit side by side push each other away. If both go along together, they take longer to part:

| Both go at, next to light | Time to get from 6 to 24 apart, next to when they are at rest | Einstein's sum |
|---:|---:|---:|
| 0% | 1.00 | 1.00 |
| 30% | 1.06 | 1.05 |
| 60% | 1.31 | 1.25 |
| 80% | 1.72 | 1.67 |

It comes to within 5% of what Einstein says of anything that moves. The magnetic pull between two currents is part of the reason. The rule for the pairs looks the same to anyone who goes along steadily, so this had to come out, but for the grid, the edges and the way we put the charges in. [The aether wind](wind.md) has more on that.

## Is magnetism spinning pairs?

Fleming says that "the magnetic field is zeptons rotating in response to charge motion" (*The Zero-Point Universe*, p. 60). So we took a charge at rest and led it past some pairs at 30% of light speed, from 20 before them to 20 after. We added up how far they turned. Anticlockwise is plus. Then we worked out, by the usual formula, how strong the magnetic field of such a charge is there, and how far a pair would turn if that was how fast it turned.

| Pairs that are | Plus: in all they turn by | The magnetic field says | Minus: they turn by | The magnetic field says |
|---|---:|---:|---:|---:|
| 3 above | 164° | 164° | −164° | −164° |
| 6 above | 149° | 148° | −149° | −148° |
| 12 above | 123° | 121° | −123° | −121° |
| 6 below | −149° | −148° | 149° | 148° |

They agree to within 2%. So this rule, which isn't his, gives the turning the sign that Fleming's idea needs. Each plus that goes all the way by to the right turns the pairs above it by half a turn anticlockwise, and each minus by half a turn clockwise. So near a wire, how fast a pair turns, on average, says how strong the current is. A minus that goes left counts the same as a plus that goes right, as it does for a compass. (In the lab, the pairs near a wire follow a formula for charges that go steadily.) In a flat world a wire cuts everything in two, so on average the field is as strong far off as near. Near a real wire it goes down with distance.

## Plus and minus meet

We put a plus and a minus 24 apart and let them go. They pull each other closer, get up to 86% of light speed, and meet after 26. Then there is no charge left. With nothing let out at the edges, the energy is still there, to within 1%. 96% of it is then in pairs that turn together, which is light. The rest is in how well they agree.

## Round each other

Start them 32 apart and let each go sideways at 60% of light speed, and they go round each other. But the waves that this gives off take away what keeps them apart. They meet after 66, when they have made 0.49 of a turn. In a wider world they meet after 69, at 0.34 of a turn, so our edges have some say in it. But either way they fall in before they have been round once. A real atom lasts. There is no random light in this world to give back what is lost, as there is for [the electron in an atom](atom.md).

## Light against light

We shot one beam of light through the pairs, or two against each other. How strong the light is means how much the pairs turn from place to place, in radians for each unit of length.

| How strong | One beam: charges | Two beams: most at once | Left at the end |
|---:|---:|---:|---:|
| 0.2 | 0 | 0 plus and 0 minus | 0 |
| 0.3 | 0 | 0 plus and 0 minus | 0 |
| 0.4 | 0 | 1 plus and 1 minus | 0 |
| 0.5 | 0 | 3 plus and 3 minus | 0 |
| 0.6 | 0 | 5 plus and 5 minus | 0 |
| 0.8 | 0 | 7 plus and 7 minus | 0 |
| 1 | 0 | 11 plus and 11 minus | 0 |
| 1.3 | 0 | 14 plus and 14 minus | 0 |

Two beams make charges once they are stronger than about 0.3 to 0.4. Where they cross, the pairs are bent so hard that they lose touch, and when they find each other again there are twists between them. There were as many plus as minus each time. The new charges soon meet again and go. ("Most at once" is what we counted by looking after each step. Many last only a moment.)

How many there are depends on the beams. These are others with a strength of 0.8:

| Two beams | Most at once |
|---|---:|
| as in the table above | 7 plus and 7 minus |
| the same, on a grid twice as fine | 7 plus and 7 minus |
| shorter pulses (5 instead of 8) | 4 plus and 4 minus |
| shorter waves (9 instead of 12.6) | 6 plus and 6 minus |
| narrower beams (5 instead of 9) | 5 plus and 5 minus |

One beam of this shape made none by itself. But a narrow beam of long waves did: with waves 25 long, a pulse of 16, a width of 4 and a strength of 1.3 we got 4 plus and 4 minus, and the same on a grid twice as fine. Its sides bend the pairs too. A beam without sides could never do it by this rule, however strong: every part of it just goes along at light speed, and the pairs at each place always agree. [Strong light among pairs that point at charges](whole_pairs.md) makes equal plus and minus too, but by another route.

## Where it falls short

- **It is flat.** In real space a twist like this runs along a line, like the eye of a whirlwind. So something else would have to make a charge there. [Pairs that point, with wheels between them](hedgehog.md), can do it in real space.
- **It doesn't say why.** All charges come out with the same size, but nothing sets that size next to anything else. A plus and a minus are mirror images, so there is no proton that is heavier than an electron. Nothing here comes in quanta but the charge.
- **It isn't quite Fleming's aether.** His pairs point at charges, because their ends are pushed and pulled. That was also the rule in our other labs. Here the ends play no part.
- **Each place stands for many pairs at once.** When we tried it with single pairs on a grid, the charges got stuck between the pairs.
- **We put in the middles.** How wide the middle of a twist is, and that pairs would rather agree, is part of the rule.

## Whose idea is it?

Fleming quotes Joseph Larmor, who wrote in 1894 that "electric current is represented by vorticity in the medium, and magnetic force by the velocity of the medium" (*The Zero-Point Universe*, p. 57). Here the medium only turns, and the magnetic field is how fast it turns. That twists in a flat world behave as charges do is well known: Daniel Arovas and José Freire used it for whirls in [thin films of superfluid](https://arxiv.org/abs/cond-mat/9609145). People have since [let such whirls meet in a film of cold atoms](https://arxiv.org/abs/2105.15180) and seen them vanish with a burst of sound. None of them had Fleming's pairs in mind. To take those for the medium is our own idea.
