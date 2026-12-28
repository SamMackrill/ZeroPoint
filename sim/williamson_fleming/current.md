# Is magnetism spinning pairs?

Ray Fleming says that "the magnetic field is zeptons rotating in response to charge motion" (*The Zero-Point Universe*, p. 60). A pair lines up with a charge. If the charge goes by, the pair turns to stay in line (Figure 6-14). Beside a row of charges "the zeptons keep on spinning" (p. 56), one way above the row and the other way below. We sent charges past his pairs to see.

**Half of it comes out. If the charges in a wire come at random gaps, the pairs beside it do keep turning, the way he says, and about half as fast at twice the distance. But they turn the same way for plus and for minus charges, and a compass doesn't. They also sweep plus and minus charges to the same side, where a magnet sends them to opposite ones. So the turning of these pairs alone can't be the magnetic field. James Clerk Maxwell's own picture had something more: wheels that spin between the parts that shift. Those do give the right field.**

Run it with `python -m sim.williamson_fleming.current`. The lab's "Magnetism" tab works live by the same rules, with its own solver (`current_world.js`). It has fewer pairs, set out a little differently, on both sides of the wire. The tables here come from longer runs.

## What we assume

A pair is a stick with a plus end and a minus end, equal and opposite. It stays where it is and turns in the plane that holds the wire. Charges push on its two ends, and it is as hard to turn as its ends make it. Next to a charge it swings at a rate of κ over the distance. A charge at the speed v goes by in a time of about the distance over v. So whether a pair keeps up depends on κ/v, and not on how near it is.
For an electron and a positron 386 fm apart κ is 0.12 light speeds, by our estimate. In a wire electrons drift far more slowly than that. They also dart about at random, and we leave that out.
We leave out that pairs vanish, as Fleming says that a new one takes over the turning.

## One charge goes by

| The charge goes, next to what a pair can follow, | The pair above has turned by, soon after | And is left turning at |
|---|---:|---:|
| an eighth of it | 171° | 0.00 |
| a quarter of it | 175° | −0.01 |
| half of it | 175° | −0.17 |
| just as fast | 462° | 1.23 |
| twice as fast | 185° | 0.55 |
| 4 times as fast | 45° | 0.14 |

(The last column is in radians, while the charge goes as far as the pair is from its path.) A slow charge turns the pair half round, just as Figure 6-14 has it. One that goes about as fast as the pair can follow leaves it turning, and a much faster one is gone too soon. ("Soon after" is when the charge is six times as far along as the pair is from its path. Nothing slows the pairs down in these runs, so one that is left turning goes on for good.)

## Beside a row of charges

How fast pairs turn on average, in radians for each gap that the charges go. They can follow twice the speed of the charges. A wire has resting charges of the other sign as well, so that it has no charge on the whole. A beam hasn't.

| Distance from the row, in gaps | Wire, gaps by chance | 0.9 over the distance | Wire, even gaps | Beam, gaps by chance | Beam, even gaps |
|---:|---:|---:|---:|---:|---:|
| 0.25 | 3.53 | 3.60 | 6.01 | 2.79 | 2.73 |
| 0.5 | 1.83 | 1.80 | 0.04 | 1.18 | 0.71 |
| 1 | 0.86 | 0.90 | 0.00 | 0.32 | 0.00 |
| 2 | 0.42 | 0.45 | 0.00 | 0.06 | 0.00 |
| 4 | 0.23 | 0.23 | 0.00 | 0.01 | 0.00 |
| 8 | 0.11 | 0.11 | 0.00 | 0.00 | 0.00 |

- **If the gaps go by chance, the pairs beside a wire keep turning, and they turn about half as fast at twice the distance.** The field of a wire falls off like that too. We hadn't expected it. Pairs far off feel only the larger clumps and gaps in the row, and those take longer to go by.
- **If the gaps are even, only pairs very close to the wire keep turning.** Further off the pushes cancel out. In a real wire the electrons keep out of each other's way, so their gaps are somewhere between the two.
- **Beside a beam, with no resting charges, pairs mostly rock to and fro.** They all point away from it or towards it.
- **More charges don't make them turn much faster.** We come to that next.

