# What polarises the aether?

To Ray Fleming, charge is "an electron's ability to polarize quantum particle pair dipoles" (*Electron Properties Explained as Quantum Field Effects*, section 2). It makes the pairs round it line up. What does that, he leaves open. He calls it the bare electron, "a polarizer of undetermined but small dimensions", and doesn't say what it is made of.

Until now we left it open too. In [Charge and spin in one](both.md) we put the charge in by hand, as a place that all pairs point away from. The wave that gives it its spin was a second thing. The two were only loosely tied, so the charge slipped to one end, about 3 pm off the middle. That was a fault of our model. Real electrons show nothing like it.

So here one thing does it all: a wave that turns.

**It works. A wave that turns the same way everywhere winds the wheels between the pairs, and the pairs line up with it, all the way out. The charge is the wave itself, so it sits in the middle, and from outside it looks like a point. It holds itself together, in a hole that it makes in the pairs. With an electron's spin and weight it is 1.21 pm in radius, where Fleming expects 1.2 to 1.6, and as a magnet it is only 15% too strong. Our last one was three times too strong.**

**But an uneven push tears some of it off, with some of its charge, and no real electron does that. If it is held too tightly, it gives its energy away by itself. We put the wave in as Paul Dirac wrote it down in 1928, with its spin of ½. And nothing here says why every electron has just so much charge.** For that, see [Why is every charge the same?](whole.md)

Run it with `python -m sim.williamson_fleming.polarise`. That takes about an hour on an ordinary processor. In the lab's "What makes a charge" tab the electron at rest is worked out live, and so is the sheet of pairs. The films are from the long runs.

## How can a wave line up pairs that it never touches?

Between the pairs there are wheels, as James Clerk Maxwell drew them in 1861. Fleming has none, but without them our pairs could make [no charge in real space](hedgehog.md).

