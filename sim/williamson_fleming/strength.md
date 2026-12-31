# How strong is a charge?

To Ray Fleming, charge is the ability to polarise the aether. A charge is a "unit polarizer": it always lines up the same amount of the aether. Then how strong it is, the famous 1/137, only says how easily the aether's pairs let themselves be lined up. How a charge does it, he leaves open.

This study makes that picture work and then holds it against what instruments have read. It uses no quarks, since Fleming has none. Where heavy matter counts, we only take how often detectors saw it come out.

**A pair is a wave below zero and the empty place above it. A field pulls the wave a little way out of its place, and that is all that lining up means here. How far it can be pulled is just the radius of Williamson's loop.**

**A charge has been hit hard enough to see it through fewer pairs. It gets stronger, as it should. Five readings fit, but only if every kind of pair that was counted takes part. With pairs of electrons only, none fits.**

**If all of the springiness of space comes from pairs, the strength isn't ours to choose any more. Down to Planck's length, the pairs that were counted give 67 of the 137 that a real charge needs. Fleming expects a second, heavier family of pairs. If it is like the first, the two together give 113. Nobody has seen that family yet.**

Run it with `python -m sim.williamson_fleming.strength`. It takes a few seconds. In the lab's "How strong a charge" tab one pair is worked out live.

## What is a pair, and how does it line up?

In Dirac's full aether every place for a wave with an energy below zero is taken, and for each there is an empty place above zero. Those two make one pair. In a field the two mix a little. Then the middle of the wave isn't where it was: a bit of minus has moved towards a plus charge, and has left a bit of plus behind.

Two things decide how far it goes.

- **Its reach.** The most that a wave with the energy E can stray is 1/2E across its own way and 1/2E² along it, in units of ħ/mc. At rest that is 0.193 pm, the radius of the loop that Williamson and van der Mark drew (see [The loop in the beat](beat.md)). Without the trembling, a pair couldn't line up at all.
- **The gap.** To get right out, a wave has to climb 2E. For a pair at rest that is 1.022 MeV, and this can be read off: light needs at least that much to free an electron and a positron.

A steady field F holds the wave's middle F/4E³ away from its place. If the field is jerked on, the middle goes round and round instead, between nothing and twice that. If it comes on slowly, the middle just moves over.

Fleming calls what the pairs do to a charge the van der Waals torque. In his picture two charges turn round each other and get turned. In ours a wave is pulled out of its place. The gap takes the part of the torque.

## What do all of them do together?

Each pair adds its reach, squared, over its gap. Add that up for all waves whose momentum is less than some P, and it tells how springy the aether is. If the aether has no other springiness, then one over the strength of a charge is

1/α = (1/3π) (2 asinh P − 2P/E + (P/E)³/3), with E² = 1 + P²

for each kind of pair, with P in units of its own weight. More pairs share the work, each leans less, and the charge gets weaker.

We checked that in another way. We put a charge into a small space with up to 1,030 waves below zero, solved for all of them at once, and counted where the charge had gone. The two agree to six digits.

## What did the instruments read?

