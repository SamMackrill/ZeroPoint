# What is inside a flash of light?

Ray Fleming says that light is made of pairs of an electron and a positron. On [a single row of pairs](same.md) that worked out exactly. But a row has no room for light to swing in two ways, as real light does, and there the two halves could never part. So two questions were left. What holds a pair together in real light? And does that also give light its two ways to swing?

**In real light, pairs open, go round each other and close again. Which way they go round is which way the light turns. Nothing has to hold them, because they never have the energy to leave. They have been hit at CERN, and how they share the light's energy comes out right with nothing adjusted.**

**But they are as heavy as free ones, and Fleming says that they have no weight. And pairs that were counted make up at most half of a flash.**

Run it with `python -m sim.williamson_fleming.flash`. That takes a few seconds. In the lab it is the "Inside a flash" tab.

## What did we work out?

We took light as Maxwell has it, and an electron and a positron as Dirac's waves. Then we asked how often a pair is there. The two never have enough energy to be free, so they are there only for a while, and the more energy is missing, the more rarely.

Say that the electron has the share u of the light's energy, and a push k to one side, while the positron has the rest. Then the pair is there

α/2π² · ((u² + (1 − u)²)k² + m²) / (k² + m²)²

times, where α is 1/137 and m is the weight of an electron. We found that with the waves themselves, and it agrees with this well-known formula.

## What gives light its two ways to swing?

Each half has a spin of ½. The light has one whole unit, to the right or to the left.

- **In most pairs the two spins point against each other**, so they cancel. Then the light's unit is all in how the two go round each other: to the right in light that turns to the right, and to the left in light that turns to the left.
- **In the others both spins turn with the light.** That makes one unit too, and the two just open and close.

Among pairs wider than a tenth of ħ/mc, 74 of 100 are of the first kind. The finer you look, the more of them there are.

Fleming writes that in light that turns, "the quantum dipoles rotate around the vector that points in the direction of the photon's motion" (*Goodbye Quarks*, chapter 15). So for most of the pairs we agree.

**Light that swings up and down** is right and left at once. Then the pairs don't go round. They open along a line and close again. If the two spins cancel and both have the same share of the energy, that line is never the one along which the light swings. Taken over all pairs of the first kind, they open across the swing three times as often as along it. We didn't expect that, and we haven't held it against a reading.

## What holds the two together?

Nothing has to. A free electron and a free positron need at least 1.02 million eV. A flash of green light has 2.3 eV. So the pair can't leave. It is there on loan, for about ħ/2mc², which is 6 × 10⁻²² seconds.

