# Do two slits need fields faster than light?

A photon that meets a wall with two slits makes one dot on the screen behind it. But many photons, sent one by one, make fringes, as waves would that go through both slits. Fleming says that this can only be if the photon's fields are much faster than light (*The Zero-Point Universe*, p. 146 to 149).
We let a wave of pairs spread at light speed, and let the photon's central pair go where the energy of the wave goes. **The wave goes through both slits, the central pair goes through one, nothing is faster than light, and the dots lie where the light does. If the wave spread sideways faster than light, the fringes would be further apart than they are.**

Run it with `python -m sim.williamson_fleming.slits`. The lab's "Two slits" tab sends the photons live, with its own solver (`slits_world.js`).

## What Fleming says

His photon is a row of central pairs. Each lives for half a wave and then the next one carries on. All round it other pairs turn a little too, and they are its field. He says that the field dies with the pair each time, so at light speed "the fields would only go out a half wavelength to either side of the photon's path", and "the fields, and thus the photon, could never make it through the slits" (p. 147).

But he also says that "anything in the way of the wave front can affect the movement of the central pair" (p. 45). We take that up, and drop the first idea. If each pair hands its turning on to those next to it, as in [Falling alike](drop.md), the wave doesn't end with the pair that began it. It goes on at light speed for as long as nothing stops it.

## What we did

The world is flat. The lamp sends out a pulse of about five waves. 6 waves away is a black wall with two slits, each one wave wide and 3 waves apart, and 10 waves behind that is the screen. The wave holds energy at each place, and hands it on to the next. The central pair starts out near the lamp, when and where the energy does. From then on it goes the way the energy goes, as fast as the energy goes. That is never faster than light.
Where black things take energy out of the wave, they take the central pair with the same chance.

In `hop` the central pair stays where it is while it lives. Then the next one forms as far along as the energy went meanwhile. In `straight` it takes no notice of the wave.

## Fringes

| The central pair | Photons | Dots on the screen | Out of place, in a hundred | By chance alone |
|---|---:|---:|---:|---:|
| goes where the energy goes | 100,000 | 18,533 | 3.6 | 2.3 |
| the same, with 32 cells to a wave | 100,000 | 18,382 | 3.3 | 2.4 |
| in hops of an eighth of a turn | 100,000 | 17,479 | 6.5 | 2.4 |
| in hops of a quarter | 100,000 | 18,443 | 10.3 | 2.4 |
| in hops of half a turn, as long as one of his pairs lives | 100,000 | 19,707 | 14.3 | 2.3 |
| in hops of a whole turn | 100,000 | 21,360 | 40.8 | 2.2 |
| goes straight on | 100,000 | 22,518 | 60.4 | 2.1 |
| goes where the energy goes, only the upper slit open | 100,000 | 9,149 | 3.4 | 3.3 |
| only the lower slit open | 100,000 | 9,025 | 4.5 | 3.4 |
| both open, light half a turn late in the upper one | 100,000 | 19,820 | 2.9 | 2.3 |
| both open, 16 pieces of glass by turns | 192,000 | 37,511 | 2.5 | 1.8 |

"Out of place" is how many dots would have to move for them to lie just as the light does. Even if each dot landed with the odds that the light gives, some would be out of place by chance, and the last column says how many.

- **The dots lie where the light does.** The bright place next to the middle is 3.16 waves from it. In between it is dark: only 5.6 dots for each hundred in the middle. (The dots are a little further out of place than chance explains. Shorter steps in time make that smaller, but don't quite remove it.)
- **No central pair crossed the middle** when both slits were open and alike, and none was faster than light. Each dot in the upper half came through the upper slit.
- **Without the wave there are no fringes.** Central pairs that go straight on make two stripes.
- **With one slit shut there are none either**, and dots land in places that were dark before.
- **Glass in one slit moves the fringes for all photons**, also for those that go through the other slit. If each photon finds another piece of glass there, the fringes wash out: 88 dots in the dark places for each hundred in the middle.
- **Hops as long as one of his pairs lives nearly do.** The fringes are where they should be, but 14 dots in a hundred are out of place. With hops of a whole turn 41 are. So the wave has to tell each new pair where to form, and at least about twice in a turn.

## If the field were faster

We let the wave spread sideways faster than it goes forwards.

| Speed sideways, in light speeds | Next bright place, waves from the middle | Times as far as at light speed | The square of the speed |
|---:|---:|---:|---:|
| 1 | 3.17 | 1.00 | 1.00 |
| 1.1 | 3.90 | 1.23 | 1.21 |
| 1.2 | 4.71 | 1.49 | 1.44 |
| 1.3 | 5.67 | 1.79 | 1.69 |
| 1.4 | 6.62 | 2.09 | 1.96 |
| 1.5 | 7.89 | 2.49 | 2.25 |
| 2 | 13.56 | 4.28 | 4.00 |

So the fringes move apart, about as the square of the speed. Real fringes are where light speed puts them, and people measure the wavelength of light by them. Other ways of measuring it, which count waves along the way that light goes, give the same. A field that makes the fringes can't be spreading sideways much faster than light. That says nothing about fields that don't.

## Does it take the same time?

Fleming says that a photon gets from the lamp to the middle of the screen in "the same time *t*" whether the wall is there or not (p. 146). In our runs it takes longer, by as much as the way through the slits is longer, and a bit more, since narrow slits hold light up.

| Slits this far apart | Next bright place | The way is longer by | Light came later by, in turns |
|---:|---:|---:|---:|
| 2 | 4.70 | 0.13 | 0.18 |
| 2.5 | 3.78 | 0.21 | 0.27 |
| 3 | 3.17 | 0.30 | 0.37 |
| 3.5 | 2.72 | 0.40 | 0.50 |
| 4 | 2.39 | 0.52 | 0.64 |

It has to be so. A dark fringe is where one way is half a wave longer than the other. If every way took the same time, no place would be darker than another.

## What this doesn't show

- The world is flat, and the wave only goes up and down. Light has a direction to it as well.
- We put in that all the energy of a photon goes with its central pair and makes one dot. The runs don't explain that. Real photons do so: [Philippe Grangier, Gérard Roger and Alain Aspect](https://doi.org/10.1209/0295-5075/1/4/004) sent them one by one to a half-silvered mirror in 1986, and the counters behind it almost never clicked together.
- The rest of the wave goes on after the photon has landed. We don't say what becomes of it.
- Two photons can be made together and measured far apart. Experiments with such pairs rule out every picture where each photon carries its own instructions and nothing goes faster than light. This is such a picture. So Fleming's fast fields may be needed there. We haven't tried that yet.
- The next bright place is nearer than it would be for two thin slits, which would put it at 3.57 waves. Light slants through the slits and comes out nearer their outer edges, and each slit sends less light to the sides.

## Whose idea is it?

The central pair and the wave of pairs round it are Fleming's. That the pair goes where the energy goes is our rule for this lab, but not a new idea. [R. D. Prosser](https://doi.org/10.1007/BF01807089) drew such lines for light at two slits in 1976, and [Milena Davidović and others](https://arxiv.org/abs/0805.3330) have worked them out since. In 2011 [Sacha Kocsis and others](https://doi.org/10.1126/science.1202218) measured the average paths of real photons behind two slits, and they look much like these. [Konstantin Bliokh and others](https://arxiv.org/abs/1304.1276) showed that what they measured is the way the energy of the light goes.
