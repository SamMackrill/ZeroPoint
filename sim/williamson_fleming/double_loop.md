# Williamson's loop among the pairs

Open [Williamson's loop](output/trapped_light.html#ball/williamson) in the lab. Code: `double_loop.py`. It uses the medium of
[Pairs that carry the whole field](full_aether.md): λ₀ = T₀ = c = 1, ω₀ = 10π, a = 0.06, the `share` law and β = 1.

**In short.** Williamson and van der Mark's electron is light that goes twice round a loop. We launched it among pairs that carry
the whole field. It doesn't stay. @FREE@ of the light is left near the loop after two turns of the light. A charge in the middle
keeps @CHARGE@, but as light of its own kind and not as their loop. The loop's own charge keeps @OWN@. In this model nothing about
the path holds the light, and the loop owes its spin to its charge.

## What they proposed, and what we launched

*Is the electron a photon with toroidal topology?* (Annales de la Fondation Louis de Broglie 22, 133, 1997) proposes one wavelength
of circularly polarised light that goes twice round before it closes. The light twists once on the way, so its electric field always
points the same way relative to the loop. That gives the loop a charge. The paper assumes that the light stays in (pp. 135–140), estimates the charge
from the energy (pp. 141–143) and puts the spin at ½ħ (§4). It doesn't give the field at every place.

So the start is **our reading** of it:

- The light sits in a soft tube round the path. The tube is half as wide as the loop, and one wavelength is 3 λ₀, so the loop's radius is @RADIUS@ λ₀. That is four
  times the reach of the torque between pairs.
- The electric field turns once in the frame of the path. The magnetic field is as strong and square to it, so the energy flows
  along the path.
- We then take out the part of the electric field that starts or ends on the loop. In these equations div **p** can never change, so
  light that starts with no charge can't gain one.

That last step removes the loop's own charge. The runs called "own" put it back. It lines up the pairs along the path, and like
every charge in this lab it stays where it was put. That is a limit of the model, since in their picture the charge goes round with the light.

## What happened

Share of the light within four loop radii of the middle, after 2 turns of the light. With a charge the second figure is after 4 turns.

@TABLE@

- **With no charge** the light is mostly gone in one turn. Weak and strong light do the same.
- **With a charge in the middle** some light stays, and the share levels off. We followed what stays. It turns @LEFTCHARGE@ times per T₀, not
  the loop's @RATE@. Light at that rate is above the ceiling, the highest rate that waves in open space can have, so nothing can
  carry it off. It is the light that [a charge can hold](full_aether.md), shaken out of the launch.
- **With the loop's own charge** the same thing happens with less light, @LEFTOWN@.
- **Light shaped to fit the charge** ("held") stays: @HELD@ after 4 turns.
- **Smaller loops** keep more for longer. Their waves are shorter, and near the ceiling short waves travel slowly. With no charge
  this only puts off the leaving.

**Why it leaves.** Their light turns @RATE@ times per T₀. Waves in open space can turn at any rate up to 2.289, so there is always one
that can carry it off. For the ceiling to help, the loop would have to be so small that the torque blurs it.

## What would hold it

Light stays on a path if it goes slower there than outside, as in a glass fibre. `guided()` draws such a path by hand and launches
their loop on it. The pairs on the path line up more easily, by the square of the slowdown. Nothing in the model makes such a path.
Turns are of the slowed light.

@SLOWTABLE@

About half of the light leaves in the first turn, because the launch doesn't quite fit the path. So their loop could last, but only
if light went about seven times slower on it.

**Our lined-up pairs do the opposite.** Harder to line up means faster light. For long, weak waves among pairs that are 90% lined up,
the speed rises to √(artanh 0.9 / 0.9) = 1.28 c if the wave's field points across the pairs, and to 1/√(1 − 0.9²) = 2.29 c if it points along them.

**This may be at odds with Fleming.** He says that "the speed of light is reduced near matter" (*The Zero-Point Universe*, ch. 23), because matter adds to the
torque, and that this changes both the electric and the magnetic constant (*General relativity as a quantum van der Waals torque
effect*, pp. 2–4). In our rule more resistance to lining up lowers the electric constant, and long waves speed up near a charge. The
stiffer pairs near a charge are also what holds light there. A rule under which light slows near a charge needs its own test. It should
raise both constants, as he says, and we would have to see again whether a charge still holds light.

## The spin comes from the charge

Angular momentum of the launched loop, as a multiple of ħ for each quantum of light (energy over 2π times the rate, in empty space):

@SPINTABLE@

As the paper draws it, their loop has about ½ħ. Take its charge out and that goes to about zero.

There is a reason. Take a field that looks the same at every angle round the axis. If neither **p** nor **B** has ends, the parts that
carry spin about the axis can be written as the curls of two stream functions, ψ and χ. The spin is then the integral over
the (ρ, z) half-plane of ∂(ψ, χ)/∂(ρ, z), which depends only on the edge, where both are zero. About five sixths of the light in their loop looks the same at every angle,
and the rest turns out to carry very little spin. Loops that twist the other way, or twice, look much less alike from angle to angle, and keep some.

## Checks

- **Exact answer.** Weak light with no charge near is a sum of waves that each keep their own rate, so it can be worked out with
  no steps in time. Without the absorbing edge the solver agrees to four digits.
- **Edge.** The edge of the box soaks up a little more than open space would. A box half as wide again gives @WIDE@.
- **Grid.** 180³ in place of 128³ gives @FINE@.
- **Launch.** Blending the light along the path matters. Taking the nearest point of the path left jumps between the two passes,
  and the share that stayed then depended on the grid.
- **Set off as a wave.** Launched so that the pattern moves at the rate of a wave of its length, whatever magnetic field that takes,
  the light leaves in the same way: @WAVE@.
- **β = 0**, where only lining up gets harder, gives @LIGHT@.

## What this doesn't show

- It doesn't test their claim that light can hold itself on the loop by some means outside these equations. In 2015 Williamson
  added an extra field, the pivot, to do that. We tried the pivot [in empty space](pivot.md), not here.
- The charge is a stand-in that we put there. Light can't make one in these equations. For that, pairs would have to hand charge on:
  dp/dt = curl **B** − **j**, with a rule for **j** that Fleming doesn't give.
- Other shapes of tube, or light with a different strength at each place, weren't tried.
- These are static pairs. Each pair keeps its place, and pairs that vanish and form again are tested in [the other runs](full_aether.md).
