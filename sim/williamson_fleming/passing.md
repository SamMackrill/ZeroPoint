# Does gravity have to be faster than light?

Fleming says that it does, and by a lot: at least 2 × 10¹⁰ times as fast (*The Zero-Point Universe*, chapter 19). If the pull of a star took as long as its light to get to us, he says, it would point to where things were some time ago, and orbits wouldn't last.
But he also says that gravity goes from pair to pair. We tried just that, with nothing that goes faster than light. **The pull points to where a star is now, or very nearly, it goes down as 1/distance², and orbits last.**

Run it with `python -m sim.williamson_fleming.passing`. The lab's "Speed of gravity" tab works it out live, with its own solver (`passing_world.js`).

## What Fleming says, and what he leaves out

His figure 19-1 shows a planet at B that goes round a star, and gets the pull that it would have had at A, where it was a little earlier. Such a pull points a little forward along the planet's way, so it speeds the planet up. By our sum, the Earth would be twice as far from the Sun after 1201 years.
He takes the number 2 × 10¹⁰ from Tom Van Flandern, who worked out how fast such a pull would have to be if orbits are to last as they do.

The chapter begins with a passage by Arthur Eddington from 1920, about two bodies that are each drawn to where the other one was. Fleming ends the quote at "if the speed is at all comparable with that of light". In [the book](https://www.gutenberg.org/ebooks/29782) (*Space, Time and Gravitation*, p. 94) the next sentence is:

> The argument is fallacious, because the effect of propagation will not necessarily be that *S* is attracted in the direction towards *J′*. Indeed it is found that if *S* and *J* are two electric charges, *S* will be attracted very approximately towards *J* (not *J′*) in spite of the electric influence being propagated with the velocity of light.

Steve Carlip showed in 2000 how it works out in [Einstein's theory](https://arxiv.org/abs/gr-qc/9909087). Here we see how it works out for pairs.

## The rule

How slow the pairs are at a place is u, the part of their pace that they have lost. Heavy things slow the pairs near them (that is Fleming's), and things made of trapped light fall to where light is slower (see [Slow light and gravity](fall.md)). Each new pair takes over from the pair that was there before it, and from its six neighbours:

    new = old + the last change + 1.5 · (average of the neighbours − old)

That is all. In words: it goes on changing as the one before did, and is drawn to its neighbours. A star takes the same bit off the pace of the pairs in it, each time. Nothing in the rule says how pulls go down with distance, how fast the news goes, or where any star is. (The edge of our box is another matter. See [below](#does-it-depend-on-our-choices).)

A star is a soft ball, 1.4 cells wide (one standard deviation). Light goes half a cell in each generation of pairs. Lengths are in cells, and light goes one cell in a unit of time.

## A star appears

We put a star where there was none. This is when the slowness was half as big as it was going to be:

| Cells from the star | Time | With smaller cells |
|---:|---:|---:|
| 10 | 9.8 | 9.9 |
| 20 | 19.9 | 19.9 |
| 30 | 29.9 | 29.9 |

So the news goes at light speed. On a grid, a trace of it can go a whole cell in each generation, which is twice as fast. But it is only a trace: 30 cells away, 0.002% of the slowness was there 10 units of time before light from the middle of the star, and 2% was there 5 before. (Real matter can't just appear. This is only to see how the news goes.) What it leaves behind goes down as 1/distance, to within 0.3% from 8 to 40 cells away. The pull is how fast that changes, and goes down as 1/distance², as gravity does.

**If each new pair were only the average of its neighbours**, the dent would end up the same. But the news would creep, like ink in water:

| Cells from the star | Time | Time ÷ distance² |
|---:|---:|---:|
| 6 | 113 | 3.14 |
| 12 | 466 | 3.24 |
| 18 | 1059 | 3.27 |

To get as far as the Earth is from the Sun, with pairs that last as long as an electron and a positron may, and light going half a cell in that time, it would take 4.0 × 10¹⁹ years. So pairs have to hand on how things change, not only how they are.

**If pairs forget a little**, the reach is finite. Fleming thinks gravity reaches about 10²⁰ metres (p. 141), and says that the jitter of space disturbs it on the way. When each new pair forgets a little of the slowness that it takes over, the dent goes down as e^(−distance/reach)/distance instead. With a reach of 10 and of 20 cells, it stayed that way to within 5% up to 30 cells away.

## A star on the move

Now the star has always gone at one speed. We look from straight out to the side, and ask where the line of the pull crosses the star's path. 0 is where the star is now.

| Star's speed | Cells away | The pull points to | When the news left, the star was at |
|---:|---:|---:|---:|
| 10% | 10 | 0.00 | -1.00 |
| 10% | 20 | 0.00 | -2.01 |
| 10% | 30 | 0.00 | -3.02 |
| 30% | 10 | 0.00 | -3.15 |
| 30% | 20 | 0.00 | -6.29 |
| 30% | 30 | 0.00 | -9.44 |
| 50% | 10 | 0.01 | -5.77 |
| 50% | 20 | 0.15 | -11.55 |
| 50% | 30 | 0.81 | -17.32 |

The whole dent goes along with the star. Each pair takes over a change as well as a slowness, and a steady change goes on by itself.

From places ahead of the star or behind it, the pull does miss the star a little, by about its speed squared. These are 20 cells away, at 45°:

| Star's speed | From | The pull points to | Theory for waves | When the news left, the star was at |
|---:|---|---:|---:|---:|
| 10% | ahead | -0.14 | -0.14 | -2.16 |
| 10% | behind | 0.14 | 0.14 | -1.87 |
| 30% | ahead | -1.35 | -1.40 | -7.84 |
| 30% | behind | 1.36 | 1.40 | -5.04 |
| 50% | ahead | -4.57 | -4.71 | -17.19 |
| 50% | behind | 4.49 | 4.71 | -7.76 |

At 30 km/s, the Earth's speed round the Sun, speed squared is 1 × 10⁻⁸.

With averages alone the dent trails behind, like smoke. At only 3% of light speed, the pull 20 cells away points 10 cells behind the star.

## The star stops dead

Is this a trick that lets news go faster than light? No. We stopped a star that went at 30% of light speed. This is where the pull pointed, in cells from where it stopped:

| Time since | 10 cells away | 20 cells away | 30 cells away | If it had gone on |
|---:|---:|---:|---:|---:|
| 0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 8 | 2.0 | 2.6 | 2.6 | 2.4 |
| 16 | 0.0 | 5.0 | 5.3 | 4.8 |
| 24 | 0.0 | 0.1 | 7.9 | 7.2 |
| 32 | 0.0 | 0.0 | 1.6 | 9.6 |
| 40 | 0.0 | 0.0 | 0.0 | 12.0 |
| 48 | 0.0 | 0.0 | 0.0 | 14.4 |

Until light could get there from the star, the pull went on to where the star would have been, and a little further. (From then on we look at it from behind, so it misses by the speed squared, as above.)

## Two stars go round each other

This is Eddington's case. Each star turns all the time, so the news of it is always late. Each is drawn to where the pairs around it are slower, its own dent and all. They begin 20 cells apart, and go round 10 times. For comparison, we also drew each star to where the other one was.

| Speed | Apart after 10 turns | Nearer in each turn | What the waves should do | Drawn to where it was: 60 cells apart after |
|---:|---:|---:|---:|---:|
| 9.8% | 19.8 | 0.10% | 0.09% | 0.77 |
| 12.1% | 19.5 | 0.27% | 0.27% | 0.64 |
| 14.3% | 18.7 | 0.63% | 0.64% | 0.58 |
| 18.7% | 14.9 | 2.38% | 2.45% | 0.52 |

The last column is in turns. So Eddington's picture throws them apart within one turn, and with pairs they keep going round. (At the end of each half turn the gap goes up and down a little, as they don't start on quite a round orbit.)

They do come a little nearer in each turn. They send out waves of slowness, and those carry off energy. The third column is what we saw in turns 1 to 4 (later on, the fastest come nearer more quickly). The fourth is theory: how much energy should go out far away, from two points that go round steadily at the speed they had in those turns, and how much nearer that should bring them by Newton's laws. The two agree to within 3%.

We also measured the energy. We led two stars round a steady circle, and added up what went out through a box around them, 72 cells wide, and how much work it took to keep them going. Each is given as how much nearer it would bring them in a turn:

| Speed | What went out | The work it took | Theory |
|---:|---:|---:|---:|
| 10.0% | 0.11% | 0.11% | 0.11% |
| 12.5% | 0.33% | 0.32% | 0.32% |
| 15.0% | 0.80% | 0.80% | 0.81% |
| 20.0% | 3.36% | 3.35% | 3.38% |

Some of that work is against the star's own dent, which is always a little off centre. If stars don't feel their own dents, two at 15% drift out to 30 cells in 10 turns, because then nothing pays for the waves.

**They can rush through space too.** We let the two stars at 10% also go along together at 20% of light speed. After 10 turns they were 19.8 cells apart, next to 19.8 without that. And a light planet that goes round a star kept 14.0 to 14.1 cells from it when the star stayed put, and 14.0 to 14.6 when both rushed along at 20%.

Real stars come nearer like this. Two that go round each other in 8 hours were found in 1974, and [their orbit shrinks](https://en.wikipedia.org/wiki/Hulse%E2%80%93Taylor_pulsar) as Einstein's theory says. In 2017 the last waves of two such stars and a flash of gamma rays came in after more than 100 million years on the way, [1.74 ± 0.05 seconds apart](https://doi.org/10.3847/2041-8213/aa920c). That puts the speed of the waves within a few parts in 10¹⁵ of light's. If they went 2 × 10¹⁰ times as fast, they would have been here more than 100 million years before the flash.
Our waves aren't quite like those. Einstein's stretch things one way and squeeze them the other way, and carry off a different amount of energy.

## What this gives Fleming

- **How space can know where matter is.** He asks how that could be without magic (p. 143 and 144). It doesn't need to. Each pair only knows its neighbours.
- **A pull that reaches far enough.** The push from [two kinds of pairs](kinds.md) goes down too fast by our sums. Slowness that is handed on goes down as it should.
- **No need for anything faster than light.**

## What this doesn't show

- **How a star slows the pairs in it**, and how a pair could take over a change from the one before. We have only said what they do.
- **That nothing at all shows when everything rushes along.** The dent of a star on the move is a little flatter, by about its speed squared, and that makes orbits a little less round. The Sun and its planets go at 370 km/s next to the oldest light there is, and nothing of the kind shows. In relativity nothing shows, because everything else changes with speed as well, and in step: lengths, clocks, how heavy things are, and every other force. Here we only have the flatter dent, and Newton's laws for the rest. In [Do all things fall alike?](drop.md) lengths and clocks do change, if pairs hand on their swing as well as their slowness.
- **What gravity is.** Newton's law of motion is put in. So is how strong each star is.
- **Fleming's other reason for fast fields.** He says that they must get through both of two slits in time (p. 146 and 147). We look at that in [Two slits](slits.md).

## Does it depend on our choices?

- **Smaller cells.** With cells two thirds as big, the pull of a star at 30% of light speed points to within 0.002 cells of the star, seen from the side. Two stars at 15% are 19.43 cells apart after four and a half turns, and 19.50 with the usual cells.
- **The edge of the box.** Each cell at the edge takes over what was half a cell nearer to where the star was when that wave set out. So waves leave as if there were no edge. But that means that the edge does know where the star was, and that waves go down as 1/distance. So we checked that it isn't the edge that makes our results. A star that appeared in a box 240 cells wide gave the 1/distance above before anything could get back from the edge. And in a box half as big again each way, two stars at 15% were 19.40 cells apart after 5 turns, and 19.39 in the usual one.
