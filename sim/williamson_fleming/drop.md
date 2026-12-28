# Do all things fall alike?

In real life they do. A satellite compared titanium and platinum, and [they fell alike to within a few parts in 10¹⁵](https://arxiv.org/abs/2209.15487). That is known as the equivalence principle.
In [Slow light and gravity](fall.md) we dropped light that was held between two mirrors. Here nothing holds the light but the pairs, and nobody tells it what size to be. **Slow light and slow pairs pull on a patch just as hard as they should. But weak and strong patches fall alike only if each pair hands its swing on to its neighbours at light speed. Then a patch also gets shorter when we push it along, and its clock gets slower, just as relativity says.**

Run it with `python -m sim.williamson_fleming.drop`. The lab's "Falling alike" tab works it out live, with its own solver (`drop_world.js`).

## What falls

A patch of trapped light that holds itself together, like [the first ones we found](trapped_light.md). In it the pairs swing round in step, and so far that they get softer. Softer pairs turn more slowly than those round about, and a swing that slow can't get out through them. There are no mirrors, no walls and no electric charge.

We tried two sorts of pairs. They differ in what goes from one pair to the next:

- **They keep it to themselves.** Each pair has its own swing, and only feels the light that goes between them. This is the medium of our first patches, with the pivot on.
- **They hand it on.** Each pair hands its swing on to its neighbours, at light speed. There is no other light. With p for how far a pair is pulled, and which way, and V for what that costs,

      K ∂²p/∂t² = ∇·(∇p/K) − ∂V/∂p

Physicists have known patches of the second sort for a long time. Sidney Coleman called them Q-balls in 1985.

We work in space, not in the flat world. Lengths are in λ₀, times in T₀, and light speed far away is 1.

## What changes where light is slower

Near something heavy, Fleming says, light loses twice as big a share of its speed as clocks lose of their pace (*The Zero-Point Universe*, chapter 23). That is for weak gravity. We take it further, to any amount: where light is K times slower, the pairs turn √K times more slowly. We put that in, and change K by 1% (in the main runs) for each λ₀ further down.

The rest is ours, and follows if

- a pair always has the same charge and the same quantum,
- its size goes by how far light gets while it turns once, and
- it gets soft when it is pulled by the same share of its size.

Then where light is K times slower, pairs are √K times smaller, there are K√K times as many of them in the same space, and they are K√K times harder to get going. We also tried other amounts of slowing for the pairs.

No pull is put in anywhere. Nor is it said that anything has to shrink, apart from the pairs.

## How they fall

We let go of each patch, and compared how far it fell with a stone. The stone is worked out from Einstein's rule. "Hard to get going" is a patch's momentum for each unit of speed, next to its energy. By E = mc² that should be 1.

| Pairs that | Patch | Turns in a T₀ | Hard to get going | Should fall, next to a stone | Fell |
|---|---|---:|---:|---:|---:|
| keep it to themselves | weak | 6.98 | 0.856 | 1.168 | **1.187** |
| keep it to themselves | middling | 6.89 | 0.792 | 1.262 | **1.273** |
| keep it to themselves | strong | 6.80 | 0.749 | 1.335 | **1.340** |
| hand it on | weak | 4.18 | 1.000 | 1.000 | **0.994** |
| hand it on | middling | 3.54 | 1.000 | 1.000 | **0.994** |
| hand it on | strong | 2.74 | 1.000 | 1.000 | **0.997** |

Two things settle how fast something falls: how hard it is pulled, and how hard it is to get going.

**The pull takes care of itself.** A patch has less energy where its pairs turn more slowly. With √K the pull comes out exactly right for its energy, whatever the pairs do with their swing, and however strong the patch is.

**How hard it is to get going doesn't.** When pairs keep their swing to themselves, a patch is only 75% to 86% as hard to get going as its energy says, and strong ones less so than weak ones. So they all beat the stone, and the strong one beats the weak one. When pairs hand their swing on at light speed, it is 100% however strong the patch is.

"Should fall" comes from the shape of a patch at rest, and has nothing to do with the runs. The runs agree with it to within 1.6%.

If pairs slow by some other amount, the pull changes with it:

| Pairs slow, next to light | Fell, handed on | Fell, kept to themselves |
|---|---:|---:|
| not at all | 0.01 | 0.00 |
| a quarter as much | 0.50 | 0.64 |
| half as much | 0.99 | 1.27 |
| three quarters as much | 1.49 | 1.91 |
| as much | 1.97 | 2.54 |

So how much its clock slows on the way down sets how hard a patch is pulled, for its energy. With pairs that keep their pace, next to nothing falls.

## It shrinks by itself

We lowered the middling patch slowly to where light is half as fast, without letting it go. This is how big it was then, and how fast it turned, next to before:

| Pairs slow, next to light | Size, by the rule | Size, handed on | Size, kept to themselves | Pace, by the rule | Pace, handed on | Pace, kept to themselves |
|---|---:|---:|---:|---:|---:|---:|
| not at all | 50% | 49% | 51% | 100% | 100% | 100% |
| half as much | 71% | 70% | 70% | 71% | 71% | 71% |
| as much | 100% | 100% | 101% | 50% | 50% | 50% |

By the rule, a patch's size goes by how far light gets while it turns once. In [Slow light and gravity](fall.md) we had to say how much the gap between the mirrors shrinks, and only one amount made light fall as a stone does. Here the patch finds that amount by itself.
Fleming would like to do without things that shrink, but he allows that they may, a little, and in all three dimensions (p. 172). If things are made like this, his own rule shrinks them alike in all directions, by the right amount.

## Push it along, and it gets shorter

We pushed the middling patch, always just as hard, from rest. (How: a patch has spin, and we made the pairs further along lag a little in each step. It is much like what an electric field does to a charge.) At some speeds we stopped pushing for a while, and measured it.

Among pairs that hand their swing on:

| Should go at | Went at | Length, next to at rest | Pace, next to at rest | Relativity says, for both | Width | Energy, next to at rest | Relativity says |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 30% | 29.9% | 95.3% | 95.4% | 95.4% | 100.0% | 1.048 | 1.048 |
| 60% | 59.7% | 79.6% | 80.2% | 80.2% | 100.1% | 1.249 | 1.246 |
| 80% | 78.9% | 58.9% | 61.1% | 61.4% | 100.3% | 1.661 | 1.628 |

Nobody told it to shrink, or to slow down. But it gets shorter, its clock gets slower, and it takes more and more to speed it up, all much as relativity says. (At the highest speed it is only a few cells long, and comes out 4% too short. With cells half as big again it was 9% too short, so that is the cells' doing.) So someone made of such patches couldn't tell from their rulers and clocks that they are on the move. Both change in step.

The pairs at the front of it get out of step with those at the back. That looks just like de Broglie's wave: the faster the patch goes, the closer together the crests.

Among pairs that keep their swing to themselves:

| Should go at | Went at | Length, next to at rest | Pace, next to at rest | Relativity says, for both | Width |
|---:|---:|---:|---:|---:|---:|
| 10% | 10.0% | 102.1% | 99.7% | 99.5% | 101.8% |
| 15% | 15.0% | 106.5% | 99.3% | 98.9% | 105.6% |
| 20% | 20.0% | 112.0% | 98.8% | 98.0% | 110.2% |
| 25% | 25.1% | 120.3% | 98.1% | 96.8% | 117.0% |
| 30% | 29.9% | 139.4% | 97.4% | 95.4% | 133.7% |

This one gets longer, not shorter, and wider too. (We pushed it four times more gently than the other. A harder push stretches it more. What got away from it was soaked up.)

Then we pushed it to 35% and left it to itself. The pull of its pairs couldn't hold it: after 5 T₀, 64% of its spin was still within 0.4 λ₀ of its middle, after 15 T₀ 35%, and after 25 T₀ 17%.
There is a reason for that. In this medium, light like this only gets through if it turns more than 7.07 times in a T₀. For something on the move that limit is lower, because it meets the crests of light that goes its way less often. The patch's own clock slows much less, so the two get closer:

| Went at | The patch turned | Light gets out from |
|---:|---:|---:|
| 10% | 6.87 | 7.04 |
| 15% | 6.85 | 6.99 |
| 20% | 6.81 | 6.93 |
| 25% | 6.76 | 6.86 |
| 30% | 6.71 | 6.77 |
| 34% | 6.68 | 6.70 |
| 32% | 6.74 | 6.72 |

By the last row the patch was above the limit, and light could get out.
When pairs hand their swing on, the patch's clock and the limit slow down alike, and they never meet.

**Michelson and Morley.** In 1887 Albert Michelson and Edward Morley looked for a sign that we rush through an aether, by sending light along two arms and back. They found none. [Newer tests](https://arxiv.org/abs/1002.1284) with turning boxes of light find that light there and back takes as long along one way as along another, to one part in 10¹⁷.
Fleming says that this doesn't rule out an aether, and that nothing has to get shorter to explain it (chapters 21 and 22). We agree about the aether. But George FitzGerald and Hendrik Lorentz thought that things do get shorter along the way they go, and that this hides it. Patches do that by themselves, if their pairs hand on their swing. If the pairs keep it, they do the opposite. In [Could we feel the aether rush by?](wind.md) we try their test.

This is part of an answer to a question that was left over in [Speed of gravity](passing.md). The dent of a star that rushes along is flatter, and nothing else in that lab changed to make up for it. Here is something that does. We haven't put the two together yet.

## Do they last?

We shook the patches by up to a tenth, everywhere, and watched for 100 T₀. What got away was soaked up. This is how much of its spin was still within 0.4 λ₀ of its middle at the end:

| Pairs that | Weak | Middling | Strong |
|---|---:|---:|---:|
| keep it to themselves | 98.5% | 99.9% | 99.9% |
| hand it on | 100.0% | 100.0% | 100.0% |

So as long as they aren't pushed too fast, both sorts last.

## What this asks of Fleming's pairs

He writes that "there is contention about whether or not light truly is affected by gravity, whether the Equivalence Principle is real" (p. 178). In our runs it isn't free. Slow light and slow pairs give the right pull, but not the right inertia.
He also says that gravity goes "zepton-to-zepton" (p. 143). It looks as if everything else has to go that way too, and at light speed. In most of this lab, pairs keep their swing to themselves. We only dropped the patches of our first medium. But we expect that patches in most of the others would break the rule that all things fall alike too, and would show that they rush through space. That is worth changing.

## What this doesn't show

- **Pairs that also carry ordinary light.** Those that hand on their swing here are the simplest kind there is. Swings slower than their own pace don't get through them at all, so ordinary light wouldn't either. In a full account, pairs would do both.
- **Why something heavy slows light and pairs.** That is put in by hand.
- **An electron.** These patches have no charge, and a whole range of strengths will do. Nothing picks out one mass.
- **That relativity comes from the pairs.** Our second rule treats every steady speed below light's alike, so what is made by it does too. We chose the rule. What the runs show is that the other rule, which looks as natural for pairs that stay put, fails.
- **Which stuff falls how fast.** We compared weak and strong patches of one sort of pairs. Real tests compare metals.

## Does it depend on our choices?

How far the middling patches fell, next to a stone:

| Runs | Handed on | Kept to themselves |
|---|---:|---:|
| As usual | 0.994 | 1.273 |
| Cells two thirds as big | 0.997 | 1.267 |
| Steps half as long | 0.986 | 1.259 |
| A bigger box | 0.994 | 1.273 |
| Half the pull | 0.994 | 1.273 |
| Four times the pull | 0.993 | 1.269 |

At the end of each fall, a patch had the energy that it began with, to within 0.07%.

With cells half as big again, the patches that we pushed were as long to within 5%, up to the last speed at which they held together.

**If pairs can be pulled just as far before they get soft**, however slow light is, all this fails. Then patches fell 1.22 (handed on) and 1.39 times as far as a stone, where the sums say 1.23 and 1.37. So it matters that they get soft at the same share of their size.
