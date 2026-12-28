# Why doesn't an electron fall into its nucleus?

An electron going round a nucleus should give off light. That takes energy, so it should spiral in, and quickly. Real ones don't. Here we put the charge with no mass from [What keeps a charge going?](inertia.md) near a nucleus
and see what it does. By itself it falls in. Add random light and it is jolted about in a cloud instead, and it stays up. With weak light the cloud comes out
roughly as big as quantum mechanics says it should be. How close it comes depends on which waves of light we let in, and we chose those.

This is ordinary 3D space. Lengths are in λ₀ and times in T₀, so light speed is 1. Run it with `python -m sim.williamson_fleming.atom`. The lab's "Electron and nucleus" tab works it out live, with its own solver (`atom_world.js`).

## What Fleming says, and what is ours

Fleming came to zero-point energy through Hal Puthoff, whose 1987 paper argued that it keeps the hydrogen atom from collapsing. That paper "was not convincing to me since it failed to address the force opposing electrostatic attraction" (*The Zero-Point Universe*, ch. 1).

Near the end of the book, in "A Few Afterthoughts", he has an idea of his own. The positron of a pair may annihilate the atom's electron, and the pair's electron is left "some place near the nucleus, still in orbit".
"What if this happens repeatedly, many times per second? Then we would have a probabilistic cloud of electron locations, matching our observations." *Quantum jumps* takes this further: an electron can move from place to place within its cloud without taking in energy or giving any off.

So we use the rule from the last study. The electron has no mass put in. Its inertia comes from the pairs it has to turn. Every 0.02 T₀ it jumps the way the pairs pull it, just far enough that the energy stays what it was. Nothing in Fleming says that the pair which takes over must lie the way the electron is pulled.
So we also try a second rule, where chance decides the direction of each jump, and only the distance is set by the energy.

Ours, too:

- **The random light.** Each wave has half a quantum on average, as in Max Planck's zero-point energy. We put it in by hand and choose how big a quantum is. Light fades slowly, as if far-off matter soaked it up, and as much is given back at random.
- **The waves we leave out.** Random waves shorter than about 1.25 λ₀ are faded out. This matters, as we will see.
- **The two charges.** The nucleus is held still and has 0.125 of the electron's charge. Both are round blurs, 0.12 λ₀ wide. That is wider than the cloud.
- **Weak pairs.** The pairs line up only a little, so they answer in proportion and light doesn't act on light. Then the field is a sum of plain waves, each swinging by itself between jumps. The waves are those that fit a box 5 λ₀ wide. The pull between the two charges is that of open space.

## Without random light it falls in

We push the electron sideways until it is just fast enough to go round, 0.6 λ₀ out. It swings out a little, goes round about twice, shedding light, and drops to the nucleus. After 19 T₀ it never again gets further out than 0.1 λ₀. In a box 8 λ₀ wide in place of 5, where light is lost five times as slowly, that takes 24 T₀.
If chance picks which way it jumps, it takes 9 T₀. That is one run, and others will differ.

## With random light it hovers

It doesn't settle. Random light keeps jolting it outwards and the nucleus keeps pulling it back. We followed 16 electrons for 600 T₀ in each run, and counted from 60 T₀. An electron has got away once it is 2 λ₀ off, and then we stop counting it. The size is how far off the electron is on average, over all the time that electrons were still there. Quantum mechanics is worked out for the same pull, the electron's inertia and the same size of quantum.

