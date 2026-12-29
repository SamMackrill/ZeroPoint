# Could Casimir's push hold a nucleus together?

Fleming calls the Casimir effect the model for every force (*The Zero-Point Universe*, ch. 3). Random light waves run through the aether every way. The aether is the same between two mirrors as outside, but the waves in it are a little weaker there. So the waves outside push the mirrors together. In chapter 25, and in *The Nuclear Force Computed as the Casimir Effect Between Spheres*, he says that this is also what holds a nucleus together.
He worked it out with a formula for balls that nearly touch, and asked for one that also holds when they don't. We did that sum. **If protons were perfect mirrors, light would pull them together with 277 newtons at a gap of 1 fm, about as hard as the nuclear force does, and it would beat the push between their charges from 1.8 fm. But real protons let nearly all light through. By our estimate that leaves less than a millionth of the pull, and it never wins.** If they stopped waves of the aether's pairs instead, the pull would come close to the nuclear force from 0.5 to 5 fm. But it would reach too far, and never turn into a push.

Run it with `python -m sim.williamson_fleming.casimir`. The lab's "Casimir's push" tab works out the plates live, with its own solver (`casimir_world.js`), and takes the balls from the sums here.

## Two plates in random light

First we let light do the pushing. It only goes to and fro here, past two thin films that stand side by side. Each film holds charges that are free to move. A wave sets them going, and they send out waves both ways. So a film turns long waves back, and lets short ones through. Random light with Planck's zero-point energies comes in from both sides. We add up how hard it pushes on each film from outside and from between them, in ℏc/λ₀².

| The plates | From outside | From between | Left over | The sum |
|---|---:|---:|---:|---:|
| 1 λ₀ apart | 5.09 | 4.99 | 0.100 ± 0.004 | 0.099 |
| 0.5 λ₀ apart | 5.09 | 4.77 | 0.327 ± 0.003 | 0.327 |
| 0.75 λ₀ apart | 5.09 | 4.93 | 0.165 ± 0.003 | 0.164 |
| 1.5 λ₀ apart | 5.09 | 5.04 | 0.053 ± 0.004 | 0.048 |
| 2 λ₀ apart | 5.09 | 5.06 | 0.032 ± 0.004 | 0.028 |
| 1 λ₀ apart, poorer mirrors | 5.09 | 5.01 | 0.080 ± 0.002 | 0.079 |
| 1 λ₀ apart, better mirrors | 5.09 | 4.98 | 0.115 ± 0.007 | 0.114 |
| 1 λ₀ apart, better still | 5.09 | 4.97 | 0.119 ± 0.012 | 0.121 |
| 1 λ₀ apart, waves a third shorter let in | 11.46 | 11.36 | 0.096 ± 0.005 | 0.099 |
| 1 λ₀ apart, waves half as long let in | 20.37 | 20.27 | 0.094 ± 0.006 | 0.098 |

After the ± is twice the error that chance leaves. "The sum" is what the push should be, from how strong the waves of each pitch are in the aether between the films.

