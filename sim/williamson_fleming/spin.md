# What keeps the pairs turning?

Fleming's zeptons turn, and he says that this costs them something. "When it rotates, it causes other nearby zeptons to rotate", and that takes energy (*The Zero-Point Universe*, p. 151). So the aether drags on every pair that turns. This is his van der Waals torque. But if there is only a drag, why don't the pairs stop?
We left pairs alone with random light to see what they do. **In light with Planck's zero-point energies they settle at the same spin on average, ℏ, however hard they are to turn, however much charge they have, and with or without matter close by. Along any one line that is ½ ℏ. But each pair has a spin of its own, and it keeps changing.**

Run it with `python -m sim.williamson_fleming.spin`. The lab's "Spinning pairs" tab works it out live, with its own solver (`spin_world.js`).

## A pair and the light

A pair is a stick with a plus end and a minus end. It stays where it is, but it can turn any way. With n the way it points, I how hard it is to turn, and J its spin,

    dn/dt = J × n / I
    dJ/dt = n × E − a w³ J/|J|,     w = |J|/I

E is the push of the random light. The last term is the drag. A pair that turns sends out light, as any charge does that goes round, and that takes spin away from it. This is our version of the cost that Fleming describes. We chose a so that a usual pair with a spin of ℏ turns once every T₀ and loses 0.5% of its spin for each radian that it turns.

We tried two kinds of light, and none at all.

- **The aether's own light.** Every wave has half a quantum, hf/2, as in Planck's zero-point light. ℏ comes in here, and nowhere else.
- **Warm light.** Every wave has the same energy, whatever its pitch. We made it so warm that usual pairs end up with a spin of ℏ here too.
- **The dark.** No random light.

A pair has some size, so it can't follow light that is too quick for it. We let both its drag and its push fade for light much quicker than 4 turns in a T₀.

## In the dark they stop

A pair that began with 2 ℏ had 1.12 ℏ after 10 T₀, 0.40 ℏ after 100 T₀ and 0.13 ℏ after 1,000 T₀. It never quite stops, because a slow pair gives off very little light. Fleming says that "if there were no zero-point field, a single zepton would rotate infinitely fast" (p. 151). In our model it is the other way round: without the field's light, nothing keeps it turning.

## In the aether's light they settle at the same spin

| Pairs | Average spin, ℏ | The sum | Along a line | Average of its square, ℏ² |
|---|---:|---:|---:|---:|
| usual, from rest | 1.00 ± 0.01 | 1.00 | 0.50 | 1.48 |
| usual, began with 3 ℏ | 0.99 ± 0.01 | 1.00 | 0.50 | 1.48 |
| half as hard to turn | 0.99 ± 0.01 | 1.00 | 0.49 | 1.46 |
| twice as hard to turn | 1.02 ± 0.02 | 1.00 | 0.51 | 1.52 |
| half the charge | 0.98 ± 0.02 | 1.00 | 0.49 | 1.46 |
| twice the charge | 0.99 ± 0.01 | 1.00 | 0.49 | 1.44 |
| usual, but can only turn in one plane | 0.53 ± 0.01 | 0.50 | 0.53 | 0.54 |

After the ± is twice the error that chance leaves. There were 1,024 pairs in most runs, and half as many in the two longest ones. We counted over the last three quarters of each run.

Why is it always the same? A pair takes most from light that goes up and down as often as the pair goes round. The faster it turns, the more spin it loses, but the stronger is the light that it meets. In zero-point light these two keep in step at every pitch: the push has a spectrum of ℏ times the drag. More charge makes both stronger, and so does turning faster. So they balance at a spin that depends on nothing but ℏ.

The sum also says how often each spin comes up. Between J and J + dJ it is 4J e^(−2J) dJ, with J in ℏ.

| Spin, ℏ | Our usual pairs | The sum |
|---|---:|---:|
| 0 to 0.5 | 26% | 26% |
| 0.5 to 1 | 34% | 33% |
| 1 to 1.5 | 21% | 21% |
| 1.5 to 2 | 11% | 11% |
| 2 to 2.5 | 5% | 5% |
| 2.5 to 3 | 2% | 2% |

