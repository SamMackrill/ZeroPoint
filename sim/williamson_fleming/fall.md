# Does slow light make things fall?

Fleming says space is flat, and that light goes slower near anything heavy. That bends its path. But can it make a thing fall that isn't going anywhere?
If the thing is made of trapped light, yes. We put trapped light near a heavy ball, added no pull, and it falls. But it falls at the right speed only if things get smaller where light is slower, and Fleming would like to do without that.

This is the flat world. Lengths are in λ₀ and times in T₀, so light speed far from the ball is 1. Run it with `python -m sim.williamson_fleming.fall`. The lab's "Slow light and gravity" tab works it out live, with its own solver (`fall_world.js`).

## What Fleming says, and what is ours

In *General relativity as a quantum van der Waals torque effect*, Fleming writes that matter makes the pairs round it resist more, and that light and clocks both slow down for that reason. "The path of light and objects deflect due to the changes in local quantum van der Waals torque."
Chapter 23 of *The Zero-Point Universe* gives the amounts. At a distance r from a mass M, a clock loses GM/rc² of its rate (Eqs. 23-1 and 23-5), and light loses twice that share of its speed (Eq. 23-6). (Eq. 23-4 as printed would slow clocks half as much, but he means the same amount: he says 23-6 has a factor of two next to it.)

We took the second of these, and made light K times slower, with

    K = exp(2GM/rc²)

Far from the mass that is the same as Fleming's rule. Inside the ball the pull fades to nothing at the middle. The rest is ours:

- **The trapped light.** Free light always goes at light speed. Between two mirrors that face each other, one above the flat world and one below, it no longer has to go anywhere. It can rest, you can push it, and it coasts. So it has mass, and that is the kind of thing Williamson took an electron to be. The mirrors stand in for whatever keeps light trapped in matter, which we don't know.
- **The gap between the mirrors.** Near the ball it can stay the same, or get K^(s/2) times smaller. We choose s. With s = 1 the gap shrinks half as much as light slows.

With u for how strong the light is, and m for π over the gap far from the ball,

    K ∂²u/∂t² = ∇·(∇u/K) − m²u / K^(1−s)

No pull has been added. K is there twice because light is slower when both its constants, ε and μ, are bigger, and Fleming says matter changes both. We made each K times bigger. Other ways to share out K leave the rays as they are, and change only what wide patches do.
The gap changes little from one crest to the next, so we follow just one way for the light to stand between the mirrors.

We let go of soft patches of light, solved this step by step, and compared them with thin rays.

## It falls

At first the light swings in step. The side nearer the ball swings more slowly and falls behind, so the crests begin to slope. Light goes square to its crests, and that is towards the ball.

From rest, how fast it starts to fall goes by how much its clock slows on the way down, and nothing else. Its clock is the light going to and fro between the mirrors. It slows (1 − s/2) times as much as light does, so the patch falls (2 − s) times as fast as Newton's stone.
In a weak, steady pull, a stone falls 1.707 λ₀ in 41.3 T₀. Trapped light did this:

| The gap | How fast it should fall | Fell, by rays | Fell, by waves | Next to a stone |
|---|---:|---:|---:|---:|
| stays the same (s = 0) | 2 × | 3.367 λ₀ | 3.368 λ₀ | 1.97 × |
| s = 0.5 | 1.5 × | 2.536 λ₀ | 2.537 λ₀ | 1.49 × |
| shrinks half as much as light slows (s = 1) | 1 × | 1.697 λ₀ | 1.699 λ₀ | 0.995 × |
| s = 1.5 | 0.5 × | 0.851 λ₀ | 0.854 λ₀ | 0.50 × |
| shrinks as much as light slows (s = 2) | 0 | 0 | 0.010 λ₀ | 0.01 × |

Thrown sideways it falls a little faster, and free light, which can't be slower, falls twice as fast as a stone. Einstein's gravity says the same.

| Thrown sideways at | Should fall, next to a stone | Fell, by waves |
|---:|---:|---:|
| 0.2 of light speed | 1.04 × | 1.03 × |
| 0.4 | 1.16 × | 1.15 × |
| 0.6 | 1.36 × | 1.35 × |
| light speed (free light) | 2 × | 1.97 × |