- **What is left over pushes the plates together**, and harder the closer they are.
- **The shortest waves hardly matter.** When we let in waves half as long, light pushed 4.0 times as hard, but on both sides alike. Fleming says so too: "the vast majority of the energy is in the ultra small wavelength vacuum fluctuations and they are pushing on both sides of an object at all times" (p. 30).
- **It isn't only that long waves are kept out.** He says that waves longer than the gap don't fit between the plates. That is right, but the waves that do fit build up there until they are stronger than outside, and they push the plates apart. What is left over is the difference between the two. (Our films aren't perfect mirrors, so the waves that fit best are a little longer than they would be between perfect ones.)

## Two balls

Between balls, light also goes past the sides and round the back. There is an exact way to do that sum, by [Thorsten Emig, Noah Graham, Robert Jaffe and Mehran Kardar](https://arxiv.org/abs/0707.1862) and others. It adds up every round trip that light can make between the two. We worked it out for perfect mirrors, and for thin shells full of charges that are free to move, which let short waves through.

Two protons are 0.84 fm in radius. These are forces in newtons:

| Gap, fm | Mirrors | Shells like Fleming's | The same shells, if they stop pairs | Real protons, by our estimate | His formula | The push of their charges | Nuclear force, by Reid |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 0.2 | 102,000 | 40,700 | 13,800 | 3.0 × 10⁻³ | 63,900 | 65 | 3,440 |
| 0.5 | 4,260 | 2,450 | 1,840 | 9.1 × 10⁻⁴ | 3,530 | 48 | 1,450 |
| 1 | 277 | 192 | 324 | 1.7 × 10⁻⁴ | 359 | 32 | 386 |
| 1.5 | 45 | 34 | 108 | 4.4 × 10⁻⁵ | 90 | 23 | 132 |
| 2 | 11 | 8.7 | 48 | 1.4 × 10⁻⁵ | 33 | 17 | 59 |
| 3 | 1.3 | 1.1 | 14 | 2.0 × 10⁻⁶ | 7.6 | 11 | 18 |
| 5 | 0.06 | 0.05 | 2.8 | 1.2 × 10⁻⁷ | 1.2 | 5.2 | 2.8 |
| 10 | 6.7 × 10⁻⁴ | 5.7 × 10⁻⁴ | 0.25 | 1.3 × 10⁻⁹ | 0.08 | 1.7 | 0.05 |

**His formula** is π³ℏc R²/(720 L³ (2R + L)), for balls of radius R with a gap L. With his 0.8775 fm it gives 381 N at 1 fm, where his paper has 379. It comes from Aurel Bulgac, Piotr Magierski and Andreas Wirzba, who gave it for a simpler kind of wave and for balls that nearly touch. For light it would be twice as much there. Further out the exact pull falls below it. At about 1 fm the two happen to come close, so his number there was a good one. The pull beats the push of the charges from 1.8 fm, and not from 2.6 fm as his formula has it.

**The nuclear force** can't be measured straight away. These numbers are from Roderick Reid's fit of 1968 to how protons and neutrons bounce off each other, for two whose spins cancel out. Near 1 fm it is about as strong as the pull between our mirrors. But it changes much more slowly with distance. Light's pull is 3 times too strong at 0.5 fm, and 5 times too weak at 2 fm.

So the size that Fleming hoped for is there. How it changes with distance doesn't fit as well.

## Does the pull stop close up?

The nuclear force does. When two protons get very close, it turns into a push. Fleming knew that light's pull on mirrors only grows, up to a point where nothing could hold them apart. His way out is that a proton isn't a solid ball but an open shell, something like a rhombic triacontahedron. Waves shorter than about 0.7 fm go through it. So close up the pull would stop, "allowing Coulomb forces to dominate" (p. 195).

We tried shells like that. The pull is weaker at every distance, and it wins from 1.7 fm. But it doesn't stop. It still grows all the way in, and much faster than the push of the charges.

That is no accident. For both kinds of ball that we tried, every round trip that light makes adds to the pull, and each one fades steadily as they move apart. So the pull can only grow as they get closer. [Oded Kenneth and Israel Klich](https://arxiv.org/abs/quant-ph/0601011) showed in 2006 that light always pulls a body and its mirror image together. Something else has to keep protons apart. In his paper he says as much, and thinks of the pressure that also holds up white dwarfs and neutron stars.

## But are protons mirrors?

This is where it goes wrong. Light's pull needs both balls to answer to light. In a mirror ball an electric field pulls plus and minus to opposite sides. How strongly it does so in a real proton has been measured, by bouncing gamma rays off protons. [It is](https://pdglive.lbl.gov/view/S016EPL) 531 times less. Both balls have to answer, so that counts twice. At a gap of 1 fm that leaves about 1.7 × 10⁻⁴ N by our estimate, 1.6 million times less than between mirrors, against a push of 32 N. The estimate is a rough one so close up, but it would have to be out by 200,000 times for light to win.

"If a particle has charge and can scatter other particles, which a proton can, it will participate in the Casimir effect", Fleming writes. It does. But it is the amount that matters.

For his idea to work, there would have to be something else in the aether that protons do turn back, and that we don't notice when we shine light on them.

## What if protons stop the pairs, and not light?

His pairs of zeptons might be that. This step is ours, and it is a guess. If each pair hands its swing on to the next, as we needed for patches of light that [fall alike](drop.md), then waves of swinging pairs go through the aether too, and they have zero-point energy as light does. Say a proton's shell holds the pairs in it still. Then these waves push protons together as well.

We took the simplest kind: pairs that swing one way only, whose waves go nearly at light speed when they are short. The smallest pulse of such a wave has as much energy as an electron and a positron, 1 MeV. The shell is Fleming's: it lets waves shorter than 0.7 fm through, as before for light. We turned nothing to make it fit.

- **From 0.5 to 5 fm the pull is 0.8 to 1.3 times the nuclear force** by Reid's fit. At 1 fm it is 324 N against 386, and at 3 fm 14 N against 18.
- **But it reaches too far.** At 10 fm the nuclear force is as good as gone, and the pairs would still take away 15% of the push between the charges, and 4% at 20 fm. When slow protons bounce off each other, people have to count changes of less than 1% in that push (Leslie Foldy and Erik Eriksen, 1955). They would have seen it.
- **More energy in the smallest pulse doesn't mend that.** With 70 MeV, half of what a pion has, the pull does fade as soon as the nuclear force does. But then it is 0.7 times the nuclear force at 1 fm, and 0.3 times at 3 fm.
- **And it never turns into a push.** At 0.2 fm it is 4 times too strong.

So it isn't the nuclear force either, at least not in this simple form. That it comes so close in between may well be chance. Any push of this kind between two things as big as protons comes out at some hundreds of newtons at 1 fm, if they stop the waves well. If pairs can swing all three ways, and a proton stops them all, the pull is three times as strong. And nobody knows why a proton should hold pairs still.

## What this doesn't show

- **That nothing like it could work.** We tried light, and the simplest waves of pairs.
- **That the pairs' pull would bounce protons off each other as they do.** We only set forces side by side. To say how protons would scatter takes a sum of its own.
- **Real protons close up.** For real protons we use Hendrik Casimir and Dirk Polder's law of 1948, for bodies that are small next to the distance between them. This close it is only a rough guide. It leaves out how large they are, how they answer to short waves, and that they answer to uneven fields too.
- **Neutrons.** They answer to light about as much as protons do. So light's pull would be alike for both, as the nuclear force nearly is.
- **Balls that move.** When you throw the balls in the lab, they go as stones would, but never faster than light, with the pull and the push that they would have if they were held still. Real protons can also tunnel through the hill that their charges make.

## The sum

Take ball 1 and send a wave at it, at an imaginary pitch κ, where waves don't swing but die away. It sends back T times as much, by Gustav Mie's sum of 1908. U says how the waves of one ball look from the other. The energy of the two is

    ℏc/2π ∫₀^∞ dκ log det(1 − X²),     X = √T U √T

and the pull is how fast that goes down as they get closer. X has a row for each way that a wave can go round a ball. We write U as a sum of plane waves that die away from one ball to the other, each as e^(−κxd) with x ≥ 1, where d is from middle to middle. In that form nothing is below zero. So log det(1 − X²) is minus a sum of such waves, all with the same sign. That is why the pull can only grow as d gets smaller.

A shell of free charges answers a wave with a sheet of current. Next to a perfect mirror, T is then smaller by 1 + 1/(w I K) for magnetic waves and 1 + κ²/(w I K (½ + κI′/I)(−½ − κK′/K)) for electric ones, with the ball's radius as 1. I and K are Bessel's functions of order l + ½. A flat sheet like it turns back a fifth of light with a wavelength of 2π/w, and less of anything shorter. "Shells like Fleming's" have 2π/w = 0.7 fm.

For pairs there is only one kind of wave, and T is smaller by 1 + 1/(w I K). A wave of pitch k has ω² = Ω² + c²k², where ℏΩ is its smallest pulse. So we take √(κ² + Ω²/c²) in place of κ in T and U, and then the pull fades as e^(−2Ωd/c) on top of what it did before.

## Does it depend on our choices?

- Far apart, at a gap of 60 radii, the energy of two mirrors is that of the series of Emig and the others, to within 0.1%.
- When they nearly touch, each small piece of a ball only sees the piece across from it, and the pull is that of small plates. At a gap of 0.025 radii ours is 96% of that, and at 0.04 it is 94%, so it gets there. Shells that let short waves through come near to the pull of flat sheets like them in the same way.
- Far apart, shells pull as thin shells of free charges should, whatever they let through, to within 0.5%.
- For the simpler waves that Bulgac and the others used, our sum gives 1.012 times theirs at a gap of 0.1 radii. It should be a little over 1.
- With finer sums the pull at the smallest gap changed by less than 0.1%.
- It takes light a while to build up between the films, and longer between better mirrors. We wait until what is still missing is too little to matter: a tenth of what chance leaves, or less.
- With steps half as long, the plates 1 λ₀ apart were pushed with 0.099 ± 0.004, where it was 0.100 ± 0.004. If light of every pitch were let in, the sum would say 0.098, and not 0.099.