## Is that an electron's spin?

Half of it is there. Fleming asks how particles "of varying mass, and hypothetical size and structure" could "have the same quantized spin", and he looks for the answer in the aether and not in the particles (*Particle Spin and Magnetic Moment as Quantum Field Effects*, p. 2). Here the aether's light does give the same spin to pairs of any kind. Take any line you like, and the spin along it is 0.50 ℏ on average, one way or the other. An electron's is ½ ℏ too.

But for an electron it is always exactly that. For our pairs only the average is. They have all sorts of spins, and after about 40 turns a usual pair has mostly forgotten which way it went. What would make the spin come in steps, we haven't found. And our pair is a pair, not an electron.

## In warm light it does depend on the pair

| Pairs | Average spin, ℏ | The sum | Along a line | Average of its square, ℏ² |
|---|---:|---:|---:|---:|
| half as hard to turn | 0.70 ± 0.00 | 0.71 | 0.35 | 0.63 |
| usual | 1.00 ± 0.01 | 1.00 | 0.50 | 1.26 |
| twice as hard to turn | 1.42 ± 0.01 | 1.41 | 0.71 | 2.55 |

Warm light gives every pair the same energy on average. So the ones that are harder to turn end up with more spin, in step with the square root.

## Do pairs turn more slowly near matter?

Fleming says that there is more torque on the pairs near matter, so that they turn more slowly, and that this is why clocks run slow there (p. 177). In our model the first part holds, but the second doesn't follow.

| Next to the pairs is | Average spin, ℏ | The sum | Along a line | Average of its square, ℏ² |
|---|---:|---:|---:|---:|
| nothing | 1.00 ± 0.01 | 1.00 | 0.50 | 1.48 |
| matter | 1.02 ± 0.00 | 1.00 | 0.51 | 1.52 |
| matter that only takes in light | 0.15 ± 0.00 | – | 0.08 | 0.03 |

Matter takes in light, so a pair next to it is slowed more. We made it five times as much at one turn in a T₀. But whatever takes in light also gives off random light, and just as much more of it. Harry Nyquist found that for wires in 1928, and Herbert Callen and Theodore Welton for anything at all in 1951. We put that in. So more drag comes with more push, and the spin stays as it was. Matter that only takes would nearly stop the pairs, but nothing we know of is like that.

If pairs do turn more slowly near matter, it has to be for another reason. They would if matter made them harder to turn. With the same spin, they would then go round more slowly.

## What is known, and what is ours

Timothy Boyer did [a sum like ours in 1970](https://doi.org/10.1103/PhysRevD.1.2257), for sticks that turn in a plane, so we don't claim to have found this. We worked the sum out again for sticks that can turn any way, and ran it.

From Fleming we have pairs that turn, a drag on them that comes from the aether, and random light with Planck's energies. The rest is ours:

- **Our pairs last.** His flash in and out, and each new one "continues the spinning motion" (p. 56). We take a chain of them as one pair.
- **The light is put in.** In his aether it would have to come from the other pairs. ℏ is put in with it, as its strength. What comes out is that a pair ends up with that much spin.
- **Each pair is on its own.** So we can't say whether neighbours turn the same way, as Fleming thinks.
- **A pair is a stiff stick**, and goes by ordinary mechanics. For an electron and a positron that wouldn't do. If they are as far apart as the electron's Compton wavelength over 2π, then at a spin of ½ ℏ their ends already go at half of light speed. By our sum they would lose 4/3 of the fine-structure constant, or 1.0% of their spin, for each radian. We used 0.25% at that spin, which is a few times less.

## Does it depend on our choices?

With steps half as long the usual pairs had 0.99 ± 0.01 ℏ. With light twice as quick let in it was 1.04 ± 0.01 ℏ, and with other random light 0.99 ± 0.01 ℏ. Quick light makes the pairs tremble a little on top of their turning, so the more of it we let in, the more spin we count.
