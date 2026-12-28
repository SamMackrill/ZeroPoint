# Can a ball keep turning without tearing the aether?

In quantum mechanics an electron is back as it was only after two whole turns. John Williamson says the same of his electron, light on a double loop: it "returns to its starting configuration after a 720-degree rotation" (*On the nature of the photon and the electron*, 2015). And Ray Fleming says that an electron's spin belongs to the pairs round it and not to the particle in the middle (*Particle Spin and Magnetic Moment as Quantum Field Effects*, p. 2). So we put a ball into an aether of pairs, let it hold on to the pairs that touch it, and turned it.

**If pairs can only turn the way that the ball does, the aether winds up tighter with each turn. If they can turn any way, and each holds on to its neighbours, they come free again after every two turns, and never after one. The pairs find the way by themselves. So nothing has to tear, however long the ball turns. But it isn't free: each time the pairs tip over, the ball gives off waves.**

Run it with `python -m sim.williamson_fleming.belt`. The lab's "Two whole turns" tab works live by the same rules, with its own solver (`belt_world.js`).

## What we assume

Pairs stay in their places and only turn. If a pair is turned differently from its neighbours, that costs energy, and the more so the greater the difference. Pairs are as hard to set going as it takes for news to go from pair to pair at light speed. Far away they stay as they are. A little random shaking stands for the aether's random light. There are three kinds:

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
- **Pairs that hold on are free after two turns.** After one, their twist is as tight as that of flat pairs. It gets up to 1.46, at 1.2 turns, before they tip over.

Why two? Think of every way that a thing can be turned as a place on a map. Turning the ball once goes round a loop on that map. In real space that loop can't be shrunk to nothing, but the loop that goes round twice can. After two turns the pairs have only to slide along the map to come free. You can try it with a belt: hold one end still and give the other two whole twists. Without turning that end any more, you can take out the twists by passing the belt round it. With one twist you can't.
This isn't new. Paul Dirac used to show it with strings, and in 1980 [Ernest Battey-Pratt and Thomas Racey](https://doi.org/10.1007/BF00671608) showed that a ball in a medium that fills all of space can turn for ever like this. What we add is that the pairs find the way by themselves, and what it costs.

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

If the ball turned slowly enough, and the pairs always took the easiest way, going round might cost nothing. Here they don't. They stay wound up until the shaking happens to tip them, then go over with a jerk, and what they held goes off as waves. This much is lost each time round, next to what it takes to wind up flat pairs by one turn:

| The rim goes at, next to light | Lining up, each turn | Holding on, each two turns |
|---:|---:|---:|
| 2% | 0.24 | 0.66 |
| 5% | 0.35 | 1.00 |
| 10% | 0.49 | 1.38 |
| 20% | 0.57 | 1.99 |
| 40% | 0.62 | 2.28 |

The slower, the less. With the rim at 5% of light speed, pairs that hold on lose 1.00. With ten times weaker shaking they lose 1.19, as they tip over later, and with ten times stronger shaking 0.76. A finer grid gives 1.00. With no shaking at all they would never find out that they can tip over.

## What has it to do with electrons?

- **Two turns are real.** In 1975 [Helmut Rauch and others](https://doi.org/10.1016/0375-9601(75)90798-7) turned the neutrons on one side of a split beam with a magnet. After one whole turn the waves of the two halves were out of step, and after two they were in step again. Electrons and protons are like that as well.
- **It leaves room for half a quantum of spin.** In quantum mechanics the wave of a thing that turns has to fit on to itself. If one turn brings everything back, only whole quanta fit. If it takes two, halves fit as well, and an electron has half a quantum. An aether whose pairs only line up would leave room for whole quanta only.
- **It isn't Williamson's double loop.** In his electron it is the path of the light that takes two turns to close. Here it is the aether round a ball.

## What this doesn't show

- **That an electron has half a quantum of spin.** Pairs that hold on allow it. They don't demand it.
- **Why a real electron doesn't slow down.** Something would have to give back what the waves take, as random light does for [the electron in an atom](atom.md). Or nothing less than a whole quantum could get away. We haven't tried either.
- **What the ball is, or why it should turn.** We turn it by hand.
- **That Fleming's pairs hold on like this.** He says that pairs resist being turned. That each wants to stay as it is compared with its neighbours, and the formula for it, is ours. He doesn't write about two turns, as far as we have found.
- **That the pattern holds together.** Pairs at the same distance are all turned alike here, so we can't see whether it would break up in some other way.