A wave that turns winds the wheels that it goes past, by a fixed amount each time. One that turns the other way winds them the other way, though for that we have to borrow an idea from Dirac ([see below](#what-is-wrong-with-it)). Wound wheels wind their neighbours, and so it spreads, at light speed. That is the whole rule.

The lab has a flat sheet of pairs on which you can try that. At first a plus and a minus sit in the same place. No wheel is wound, and no pair lines up. Now pull them apart. The wheels along the way are wound, and then those further out, until all pairs line up from the plus to the minus. Draw any ring round one of them and count how far the wheels along it are wound. It is always the same, one unit. If you put the two together again, nothing is left but a little light that runs off.

So nobody has to tell the pairs far away that there is a charge. The wheels remember what went by.

This is Gauss's law, and Fleming builds on it: the flux "over the area of any radius sphere around a charge is the same" (the same paper). It is also why nobody can see from outside how big a charge is, or what is in it. **An electron with a size can look like a point.**

These are Maxwell's laws, which every electric motor and every radio bears out, told in pairs and wheels. So here is a way in which the aether could do it. And it answers Fleming's open question, if we let him have the wheels: whatever turns in step with them polarises the aether.

## What is the wave?

It is really two waves, and both go at light speed. One turns right-handed about the way that it goes, and the other left-handed. Where the pairs agree which way to point, they keep turning the one into the other. A wave that is turned back all the time can't get anywhere at light speed, and so it has weight. Where the pairs don't agree, both run free and weigh nothing.

The more of the wave there is at a place, the less the pairs there agree. So the wave makes a hole in the pairs, and stays in it, because outside it would weigh more. Williamson has something like it: the field is confined by the mass, and the mass by the field ([2015](https://eprints.gla.ac.uk/110952)).

If you turn such a wave round once, it comes back upside down. Only after two turns is it as it was. That is what the light does on Williamson and van der Mark's double loop.

Here are the rules, in units in which ħ, the speed of light and the weight of the wave where all pairs agree are 1. R and L are the two waves, and p says how far the pairs agree: 1 far away, and less in the hole.

- i ∂R/∂t = −i σ·∇R + p L and i ∂L/∂t = +i σ·∇L + p R
- ∂²p/∂t² = ∇²p − ½ h² p (p² − 1) − y² (R†L + L†R)
- The charge at a place is e times how much of the wave there is: |R|² + |L|².

y says how strongly the wave and the pairs act on each other, and h how firmly pairs agree. Our usual rules are y = 6 and h = 0.25. There is one quantum of the wave in all, and e is an electron's charge.

## One at rest

It is the same all round. We work it out from the middle outwards, together with the hole and with what its own electric field does to it.

| | Our last one | This one | A real one |
|---|---|---|---|
| Where its charge is | about 3 pm off | in the middle | in the middle, to within 4 × 10⁻²⁰ pm along its spin |
| Spin | ½ | ½ | ½ |
| As a magnet (g) | 5.9 | 2.31 | 2.002 |
| Radius | 2.0 to 2.2 pm | 1.21 pm | Fleming expects 1.2 to 1.6 pm. In collisions it looks like a point |
| How fast its wave turns, next to what its energy calls for | 88% | 82% | 100% |

(The limit in the first row is that of [Roussy and others](https://arxiv.org/abs/2212.11841), 4.1 × 10⁻³⁰ e·cm. For all we know a lopsided electron would show up there.)

The radius is the root of the mean square distance from the middle. Half of the charge is within 1.04 pm, and 99% within 2.5 pm.

18% of its energy is in the hole, and 0.1% in its electric field. The rest is the wave. Its charge goes round the axis, at up to 71% of light speed, and that makes it a magnet.

Why is g 2.31 and not 2? Dirac's wave gives just 2 if it is spread out. If it is squeezed into a hole it gets a bit more. We can't tell what a real electron's extra 0.002 has to do with that. The usual theory gets it right to twelve digits, and ours is nowhere near.

## Do we have to choose the rules just right?

Only roughly. We tried 53 sets of rules, with y from 3.6 to 20 and h from 0.1 to 2. Whenever the wave held itself, its radius was between 0.74 and 2.2 pm and its g between 2.08 and 2.79.

| y | h | Energy, next to a free wave's | Radius | g | Does it last? |
|---:|---:|---:|---:|---:|---|
| 3.6 | 0.1 | 0.985 | 2.22 pm | 2.08 | yes |
| 5 | 0.1 | 0.922 | 1.40 pm | 2.28 | yes |
| 7 | 0.1 | 0.792 | 1.12 pm | 2.56 | yes |
| 12 | 0.1 | 0.537 | 0.95 pm | 2.79 | no |
| 4.5 | 0.25 | 0.992 | 1.83 pm | 2.09 | yes |
| 6 | 0.25 | 0.924 | 1.21 pm | 2.31 | yes |
| 7 | 0.25 | 0.864 | 1.09 pm | 2.43 | yes |
| 8 | 0.25 | 0.804 | 1.02 pm | 2.51 | no |
| 20 | 0.25 | 0.407 | 0.80 pm | 2.56 | no |
| 7.5 | 0.5 | 0.923 | 1.05 pm | 2.34 | yes |
| 8.5 | 1 | 0.994 | 1.02 pm | 2.27 | yes |
| 20 | 2 | 0.708 | 0.74 pm | 2.34 | no |

So the size is no matter of luck. A wave like this with a given weight can't be made much smaller. Half of the Compton wavelength of an electron is 1.21 pm too, and that the two are the same to within 1% is luck: with other rules they aren't.

**But only 18 of the 53 last.** We put each one into full space, stirred it with a tiny push on its upper half, and let it go for 400 units of time, or 470 zs. Those that are held loosely stayed as they were. The others lost a fifth of their energy or more by themselves, most of them within 200 zs, and they go on losing it. (One with y = 10 and h = 0.5 has 18% of its energy left after 360 zs, and 82% of its wave.) That begins about when the hole gets so deep that the pairs in the middle turn over and agree the other way (p below zero). Then part of the wave starts to turn the other way round, which gives it an energy below zero. What it gives away runs off as waves in the pairs.

Dirac met the same trouble. His answer was that all places below zero are taken already, so that nothing can fall into them. We have left that out.

The 18 that last are 1.02 to 2.2 pm in radius, with a g of 2.08 to 2.56. So what lasts is about as big as Fleming expects.

Now look at g. The larger and looser the wave, the nearer g comes to 2, and the less holds it. With our usual rules it takes 42 keV to set the wave free. With those that give 2.08 it takes 8. **We can't have both a true magnet and a firm hold.**

If the pairs agree firmly and the wave hardly acts on them, nothing holds it at all. It spreads out and is gone.

And how strong may its charge be? The stronger, the more it pushes itself apart. With our usual rules one with eight times an electron's charge can still hold itself, and at nine times it would weigh less if it ran free. (We worked those out at rest only.) So nothing here picks out the charge that an electron has.

## Does it last?

We put it into full space, and let everything move as it likes. At rest it stays as it is: after 600 units of time, or 710 zs, all of it is still there.

Then we pushed it. An electric field pushes its charge to one side for about 14 zs, and then stops.

| Push | brings | What is left of the wave | Its spin | Its speed |
|---|---:|---:|---:|---:|
| All of it | 10 keV | 100.0% | 0.50 | 19% of light speed |
| All of it | 39 keV | 100.0% | 0.50 | 36% of light speed |
| All of it | 142 keV | 99.7% | 0.50 | 61% of light speed |
| All of it | 452 keV | 98.2% | 0.50 | 84% of light speed |
| All of it | 1,175 keV | 91.2% | 0.48 | 93% of light speed |
| Only its upper half | 4 keV | 99.7% | 0.50 | 10% of light speed |
| Only its upper half | 17 keV | 98.5% | 0.50 | 19% of light speed |
| Only its upper half | 37 keV | 96.0% | 0.48 | 28% of light speed |
| Only its upper half | 63 keV | 91.6% | 0.46 | 36% of light speed |
| Only its upper half | 134 keV | 75% | 0.38 | 51% of light speed |
| Only its upper half | 223 keV | 43% | 0.22 | 65% of light speed |
| Upper half one way, lower half the other | 2 keV | 99.7% | 0.50 | stays |
| Upper half one way, lower half the other | 7 keV | 98.5% | 0.50 | stays |
| Upper half one way, lower half the other | 15 keV | 96.0% | 0.49 | stays |
| Upper half one way, lower half the other | 26 keV | 91.4% | 0.46 | stays |
| Upper half one way, lower half the other | 45 keV | 80% | 0.40 | stays |
| Upper half one way, lower half the other | 96 keV | 15% | 0.08 | stays |

(Spin and speed are those at the end, after 300 units or 360 zs. The spin is what someone sees who goes along with it.)

**Pushed evenly, it stays whole,** unless the push is very hard. One that brings as much as a quarter of its own weight takes away 0.3% of it. It goes on by itself, as fast as Einstein says for a thing of its weight, and gets shorter along the way that it goes. It keeps its spin, and doesn't tip over.

**An uneven push tears some of it off.** That happens if we push only its upper half, or push its lower half the other way. What is left stays upright. Our last one toppled at 47 keV. But the piece that is torn off takes its share of the charge and the spin along. No real electron leaves a part of itself behind. If a push tears off too much, the rest can't hold itself, and all of it runs off.

So the old fault is gone, and what is left of it is the one that we met before: nothing in our rules makes steps. A wave can have any amount of itself. In quantum theory there is one quantum or none, and a part of one can't run off.

## What if two of them meet?

We haven't let two of them meet yet, but we can say what would come of it. We worked out two at rest in the same hole, one with its spin up and one with it down. With our usual rules they weigh 84% of what two weigh that are far apart, and with the others 74% to 93%. So they would sooner share a hole than part. That is worth 162 keV with our usual rules, and an electron's charge is far too weak to stop it. And in one hole they are held so tightly that they wouldn't last, just as a single one doesn't with a y of about 8.5.

Quantum theory has a rule that keeps two electrons out of the same state, and we have left it out. But it wouldn't help here. Two electrons with opposite spins may be in the same place, and that is just the case that we worked out. Real ones don't stick together all the same. They push each other away, as Coulomb's law says, down to distances far smaller than our electron.

So a hole that any electron can use can't be the whole story. Either nothing but the wave that made it may be in it, or something else holds the wave.

## What Fleming says

- Charge is the ability to polarise the pairs. Ours does that.
- "Unit charge exists because the polarizability of space is the same for any polarizer." In our rules e belongs to the aether too, and it is the same for every wave, whatever its size. But a wave with half a quantum would have half of that charge.
- He expects the spin to come from the pairs round the bare electron, which turn as they line up. "The bare electron at the center does not need to rotate." **There we differ.** In ours the spin is in the wave in the middle.
- He says that only a few pairs have to turn by a part of a degree to make the field. In our pictures they turn much more, so that you can see it.

## How sure are we of the numbers?

- **At rest.** With 240, 480, 960 or 1920 steps from the middle, the energy, the radius and g agree to four digits. The parts of the energy balance as they must if you squeeze it a little. And the energy changes with the charge just as its electric field says it should.
- **In full space.** The one at rest weighs the same there to within 0.02%. We made the run with a 63 keV push on its upper half again. What was left of the wave after 360 zs was 91.6%. On a finer grid it was 91.5%, in a box a third wider 92.0%, and with half the step in time 91.8%. (In a box only two thirds as wide it was 88.8%, because the walls soaked up the edge of the wave. So we didn't use that one.) A tight one loses its energy in just the same way on a finer grid.
- **Light speed.** Between the turns the two waves go at light speed, and that part of our sums is exact. A plane wave turns at the right rate, and one that we push gets just the speed and weight that relativity gives.
- **In the browser.** The live electron comes from the same rules in a second program. The two agree to four digits.

## What is wrong with it?

- **It comes apart.** See above.
- **We put its spin in.** Dirac's wave has a spin of ½ from the start. Light has 1. Williamson and van der Mark wanted to make an electron out of light, and how light could turn into such a wave is open.
- **We put in how much there is of it, how strong its charge is, and what it weighs.** The size and the magnet follow from those. If all places below zero are taken, only whole charges are left ([next study](whole.md)), but that one isn't an electron yet.
- **"How far the pairs agree" is one number here.** We haven't built the hole out of pairs that point somewhere, as in our last electron. So we don't know what the pairs in it do.
- **Its wave turns too slowly.** Something that weighs 511 keV should turn at the rate that goes with 511 keV. This wave turns at 82% of it, since part of the weight is in the hole. So if it moves, its stripes must be about 22% too wide. That follows from its clock, and we haven't measured it. Those of our last one are [13% too wide](along.md).
- **A wave like this can fall to energies below zero.** Then it turns the other way. Dirac's answer was that all of those places are taken already, so that nothing can fall into them. We left that out, and so an electron that is held too tightly doesn't last.
- **The positron is his as well.** In our sums the charge is simply how much of the wave there is, so it always has the same sign. A wave that turns the other way has an energy below zero, but not the opposite charge. To Dirac, a place below zero that is empty looks like a wave with the opposite charge and an energy above zero. That is how he came to the positron. So the positron in the lab is our electron's mirror image, and the wave that only swings is what his theory says of one. We have made no run of either.
- **In full space we left out its own electric field,** which is 0.1% of its energy.
- **Experiments see no size.** We can't explain that. From outside it looks like a point, but electrons that are shot at each other do get inside.
- **Two of them would share one hole.** See above.
