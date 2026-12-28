# Why doesn't an electron fall into its nucleus?

An electron going round a nucleus should give off light. That takes energy, so it should spiral in, and quickly. Real ones don't. Here we put the charge with no mass from [What keeps a charge going?](inertia.md) near a nucleus
and see what it does. By itself it falls in. Add random light and it is jolted about in a cloud instead, and it stays up. In weak light the cloud is as big as quantum mechanics says, with nothing for us to choose.
In stronger light the short waves throw it about, the cloud gets too big, and in the end the electron gets away.

This is ordinary 3D space. Lengths are in λ₀ and times in T₀, so light speed is 1. Run it with `python -m sim.williamson_fleming.atom`. The lab's "Electron and nucleus" tab works it out live, with its own solver (`atom_world.js`).

## What Fleming says, and what is ours

Fleming came to zero-point energy through Hal Puthoff, whose 1987 paper argued that it keeps the hydrogen atom from collapsing. That paper "was not convincing to me since it failed to address the force opposing electrostatic attraction" (*The Zero-Point Universe*, ch. 1).

Near the end of the book, in "A Few Afterthoughts", he has an idea of his own. The positron of a pair may annihilate the atom's electron, and the pair's electron is left "some place near the nucleus, still in orbit".
"What if this happens repeatedly, many times per second? Then we would have a probabilistic cloud of electron locations, matching our observations." *Quantum jumps* takes this further: an electron can move from place to place within its cloud without taking in energy or giving any off.

So we use the rule from the last study. The electron has no mass put in. Its inertia comes from the pairs it has to turn. Every 0.02 T₀ it jumps the way the pairs pull it, just far enough that the energy stays what it was. Nothing in Fleming says that the pair which takes over must lie the way the electron is pulled.

The rest is ours too:

- **The random light.** Waves come from every side, and each has half a quantum on average, as in Max Planck's zero-point energy. We put that in by hand and choose how big a quantum is.
- **The two charges.** The nucleus is held still and has 0.125 of the electron's charge. Both are round blurs, 0.12 λ₀ wide. That is wider than the cloud.
- **Weak pairs.** The pairs line up only a little, so they answer in proportion and light doesn't act on light.

There are no walls. The light that the electron gives off leaves for good. What is left of it near the electron after each jump soon fades, and `echo` in `atom.py` works out how, from the waves of open space. That makes the runs quick: 96 atoms for 300 T₀ take a minute or two.

## Without random light it falls in

We push the electron sideways until it is about fast enough to go round, 0.6 λ₀ out. It goes round about once, shedding light, and drops to the nucleus. After 15 T₀ it is within 0.11 λ₀, and after 30 T₀ within 0.004 λ₀. If chance picks which way it jumps, it falls about as fast.

## With random light it hovers

It doesn't settle. Random light keeps jolting it outwards and the nucleus keeps pulling it back. We followed 96 atoms for 300 T₀ in most runs, and counted from 40 T₀. An electron has got away once it is 2 λ₀ off, and then we stop counting it.
The size of a cloud is how far off its electron is on average.

