# Could a push from all sides be gravity?

Fleming says gravity is a push. The random jitter of space presses on everything from all sides, each body shades the next from a little of it, and so they are pushed together.
We put two bodies in random light, which means waves that run through the aether every way, and measured. It works, and it goes down with distance as gravity should, but only if the bodies keep the light they take in. Then they heat up. If they give the light back, the push is gone. (Fleming also has another push in mind, [from two kinds of pairs](kinds.md).)

This is the flat world. Lengths are in λ₀, times in T₀, and energies in units of the random light on each λ₀². Run it with `python -m sim.williamson_fleming.shadow`. The lab's "Fatio's push" tab works it out live, with its own solver (`shadow_world.js`).

## The idea

Nicolas Fatio thought of it in about 1690, and Georges-Louis Le Sage made it widely known. Chapter 17 of *The Zero-Point Universe* takes it up. Fleming says that Fatio's particles are the pairs that fill space, and calls the push a close relative of the Casimir effect.

Something streams through space evenly from all sides. A body that is alone is pushed equally from every side. With another body near, a little less comes from that side.
In ordinary space the other body takes up a share of the sky that goes as 1/distance², and so does the push. In our flat world it goes as 1/distance, and gravity would too.

## What we did

The light is a wave u, with

    ∂²u/∂t² = ∇²u − 2·takes·∂u/∂t − stiff·u + noise

- **The random light** is given off by a rim all round, which also takes in all that gets to it. So the waves that get to the middle come evenly from all sides. Its waves are about 1 λ₀ long, with a spread.
- **The bodies** are round and 1.6 λ₀ wide. Inside, light dies away (`takes`). A body can keep what it takes, or give back as much as it would take in with that light all round it, by noise of its own that goes with the taking just as it does for the rim. A mirror has `stiff` in place of `takes`.
- **The push** is the momentum that the light loses in the body.

We ran the waves for up to 12,000 T₀, because the jolts are much bigger than the push that is left on average. We also worked out the same thing as a sum over waves that go round each body and back and forth between the two. Nothing was fitted.

## What came out

Push means towards the other body. "Gains" is the energy a body takes in every T₀, less what it gives back, as an average of the two. The ± are one standard error.

| The bodies | Apart | Push on the left one | By our sum | Push on the right one | By our sum | Gains | By our sum |
|---|---:|---:|---:|---:|---:|---:|---:|
| both keep it | 2.4 | 0.179 ± 0.003 | 0.179 | 0.174 ± 0.003 | 0.179 | 1.40 | 1.39 |
| both keep it | 4 | 0.105 ± 0.004 | 0.106 | 0.105 ± 0.003 | 0.106 | 1.47 | 1.47 |
| both keep it | 6 | 0.071 ± 0.004 | 0.070 | 0.073 ± 0.003 | 0.070 | 1.50 | 1.50 |
| both keep it, half gets through | 4 | 0.015 ± 0.002 | 0.015 | 0.014 ± 0.001 | 0.015 | 0.60 | 0.61 |
| both give it back | 2.4 | 0.003 ± 0.006 | -0.001 | -0.006 ± 0.006 | -0.001 | 0.00 | 0.00 |
| both give it back | 4 | 0.007 ± 0.006 | 0.000 | 0.009 ± 0.006 | 0.000 | 0.01 | 0.00 |
| mirrors | 4 | -0.007 ± 0.006 | 0.000 | -0.004 ± 0.006 | 0.000 | 0.00 | 0.00 |
| the left one gives it back, the right one keeps it | 4 | 0.098 ± 0.005 | 0.106 | 0.005 ± 0.004 | 0.000 | 0.73 | 0.73 |

The waves and the sum agree.

**It goes down with distance as gravity would.** These are from the sum. When they keep the light, push times distance stays nearly the same:

| Apart | They keep it | × distance | They give it back | Mirrors |
|---:|---:|---:|---:|---:|
| 2 | 0.2153 | 0.431 | -0.0018 | 0.0245 |
| 3 | 0.1420 | 0.426 | -0.0001 | -0.0002 |
| 4 | 0.1059 | 0.424 | 0.0000 | -0.0001 |
| 5 | 0.0844 | 0.422 | 0.0000 | 0.0000 |
| 6 | 0.0702 | 0.421 | 0.0000 | 0.0000 |
| 7 | 0.0601 | 0.421 | 0.0000 | 0.0000 |
| 8 | 0.0525 | 0.420 | 0.0000 | 0.0000 |

**It goes by how much light the two take in, if most gets through.** These are 4 λ₀ apart, by the sum. "Matter" is how fast light dies away inside:

| Matter | Gets through the middle, roughly | Takes in | Push | Push ÷ (takes in)² |
|---:|---:|---:|---:|---:|
| 0.1 | 73% | 0.347 | 0.0049 | 0.0411 |
| 0.2 | 53% | 0.605 | 0.0154 | 0.0421 |
| 0.5 | 20% | 1.061 | 0.0499 | 0.0444 |
| 1 | 4% | 1.347 | 0.0844 | 0.0465 |
| 2 | 0.2% | 1.466 | 0.1059 | 0.0493 |

