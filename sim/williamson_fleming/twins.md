# Is this where fields must be faster than light?

Fleming says that the aether's fields are far faster than light. For [two slits](slits.md) and for [gravity](passing.md) our runs didn't need that. Here is a case where it would help. Some light sources make photons two at a time, with an odd link between them. Put a filter in the way of each, as far apart as you like. When the filters stand alike, the two always do the same. When they don't, the two do the same less often than any plan made at the lamp allows.
Fleming doesn't write about such photons, as far as we have found, so we asked on his behalf. **If each of his photons goes its own way, they can't do what real ones do. If the first one sends word to the other through the aether, and word gets there in time, they do. The two tests we looked at can't rule out word as fast as Fleming says fields are. But the word is ours, and we put it in by hand.**

Run it with `python -m sim.williamson_fleming.twins`. The lab's "Twin photons" tab counts them live, with its own solver (`twins_world.js`).

## The puzzle

Each filter stands at 0°, 60° or 120°. Each of the three is as likely as the others, and is picked at random while the photons fly, without regard to the other filter. A photon goes through, or it is turned aside. Quantum mechanics says of a perfect test, and experiments bear out as well as their filters and counters allow, that

- if the two filters stand alike, the two photons always do the same;
- if they don't, the two do the same one time in four.

Perhaps the photons agree at the lamp on what to do. But they don't know how the filters will stand, so each needs an answer ready for all three angles, like a card with three marks. There are only two answers, so at least two marks on any card are the same. With filters that stand at different angles they then do the same at least one time in three, in the long run. A quarter can't be done. John Bell found this out in 1964, and [David Mermin](https://doi.org/10.1063/1.880968) put it in much this way.

## What we tried

In our model the lamp starts both central pairs turning in the same plane, a different one for each couple.

- **Each by its own chance.** At a filter the wave splits, and the pair goes with the energy, as at the two slits. So it goes through with the chance cos² of the angle between its plane and the filter.
- **Cards.** Both carry the same answers. If a photon went through whenever its plane was within 45° of the filter, that would be like dealing the six mixed cards evenly.
- **Word.** Each goes by its chance, but the first to be split sends word through the aether: "turn to the plane of my filter", or to the one across it if it was turned aside. If word gets there in time, the other one is split from that plane.

| The rule | Do the same, filters alike | Filters not alike | Bell's sum |
|---|---:|---:|---:|
| Each goes by its own chance | 75.0% | 37.5% | 1.41 |
| Cards: the six that don't say the same three times | 100.0% | 33.4% | – |
| Cards: all eight | 100.0% | 50.2% | – |
| Word comes in time | 100.0% | 25.0% | 2.82 |
| Word comes too late | 75.0% | 37.4% | 1.41 |
| Quantum mechanics | 100% | 25% | 2.83 |

From 400,000 couples for each rule. Bell's sum (in the form that John Clauser and others gave it) uses other angles, 22.5° apart. It can't be more than 2 for any rule where each photon only knows what it brought from the lamp, as long as the lamp can't know how the filters will stand.

- **Chance alone fails both ways.** Even with filters alike, the two differ one time in four.
- **Cards get down to a third, and no further.** We also dealt them in 100,280 uneven ways, made up at random. None got below a third.
- **Nor does any other secret help.** For Bell's sum we made up 200,000 rules at random, in which both photons share a secret and do as it says, or by odds that it gives. None passed 2.
- **Word does it, if it is in time.** It has to be faster than light, or it never catches a photon that goes the other way.
- **Neither end can tell what the other does.** With word, half of the photons go through at the right filter, whichever way the left one stands. You only see the pattern when you bring both lists together. So nobody can send a message with these two photons.

## Could we catch word being late?

If both photons are split at the same moment, no word can be in time. But that has to be the same moment by the aether's clock. We go through the aether at some speed, and then two places that measure at the same moment by their own clocks don't do so by the aether's. One is a little earlier. Only when the line between them stands square to the way we go are they really together.
We go through the light that is left over from the Big Bang at 370 km/s, and that way points 7° from the plane of the equator. If we go through the aether in that way, a line from east to west stands square to it twice in each turn of the Earth, which we round to 24 hours. (If we went along the Earth's axis, it would stand square to it all day.) Word is then too late, for this long each day:

| Word goes at this many times light speed | If we go at 30 km/s | At 370 km/s | At 3000 km/s |
|---:|---:|---:|---:|
| 10 | all day | all day | all day |
| 100 | all day | all day | all day |
| 1,000 | all day | 14.6 hours | 92 minutes |
| 10,000 | all day | 75 minutes | 9.2 minutes |
| 100,000 | 92 minutes | 7.5 minutes | 55 seconds |
| 1,000,000 | 9.2 minutes | 45 seconds | 5.5 seconds |
| 20,000,000,000 | 28 thousandths of a second | 2 thousandths of a second | less than a thousandth of a second |

30 km/s is how fast we go round the Sun. Nobody knows how fast we go through an aether.

People have looked. [Daniel Salart and others](https://arxiv.org/abs/0808.3316) covered every time of day, between two villages 18 km apart. [Juan Yin and others](https://arxiv.org/abs/1303.0614) watched for 12 hours on end, with filters that were set at random, as Salart's were not. Neither looked at our three angles, but both kept finding a stronger link than Bell's limit allows.
Both conclude that word, if there is any, goes at least about 10,000 times as fast as light, if we go through the aether at less than a thousandth of light speed.

Fleming gives "at least 2 x 10¹⁰ times the speed of light" for his fields (*The Zero-Point Universe*, p. 149). Neither test could notice word that fast, whichever way we go. The table is for photons that are measured at exactly the same moment. Salart's came in step to within 0.32 billionths of a second, which is 5.4 millionths of the time that light takes from village to village.
Even when the line stands square, that alone gives word some time to get there. If we spread the photons by that much in a bell curve, then at the best time of day word is too late for:

| Word goes at this many times light speed | Too late for |
|---:|---:|
| 10,000 | all couples |
| 100,000 | 94% of them |
| 1,000,000 | 15% of them |
| 20,000,000,000 | one couple in 140,000 |

So in our own counts, with 6,000 couples in each quarter of an hour, word at 10,000 times light speed shows up twice a day: in the worst quarter the two do the same in 38.1% of the cases, against 25%. With word at Fleming's speed nothing stands out (26.6% at the most, which is chance).

## What this doesn't show

- **That there is any word.** We only show what it would have to do. In our rule it tells the one other photon just which way to turn, however far away it is. Real photons still broke Bell's limit [1,200 km apart](https://doi.org/10.1126/science.aan3211). None of the fields that Fleming describes, as far as we have found, does such a thing.
- **That word is the only way out.** Quantum mechanics gives the right answers without putting any word into the sum. Some people have the lamp know beforehand how the filters will stand.
- **What happens with more than two.** [Jean-Daniel Bancal and others](https://arxiv.org/abs/1110.3795) looked at any theory of this kind that gives what quantum mechanics says whenever word can get there in time. They showed that four people could then send messages faster than light, however fast the word is. We haven't built that. In an aether that is at rest it isn't a contradiction, but nobody has seen it.