Light goes 0.193 pm in that time. That is just the radius of [Williamson's loop](beat.md). It is no accident, because both are ħ/2mc.

So pairs can't open much wider than that loop is across, which is 0.386 pm.

| How wide the pair opens | Pairs for each step in width, next to small ones |
|---:|---:|
| 0.02 pm | 103% |
| 0.19 pm | 101% |
| 0.39 pm | 63% |
| 0.77 pm | 16% |

Smaller ones are all equally common: each time you look twice as finely, just as many come on top.

If the pairs came one after another, nearly three million would fit into one swing of green light. Fleming draws two. And he has them "cover their wavelength at the speed of light", so each is as long as half a wave of the light.

## Has anybody seen them?

Yes. In the LEP ring at CERN, electrons ran past light that came from other electrons. Now and then one of them hit something in that light, and a muon and its opposite flew off. (A muon is a heavy electron. It is easier to tell from everything else.) From the way that all of them went, you can work out which share of the light's energy the one that was hit had.

A pair in light with that much energy lives slowly, like everything that is fast. That is why it lasts long enough to be hit.

[The OPAL team](https://arxiv.org/abs/hep-ex/9902024) counted more than 8,000 such hits from 1990 to 1995. They sorted them by how hard the hit was, on average 3, 13.4 and 130 GeV². This is the set in the middle:

| Share of the energy | Found | Our sum |
|---:|---:|---:|
| 0–10% | 0.095 ± 0.012 | 0.122 |
| 10–20% | 0.264 ± 0.023 | 0.274 |
| 20–30% | 0.319 ± 0.027 | 0.366 |
| 30–40% | 0.428 ± 0.034 | 0.435 |
| 40–50% | 0.446 ± 0.035 | 0.501 |
| 50–60% | 0.558 ± 0.041 | 0.577 |
| 60–70% | 0.698 ± 0.050 | 0.669 |
| 70–80% | 0.770 ± 0.051 | 0.774 |
| 80–90% | 0.871 ± 0.062 | 0.871 |
| 90–97% | 0.795 ± 0.069 | 0.848 |

(What is given is F₂/α: the share, times how often it was found.)

**Nothing in our sum was adjusted.** It works out the whole encounter of the two flashes. Over all 24 readings it is off by 29, added up in squares of the errors, and chance alone makes about 24.

If the two shared the energy evenly, as on our row, it would be off by 328. If there were no pairs in light at all, by more than a thousand.

## How heavy are they?

Fleming writes that "a quantum electron-positron pair is massless". For the pair as a whole we can agree, because it goes along with the light. He also says that if it did have mass, "it would not be easily measured".

But it can be, for each half. We let the muons in light have any weight, and asked which one fits the readings.

| The muons weigh | Off by |
|---:|---:|
| 0 | 78 |
| 50 MeV | 52 |
| 80 MeV | 34 |
| 100 MeV | 29 |
| 120 MeV | 31 |
| 150 MeV | 43 |
| 200 MeV | 97 |

**The best is 103 MeV (+13 −11). A free muon weighs 105.7.** So each half seems to weigh in light what it weighs outside. Richard Nisius [found the same way](https://arxiv.org/abs/hep-ex/9912049) 113 MeV (+14 −17), from the first ten readings alone.

That matters for our electron. Whatever gives things their weight doesn't switch off for a pair that is there for only a moment.

## Is light nothing but pairs?

The finer you look, the more pairs you find. In OPAL's sharpest hits, muon pairs were about 0.7% of the light. What if we go on with the same rule, down to Planck's length, and take all kinds of pairs that have been counted?

| Pairs | Of a flash |
|---|---:|
| Electrons only | 8% |
| Muons and taus too | 22% |
| All that were counted | 49% |
| With a heavy family like Fleming's protons | 83% |

This is the same sum as in [How strong is a charge?](strength.md). There the pairs that were counted gave 67 of the 137 that a real charge needs. Here they make up 67 parts in 137 of a flash. **So two of Fleming's claims stand or fall together: that light is nothing but pairs, and that a charge is as strong as the pairs let it be.** Both need the pairs to add up to 137, and so far something is missing.

Nearly all of that lies far below what instruments can see. We only carry on with the rule.

## Can two flashes bump into each other?

On our row they ran straight through each other. In full space a pair in one flash can hit a pair in the other. That is very rare. [ATLAS saw it](https://arxiv.org/abs/2008.05355) where lead nuclei fly past each other at CERN: 120 ± 22 nb, and 78 ± 8 was worked out. That is a bit under two errors too many. We haven't done that sum ourselves.

## What is wrong with it?

- **We put light in.** Maxwell's light is there from the start, and the pairs come out of it. So we haven't made light out of pairs. We have shown how many of them there are.
- **It is not new.** Such sums have been in print for a long time, and we check ours against [a review of 1975](https://doi.org/10.1016/0370-1573(75)90009-5). New is only that we ask Fleming's questions of them.
- **OPAL's errors aren't independent of each other.** We took them as if they were. The error on our weight could be somewhat larger.
- **The picture in the lab is a picture.** How wide the pairs open, how they share the energy and which way they go is drawn by lot, as often as the sum says. The paths between are drawn, not worked out. And a real flash is far longer next to its pairs, and they are far rarer.
- **What was read are muons.** We haven't looked for such readings on electrons in light.

## What next?

On the row, an electron was light with one whole turn in it. In full space the pairs in light go round each other, on circles up to about as wide as Williamson's loop. So is there a way for them to go round in full space that can't be undone?
