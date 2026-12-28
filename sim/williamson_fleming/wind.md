# Could we feel the aether rush by?

Fleming's aether stays where it is, and light goes at light speed next to it and to nothing else (*The Zero-Point Universe*, p. 163). So a room that rushes along has an aether wind blowing through it. Would anyone in the room notice? In 1887 Albert Michelson and Edward Morley looked for just that, and found no convincing sign of it.
We let a lamp flash in a room of mirrors. **If the room keeps its shape and only its clocks slow down, the wind shows. If we make it shorter, by the rule that our patches of light came close to by themselves, nothing shows.** So there can well be an aether, but then things that rush through it have to get shorter.

Run it with `python -m sim.williamson_fleming.wind`. The lab's "Aether wind" tab works it out live, with its own solver (`wind_world.js`).

## The room

The lamp is in the middle, and the mirrors stand in a circle round it, 3 λ₀ away. The lamp flashes once. At rest the light gets to all the mirrors at once, and comes back to the lamp all at once. We measure when it is back and how strong it is.

Then the whole room rushes along, through an aether that stays put. We go along with it. In our flat world the light u obeys

    (∂/∂t − v ∂/∂x)² u = ∇²u − V u + lamp,

where v is the speed of the room, and V is large in the mirrors. We tried three rooms:

- **It keeps its shape**, and its clocks slow to √(1−v²) of their pace. That is our simplest reading of Fleming, and not all that he says (see below).
- **It gets shorter.** In [Do all things fall alike?](drop.md) we pushed a patch of light along, among pairs that hand their swing on. It got shorter the way it went, no narrower, and turned more slowly, both by close to √(1−v²). Nobody told it to. Here we do tell the room. We give it just that shape and that clock, and a lamp that flashes a little earlier at the back than at the front, as it would if it were made of such pairs.
- **It gets longer.** Patches among pairs that keep their swing to themselves, as most of the lab's pairs do, get longer on the move, and wider too. We give the room the shape that they had in our runs. At about a third of light speed such patches lose their light, so we stop at 30%.

So the shapes and the clocks are put in. We didn't build a room out of patches.

## What comes back

Times are in T₀, by the room's own clock. At rest light takes 6.00 T₀ to a mirror and back. "In straight lines" is how long light takes there and back at light speed next to the aether, by a sum. To time the light one way, we left only the mirror at the end or the one at the side. The last column is the most that the light swings at the lamp when it comes back, with mirrors all round.

| The room | It goes at | To the end and back | In straight lines | To the side and back | In straight lines | Back at the lamp the light swings, next to at rest |
|---|---:|---:|---:|---:|---:|---:|
| keeps its shape | 10% | 6.03 | 6.03 | 6.00 | 6.00 | 100% |
| keeps its shape | 20% | 6.11 | 6.12 | 6.01 | 6.00 | 98% |
| keeps its shape | 30% | 6.26 | 6.29 | 6.01 | 6.00 | 87% |
| keeps its shape | 40% | 6.49 | 6.55 | 6.02 | 6.00 | 57% |
| keeps its shape | 50% | 6.82 | 6.93 | 6.03 | 6.00 | 30% |
| keeps its shape | 60% | 7.30 | 7.50 | 6.03 | 6.00 | 29% |
| gets shorter by the rule | 10% | 6.00 | 6.00 | 6.00 | 6.00 | 100% |
| gets shorter by the rule | 20% | 6.00 | 6.00 | 6.00 | 6.00 | 100% |
| gets shorter by the rule | 30% | 6.00 | 6.00 | 6.00 | 6.00 | 100% |
| gets shorter by the rule | 40% | 6.00 | 6.00 | 6.00 | 6.00 | 100% |
| gets shorter by the rule | 50% | 6.00 | 6.00 | 6.00 | 6.00 | 100% |
| gets shorter by the rule | 60% | 5.99 | 6.00 | 6.00 | 6.00 | 100% |
| has the shape of patches whose pairs keep their swing | 10% | 6.16 | 6.17 | 6.12 | 6.12 | 103% |
| has the shape of patches whose pairs keep their swing | 20% | 6.88 | 6.91 | 6.67 | 6.66 | 107% |
| has the shape of patches whose pairs keep their swing | 30% | 8.86 | 8.95 | 8.19 | 8.19 | 60% |

In the room that keeps its shape, light from the ends comes back later than light from the sides. The flash no longer comes back all at once. At 60% of light speed it swings only 29% as far at the lamp as it does at rest. So whoever is in this room can feel the wind, without looking out.

In the room that gets shorter by the rule, light takes as long as at rest, whichever way it goes. It all comes back at once, and swings as far as at rest. With the rule put in, that had to come out: Hendrik Lorentz had worked it out by 1904. So these runs check our sums and our solver. They don't show that a real room does this.

In the third room it is worse than in the first. (Its lamp gets bigger on the move too, so at low speeds the light swings a little further than at rest.)

## With just the shape that our patches had

Our patches weren't quite so neat. The one that we pushed to 59.7% of light speed was 79.6% as long, and its clock went at 80.2% of its pace, where the rule says 80.2% for both. Would a room like that hide the wind? And does it matter that the lamp flashes a little earlier at the back?

| The room | It goes at | To the end and back | To the side and back | Back at the lamp the light swings, next to at rest |
|---|---:|---:|---:|---:|
| has just the shape and the clock that our patches had | 29.9% | 6.00 | 6.00 | 100% |
| has just the shape and the clock that our patches had | 59.7% | 5.94 | 6.00 | 99% |
| gets shorter by the rule, but its lamp flashes all at once | 60.0% | 5.99 | 6.00 | 97% |

