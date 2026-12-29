# Does our electron do what a real one does when you push it?

In [Charge and spin in one](both.md) we found the nearest thing to an electron that we have: a charge with a wave hiding in its middle, which has to go round twice and so has a spin of ½. But it only sat there. Here we push it along with an electric field and let it go.

**It goes on by itself, and no pair goes along with it. The pairs stay where they are, and each place hands the pattern on to the next. The faster it goes, the more energy it has, the slower its clock runs and the shorter it gets, as Einstein says of an electron. Its clock is the wave.**

**And once it moves, its wave has stripes. Louis de Broglie said in 1924 that a moving electron must have a wave like that, and John Williamson and Martin van der Mark showed in 1997 that light going round in an electron would make it. Ours comes close: with our usual rules the stripes are 13% too wide, and with the other rules that we tried it would be 8% to 16%.**

**What is still wrong: with a charge as weak as an electron's it is lopsided, and a real electron isn't.**

Run it with `python -m sim.williamson_fleming.along`. It takes about two hours and a graphics card. The lab's "Push it along" tab works live by the same rules, for strong charges, with its own solver (`along_world.js`). For the electron-sized one it shows cuts from these runs.

## What we did

The rules are those of [Charge and spin in one](both.md), with nothing added: pairs that stay in their places and only turn, a wheel between each two neighbours, and a wave that counts how far the pairs have turned. We put the finished thing into full space, on a grid that steps along with it. Then two plates far away make an even electric field. It pushes the charge as it would push an electron. We turn it up and down gently, switch it off, and watch for a long time.

The walls of our box know how the field of a charge looks that goes by at that speed, so they don't hold it back much.

## Does it go on by itself?

| Charge, next to an electron's | Pushed | Speed, of light's | It went on for so many of its radii | Speed kept | Its energy grew by | Einstein says | Its clock ran at | Einstein says | It was as long as | Einstein says |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1.0 | along its spin | 20.7% | 8 | 100.2% | 2.2% | 2.2% | 97.7% | 97.8% | 98% | 98% |
| 1.0 | along its spin | 40.6% | 15 | 100.1% | 9.5% | 9.4% | 91.2% | 91.4% | 91% | 91% |
| 1.0 | along its spin | 50.0% | 9 | 99.7% | 15.9% | 15.5% | 86.3% | 86.6% | 86% | 87% |
| 4.6 | across | 20.2% | 22 | 99.9% | 2.3% | 2.1% | 97.9% | 97.9% | 97% | 98% |
| 4.6 | across | 39.5% | 43 | 99.7% | 9.5% | 8.8% | 92.0% | 91.9% | 89% | 92% |
| 4.6 | along its spin | 19.8% | 22 | 98.5% | 2.4% | 2.0% | 98.0% | 98.0% | 98% | 98% |
| 4.6 | along its spin | 37.5% | 41 | 98.1% | 8.7% | 7.9% | 92.8% | 92.7% | 92% | 93% |
| 21 | across | 20.9% | 41 | 103.2% | 2.2% | 2.3% | 97.6% | 97.8% | 97% | 98% |
| 21 | across | 42.3% | 83 | 102.0% | 10.2% | 10.3% | 90.1% | 90.6% | 89% | 91% |
| 21 | along its spin | 20.9% | 41 | 103.1% | 2.5% | 2.3% | 97.6% | 97.8% | 97% | 98% |
| 21 | along its spin | 41.9% | 83 | 101.3% | 10.4% | 10.2% | 90.3% | 90.8% | 89% | 91% |

Its radius here is the average distance of the wave from the middle. "Speed kept" compares the second half of the time with the first.

- **It goes on.** In no run did the speed change by more than 3.2% from the first half to the second, and nothing pushed it. The electron-sized one kept its speed to within 0.3%. Small, strongly charged ones got up to 3.2% faster, and the others up to 2% slower, with nothing to push them. We haven't looked into why.
- **It has the energy that Einstein says**, to within 0.8%, **and its clock runs as slowly as he says**, to within 0.5%. We count how often the pairs in the wave turn, next to one at rest.
- **It gets shorter**, by about as much as he says. The strong charges, whose waves are only a few grid steps wide, get up to 3% shorter than they should.
- **It keeps its spin** to within 0.01%.
- **Pushed across its spin, a strongly charged one also goes a little to one side**, at right angles to both, by up to 7% of the way. We haven't looked into why.

We didn't put Einstein's rules in, but we can't claim them as a surprise either. Our rules have one speed in them, that of light, and nothing in them says what is at rest. Whatever is made by rules like that has to do as Einstein says when it moves. The grid is the only thing that knows what is at rest, and it is what spoils the numbers a little. What we didn't know beforehand is whether the thing holds together while it is pushed, and it does.

That is also how Hendrik Lorentz saw it: there is an aether at rest, but clocks and rulers change when they move through it, so nobody can tell. Fleming takes over equations that say the same (*The Zero-Point Universe*, p. 173). See [Aether wind](wind.md).

## Nothing goes along but the pattern

Each pair stays in its place. When the charge comes by, it turns, and turns back, and then the charge is somewhere else. Fleming says that zeptons vanish and hand on their state to new ones. We don't have that here. Our pairs last. But it is the same in one way: what we call an electron is a pattern, and it goes from place to place without anything that goes along.

Fleming puts some words of Lorentz from 1906 at the head of his chapter 22. They fit what we see here very well. Lorentz suggests

> thinking of the particles of matter as of some local modifications in the state of the ether. These modifications may of course very well travel onward while the volume-elements of the medium in which they exist remain at rest.