These factors hold at the start. Once it moves, the light falls one or two parts in a hundred behind them, and so do the rays.

## Could everything keep its size?

Fleming would like it to. Of light speed, clocks and length he calls variable length "the weakest of the three choices". He cites others who have worked gravity out in flat space, but says that many "slip back into using length contraction equations".

Trapped light doesn't allow it. There is one knob for how much light slows and one for how much things shrink, and four things to get right:

| | Light as slow as Fleming says, sizes stay the same | Light slowed half as much, sizes stay the same | Light as slow as Fleming says, sizes shrink half as much | What is seen |
|---|---|---|---|---|
| How fast things fall | twice too fast | right | right | all things alike |
| How much clocks slow | twice too much | right | right | GM/rc² |
| How far the Sun's edge bends starlight | 1.75″ | 0.88″ | 1.75″ | 1.75″ |
| How far Mercury's path turns in a century, beyond what the other planets do | it would go round too fast | 14.3″ | 43.0″ | 43″ |

So the shrinking isn't a slip. It is what light needs if matter is made of it.

Fleming's own two rules point the same way. Near matter "the speed of rotation of the zeptons in space is slowed" (p. 177), and the clocks with it, by GM/rc². Light slows by twice as much. So while a pair turns once, light gets less far than it would elsewhere, by a share of GM/rc². If that distance is what sets how big things are, then they shrink by just the amount that is needed, with nothing more put in. In [Do all things fall alike?](drop.md) patches of light that hold themselves together do just that.