Our usual quantum (Planck's constant over 2π) is 0.00005. The cloud is then 0.0146 λ₀, and quantum mechanics says 0.0142 λ₀, for the same pull, inertia and quantum. The spread is close too: the shares of the time at each distance overlap by 90%, even though that comparison leaves the light out.

**Quantum mechanics has to count the light in.** As it is usually taught, it leaves out what light does to the electron's place in the atom. That is a small thing in a real atom, but not here. For an electron on a spring it can be worked out exactly (`light_adds`), and near its middle a blurred nucleus pulls like a spring: harder the further out the electron is.
Counting light in makes our usual cloud 9% wider. With a nucleus of the electron's whole charge it makes the cloud 12% narrower. Our electron does the same:

| Nucleus's charge | Quantum mechanics, light left out, λ₀ | Quantum mechanics, λ₀ | Ours, λ₀ | Ours over quantum mechanics |
|---:|---:|---:|---:|---:|
| 0.06 | 0.0157 | 0.0171 | 0.0185 | 1.08 |
| 0.125 | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| 0.25 | 0.0109 | 0.0116 | 0.0117 | 1.01 |
| 0.5 | 0.0092 | 0.0092 | 0.0092 | 1.01 |
| 1 | 0.0077 | 0.0068 | 0.0068 | 1.00 |

**On a spring, it had to.** It has been known since the 1960s that half a quantum of random light in each wave does for an ordinary electron on a spring just what quantum mechanics does. What is new here is only that the electron has no mass and moves in jumps. As a test, we held it with springs, in light that is the same all over the atom:

| Stiffness of the spring | Quantum mechanics, light left out, λ₀ | Quantum mechanics, λ₀ | Ours, λ₀ |
|---:|---:|---:|---:|
| 0.27 | 0.0168 | 0.0184 | 0.0183 |
| 0.54 | 0.0141 | 0.0154 | 0.0154 |
| 4.33 | 0.0084 | 0.0074 | 0.0074 |

(These are root-mean-square distances.)

## In stronger light, short waves throw it out

This table has the size of our cloud over that of quantum mechanics, for quanta of different sizes and three kinds of random light:

| Size of a quantum | Every wave, as it comes | The same all over the atom | Only waves longer than about 1.25 λ₀ |
|---:|---:|---:|---:|
| 0.00002 | 1.01 |  |  |
| 0.00005 | 1.03 | 1.00 | 0.92 |
| 0.0001 | 1.06 | 1.00 |  |
| 0.0002 | 1.12 | 1.00 |  |
| 0.0003 | 1.18 |  |  |
| 0.0005 | 1.31 | 1.00 | 0.94 |
| 0.0007 | 1.45 |  |  |
| 0.001 | 1.94 (17 of 96 got away) | 1.00 | 0.95 |
| 0.002 |  | 1.01 | 1.00 |
| 0.003 |  | 1.02 |  |
| 0.004 |  | 1.04 |  |
| 0.006 |  | 1.11 (4 of 96 got away) |  |
| 0.01 |  | 1.53 (59 of 96 got away) |  |

With every wave let in, a stronger light makes the cloud too big, and by 0.001 electrons start to get away. The short waves do it. They push hard, and differently at different places in the atom, so an electron that has moved a little is pushed another way.

If the light is the same all over the atom, as if every wave were long, the match is within 1% up to a quantum of 0.002. Beyond that the cloud reaches out of the blur, to where the pull falls with the square of the distance, and electrons get away again.
Leaving out the short waves works nearly as well, but the cloud is then a little small in weak light, because it needs some of them.

Quantum mechanics has no such trouble: short waves don't throw an atom apart when it is at its lowest energy. So the jolts are a fault of random light as a picture of an atom, or of an electron that is a stiff blur. And our light is weak for its charges. Next to the square of the electron's charge, a real quantum is about 200,000 times bigger than ours. Going by this table, light that strong would throw our electron out at once.

**It isn't hydrogen.** Both charges are wider than the cloud. Others have lost the electron too, with an ordinary one that has its own mass, in random light. In 2003 a flat calculation looked like hydrogen ([Cole and Zou](https://arxiv.org/abs/quant-ph/0307154)). In 2015 longer ones in 3D always lost the electron in the end
([Nieuwenhuizen and Liska](https://arxiv.org/abs/1502.06856)).

## Which way does it jump?

Nothing in Fleming says that the pair which takes over must lie the way the electron is pulled. So we let chance pick the direction of each jump. The jump still goes just as far as keeps the energy the same.

Near a nucleus such an electron still hovers, in a wider cloud. (Here the light is the same all over the atom.) With no nucleus near, we push it for 3 T₀ and let go. The table says how far it is from where it started after 60 T₀, along the push. For the chance rule that is the average of 96 electrons.

| A jump every | Chance: cloud over the other rule's | Chance: how far after a push, λ₀ | The way the pairs pull: how far, λ₀ |
|---:|---:|---:|---:|
| 0.02 T₀ | 1.72 | 0.3 ± 0.0 | 11.7 |
| 0.01 T₀ | 1.52 | 0.6 ± 0.0 | 11.7 |
| 0.005 T₀ | 1.36 | 1.2 ± 0.1 | 11.7 |
| 0.0025 T₀ | 1.24 | 2.5 ± 0.1 | 11.7 |
| 0.00125 T₀ | 1.17 | 4.4 ± 0.2 | 11.7 |

The more often it jumps, the nearer the chance rule comes to the other one, for the cloud and for coasting. So if jumps come often enough, it seems not to matter which way each one goes. That would suit Fleming's picture, where a pair can lie any way.

## What the size depends on

| Runs in weak light | Quantum mechanics, light left out, λ₀ | Quantum mechanics, λ₀ | Ours, λ₀ | Ours over quantum mechanics |
|---|---:|---:|---:|---:|
| Our usual atom | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| The same, after 1000 T₀ | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| Starting 0.1 λ₀ off | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| Counting just where it gave off its own light | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| Blurs 0.08 λ₀ wide | 0.0085 | 0.0090 | 0.0092 | 1.02 |
| Blurs 0.18 λ₀ wide | 0.0197 | 0.0217 | 0.0223 | 1.03 |
| A jump every 0.005 T₀ | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| A jump every 0.01 T₀ | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| A jump every 0.05 T₀ | 0.0130 | 0.0142 | 0.0146 | 1.03 |
| A jump every 0.1 T₀ | 0.0130 | 0.0142 | 0.0147 | 1.04 |
| A jump every 0.2 T₀ | 0.0130 | 0.0142 | 0.0207 | 1.46 |
| A jump every 0.3 T₀ | 0.0130 | 0.0142 | 0.0133 | 0.94 |
| A jump every 0.5 T₀ | 0.0130 | 0.0142 | 0.0382 | 2.69 |

How often it jumps doesn't matter, as long as it is about ten times in each T₀ or more.

## How sure is it?

- **An earlier version was wrong about this.** It kept the light in a box 5 λ₀ wide, where it faded slowly and was topped up at random. The cloud then came out nearly 1.4 times too big with every wave let in, and we had to leave out short waves to get the right size. So we said that the match rested on a choice of ours. The box was to blame. Topping up the waves close to the electron jolted it, and kept its jumps going long and short by turns. With no box, there is nothing to choose in weak light.
- **A test with a known answer.** On a spring, the runs come within 1% of what quantum mechanics says, for three springs.
- **Its own light.** We take the light that the electron gave off itself to be the same all over the atom. Working it out from just where each jump was made changes the size by 0.5%.
- **Each jump has to be solved closely.** What pulls the electron is taken half way along the jump, so the jump is an equation. Every jump of every run was solved to within a millionth of a λ₀.
- **Two solvers.** The one in the browser is written separately. Thrown with no random light, the electron is in the same place in both, to within 0.001 λ₀ for 30 T₀. With random light the clouds agree to within the spread between runs.

## What this doesn't show

It doesn't say where the random light comes from, or how big a quantum should be. It doesn't explain why light should come in quanta at all. And we haven't tried an electron that jumps between shells, which Fleming also describes.
