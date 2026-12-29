# What happens when two of our electrons meet?

In [Charge and spin in one](both.md) we found the nearest thing to an electron that we have, a charge with a wave in its middle. In [Push it along](along.md) it did nearly all that a real electron does when you push it. Here we put two of them next to each other and let go.

**A plus and a minus pull each other, meet, and wipe each other out, and nearly all of their energy goes off as light and other waves. An electron and its opposite, a positron, turn into light too. From far off, two that are alike push each other away, as hard as Coulomb's law says.**

**But if two with a charge as weak as an electron's come within about 9 pm of each other, they pull each other in and melt into one, like two drops of water. Real electrons never do that. So something is still missing that keeps two electrons from being in the same place.**

Run it with `python -m sim.williamson_fleming.meet`. It takes about an hour, and needs a graphics card. The lab's "When two meet" tab works live by the same rules, for strong charges, with its own solver (`meet_world.js`). For the electron-sized ones it shows films of these runs.

## What we did

The rules are those of [Charge and spin in one](both.md), with nothing added. Pairs stay in their places and only turn, there is a wheel between each two neighbours, and there is a wave that counts how far the pairs have turned. A plus is a place that all pairs point away from, and at a minus they all point towards it.

We took one that had settled down by itself and put it on the grid twice, at rest. We didn't tell them to pull or push.

Each of them has things that can be one way or the other:

- **its charge**, plus or minus;
- **its count**. The pairs in the wave turn and turn, and our rules never lose any of that turning. We count it as plus one if they turn one way, and as minus one if they turn the other;
- **where it is in its swing**, compared with the other one;
- **which way up it is**, and so which way its spin points.

## A plus and a minus

These two begin 6 pm apart, so that their waves just touch. If their counts are opposite, all of it can go, and nearly all of it does:

| Time, zeptoseconds | How much of their energy is still there | And of the two waves |
|---:|---:|---:|
| 0 | 100% | 100% |
| 51 | 97% | 79% |
| 102 | 72% | 28% |
| 147 | 45% | 3% |
| 198 | 24% | 1% |
| 249 | 13% | 1% |
| 332 | 7% | 1% |

What is left then is mostly waves that are still on their way out of our box.

If their counts add up, that can't be. The charges cancel, but the count has to stay somewhere. So a lump without a charge is left. 96% of their energy is still there after 332 zs, and all of the count.

## Two alike, far apart

| Who | They begin | They move, after 399 zs | Coulomb's law says |
|---|---:|---:|---:|
| Two alike | 11.2 pm apart | 0.40 pm further apart | 0.38 pm |
| A plus and a minus | 11.2 pm apart | 0.41 pm nearer | 0.39 pm |

So they push and pull as hard as real charges do, to within 6%. One thing had to be counted in. Each of ours has its charge about 3 pm to one side of its wave, and its field is lopsided as well. Two of them side by side should push each other 18% harder at this distance than two points would, and the last column has that in it. We worked it out from the field of a single one. For a real electron nobody has found anything like that.

## Two alike that touch

If they begin nearer, something else wins:

| They begin | After 133 zs they are |
|---:|---:|
| 7.2 pm apart | 3.5 pm apart |
| 7.6 pm apart | 3.5 pm apart |
| 8.0 pm apart | 3.4 pm apart |
| 8.4 pm apart | 5.8 pm apart |
| 8.8 pm apart | 8.6 pm apart |
| 9.2 pm apart | 0.01 pm nearer |
| 9.6 pm apart | 0.05 pm further apart |

So nearer than about 9 pm they pull each other in, although their charges are alike. A plus and a minus from the same distance fall together about as fast. This pull doesn't care about charge. Then they melt into one:

| How the second one differs | Their energy at the end | Their count at the end |
|---|---:|---:|
| not at all | 96% | 100.0% |
| its pairs are half a swing of the wave ahead | 96% | 100.0% |
| it is upside down, so its spin points the other way | 96% | 99.9% |
| not at all, on a coarser grid | 96% | 100.0% |