| Size of a quantum (Planck's constant over 2π) | Quantum mechanics, λ₀ | The way the pairs pull | Any way, by chance |
|---:|---:|---:|---:|
| 0.0005 | 0.043 | 0.044 | 0.037 |
| 0.001 | 0.061 | 0.062 | 0.053 |
| 0.002 | 0.088 | 0.091 | 0.074 |
| 0.003 | 0.11 | 0.12 | 0.092 |
| 0.004 | 0.13 | 0.15 (2 of 16 got away) | 0.11 |
| 0.006 | 0.17 | 0.28 (13 of 16 got away) | 0.14 |
| 0.01 | 0.24 | all got away | 0.26 (6 of 16 got away) |

Up to 0.002 the first rule comes within 4% of quantum mechanics, though we chose which waves to leave out (see below). So does the spread: the share of the time at each distance overlaps what quantum mechanics gives by 96% or more.
Half a quantum for each wave is all we took from quantum mechanics.

Stronger light makes the cloud too big, and then electrons get away. That starts where the cloud reaches out of the blur, to where the pull falls with the square of the distance.

## Don't read too much into the match

**For weak light this had to come out about right.** Near its middle a blurred nucleus pulls like a spring. It has been known since the 1960s that half a quantum of random light in each wave gives an ordinary electron on a spring the cloud that quantum mechanics gives it.
What is new here is only that it also works for an electron with no mass that moves in jumps.

**We chose the waves that come close.** We tried several shortest waves for this nucleus, and kept 1.25 λ₀ for the main runs knowing that it comes near quantum mechanics. So the 4% above isn't a prediction. For a spring and weak light we can work out our own answer exactly, jump by jump, for an electron that goes the way it is pulled. This table has the size of the cloud over that of quantum mechanics, for different shortest waves:

| Nucleus's charge | 2 λ₀ | 1.25 λ₀ | 0.8 λ₀ | 0.6 λ₀ | every wave |
|---:|---:|---:|---:|---:|---:|
| 0.06 | 0.93 | 1.14 | 1.39 | 1.54 | 1.78 |
| 0.125 | 0.85 | 0.99 | 1.13 | 1.23 | 1.38 |
| 0.25 | 0.71 | 0.89 | 1.03 | 1.13 | 1.28 |
| 0.5 | 0.49 | 0.75 | 0.93 | 1.05 | 1.24 |

Our usual atom has 0.125 and 1.25 λ₀. Other choices give anything from about half the right size to nearly twice. No one choice suits every nucleus. In a real atom light acts on the electron far more weakly than here, and short waves matter much less.

**The mass isn't quite fixed.** Quantum mechanics treats the electron as having one mass, so we used its inertia when pushed slowly. But the pairs take time to turn. Shaken as fast as it swings in our usual nucleus, the electron has 14% more inertia. That alone would change the size by about 3%, so a closer match than that means little.

**With every wave let in, the light is too strong for the electron.** At a quantum of 0.002 it is then as strong as the electron's own field nearby, and every electron gets away. With weaker light, those that go the way they are pulled stay, in a cloud 1.5 to 1.9 times the right size.

**It isn't hydrogen.** Both charges are wider than the cloud, and the electron gets away once the cloud outgrows them. Others have lost the electron too, with an ordinary one that has its own mass, in random light. In 2003 a flat calculation looked like hydrogen ([Cole and Zou](https://arxiv.org/abs/quant-ph/0307154)). In 2015 longer ones in 3D always lost the electron in the end
([Nieuwenhuizen and Liska](https://arxiv.org/abs/1502.06856)).

## Which way does it jump?

Nothing in Fleming says that the pair which takes over must lie the way the electron is pulled. So we let chance pick the direction of each jump. The jump still goes just as far as keeps the energy the same.

Near a nucleus such an electron still hovers in a cloud. It is 19% smaller than the other one if it jumps every 0.02 T₀, and 9% smaller if it jumps every 0.0025 T₀. It bears stronger light before it gets away.

With no nucleus near, we push it for 2 T₀ and let go. This is how far it is from where it started after 60 T₀, along the push. For the chance rule it is the average of 12 electrons.

| A jump every | Any way, by chance, λ₀ | The way the pairs pull, λ₀ |
|---:|---:|---:|
| 0.02 T₀ | 0.25 ± 0.04 | 10.1 |
| 0.01 T₀ | 0.61 ± 0.11 | 10.1 |
| 0.005 T₀ | 1.06 ± 0.11 | 10.1 |
| 0.0025 T₀ | 2.04 ± 0.17 | 10.1 |
| 0.00125 T₀ | 3.67 ± 0.23 | 10.1 |

If it jumps every 0.02 T₀, the chance rule soon stops it. But each time we halve the wait it gets about twice as far. An electron that goes the way it is pulled gets just as far however often it jumps.
So if the jumps come often enough, it may not matter which way each one goes: the charge would coast all the same. That would suit Fleming's picture, where a pair can lie any way. We can't say for sure. At our shortest wait the chance rule still gets only 36% as far.

The clouds can't tell us which rule is right, because their size depends on the waves we let in.

## What the size depends on

| Runs | Quantum mechanics, λ₀ | The way the pairs pull | Any way, by chance |
|---|---:|---:|---:|
| Our usual atom | 0.088 | 0.091 | 0.074 |
| Leaving out waves shorter than about 2 λ₀ | 0.088 | 0.075 | 0.053 |
| Letting in waves down to about 0.8 λ₀ | 0.088 | 0.12 | 0.11 |
| Letting in waves down to about 0.6 λ₀ | 0.088 | 0.16 (4 of 16 got away) | 0.16 (1 of 16 got away) |
| Letting in every wave | 0.088 | all got away | all got away |
| Box 4 λ₀ wide | 0.089 | 0.093 | 0.072 |
| Box 7 λ₀ wide | 0.087 | 0.089 | 0.076 |
| Light lost half as fast | 0.088 | 0.093 | 0.071 |
| Light lost twice as fast | 0.088 | 0.091 | 0.076 |
| Finer detail in the electron's own field | 0.088 | 0.090 | 0.073 |
| Starting further off | 0.088 | 0.091 | 0.074 |
| Nucleus with 0.06 of the electron's charge | 0.11 | 0.16 | 0.11 |
| Nucleus with 0.25 of the electron's charge | 0.073 | 0.065 | 0.055 |
| Nucleus with 0.5 of the electron's charge | 0.061 | 0.045 | 0.040 |
| A jump every 0.0025 T₀ | 0.088 | 0.089 | 0.081 |
| A jump every 0.005 T₀ | 0.088 | 0.091 | 0.078 |
| A jump every 0.01 T₀ | 0.088 | 0.092 | 0.077 |
| A jump every 0.1 T₀ | 0.088 | 0.088 | 0.062 |
| A jump every 0.2 T₀ | 0.088 | 0.089 | 0.056 |
| A jump every 0.3 T₀ | 0.088 | 0.085 | 0.061 |
| A jump every 0.5 T₀ | 0.088 | 0.017 | 0.040 |
| Every wave let in, and a quantum of 0.00025 | 0.030 | 0.045 | 0.060 |
| Every wave let in, and a quantum of 0.0005 | 0.043 | 0.068 | 0.094 |
| Every wave let in, and a quantum of 0.001 | 0.061 | 0.12 | 0.20 (2 of 16 got away) |

Most of these numbers are good to 1 or 2%. The biggest clouds, and those that electrons got away from, are rougher. With the first rule the box, how fast light is lost and where the electron starts hardly matter, and nor does the time between jumps while it is short. For both rules the shortest waves matter. So does the time between jumps once it is a good part of 0.44 T₀, which is how long the pairs' fastest swing takes.

## How sure is it?

- **Each jump has to be solved closely.** What pulls the electron is taken half way along the jump, so the jump is an equation. Our first version solved it roughly. Then electrons got away that shouldn't have, and we nearly wrote that random light can't hold them in 3D. Now the energy stays the same to better than 1 part in 100 of the electron's own, over 20 T₀.
- **Each jump has to keep the energy.** An earlier version took 2% off every jump, to stop them going long and short by turns. That lost energy, and with the chance rule it lost more than the electron's own in 20 T₀. A review caught it. We have made every run again without it.
- **A test with a known answer.** On a spring, and in weak light, we can work out how far off the electron should be. The runs come within 0.6% of it, for two choices of the shortest wave.
- **Two solvers.** The one in the browser is written separately. Thrown with no random light, the electron is in the same place in both, to within 0.001 λ₀ for the first 18 T₀. With random light the clouds agree to within the spread between runs.

## What this doesn't show

It doesn't say where the random light comes from, or how big a quantum should be. It doesn't explain why light should come in quanta at all. And we haven't tried an electron that jumps between shells, which Fleming also describes.