It hides the wind nearly as well. So it is the shape and the clock that do it, and not the lamp. What our patches add to Lorentz is that something made of light can come this close to the rule without being told. Plain light and pairs that hand their swing on follow the same kind of rule: what one does gets to the next at light speed.

## The swimmer

Fleming explains the test with someone who swims against a stream and back. It takes a little longer one way and a little less the other, and "those two time differences cancel out" (p. 155). They don't cancel. Say that one length takes you a minute in still water, and that the stream goes half as fast as you swim. Going up takes 2 minutes, and coming back 40 seconds. That makes 2 minutes 40, not 2 minutes. You lose more on the slow part, because you spend longer in it. Across the stream and back takes 2 minutes 19.

## Two arms, and turning them

Michelson and Morley sent light along two arms and back, and turned the arms round. If one arm's light is late, then after a quarter of a turn the other's is. We did the same at 30% of light speed, but we timed one arm at a time. (They saw how the light of both arms added up, and so could we have, but the times are easier to follow.) This is how much later the light is back from the first arm than from the second, in T₀ by the room's own clock:

| Arms turned by | Room keeps its shape | In straight lines | Room gets shorter | In straight lines |
|---:|---:|---:|---:|---:|
| 0° | +0.25 | +0.29 | 0.00 | 0.00 |
| 15° | +0.22 | +0.25 | 0.00 | 0.00 |
| 30° | +0.12 | +0.14 | 0.00 | 0.00 |
| 45° | −0.01 | 0.00 | 0.00 | 0.00 |
| 60° | −0.13 | −0.14 | 0.00 | 0.00 |
| 75° | −0.22 | −0.25 | 0.00 | 0.00 |
| 90° | −0.26 | −0.29 | 0.00 | 0.00 |

Theirs was a far smaller effect to look for. Earth goes round the Sun at 30 km/s, a ten-thousandth of light speed, and each of their arms was as good as 11 metres long. If nothing else happened, the light from the two arms should have shifted by 0.4 of a wave as they turned. [They wrote](https://en.wikisource.org/wiki/On_the_Relative_Motion_of_the_Earth_and_the_Luminiferous_Ether) that the "actual displacement was certainly less than the twentieth part of this, and probably less than the fortieth part". [Newer tests](https://arxiv.org/abs/1002.1284) find that light there and back takes as long along one way as along another, to one part in 10¹⁷.

## Does it fit Fleming's aether?

An aether that stays put is fine. But Fleming says that nothing has to get shorter to explain what Michelson and Morley saw. This is his case, as far as we can follow it:

- The lamp and the mirrors go along together, so the test can't show a wind, and "the angle relative to some perceived æther velocity is simply not relevant" (p. 159).
- Light goes at c − v one way and at c + v the other, "with the two-way round trip of a light signal averaging out to c" (p. 174).
- Einstein and Ludwig Hopf showed that "length contractions are unnecessary to explain the Michelson-Morley result" (p. 159). Their paper of 1910 is about how heat radiation pushes on something that moves through it, though, and not about light sent along two arms. We look at it in [Would the aether slow us down?](drag.md).
- Waves of light get shorter on the move, and clocks slow (p. 168). Things may get smaller too, a little, and in all three dimensions, not just one (p. 172).

In our room the lamp and the mirrors do go along together, and light does go at c − v and c + v. The mean of those two speeds is c. But light spends longer at the slower one, so the trip takes longer than it does at rest. Slow clocks alone don't hide that, because they change the time of both arms by the same share. For the same reason it wouldn't do if things shrank by the same share in all three dimensions.

What is needed is in his book. On p. 173 he takes over a set of equations from Franco Selleri, and calls them "the proper frame transformations":

    x = (x₀ − βct₀)/√(1−β²),   y = y₀,   z = z₀,   t = √(1−β²) t₀ + e₁(x₀ − βct₀)

They say that something on the move is √(1−β²) times as long the way it goes, just as wide, and that its clocks slow by as much. (Here β is v/c. The page has v²/c², which must be a slip. The last part is about how clocks in different places are set.) Selleri calls it the shortening of rods. Fleming would rather call it the shortening of light's waves. But only if rods do it as well does light take the same time there and back in every direction.

And he puts a passage by Lorentz from 1906 at the head of chapter 22. Lorentz suggests

> thinking of the particles of matter as of some local modifications in the state of the ether. These modifications may of course very well travel onward while the volume-elements of the medium in which they exist remain at rest.

Our patches are something like that. If matter is too, and pairs hand it on at light speed, then things would get shorter by themselves.

## What this doesn't show

- **A room made of patches.** Its mirrors are put in by hand, and so are its shape and its clock. We took them from single patches, and a room is many of them, held apart by something. Whether that something gets shorter too, we haven't tried.
- **One way only.** By clocks that stay with the aether, light takes longer to catch up with the mirror ahead than to come back from it, in all three rooms. To see that from inside, you would need two clocks in two places that show the same time. We haven't tried to set them.
- **Pairs that do both.** The light among the mirrors is plain light. The pairs that make patches in our runs don't let slow light through (see [the last study](drop.md)). In a full account the same pairs would do both.
- **How fast Earth goes through the aether.** Nothing in here can tell.
- **That Fleming's aether is there.** The room that gets shorter behaves just as Einstein's relativity says, with an aether or without one.

## Does it depend on our choices?

Our times agree with light in straight lines to within 2.6%. The room that keeps its shape is worst, at the highest speed. Its light comes back stretched out, and we go by the middle of it.

With cells two thirds as big, at 50% of light speed, light took 6.82 T₀ to the end and 6.03 to the side in the room that keeps its shape, where it was 6.82 and 6.03. Back at the lamp the light swung 29.8% as far as at rest, where it was 29.8%. In the room that gets shorter it was 6.00 and 6.00 where it was 6.00 and 6.00, and 99.9% where it was 99.9%.
