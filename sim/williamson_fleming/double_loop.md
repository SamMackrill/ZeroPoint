# Williamson's loop among the pairs

Open [Williamson's loop](output/trapped_light.html#ball/williamson) in the lab. Code: `double_loop.py`. It uses the medium of
[Pairs that carry the whole field](full_aether.md): λ₀ = T₀ = c = 1, ω₀ = 10π, a = 0.06, the `share` law and β = 1.

**In short.** Williamson and van der Mark's electron is light that goes twice round a loop. We launched it among pairs that carry
the whole field. It doesn't stay. @FREE@ of the light is left near the loop after two turns of the light. A charge in the middle
keeps @CHARGE@ and a charge spread along the path keeps @RING@, but mostly as light of another kind and not as their loop. In this model nothing about
the path holds the light, and the loop owes its spin to its charge.

## What they proposed, and what we launched

*Is the electron a photon with toroidal topology?* (Annales de la Fondation Louis de Broglie 22, 133, 1997) rests on one postulate,
"a self-confined single-wavelength photon" (§1). Circularly polarised light goes twice round a loop before it closes. It twists exactly once on
the way, so its electric field always points inward (or always outward) and its magnetic field always points up. "The photon remains
uncharged" (§2). The field it has outside is what looks like a charge, estimated at 0.91 e (§3). Going round twice in each turn of the light
gives a spin of ½ħ (§4). The paper doesn't give the field at every place.

So the start is **our reading** of it:

- The light sits in a soft tube round the path. The path goes round a ring half as thick as the loop is wide, and one wavelength is 3 λ₀, so the loop's radius is @RADIUS@ λ₀.
  That is four times the reach of the torque between pairs.
- The electric field turns once in the frame of the path. The magnetic field is as strong and square to it, so the energy flows
  along the path.
- We then take out the parts of both fields that have ends. A magnetic field can't have any. An electric field ends on charge, and in these equations
  div **p** can never change, so light that starts with no charge can't gain one.

That last step also takes away what made the loop look charged. Two kinds of run put something in its place:

- **A charge along the path** ("ring"). One charge is spread evenly along the path, as soft as the tube, and lines up the pairs all round it. From outside
  it looks like the charge they describe.
- **The ends that were taken out** ("own"). The drawn field fades out at the edge of the tube, so its lines end there. That makes as much
  plus as minus, and from far off it looks like no charge.

Like every charge in this lab, these stay where they are put. In their picture the field that looks like charge belongs to the light and comes with it.

## What happened

Share of the light within four loop radii of the middle, after 2 turns of the light. With a charge the second figure is after 4 turns.

@TABLE@

- **With no charge** the light is mostly gone in one turn. Weak and strong light do the same.
- **With a charge in the middle** some light stays, and the share levels off. We listened to the pairs near the middle for 20 T₀ more.
  They swing most strongly at @LEFTCHARGE@ turns per T₀, not the loop's @RATE@, and @ABOVECHARGE@ of the swinging is above the ceiling, the highest rate that weak waves in open
  space can have. Such light can't be carried off as waves of its own rate. It is the kind of light that [a charge can hold](full_aether.md), shaken out of the launch.
- **With a charge along the path** the same thing happens, @LEFTRING@.
- **With only the ends put back**, @OWN@ stays. With them as strong beside the light as in the drawing it is @OWNSTRONG@.
- **Light shaped to fit the charge** ("held") stays: @HELD@ after 4 turns.
- **Smaller loops** keep more for longer. Their waves are shorter, and near the ceiling short waves travel slowly. With no charge
  this only puts off the leaving.

**Why it leaves.** Their light turns @RATE@ times per T₀. Waves in open space can turn at any rate up to 2.289, so there are always some
that can carry it off, and in these runs they do. For the ceiling to help, the loop would have to be so small that the torque blurs it.

## What would hold it

Light stays on a path if it goes slower there than outside, as in a glass fibre. `guided()` draws such a path by hand and launches
their loop on it. Nothing in the model makes such a path. Light can be slowed in two ways, and both are here. Either the electric and the
magnetic constant both rise, each by the slowdown, or only the electric one does, by its square. The table gives the share still near. Turns are of the slowed light.

@SLOWTABLE@

These shares depend on the launch, which doesn't quite fit the path. More than half of the light leaves in the first turn even on the slowest paths. The loss in
the last turn says more about the path itself. Either way, up to four times slower holds almost nothing, and to keep a fifth
for six turns takes seven to ten times. That is what we tried, and a launch shaped to fit the path might need less.

**Our lined-up pairs do the opposite.** Harder to line up means faster light. For long, weak waves among pairs that are 90% lined up,
the speed rises to √(artanh 0.9 / 0.9) = 1.28 c if the wave's field points across the pairs, and to 1/√(1 − 0.9²) = 2.29 c if it points along them.

**This may be at odds with Fleming.** He says that "the speed of light is reduced near matter" (*The Zero-Point Universe*, ch. 23), because matter adds to the
torque, and that this changes both the electric and the magnetic constant (*General relativity as a quantum van der Waals torque
effect*, pp. 2–4). In our rule more resistance to lining up lowers the electric constant, and long waves speed up near a charge. Those
stiffer pairs are also what holds light near a charge. A rule under which light slows near a charge needs its own test. It should
raise both constants, as he says, and we would have to see again whether a charge still holds light.

## The spin comes from the charge

Angular momentum of the launched loop, as a multiple of ħ for each quantum of light (energy over 2π times the rate, in empty space):

@SPINTABLE@

As we drew it, their loop has about ½ħ. Some of that comes from ends on the drawn magnetic field, which can't be there. Without them
@REAL@ is left. Take the ends off the electric field as well, so that there is no charge anywhere, and it goes to almost nothing.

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
- The rate of what stays is where the swinging near the middle is strongest. It doesn't show that all of that light turns at one rate.
- Other shapes of tube, or light with a different strength at each place, weren't tried.
- These are static pairs. Each pair keeps its place, and pairs that vanish and form again are tested in [the other runs](full_aether.md).