H. E. Puthoff, whose version Fleming cites, [has things shrink by just this much](https://arxiv.org/abs/gr-qc/9909037).
Rulers shrink as well, so anyone who measures space with one finds it curved. You can say, with Einstein, that space is curved. Or you can say it is flat and the rulers shrink. To this order the numbers are the same.

**What clocks tell us.** A metal box with radio waves bouncing about in it makes a good clock, and it is trapped light. If boxes kept their size, it would slow twice as much near the Sun as an atomic clock does. Our distance from the Sun changes through the year, so the two would drift apart and back.
[John Turneaure and others](https://doi.org/10.1103/PhysRevD.27.1705) looked for that in 1983 and found the two alike to within 2%. [Michael Tobar and others](https://arxiv.org/abs/0912.2803), with light in a sapphire crystal, got it down to a few parts in ten thousand in 2010.
Someone could still say that an atom's clock slows twice as much too, but satellites have measured atomic clocks, and they slow by GM/rc².

## Light that goes past

With Fleming's rule light bends by 4GM/bc² for a weak pull, where b is how close it would pass. That is all of the bending that is seen, in flat space, whatever the sizes of things do. Our ball is squeezed as tight as a neutron star or nearly so, and light bends more. "In the runs" is over about 16 λ₀ of the path. "Behind by" is how much less far along it got in 16 T₀ than light with no ball. Most of that is because it was slower on the way, and a little because its path is bent.

| GM/c² | b | By rays, in the runs | By waves, in the runs | From far away to far away | 4GM/bc² | Behind by |
|---:|---:|---:|---:|---:|---:|---:|
| 0.1 | 2.5 | 10.6° | 10.6° | 10.5° | 9.2° | 0.99 λ₀ |
| 0.1 | 3 | 8.8° | 8.9° | 8.6° | 7.6° | 0.86 λ₀ |
| 0.1 | 4 | 6.0° | 6.0° | 6.2° | 5.7° | 0.68 λ₀ |
| 0.1 | 5 | 4.3° | 4.3° | 4.9° | 4.6° | 0.57 λ₀ |
| 0.2 | 2.5 | 24.0° | 23.8° | 25.1° | 18.3° | 2.29 λ₀ |
| 0.2 | 3 | 19.9° | 19.8° | 19.6° | 15.3° | 1.95 λ₀ |
| 0.2 | 4 | 12.9° | 12.9° | 13.7° | 11.5° | 1.44 λ₀ |
| 0.2 | 5 | 9.0° | 9.0° | 10.5° | 9.2° | 1.15 λ₀ |

The book says something else about direction (p. 181). Half of the slowing comes from the pairs' torque, and light that goes straight in or out doesn't feel that half. Light that goes past feels both. It doesn't say what happens at a slant.
The simplest guess is that the second half goes as the square of how much of the way is across. Then it makes light late, but by the same amount however close it passes, so it doesn't bend it. Starlight would bend only half as far as is seen. So we took the whole of Eq. 23-6 in every direction, and that is what the numbers here need.

## Going round

A patch much smaller than its path goes round the ball like a planet, and the path turns on a little each time. For weak pulls it turns by 2π(2 + s)·GM/pc² in each round, where p is how far out the patch is when it is a quarter of the way round from its closest point. With s = 1 that is Einstein's 6πGM/pc².
Rays agree: 0.2252° for 0.225° at GM/c² = 0.001 λ₀. For Mercury it gives 42.98″ a century. With light slowed half as much and nothing shrinking, it gives 14.33″.

Fleming has another account of Mercury: a force between all matter, much like the electric and magnetic ones, that comes with inertia. We haven't tried that.

## Near the ball

Where the pull is strong, sizes that shrink half as much as light slows no longer follow Newton. From rest at 5 λ₀ from a ball with GM/c² = 0.2 λ₀, a Newton stone would be 1.93 λ₀ out after 24.5 T₀. Our light was 2.60 λ₀ out by waves and 2.57 by rays.
A stone in Einstein's gravity lags Newton's too, timed by a clock far away. In the live lab the stone follows Einstein until it gets to the ball, and up to then the light keeps up with it.

## What if matter were a bare charge?

In [an earlier study](inertia.md) a charge with no mass of its own coasts, because its field does. Its inertia is 1.40 times its field's energy ÷ c². We haven't dropped one, but a sum says what it would do.
Where both constants are K times bigger, the field of a charge of the same size has K times less energy. If the charge shrinks half as much as light slows, its field has √K times less, just as trapped light has. So it is pulled as hard as trapped light with the same energy, but is 1.40 times harder to get going. It would fall only 0.71 times as fast as a stone.
This is an old puzzle about the electron: something has to hold a charge together, and that has to make up the difference. Trapped light has no such gap here. That is a point for Williamson, who took the electron to be light through and through.

## Does it depend on our choices?

All of these are dropped in a weak, steady pull with s = 1. Times differ a little, so compare along each row.

| Runs | By rays | By waves | A stone |
|---|---:|---:|---:|
| As usual | 1.697 λ₀ | 1.699 λ₀ | 1.707 λ₀ |
| A finer grid | 1.633 λ₀ | 1.634 λ₀ | 1.642 λ₀ |
| Shorter steps | 1.616 λ₀ | 1.617 λ₀ | 1.626 λ₀ |
| Mirrors half as far apart | 1.697 λ₀ | 1.697 λ₀ | 1.707 λ₀ |
| A wider patch | 1.697 λ₀ | 1.696 λ₀ | 1.707 λ₀ |
| Pulled twice as hard | 1.654 λ₀ | 1.654 λ₀ | 1.673 λ₀ |

## What this doesn't show

- **Why something heavy slows light.** We put Fleming's rule in. We haven't got it out of the pairs, nor why it should fall off with distance as 1/r. In our runs with [glass](glass.md), atoms slow light only where they are, not in the space round them. And in glass the pairs pull back less, where Fleming says they resist more.
- **What traps the light.** The mirrors are ours, and so is the rule that their gap shrinks. A better answer is light that traps itself. We [tried that next](drop.md): it shrinks by the right amount by itself, but it falls as a stone does only if pairs hand their swing on to each other.
- **Fleming's push.** He also says bodies are pushed together, because pairs press harder from outside than from between them. We left that out here. We have [tried it with random light](shadow.md), and there it works only if things keep the light they stop. His own way, [with two kinds of pairs](kinds.md), goes down too fast with distance, by our sums. If matter is trapped light, slow light alone already makes it fall as fast as it does, and a push would come on top.
- **Anything new about gravity.** Einstein tried a changing light speed in 1911, and Robert Dicke worked it out with slow light and shrinking atoms in 1957. Fleming cites Dicke's paper. What the lab adds is that you can watch it happen to light itself.