The pairs need a little drag, or the jolts of the charges would make them swing harder and harder. In the table above it was weaker for pairs further off. So we ran the wire with gaps by chance again, with the same drag for all pairs, and then with four times as many charges as well. These are the rates times the distance:

| Distance from the wire | As above | The same drag for all | Four times as many charges |
|---:|---:|---:|---:|
| 0.25 | 0.88 | 0.98 | 0.92 |
| 0.5 | 0.91 | 0.98 | 0.87 |
| 1 | 0.86 | 0.86 | 0.87 |
| 2 | 0.84 | 0.82 | 0.94 |
| 4 | 0.92 | 0.87 | 0.97 |
| 8 | 0.90 | 0.92 | 0.95 |

It stays between 0.8 and 1.0 each time. So with random gaps the pairs turn at roughly the charges' speed over the distance, however many charges there are. A compass feels four times as much with four times as many.

## The sign

Swap all plus charges for minus ones. A pair that points the other way then feels just the same twist, so each pair turns as before. In our runs the two rates agree to within 1%, and by the equations they should be exactly the same. This stays true if the pairs twist each other as we have them do further down.

With a compass it matters. In 1876 [Henry Rowland](https://ajsonline.org/article/63281-magnetic-effect-of-electric-convection.pdf) spun a charged disc next to a needle, and the needle moved a little to one side. When he changed the sign of the charge, it moved to the other side, and so it did when he spun the disc the other way.

Fleming finds the way of the field with his right hand: the fingers go the way the pairs turn, and the thumb shows the field (Figure 6-16). That works for plus charges. In a metal wire it is electrons that move, and there it points the wrong way. If we turned the rule round for electrons, it would fail for plus charges.

The sign isn't lost altogether. It is in the way a pair points at the moment when a charge goes by. But it isn't in how the pair spins.

## Could we count pairs another way?

Fleming says that only a small share of the pairs take part (p. 56). Suppose each charge lines up some of the pairs. We count those with their minus end nearer to it as plus, and those with their plus end nearer as minus. This is our idea, and we only did the sum on paper (`counted` in `current.py`).

Now the count does turn round with the sign of the charges, and four times as many charges count four times as much. But the distance goes wrong. In Fleming's picture the share that a charge lines up is its electric field, which is four times weaker at twice the distance. Beside a wire the count then falls to a quarter at twice the distance, and a magnetic field only to half. If the share only halved at twice the distance, the count would come out just as a compass has it, but then the electric field would be wrong. Each pair would also have to answer to one charge alone, in a wire full of them.

## The push on a charge that goes through

Fleming says that spinning pairs sweep a moving charge aside (Figure 7-5). We sent a charge through pairs that all turn anticlockwise, with phases spread evenly, and took the mean. A plus number means a push to the left, as the charge sees it:

| The pairs turn at | Push on a plus charge | On a minus charge |
|---:|---:|---:|
| 0.25 | −1.1 | −1.1 |
| 0.5 | 1.8 | 1.8 |
| 0.75 | 4.2 | 4.2 |
| 1 | 5.8 | 5.8 |
| 1.5 | 7.5 | 7.5 |
| 2 | 7.6 | 7.6 |
| 2.5 | 6.8 | 6.8 |
| 3 | 5.3 | 5.3 |

(Rates are in radians for each spacing that the charge goes. Pushes are in units of a pair's moment of inertia times κ², over a spacing squared. The pairs can follow 1.4 times the speed of the charge.)

So they do sweep it aside. But plus and minus charges go to the same side: to the left at seven of the eight rates that we tried, and to the right at the slowest. By Fleming's rule these pairs stand for a field that points out of the page, and there a real plus charge would go to the right and a minus one to the left.
Fleming saw that there is a problem: "Unfortunately it is not that simple as negative charges deflect the opposite direction" (p. 66).

## Do neighbours pass it on?

He also says that "the spin of one zepton induces spinning in other nearby zeptons" (p. 57). So we let the pairs twist each other. Here are six rows, half a gap apart, beside a wire with gaps by chance:

| How hard they twist | Nearest row | 2nd | 3rd | 4th | 5th | 6th |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 2.95 | 1.17 | 0.75 | 0.55 | 0.43 | 0.40 |
| 0.5 | 3.15 | 1.04 | 0.60 | 0.38 | 0.25 | 0.23 |
| 1 | 2.84 | 0.58 | 0.18 | 0.14 | 0.07 | 0.05 |
| 2 | 1.72 | 0.08 | 0.06 | 0.00 | 0.03 | −0.01 |
| 4 | 0.54 | −0.07 | 0.02 | 0.02 | 0.00 | −0.01 |

And with even gaps:

| How hard they twist | Nearest row | 2nd | 3rd | 4th | 5th | 6th |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 3.62 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 0.5 | 3.43 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| 1 | 4.68 | −0.03 | 0.00 | 0.00 | 0.00 | 0.00 |
| 2 | 2.60 | −0.24 | 0.02 | 0.02 | 0.01 | −0.01 |
| 4 | 0.51 | −0.03 | 0.00 | 0.02 | −0.02 | −0.03 |

(The twist is how fast two neighbours swing in each other's push, in radians for each gap that the charges go.) If the pairs twist each other hard, little steady turning is left, least of all in the outer rows.

In those runs every row feels the wire. To see what the neighbours pass on, we then let only the nearest row feel it. These are the others:

| How hard they twist | 2nd row, steady turning | 3rd | 4th | 5th | 6th | 2nd row, how fast either way | 3rd | 4th | 5th | 6th |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 0.5 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.5 | 0.4 | 0.4 | 0.4 | 0.4 |
| 1 | 0.00 | 0.01 | 0.00 | 0.00 | 0.00 | 1.4 | 1.1 | 1.0 | 1.0 | 1.0 |
| 2 | −0.22 | −0.03 | 0.01 | −0.03 | 0.01 | 4.0 | 3.0 | 2.7 | 2.5 | 2.5 |
| 4 | −0.04 | −0.02 | −0.01 | −0.03 | 0.03 | 6.1 | 5.6 | 5.3 | 5.1 | 5.0 |

So the pairs do set their neighbours going, as he says. But they shake them about as often one way as the other. What gets passed on is the shaking, and not the way round.

## What would do it

Fleming takes his spinning pairs from Maxwell, who in 1861 thought of magnetism as small whirls in the aether. But Maxwell had two things. Between his whirls lay small round particles, like idle wheels between cogs, and those were electricity. In our own terms: let Fleming's pairs be the particles, and put wheels between them. The pairs' lean is the electric field, and the wheels' spin is the magnetic one.

- A wheel is sped up by the leans round it.
- A pair leans more if the wheels on its two sides spin differently, and less if charge flows by.

These are Maxwell's equations, so they have to give the right field. We put them in as they are, and didn't work out how pairs and wheels would push on each other to make them so. We ran them on a cut through a round wire, with charges that go at 0.3 light speeds:

| Distance from the wire, in gaps | The wheels spin at | A compass says |
|---:|---:|---:|
| 0.55 | 1.091 | 1.091 |
| 0.95 | 0.632 | 0.632 |
| 1.45 | 0.415 | 0.414 |
| 1.95 | 0.309 | 0.308 |
| 2.95 | 0.206 | 0.203 |
| 3.95 | 0.154 | 0.152 |

The wheels turn round if the charges change sign, and spin twice as fast with twice as many charges. That a moving charge is pushed by its speed times the spin of the wheels, and that plus and minus go opposite ways, is a rule that has to be added.

So the turning of pairs like ours can't by itself be the magnetic field. One way round that is to let something else turn between them that knows plus from minus. Another is to let a charge be something else: [a place round which the pairs make a whole turn](twist.md). Then their turning does give the right field, at least in a flat world. What it could be in Fleming's aether, we don't know.

## What this doesn't show

- **That magnetism can't come from pairs.** We only tried pairs with equal and opposite ends that turn in one plane, and Fleming's rule that their spin is the field.
- **What happens in a real wire.** There electrons dart about at random far faster than they drift. That would set the pairs turning both ways.
- **How magnets work.** We only looked at moving charges.
