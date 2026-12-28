# Can a ball keep turning without tearing the aether?

In quantum mechanics the wave of an electron is back as it was only after two whole turns. John Williamson says much the same of his electron, light on a double loop: it "returns to its starting configuration after a 720-degree rotation" (*On the nature of the photon and the electron*, 2015). And Ray Fleming suggests that an electron's spin belongs to the pairs round it and not to the particle in the middle (*Particle Spin and Magnetic Moment as Quantum Field Effects*, p. 2). So we put a ball into an aether of pairs, let it hold on to the pairs that touch it, and turned it.

**If pairs can only turn the way that the ball does, the aether winds up tighter with each turn. If they can turn any way, and each holds on to its neighbours, they come free again after every two turns, and not after one. A little shaking is enough for them to find the way. So nothing has to tear, however long the ball turns, if it doesn't turn too fast. But somebody has to keep turning it, as it gives off waves.**

Run it with `python -m sim.williamson_fleming.belt`. The lab's "Two whole turns" tab works live by the same rules, with its own solver (`belt_world.js`).

## What we assume

Pairs stay in their places and only turn. If a pair is turned differently from its neighbours, that costs energy, and the more so the greater the difference. Pairs are as hard to set going as it takes for news to go from pair to pair at light speed. Far away they stay as they are. A little random shaking stands for the aether's random light. Its strength is our choice. There are three kinds:

- **Flat.** A pair can only turn the way that the ball does, like the hand of a clock.
- **Lining up.** A pair can turn any way, and wants to point where its neighbours point, like a compass needle.
- **Holding on.** A pair can turn any way, and wants to stay as it is compared with its neighbours. For these it matters as well how a pair is turned about its own line.

We turn all pairs at the same distance from the ball alike. Then each kind takes only a few numbers for each distance, and a run takes seconds.

## Turning it slowly

The ball's rim goes at 5% of light speed. This is how much the twist holds after each turn, next to what it takes to wind up flat pairs by one turn:

| Turns | Flat | Lining up | Holding on |
|---:|---:|---:|---:|
| 0 | 0.00 | 0.00 | 0.00 |
| 1 | 1.00 | 0.00 | 1.00 |
| 2 | 4.00 | 0.00 | 0.00 |
| 3 | 9.00 | 0.00 | 1.00 |
| 4 | 16.00 | 0.00 | 0.01 |
| 5 | 25.00 | 0.00 | 1.00 |
| 6 | 36.00 | 0.00 | 0.01 |

- **Flat pairs wind up for ever.** Twice as many turns hold four times as much.
- **Pairs that line up are free after each turn.** The twist gets up to 0.42 of a flat turn, at about 0.7 turns. Then they tip over sideways and it runs out.
- **Pairs that hold on are free after two turns.** After one, their twist is as tight as that of flat pairs. From there on, tipping over sideways and going on is a shorter way out than going back. But it takes the shaking a while to find it. The twist gets up to 1.46, at 1.2 turns, before they do.

Why two? Think of every way that a thing can be turned as a place on a map. Turning the ball once goes round a loop on that map. In real space that loop can't be shrunk to nothing, but the loop that goes round twice can. After two turns the pairs have only to slide along the map to come free. You can try it with a belt: hold one end still and give the other two whole twists. Without turning that end any more, you can take out the twists by passing the belt round it. With one twist you can't.
This isn't new. Paul Dirac used to show it with strings, and in 1980 [Ernest Battey-Pratt and Thomas Racey](https://doi.org/10.1007/BF00671608) worked out, by geometry, how a ball in a medium that fills all of space can turn for ever like this. What we add is that the pairs find the way by themselves, and what it costs.

## Letting go

We turned the ball this far, held it still for a while and let it go. This is where it ended up, in turns:

| Turned by | Flat | Lining up | Holding on |
|---:|---:|---:|---:|
| 0.25 | 0 | 0 | 0 |
| 0.5 | 0 | 0 | 0 |
| 0.75 | 0 | 1 | 0 |
| 1 | 0 | 1 | 0 |
| 1.25 | 0 | 1 | 2 |
| 1.5 | 0 | 1 | 2 |
| 1.75 | 0 | 2 | 2 |
| 2 | 0 | 2 | 2 |

We ran each case 4 times with different shaking (flat pairs once), and it came out the same each time. Pairs that hold on bring the ball back to where it began after one turn or less. After a turn and a quarter they turn it on to two by themselves, and after two it stays.

## What it costs

If the ball turned slowly enough, and the pairs always took the easiest way, going round might cost nothing. Here they don't. They stay wound up until the shaking happens to tip them, then go over with a jerk that sends out waves. This is the work that it takes to turn the ball each time round, next to what it takes to wind up flat pairs by one turn, and how much twist is left when it has come round:

| The rim goes at, next to light | Lining up: work for each turn | Twist left at the end | Holding on: work for each two turns | Twist left at the end |
|---:|---:|---:|---:|---:|
| 2% | 0.24 | 0.00 | 0.66 | 0.01 |
| 5% | 0.35 | 0.00 | 1.01 | 0.01 |
| 10% | 0.50 | 0.24 | 1.41 | 0.01 |
| 20% | 0.57 | 0.29 | 1.88 | 0.91 |
| 40% | 0.65 | 0.65 | 2.30 | 1.14 |

- **It all goes off as waves.** We added up what the waves carry past the edge. In the long run that agrees with the work to within 3%.
- **The slower, the less work.**
- **If the ball turns too fast, the pairs are late.** When it has come round, they still hold much of the twist. Pairs that line up fall behind at 10% of light speed, and pairs that hold on at 20%.
- **The shaking isn't very important, as long as there is some.** With the rim at 5% of light speed pairs that hold on take 1.01. With ten times weaker shaking they tip over later and take 1.20, and with ten times stronger shaking 0.77. Our shaking has no pattern of its own, so a finer grid holds more of it. A grid with steps half to a third as wide gives 1.01. With no shaking at all the pairs would never find out that they can tip over.

## What has it to do with electrons?

- **Two turns are real.** In quantum mechanics electrons, protons and neutrons have a wave that is upside down after one whole turn, and as it was after two. You can't see that on one alone, but you can if you compare it with another. In 1975 [Helmut Rauch and others](https://doi.org/10.1016/0375-9601(75)90798-7) turned the neutrons on one side of a split beam with a magnet. After one whole turn the waves of the two halves were out of step, and after two they were in step again.
- **It is only a likeness.** In quantum mechanics it is things with half a quantum of spin, such as electrons, that need two turns. But we put that in ourselves when we let each pair hold on to how its neighbours are turned. There are no quanta in our sum.
- **It isn't Williamson's double loop.** In his electron it is the path of the light that takes two turns to close. Here it is the aether round a ball.

## What this doesn't show

- **How much spin the ball has.** Nothing here says that it must be half a quantum, or that it comes in quanta at all.
- **Why a real electron doesn't slow down.** Something would have to give back what the waves take, as random light does for [the electron in an atom](atom.md), or nothing less than a whole quantum could get away. We haven't tried either.
- **What the ball is, or why it should turn.** We turn it by hand.
- **That Fleming's pairs hold on like this.** He says that pairs resist being turned. That each wants to stay as it is compared with its neighbours, and the formula for it, is ours. He doesn't write about two turns, as far as we have found.
- **That the pattern holds together.** Pairs at the same distance are all turned alike here, so we can't see whether it would break up in some other way.
