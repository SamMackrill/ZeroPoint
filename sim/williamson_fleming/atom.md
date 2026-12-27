# Why doesn't an electron fall into its nucleus?

An electron going round a nucleus should give off light. That takes energy, so it should spiral in, and quickly. Real ones don't. Here we put the charge with no mass from [What keeps a charge going?](inertia.md) near a nucleus
and see what it does. By itself it falls in. Add random light and it is jolted about in a cloud instead, and it stays up. With weak light the cloud comes out
roughly as big as quantum mechanics says it should be. How close it comes depends on which waves of light we let in, and we chose those.

This is ordinary 3D space. Lengths are in λ₀ and times in T₀, so light speed is 1. Run it with `python -m sim.williamson_fleming.atom`. The lab's "Electron and nucleus" tab works it out live, with its own solver (`atom_world.js`).

## What Fleming says, and what is ours

Fleming came to zero-point energy through Hal Puthoff, whose 1987 paper argued that it keeps the hydrogen atom from collapsing. That paper "was not convincing to me since it failed to address the force opposing electrostatic attraction" (*The Zero-Point Universe*, ch. 1).

Near the end of the book, in "A Few Afterthoughts", he has an idea of his own. The positron of a pair may annihilate the atom's electron, and the pair's electron is left "some place near the nucleus, still in orbit".
"What if this happens repeatedly, many times per second? Then we would have a probabilistic cloud of electron locations, matching our observations." *Quantum jumps* takes this further: an electron can move from place to place within its cloud without taking in energy or giving any off.

So we use the rule from the last study. The electron has no mass. Every 0.02 T₀ it jumps the way the pairs pull it, just far enough that the energy stays what it was. Nothing in Fleming says that the pair which takes over must lie the way the electron is pulled.
So we also try a second rule, where chance decides the direction of each jump, and only the distance is set by the energy.

Ours, too:

- **The random light.** Each wave has half a quantum on average, as in Max Planck's zero-point energy. We put it in by hand and choose how big a quantum is. Far-off matter soaks up light, and gives it back at random.
- **The waves we leave out.** Random waves shorter than about 1.25 λ₀ are faded out. This matters, as we will see.
- **The two charges.** The nucleus is held still and has 0.125 of the electron's charge. Both are round blurs, 0.12 λ₀ wide. That is wider than the cloud.
- **Weak pairs.** The pairs line up only a little, so they answer in proportion and light doesn't act on light. Then the field is a sum of plain waves, each swinging by itself between jumps.

## Without random light it falls in

We throw the electron just fast enough to go round, 0.6 λ₀ out. It goes round about twice, shedding light, and drops to the nucleus. After 19 T₀ it never again gets further out than 0.1 λ₀. In a box 8 λ₀ wide in place of 5, where light is lost five times as slowly, that takes 23 T₀.
If chance decides which way it jumps, it takes 9 T₀.

## With random light it hovers

It never settles. Random light jolts it outwards as often as the nucleus pulls it back. We followed 16 electrons for 600 T₀ in each run, and counted from 60 T₀. The size is how far off the electron is on average. Quantum mechanics is worked out for the same pull, the electron's inertia and the same size of quantum.