## The wave of a moving electron

At rest the wave swings everywhere in step. If the whole goes along, that can't be. The wave in front has to be behind that at the back, by more the faster it goes. So at any moment there are stripes across its path. This follows from Einstein's rules for anything that swings.

De Broglie got to his wave that way. He said that an electron at rest must have a clock in it that swings as often as its weight says, and that its stripes are then h/p wide, Planck's constant divided by its momentum. In 1927 Clinton Davisson and Lester Germer, and George Thomson, found that wave. What the clock is made of, nobody knows. Williamson and van der Mark say that it is the light that goes round in the electron ([1997](https://fondationlouisdebroglie.org/AFLB-222/MARK.TEX2.pdf), pp. 150-151). In ours it is the wave in the middle of the charge.

| Speed, of light's | Our stripes, pm | De Broglie's, pm | Ours are too wide by |
|---:|---:|---:|---:|
| 20.7% | 13.0 | 11.5 | 13% |
| 40.6% | 6.1 | 5.5 | 12% |
| 50.0% | 4.7 | 4.2 | 11% |

They are too wide because the wave doesn't make up all of the weight. De Broglie's width comes out only if all of the energy is in what swings. In ours, some of it is in the pairs that make room for the wave. With the nine sets of rules in [Charge and spin in one](both.md) that would make the stripes 8% to 16% too wide. None of them gets it right.

Those others are worked out from one at rest: we only pushed electrons with our usual rules. We also tried it with the rules that make the magnet about right. In those the pairs agree again within less than one step of our grid, and the charge got stuck between two places of it. That needs a far finer grid than we can run.

Three things to know about this:

- The wave swings once while its pairs turn twice, since it counts turns by halves. So we compare the stripes of the wave, and not those of the pairs, which are half as wide.
- We can only see where the wave is in its swing by the pairs in it: how far has each turned, next to the one at the same place at rest? In the middle of an electron-sized one hardly any pairs are left to tell by, so we go by the rim. We first tried to follow the wave straight through the middle, from place to place and by the wheels. That gives stripes 80% too wide, but it leaves out what the wheels themselves do there, and isn't what somebody outside would see.
- As before we put in that there is one quantum of the wave.

Our wave ends where the electron ends, a few pm from its middle. At 21% of light speed one stripe is wider than all of it. A real electron's wave shows over far greater lengths, when it goes through two slits for instance. How that would come about here is open. Perhaps the pairs all round take part, as in [Two slits](slits.md).

## Push it across its spin

As the electron-sized one is lopsided, with its charge at one end of the line that it spins about, the plates pull on that end. We pushed one gently across that line all the time:

| Time, 10⁻²¹ s | How far it went, pm | How far its spin has tipped |
|---:|---:|---:|
| 0 | 0.0 | 0° |
| 120 | 0.1 | 8° |
| 240 | 0.6 | 21° |
| 360 | 1.7 | 34° |
| 480 | 3.3 | 46° |
| 599 | 5.3 | 59° |
| 719 | 7.9 | 73° |
| 839 | 10.9 | 87° |
| 959 | 14.4 | 99° |
| 1079 | 18.3 | 113° |
| 1199 | 22.6 | 127° |

It goes the way of the push, faster and faster, and meanwhile the line that it spins about swings round, at right angles to the push. A leaning top does the same: pull it over, and it goes round instead of falling. From how strong the field is, how far off the charge sits and how much spin there is, it should have swung by about 120° at the end, and it swung by 127°. A real electron's spin does nothing of the kind in an electric field. That is exactly how people look for a charge that sits off the middle, and they have found none.

## How sure are we of the numbers?

The same electron on a coarser grid:

| Step of the grid, pm | Speed | Energy | Einstein says | Clock | Einstein says | Length | Einstein says | Stripes too wide by |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.16 | 20.7% | 2.2% | 2.2% | 97.7% | 97.8% | 98% | 98% | 13% |
| 0.16 | 40.6% | 9.5% | 9.4% | 91.2% | 91.4% | 91% | 91% | 12% |
| 0.20 | 19.8% | 1.8% | 2.0% | 97.9% | 98.0% | 98% | 98% | 10% |
| 0.20 | 39.0% | 8.7% | 8.6% | 91.8% | 92.1% | 91% | 92% | 10% |

On a grid, nothing can be handed on in steps shorter than one place. The smaller the thing is next to those steps, the more that holds it back. Here the coarser grid changes little, and the stripes come out a few parts in a hundred narrower on it. The small waves of strong charges lose themselves to ripples as short as the grid can hold if they go faster than about half of light speed. So we didn't push those past 40%.

## What is wrong with it?

- **It is lopsided**, with a charge as weak as an electron's. See [there](both.md#its-charge-sits-at-one-end).
- **Its stripes are too wide**, by 13% with our usual rules.
- **We put in its weight, its charge and one quantum**, and the two rules that hold the wave, as before.
- **We haven't let two meet yet.**

## Sources

- J. G. Williamson and M. B. van der Mark, "Is the electron a photon with toroidal topology?", *Annales de la Fondation Louis de Broglie* 22, 133-160 (1997). Pages 150-151 are about de Broglie's wave.
- L. de Broglie, "Recherches sur la théorie des quanta", thesis, Paris (1924).
- C. Davisson and L. H. Germer, "Diffraction of electrons by a crystal of nickel", *Physical Review* 30, 705-740 (1927).
- R. Fleming, *The Zero-Point Universe*.