Simple shadows would give 1/(2π·4) = 0.040 in the last column, and thin bodies come close. Twice as much matter takes in nearly twice as much light, but only if most gets through. Fatio saw this, and said that matter must be nearly all holes. Only then can the push go by how much matter there is, and not by how wide the body is.

## Where does the light go?

Fleming writes that the push "does not work if the interactions are entirely elastic" (p. 131). He is right: mirrors take nothing in, and aren't pushed together unless they are close.

So light has to be taken in. What becomes of it?

- **If the bodies keep it**, they heat up. Kelvin, Maxwell and Poincaré said that this would turn everything to vapour. Fleming agrees that it would, and answers that we are here, so random light doesn't heat things.
- **If it doesn't heat them**, they give back as much as they take. But light that is given back shines out all round and fills in the shadow. Nothing is left of the push but a little close up.

This isn't special to our bodies. When everything in random light gives back just what it takes, at every rate, all is in balance, and no shadow is left but some ripples close up.

**If only one gives it back**, that one is pushed towards the other, which is hardly pushed at all. The two together would set off by themselves. Real gravity pulls both ways.
The one that gives back shines as strongly as it would alone. In the other's shadow that is more than it takes in, so by our sum it loses 0.10 every T₀, while the other gains 1.56.

Fleming says that the Casimir effect shows random light can push without heating (p. 132). It can. But the plates in that effect give back what they take, or reflect it, so it is a push of the kind we get close up. In ours it is gone a few λ₀ away.

## What would it take to push the Earth?

Suppose the Earth gets its push by stopping light and keeping its energy. The Sun takes up 5.4 millionths of the sky. At most that share of the push on the Earth can be missing. To make up the Sun's pull, the Earth would have to take in 1.96 × 10³⁶ watts. That is what 5 thousand million Suns give off, and every 3 days it is as much energy as the Earth is worth itself (mc²).
That holds if the Sun lets nothing through. If it lets most through, as Fatio needs, the Earth has to take in more.

Richard Feynman's objection was another one: the Earth would run into the light ahead of it. If it were ordinary light, that would hold the Earth back more than 20 times as hard as the Sun pulls (4/3 of v/c times the whole push).
Fleming answers that there is no such drag in the random light of empty space (p. 131), and he has a point: that light looks the same however fast you go, so there is no headwind. But that doesn't tell us how a body could keep taking energy from it.

## Is there a way out?

There may be one. A body could give back what it takes as something that goes through matter much more easily. Then it stays cool, its shadow is hardly filled in, and the push stays. [J. J. Thomson suggested this in 1904](https://en.wikipedia.org/wiki/Le_Sage%27s_theory_of_gravitation), and [wrote in 1911](https://en.wikisource.org/wiki/1911_Encyclop%C3%A6dia_Britannica/Matter) that X-rays don't do so.
Nothing is known that does it well enough to make gravity. The random light would also have to be renewed for ever, as it is being used up. Fleming's pairs come and go all the time, so he might have a use for this, but he would have to say what the new form is.

[Slow light](fall.md) does better. There, trapped light falls towards anything that slows light, nothing is taken in, and nothing heats up.

## What this doesn't show

- **Fleming's own long reach.** He knows that forces like the Casimir effect fall off too fast to be gravity (p. 132), and he doesn't want his pairs to be thought of as particles that fly about and hit things. He thinks that pairs of two kinds, one like electrons and one like protons, repel each other, that this makes a pressure that reaches further, and that matter disturbs it (p. 133 to 135). That is another way to press on things than ours, and we [look at it by itself](kinds.md). What we can say is about light: it leaves a lasting shadow only if something takes energy out of it.
- **The random light of empty space.** Ours has waves of about 1 λ₀, not of every length. That doesn't change how far shadows reach, or that they fill in. It does change what the push close up is like.
- **Bodies on the move.** The lab lets them go, but the careful runs hold them still. As our light isn't that of empty space, it would hold back anything that goes fast. And there the bodies don't get heavier as they heat up.

## Does it depend on our choices?

All of these keep the light, 4 λ₀ apart.

| Runs | Push on the left one | Push on the right one | By our sum | Gains |
|---|---:|---:|---:|---:|
| As usual | 0.105 ± 0.004 | 0.105 ± 0.003 | 0.106 | 1.47 |
| Other random light | 0.103 ± 0.005 | 0.104 ± 0.005 | 0.106 | 1.47 |
| A bigger world | 0.116 ± 0.005 | 0.104 ± 0.005 | 0.106 | 1.47 |
| A finer grid and shorter steps | 0.102 ± 0.005 | 0.102 ± 0.005 | 0.106 | 1.46 |