| Size of a quantum (Planck's constant over 2π) | Quantum mechanics, λ₀ | The way the pairs pull | Any way, by chance |
|---:|---:|---:|---:|
| 0.0005 | 0.043 | 0.043 | 0.034 |
| 0.001 | 0.061 | 0.062 | 0.048 |
| 0.002 | 0.088 | 0.090 | 0.068 |
| 0.003 | 0.11 | 0.12 | 0.085 |
| 0.004 | 0.13 | 0.15 (1 of 16 got away) | 0.099 |
| 0.006 | 0.17 | 0.27 (12 of 16 got away) | 0.13 |
| 0.01 | 0.24 | all got away | 0.20 (1 of 16 got away) |

Up to 0.002 the first rule comes within 3% of quantum mechanics. So does the spread: the share of the time at each distance overlaps what quantum mechanics gives by 96% or more.
We put in half a quantum for each wave, but nothing else from quantum mechanics.

Stronger light makes the cloud too big, and then electrons get away. That starts where the cloud reaches out of the blur, to where the pull falls with the square of the distance.

## Don't read too much into the match

**For weak light this had to come out about right.** Near its middle a blurred nucleus pulls like a spring. It has been known since the 1960s that half a quantum of random light in each wave gives an ordinary heavy electron on a spring the cloud that quantum mechanics gives it.
What is new here is only that it also works for an electron with no mass that moves in jumps.

**We chose the waves that come close.** We tried several shortest waves for this nucleus, and kept 1.25 λ₀ for the main runs knowing that it comes near quantum mechanics. So the 3% above isn't a prediction. For a spring and weak light we can work out our own answer exactly, from how each wave drives the electron. This table has the size of the cloud over that of quantum mechanics, for different shortest waves:

| Nucleus's charge | 2 λ₀ | 1.25 λ₀ | 0.8 λ₀ | 0.6 λ₀ | every wave |
|---:|---:|---:|---:|---:|---:|
| 0.06 | 0.93 | 1.14 | 1.37 | 1.51 | 1.71 |
| 0.125 | 0.85 | 0.98 | 1.10 | 1.17 | 1.26 |
| 0.25 | 0.71 | 0.88 | 0.99 | 1.03 | 1.10 |
| 0.5 | 0.48 | 0.72 | 0.86 | 0.92 | 0.98 |

Our usual atom has 0.125 and 1.25 λ₀. Other choices give anything from about half the right size to nearly twice. No one choice suits every nucleus. In a real atom light acts on the electron far more weakly than here, and short waves matter much less.

**With every wave let in, the light is too strong for the electron.** At a quantum of 0.002 it is then as strong as the electron's own field nearby, and every electron gets away. With weaker light they stay, in a cloud 1.4 to 1.8 times the right size.

**It isn't hydrogen.** Both charges are wider than the cloud, and the electron gets away once the cloud outgrows them. Others have lost the electron too, with an ordinary heavy one in random light. In 2003 a flat calculation looked like hydrogen ([Cole and Zou](https://arxiv.org/abs/quant-ph/0307154)). In 2015 longer ones in 3D always lost the electron in the end
([Nieuwenhuizen and Liska](https://arxiv.org/abs/1502.06856)).

## Which way does it jump?

If chance decides the direction, the electron still hovers in a cloud, a fifth to a quarter too small with weak light, and it bears stronger light. But push such an electron with no nucleus near, and it soon stops. It ends 0.3 λ₀ away, where one that goes the way it is pulled has gone 9 λ₀ in the same 60 T₀.
So only the first rule lets a charge coast. The clouds don't decide between the two, because their size depends on the waves we let in. With waves down to about 0.8 λ₀ let in, the chance rule comes closer: 1.10 times the right size, against 1.27.

## What the size depends on

| Runs | Quantum mechanics, λ₀ | The way the pairs pull | Any way, by chance |
|---|---:|---:|---:|
| Our usual atom | 0.088 | 0.090 | 0.068 |
| Leaving out waves shorter than about 2 λ₀ | 0.088 | 0.075 | 0.049 |
| Letting in waves down to about 0.8 λ₀ | 0.088 | 0.11 | 0.097 |
| Letting in waves down to about 0.6 λ₀ | 0.088 | 0.16 (5 of 16 got away) | 0.14 |
| Letting in every wave | 0.088 | all got away | all got away |
| Box 4 λ₀ wide | 0.089 | 0.091 | 0.066 |
| Box 7 λ₀ wide | 0.087 | 0.088 | 0.070 |
| Light lost half as fast | 0.088 | 0.091 | 0.064 |
| Light lost twice as fast | 0.088 | 0.090 | 0.071 |
| Half the time step, jumps twice as often | 0.088 | 0.091 | 0.070 |
| Finer waves in the electron's own field | 0.088 | 0.089 | 0.067 |
| Jumps that don't settle at all | 0.088 | 0.091 | 0.074 |
| Jumps that settle five times as much | 0.088 | 0.088 | 0.058 |
| Starting further off | 0.088 | 0.090 | 0.068 |
| Nucleus with 0.06 of the electron's charge | 0.11 | 0.15 | 0.094 |
| Nucleus with 0.25 of the electron's charge | 0.073 | 0.064 | 0.052 |
| Nucleus with 0.5 of the electron's charge | 0.061 | 0.044 | 0.038 |
| A jump every 0.1 T₀ | 0.088 | 0.088 | 0.061 |
| A jump every 0.2 T₀ | 0.088 | 0.084 | 0.056 |
| A jump every 0.3 T₀ | 0.088 | 0.078 | 0.062 |
| A jump every 0.5 T₀ | 0.088 | 0.017 | 0.039 |
| Every wave let in, and a quantum of 0.00025 | 0.030 | 0.042 | 0.052 |
| Every wave let in, and a quantum of 0.0005 | 0.043 | 0.064 | 0.081 |
| Every wave let in, and a quantum of 0.001 | 0.061 | 0.11 | 0.16 (2 of 16 got away) |

Most of these numbers are good to 1 or 2%. The biggest clouds, and those that electrons got away from, are rougher. With the first rule the box, the time step, how fast light is lost and where the electron starts hardly matter. With the second, how fast light is lost
and how much each jump settles change the size by up to a sixth. For both, the shortest waves matter, and so does the time between jumps once it is a good part of the pairs' own fastest swing, 0.44 T₀.

## How sure is it?

- **Each jump has to be solved closely.** What pulls the electron is taken half way along the jump, so the jump is an equation. Our first version solved it roughly. Then electrons got away that shouldn't have, and we nearly wrote that random light can't hold them in 3D. Now the energy stays the same to better than 1 part in 100 of the electron's own, over 20 T₀.
- **A test with a known answer.** On a spring, and in weak light, the runs come within 3% of the answer worked out from the waves, for two choices of the shortest wave.
- **Two solvers.** The one in the browser is written separately. Thrown with no random light, the electron takes the same path in both, to within 0.0005 λ₀. With random light the clouds agree.

## What this doesn't show

It doesn't say where the random light comes from, or how big a quantum should be. It doesn't explain why light should come in quanta at all. And we haven't tried an electron that jumps between shells, which Fleming also describes.