**How easily can a pair be pulled right out?** Let an electron and a positron meet, and count what comes out. How often is it something heavy, such as pions, kaons or protons, next to how often it is two muons? The Particle Data Group has [1,400 readings](https://pdg.lbl.gov/2022/hadronic-xsections/hadron.html) of that, from 0.3 to 189 GeV, and we took them as they are (`counted.csv`).

A hard hit pulls a pair right out, and a weak field pulls it only a little way. If one is easy, so is the other, whatever the pair is made of. This holds for anything that can't answer before it is asked. For pairs of electrons we can do the sum both ways, and it comes out the same. So the counts tell us how much the heavy pairs add, and we don't need a theory of them.

The counts have sharp peaks, where the aether rings. Fleming builds all of them from electrons and positrons in tight orbits (*Goodbye Quarks*, chapter 24): ρ, ω and φ are four pions in one, J/ψ nine, and Υ sixteen. In his picture they are the same pairs, only wound up tighter.

**Does a charge look stronger from close by?** From far off you see it through all of the pairs that it has lined up. A hard hit gets close, and fewer of them are in between. These are readings of it. The first three say by how much 1/α falls between two hits, and the last two give 1/α itself.

| Who | What they read | All pairs that were counted | Without the heavy ones | Electrons only | No pairs |
| --- | --- | --- | --- | --- | --- |
| [OPAL](https://arxiv.org/abs/hep-ex/0505072), 1.3 to 2.5 GeV/c | 0.60 ± 0.11 | **0.63** | 0.28 | 0.13 | 0 |
| [L3](https://arxiv.org/abs/hep-ex/0002035), 1.4 to 2.5 GeV/c | 0.78 ± 0.26 | **0.57** | 0.25 | 0.12 | 0 |
| [L3](https://arxiv.org/abs/hep-ex/0002035), 3.5 to 59 GeV/c | 3.80 ± 1.29 | **3.89** | **1.70** | 0.60 | 0 |
| [TOPAZ](https://doi.org/10.1103/PhysRevLett.78.424), 58 GeV | 128.5 ± 1.9 | **129.6** | 133.0 | 134.7 | 137.0 |
| [OPAL](https://arxiv.org/abs/hep-ex/0309053), 193 GeV | 126.7 ± 2.4 | **127.8** | 132.3 | 134.5 | 137.0 |

What is within two standard errors is bold. Only with all pairs do all five fit. We chose nothing to make them fit. The energies of the pairs and how often they come out were measured by others.

**Atoms say so too.** If a muon takes the electron's place in hydrogen, it runs some 200 times closer to the proton. Lasers in Switzerland read that its level 2s is [202.4 meV](https://arxiv.org/abs/1208.2637) below 2p. Pairs of electrons alone should set them 206.5 meV apart, and about 4 come off again because the proton isn't a point. Without the pairs, the two levels would be only those 4 meV apart, and the other way round.

So this much isn't only a thought: a charge polarises the aether, and the pairs do it by the right amount.

Two words of care. To get from what a detector counts to such a number, the teams had to take off other known effects, and for that they needed theory. And that a charge gets stronger from close by was known. What we add is what the pairs do when it happens.

## Does that make up all of its strength?

At the hardest hits, about 10 of the 137 were gone, give or take 2. So that much of a charge's strength has been seen to come from the pairs. Fleming's bold thought is that the rest does too. Then it has to come from finer pairs than anybody has looked at.

We don't know how fine the finest are. Many think that Planck's length, 1.6 × 10⁻³⁵ m, is the smallest that means anything. If everything goes on as it was at the last readings, then down to there one finds:

| Which pairs | Of the 137 |
| --- | --- |
| electrons only | 11 |
| and muons and taus | 30 |
| and all that was counted | 67 |
| and Fleming's heavy family | 113 |

**The heavy family** is his. In chapter 37 of *Goodbye Quarks* he expects that a proton and an antiproton can wind each other up in the same tight orbits as an electron and a positron, 1,836 times as heavy. The lightest should weigh about 194 GeV, and the next 248 and 256. If they are as easy to pull out as the light ones, they add another 47. We left out the bare pairs of protons, because those were counted already and seldom come out.

Nobody has seen that family. If its neutral member comes out as two flashes of light, as a neutral pion does, then ATLAS [looked for it](https://arxiv.org/abs/2102.13405) up to far higher energies and found nothing. So 113 is what his idea would give, not a finding.

The size comes out right to within a factor of two, with nothing chosen but where to stop. It isn't the right number. For that, with only the pairs that were counted, the finest would have to be far finer than Planck's length.

## What does it do for the electron?

A field has energy, and energy has weight. If an electron were a bare point in an empty aether, its own electric field would weigh more than the whole electron, once you count what is nearer than 1.4 fm. The hardest hits came a thousand times closer, and still found nothing but a point.

In a full aether its charge is a cloud (see [The loop in the beat](beat.md)), and then the field stays light. Even down to Planck's length it adds only 12% to the weight. So most of the weight has to come from something else: from how the pairs turn right-handed waves into left-handed ones and back. Why they do that is still open.

## How near is that to what Fleming says?

- **A charge is a unit polariser.** Here too. However many pairs there are, the charge lines up the same amount in all.
- **The strength says how easily the pairs are lined up.** Here too, and from close by one can watch it happen.
- **No quarks.** We don't need any. All that counts is how easily heavy matter comes out.
- **What a pair is.** To him it is an electron and a positron that turn round each other and soon vanish. Here it is a wave below zero and the empty place above. Nothing has to come and go. For weak fields that does the same as Dirac's wave.
- **What pushes back.** To him it is a torque between turning dipoles. Here it is the gap.

## What is still missing?

- **The right number**, and with it the rest of the pairs, if there are any.
- **Why there is a finest pair.** If there were none, ever finer pairs would share the work, and no charge would be left at all. Lev Landau pointed that out in the 1950s.
- **What the W does.** Above 161 GeV pairs of it come out too. In the accepted theory they work the other way, and would bring 1/67 back up to about 1/23. Fleming takes the W for a proton in a tight orbit, and then it should be like the others. We left it out.
- **What the heavy pairs do above 40 GeV.** From there on the counts also have what the Z does, and that isn't the work of the electric charge. So we let the rate stay at 3.9.
- **Strong fields.** Close to a charge the field is strong enough to do more than pull pairs a little way. We only did weak ones.

## Whose idea is it?

The unit polariser is Fleming's (*Fine Structure Constant as the Polarization of the Quantum Field by a Unit Charge*). He quotes Robert Dicke, who wrote in 1957 that the most striking effect of the pairs is that they make empty space polarisable. Dirac saw in 1933 that a charge must line up his sea, and Edwin Uehling worked out by how much in 1935. Yakov Zeldovich asked in 1967 whether all of electricity comes from the pairs, and [Gerd Leuchs and Luis Sánchez-Soto](https://arxiv.org/abs/1301.3923) asked it again in 2013. The readings were collected by V. V. Ezhela, S. B. Lugovsky and O. V. Zenin for the Particle Data Group.

That a pair is as long as Williamson's loop is wide, and the sum with Fleming's heavy family, are how we put these together.