They lose a little energy as waves while the lump settles down, and hardly any of the count.

Why do they do that? Each wave sits in a hole that it has made for itself. In there the pairs hardly agree on anything, and that costs energy. If two waves share one bigger hole, that takes less than two holes. We worked out one charge with two such waves in it, and it weighs 7% less than two with one each. For an electron's weight that is some 70 keV. To push two electrons' charges to 6 pm from each other takes only about 0.24 keV, so the push can't stop them. With a strong charge the hole is small and the push is huge, and in our live runs those never get near enough.

It doesn't matter whether their pairs turn in step, or whether one of them is upside down. Real electrons have been shot at each other so hard that they came far closer than these ever are, and they stayed two. In quantum mechanics an electron is a point with a wave that says where it may be, and not a thing a few pm wide. And two electrons can't be in the same state in the same place. Wolfgang Pauli found that rule in 1925. It allows two electrons with opposite spins to be in the same place, but they don't melt into one either. Fleming finds the rule unsatisfactory, since it doesn't say what force keeps them apart (*The Zero-Point Universe*, p. 192). Nothing in our rules does any of this yet.

## Fleming's second charge

Fleming thinks that there is a second kind of charge besides the electric one, which tells matter from antimatter ("The Matter-Antimatter Dipole"). Matter pushes matter away when the two are very near, and pulls antimatter. (In *The Zero-Point Universe* it is felt as far away as the electric one.) He takes Pauli's rule to be a sign of it. It is also what he thinks keeps an electron from falling into a proton: both are matter.

Our count is like that charge in one way. It comes with two signs, it is never lost, and only things that are opposite in both charge and count can wipe each other out. We didn't put it in for that. With both kinds there are four sorts of thing, and so four ways to meet:

| Who meets | Charges | Counts | What Fleming expects when they are near | What ours do |
|---|---|---|---|---|
| Electron and positron | opposite | opposite | They pull and wipe each other out | The same |
| Electron and electron | alike | alike | They push, harder than their charges do | They melt into one |
| Electron and proton | opposite | alike | They push, and so there are atoms | They melt into a lump without a charge |
| Positron and proton | alike | opposite | They pull, once they have got past the push of their charges | Their waves wipe each other out, and two bare charges are left with 6% of the energy |

(Our "proton" here weighs as much as our electron.)

So our waves pull each other whatever their counts are. If two counts that are alike pushed each other when they are near, as Fleming's second charge would make them, that might mend both of the things that go wrong here. It is not easy, though. It has to be stronger than the pull of the holes, which is hundreds of times stronger than the push of the charges. And it must not be felt far off, or real electrons would show it. We have tried it since: [What could keep two electrons apart?](apart.md)

## How sure are we of the numbers?

- **A coarser grid** gives the same for two alike (last row of the table above).
- **The start.** Two that are next to each other have to notice each other from the first moment, or they begin with a jolt. In our first runs they did, and far-off pairs pushed the wrong way. Now we turn each one's pairs about the common direction so that it disturbs the other as little as it can, and then correct the pairs' turning a little so that magnetic field lines end nowhere.
- **The walls** of our box know what the fields of two charges should look like there, and let waves out. They stay 8 pm away from the charges in the far runs, and never less than 5 pm. Nearer walls pull on them.
- **The energy** in the runs with two far apart changes by about 0.2% in the first moments, and by less than that after.

## What is wrong with it?

- **Two that touch melt into one.** That is the worst that we know of our electron so far.
- **A plus and a minus with counts that add up fall together**, and don't make anything like an atom.
- All that is wrong with a single one ([there](both.md#where-it-falls-short)) is wrong here too.

## Sources

- R. Fleming, "The Matter-Antimatter Dipole", in this repository's `docs/papers`.
- W. Pauli, "Über den Zusammenhang des Abschlusses der Elektronengruppen im Atom mit der Komplexstruktur der Spektren", *Zeitschrift für Physik* 31, 765-783 (1925).
