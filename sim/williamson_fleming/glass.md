# Why does light go slower in glass?

Light crosses a window at about two thirds of its usual speed, and speeds up again on the way out. Fleming says this shows that light speed isn't a law of its own. It comes from the pairs that light has to turn, and matter changes how they answer.
Here we put a grid of atoms in the path of a wave. The light slows down by itself, it bends as Willebrord Snell's law says, and with the springs cut the block turns into a mirror.

This is the flat world, where nothing changes along z. Lengths are in λ₀ and times in T₀, so light speed is 1. Run it with `python -m sim.williamson_fleming.glass`. The lab's "Light in glass" tab works it out live, with its own solver (`glass_world.js`).

## What Fleming says, and what is ours

Chapter 20 of *The Zero-Point Universe* is about where light speed comes from. In glass, Fleming writes, "the amount of torque increases in the presence of matter since the vacuum fluctuations respond to both the matter and the photon". He has no patience with the story that atoms catch light and let it go again: "You could call it the catch-and-release model. Why would some photons not go through uncaught, as gamma rays do through lead? Why would they all get caught the same amount of the time?" And then: "It is utter nonsense."

From the earlier studies we keep the pairs, and the electron with no mass that moves in jumps. The light is a wave that tips the pairs up and down along z. The rest is ours:

- **The atoms.** A nucleus is held still, and a spring keeps its electron to it. The electron can move only along z. In a flat world both are long threads, seen end on. They are blurs 0.06 λ₀ wide, 0.16 λ₀ apart.
- **The springs.** We choose how stiff they are. At our usual 26, light goes about as fast as in window glass.
- **Weak light.** Light goes through light without a trace, and the electrons move far less than the gap between the atoms.

Every 0.02 T₀ all the electrons jump at once, each just far enough that the energy stays the same. No atom keeps light, and between the atoms the pairs are the same as anywhere else.

## The light slows down

We sent light through a block 40 atoms deep, 6.4 λ₀, and measured how fast its phase turns inside. The second column is a sum over the grid, jumps and all (`slower`).

| Stiffness of the springs | Times slower, by the sum | Times slower, measured |
|---:|---:|---:|
| 18 | 1.667 | 1.667 |
| 22 | 1.574 | 1.574 |
| 26 | 1.504 | 1.504 |
| 32 | 1.428 | 1.428 |
| 40 | 1.357 | 1.357 |
| 60 | 1.253 | 1.253 |
| 120 | 1.136 | 1.136 |

What slows it? A wave moves on because tipped pairs pull back. In glass each electron moves a little way with the light and takes over some of the tilt. At our usual stiffness the electrons end up with 53% of it, and the pairs are left with 47%. So the pairs pull back less, and the wave moves on more slowly.

If the atoms were so close together that they ran into one, it would take only how many there are and how stiff their springs are: the light would go √(1 + atoms per λ₀² ÷ stiffness) times slower. That gives 1.58 where our grid gives 1.50. The rest comes from the blurs and from the length of the wave.

You can also look at it atom by atom, as [Richard Feynman](https://www.feynmanlectures.caltech.edu/I_31.html) does. Every electron that moves sends out ripples of its own, at full speed. Those ripples, added to the light that would have been there anyway, make a wave with its crests closer together. The lab can show either part by itself.

## Nothing is caught

All the light that goes in comes out, at the back or from the front, to within 0.5%. We also switched the light on at once. Behind the block even its first trace (1% of its full height) came 3.0 T₀ later than with no glass there. So no light gets through "uncaught" at full speed.

That last part is special to our electrons. They have no mass, so they answer at once. In real glass they have mass and can't keep up with a sudden start, and a faint first trace does get through at full speed.

## It bends, and it can be sent back

Snell found in 1621 how far light bends when it goes into glass. His law holds if light goes as much slower at every slant. We never put that in. At slants of 31°, 44° and 63° the light inside goes 1.504 times slower, the same as straight on. In the browser a prism bends its light to within 1° of what Snell's law says, at two stiffnesses (`tests/glass-world.test.ts`).

With the springs cut, the electrons go wherever the pairs pull them. Then no light gets through at all, and all of it comes back. That is roughly how a metal mirror works, where some of the electrons are free.

Each face of the glass sends back some light too. A plain block that slowed light as much would send back 4.1% at each face, as a window does. Our atoms are coarse next to the wave, and each face sends back 6.9%. With the atoms 0.1 λ₀ apart it comes down to 4.9%.

## What our glass gets wrong

**Colours.** In real glass blue light, with its shorter waves, goes slower than red. In ours it is the other way about:

| Length of the waves, λ₀ | Times slower, by the sum | Times slower, measured |
|---:|---:|---:|
| 0.7 | 1.481 | 1.481 |
| 0.8 | 1.485 | 1.487 |
| 1 | 1.504 | 1.504 |
| 1.3 | 1.528 | 1.528 |
| 1.6 | 1.543 | 1.543 |
| 2 | 1.556 | 1.556 |

In real glass it is the electrons' mass that slows blue light more, and ours have none.

**Disorder.** Real glass isn't a neat grid. When we put the same atoms down at random, in a block half as deep, 82% of the light went off to the sides on average (66 to 94% over four tries). With waves twice as long it was 44% (19 to 68%). Real glass is clear all the same, because it has thousands of atoms to a wave where ours has about six.

## Does it depend on our choices?

| Runs | Times slower, by the sum | Times slower, measured |
|---|---:|---:|
| As usual | 1.504 | 1.504 |
| A jump every 0.05 T₀, not 0.02 | 1.510 | 1.510 |
| A jump every 0.01 T₀ | 1.504 | 1.504 |
| A finer grid | 1.504 | 1.504 |
| Blurs 0.05 λ₀ wide, not 0.06 | 1.569 | 1.569 |
| Blurs 0.07 λ₀ wide | 1.459 | 1.459 |
| Atoms 0.12 λ₀ apart, with springs to match | 1.497 | 1.497 |

Every run is within 0.2% of the sum. The one that is furthest off has waves 0.8 λ₀ long. There the grid also stirs up very short ripples, about 0.1 λ₀ long, that swing at the same rate as the light. With blurs 0.05 λ₀ wide those ripples were strong enough to spoil the reading, so we made the blurs wider.

**A fault we found on the way.** At first the electrons jumped in turn, forwards through the block and then backwards. Light then came out 0.4% too fast, however short the steps. Taking turns that way sets them jumping to and fro. Now they all jump at once, each feeling half of what the others' jumps do.

## What this doesn't show

- **Fleming's torque.** He says the pairs in glass resist more, with a stronger van der Waals torque. In our runs they pull back less, because the electrons have taken over part of the tilt. We agree with him that nothing is caught, that the pairs feel both the light and the atoms, and that this is what changes the speed.
- **Light speed itself.** Fleming hopes to work it out from the torque. Here light speed in empty space is what we measure everything else by. What comes out is only how much slower glass makes it.
- **Anything new about glass.** Physicists have explained it this way for more than a century. What is new is only that our electrons have no mass and move in jumps.
