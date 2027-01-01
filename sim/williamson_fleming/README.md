# Williamson–Fleming Simulation (Phases 1, 2 and 2b–2f)

Offline Python (`numpy` + `torch` CPU + zero-dependency OpenCL GPU via `ctypes` + stdlib `unittest`) simulation suite investigating whether local dipole interactions in Ray Fleming's zero-point aether model can generate or sustain the toroidal double-loop energy flow of Williamson & van der Mark (1997, `B16`), alongside a linear vacuum comparison against Williamson (2015, `B17`).

When an OpenCL GPU is available (e.g., AMD Radeon RX 7900 GRE), the 3D Yee–Lorentz solvers (`solver_3d.py`, `trapped_states.py`, `pair_ensemble.py`) automatically run fused OpenCL kernels in FP32/FP64 with zero external dependencies and fall back transparently to CPU if none is present. Override device selection with `WF_DEVICE=auto|gpu|cpu`.

See the full specification, review notes (`R1–R18`, `S1–S12`), and settled decisions in [docs/planned-experiments/williamson-fleming-plan.html](../../docs/planned-experiments/williamson-fleming-plan.html).

Going on with this work? Start with the [handover note](HANDOVER.md).

## Interactive vortex lab

**Trapped light** is the opening tab. Light between the
dipole resonance and 1.41 times that frequency cannot travel through the medium. Strong
light in that range softens the dipoles, opens a clear pocket and is reflected back
into it. With the pivot on this has an exact solution. A randomly pushed patch kept 97.6%
of its energy for 400 T₀ on two grids. It is a single round patch with photon-like spin, not a
double loop. See [the study](trapped_light.md) or [the standalone page](output/trapped_light.html).
Rebuild it with `python -m sim.williamson_fleming.vortex_lab --ball-only`.

**What we've found** is the tab's first view. It starts with Williamson and van der Mark's electron and lists what an electron has to do, with how far the pairs get at each and a link to its lab. Below are all our questions, each with a short answer, a small drawing and a link to the runs behind it. Those on matter, gravity, the aether and quantum puzzles are background, and folded away. At the end their electron is set beside the light that a charge holds here.

**Try it live** is not a recording. The browser works out a flat world of pairs as you watch (`flat_light.js`, checked against `flat_light.py`), so you can drag a charge about, make it jump, bring up a second one or let opposite charges meet.

**Williamson's loop** launches Williamson and van der Mark's 1997 electron, light going twice round a loop, among pairs that carry the whole field.
Nearly all the light leaves. A charge keeps some of it, but mostly as light of another kind (`double_loop.py`, [study](double_loop.md)).

**Slow light** asks what a charge can hold if light goes slower near it, as Fleming says it does near matter. The light in our earlier runs gets away. Light
that swings to and from the charge, with two to five crests, still stays (`slow_light.py`, [study](slow_light.md)). Runs in 3D bear that out for weak light with four crests, which stayed round a still charge for 300 T₀. Stronger light broke up. Sped up gently, a charge that slows light kept 76 to 96% of it at up to 6% of light speed, and its pairs broke at about 10%. One that doesn't slow light kept 97% at 10% and lost it at 20% (`slow_pairs.py`).

**Light makes charge** is live too. A pair turned past a set limit lets go, and its ends join its neighbours' ends. A ring of light closing in on one spot
then leaves charge behind, always as much positive as negative (`letting_go.py`, [study](letting_go.md)). Weaker rings can wipe it away, and strong light breaks up a charge that is already there. If a charge has to stay in one piece, strong light that goes round in circles draws it in to its middle. If charge can only come whole, strong light frees one of each kind and weaker light frees none
(`whole_pairs.py`, [study](whole_pairs.md)). The rules are ours, built on Fleming's account of pair production.

**Push a charge** lets go of the charge itself. It has no mass and nobody moves it. At each jump it goes where the pairs round it pull it, just far enough that the energy stays the same. Pull it along and let go, and it carries on, kept going by the pairs it set turning.
The harder you push the less it gains, so it hardly passes light speed, and two opposite charges fall together (`inertia.py`, [study](inertia.md)). It runs in 3D (`push3d.py`, and `ball_world.js` in the browser) or in the flat world. In 3D two charges pull on each other by the inverse-square law, which we never put in. Fleming says that inertia is magnetism and inductance at work. The rule for the jumps is ours.

**Electron and nucleus** puts that charge near a nucleus that is held still, live and in 3D. Thrown round it, the electron sheds light and falls in. Add random light, half a quantum in every wave, and it is jolted about
in a cloud instead (`atom.py`, and `atom_world.js` in the browser, [study](atom.md)). In weak light the cloud is as big as quantum mechanics says, with nothing left for us to choose. In stronger light short waves throw the electron about, the cloud is too big, and in the end the electron gets away.
Fleming suggests that pairs which keep taking the electron's place would make such a cloud. The random light and the rule for the jumps are ours.

**Two atoms** puts two of those electrons side by side, each held to a nucleus of its own by a spring. Neither atom has any charge left over. If the same random light goes past both, they pull on each other, as hard as quantum mechanics says
and with the same change of law as they are moved apart (`two_atoms.py`, and `two_atoms_world.js` in the browser, [study](two_atoms.md)). If each has light of its own they push instead, unless they are both close together and held loosely. With the electrons on rods, one rod turns until it points at the other atom.
Fleming builds his account of forces on this pull. The springs, the random light and the rule for the jumps are ours.

**Light in glass** sends light past a grid of atoms in the flat world, each with a massless electron on a spring. The light slows down by itself, 1.50 times here, and to within 0.2% of what a sum over the grid gives (`glass.py`, and `glass_world.js` in the browser, [study](glass.md)).
It bends by Snell's law. With the springs cut, the block is a mirror. No light is caught on the way, as Fleming insists. But he puts the slowing down to more torque from the pairs, and here the pairs pull back less, because the electrons have taken over part of the tilt.

**Slow light and gravity** puts Fleming's rule for light near something heavy into the flat world, and lets go of light trapped between two mirrors. It falls, with no force put in (`fall.py`, and `fall_world.js` in the browser, [study](fall.md)).
If the gap between the mirrors stays the same, it falls twice as fast as a stone. If the gap shrinks half as much as light slows, it falls as fast as a stone does, starlight bends as far as is seen, and Mercury's path turns as it should. Fleming would like to do without any shrinking.
We put in that something heavy slows light, and haven't got it out of the pairs. The mirrors are ours.

**Fatio's push** tries the account of gravity in Fleming's book: random light presses on everything from all sides, and bodies shade each other from it. Two bodies in random light are pushed together, and the push goes down with distance as gravity would in a flat world (`shadow.py`, and `shadow_world.js` in the browser, [study](shadow.md)).
But they must keep the light they stop, and so heat up. If they give it back, that fills in the shadows, and only a little push close up is left. The bodies are ours.

**Two kinds of pairs** tries Fleming's own way for that push to reach far. Electron-like and proton-like pairs have an electric and a matter charge at each end, and between one of each kind the matter ends push when the electric ends pull. He takes that push for gravity.
Worked out between every two ends, the pull is always just as strong, so the two kinds don't feel each other. In a whole jittering sea of both, two bodies are pushed together, but the energy goes down as 1/distance⁶, as it does with one kind (`kinds.py`, and `kinds_world.js` in the browser, [study](kinds.md)). The springs and the even grid are ours.

**Speed of gravity** takes up Fleming's claim that gravity must go at least 2 × 10¹⁰ times as fast as light, or stars and planets would be pulled to where things were and fly off. He also says that gravity goes from pair to pair, so we let each new pair take over how slow it is, and how that is changing, from the pair before it and its neighbours.
At light speed, that is enough: the dent round a star goes down as 1/distance, a star on the move takes it along, and two stars keep going round each other. They come a little nearer in each turn, by as much as they should lose to the waves they send out (`passing.py`, and `passing_world.js` in the browser, [study](passing.md)). The rule for how pairs hand it on is ours.

**Falling alike** lets go of patches of light that hold themselves together, where light and pairs are slower. Slow light and slow pairs pull on each just as hard as its energy says they should, and make it shrink by the right amount.
But if each pair keeps its swing to itself, as in most of this lab, a patch is too easy to get going. It falls 1.2 to 1.3 times as far as a stone, and a strong patch falls further than a weak one. If pairs hand their swing on to their neighbours at light speed, all of them fall as a stone does. Push such a patch along, and it gets shorter and its clock slower, as relativity says (`drop.py`, and `drop_world.js` in the browser, [study](drop.md)).

**Aether wind** asks whether anyone in a room that rushes through Fleming's aether would notice. A lamp flashes among mirrors. If the room keeps its shape and only its clocks slow, light from the ends comes back late, and the flash comes back blurred.
We also make the room shorter and its clocks slower, by the rule that our patches came close to by themselves when pairs hand their swing on. Then light comes back just as it does at rest (`wind.py`, and `wind_world.js` in the browser, [study](wind.md)). The shape and the clock of the room are put in, so this is a check of the rule, and not a room built out of patches.

**Aether drag** asks why an aether full of light doesn't slow down whatever rushes through it. Two swarms of atoms race through random light. In our model warm light brakes them, as Einstein and Hopf found in 1910.
If a wave half as long has twice the energy, as in Planck's zero-point light, they keep nearly all their speed. If that light goes on to every pitch, there is no brake at all on average, as Fleming says. But it jostles the atoms more and more, and without its shortest waves it would brake whatever goes fast (`drag.py`, and `drag_world.js` in the browser, [study](drag.md)).

**Spinning pairs** asks what keeps Fleming's pairs turning, when a pair that turns gives off light and is slowed by it. We leave pairs alone with random light. In light with Planck's zero-point energies they settle at a spin close to ℏ on average, or ½ ℏ along any one line,
however hard they are to turn, however much charge they have, and with or without matter close by. But only the average is that, and each pair's spin keeps changing. Timothy Boyer did a sum like it in 1970 (`spin.py`, and `spin_world.js` in the browser, [study](spin.md)).

**Protons as knots** asks whether a proton could be a knot in Fleming's pairs, as Tony Skyrme thought of protons in 1961 without an aether. Each pair is turned about the line that runs from it to one place, by a whole turn in the middle. Such knots last, pull at each other if they are turned the right way, and join into hollow shells with holes. One that is as heavy and as big as a proton can keep the whole of its spin.
But it has no electric charge yet, and several of them hold on to each other much too tightly (`nuclei.py`, and `nuclei_world.js` in the browser, [study](nuclei.md)).

**Casimir's push** asks whether random light could hold a nucleus together, as Fleming says. Two plates in random light are pushed together, and most of the light doesn't matter, as it pushes on both sides alike.
Then we do the sum that he asked for, for two balls the size of protons at any distance. If they were perfect mirrors, light would pull them together about as hard as the nuclear force does. But the pull never stops close up, not even between open shells like his,
and real protons let nearly all light through, which leaves less than a millionth of the pull by our estimate.
If protons stopped waves of the pairs instead, the pull would stay close to the nuclear force from 0.5 to 5 fm, but it would reach too far, and never turn into a push close up (`casimir.py`, and `casimir_world.js` in the browser, [study](casimir.md)).

**Two slits** sends photons at a wall with two slits, one by one. Fleming says that they can only make fringes if their fields are much faster than light. Here a wave of pairs goes through both slits at light speed, and the photon's central pair goes where the energy of the wave goes.
It goes through one slit, never faster than light, and the dots lie where the light does. That still nearly works if it goes in hops of half a turn, as long as one of his pairs lives. If the wave spread sideways faster than light, the fringes would be further apart than they are
(`slits.py`, and `slits_world.js` in the browser, [study](slits.md)).

**Twin photons** asks where a field faster than light would really help. Some light sources make photons two at a time, with an odd link between them. At two filters that stand alike they always do the same, and at two that don't, less often than any plan made at the lamp allows. Fleming doesn't write about them, as far as we have found. If each of his photons goes its own way, they fail.
If the first sends word to the other through the aether, and word gets there in time, they do as real ones do. Two tests that went on for half a day or more say that word would have to be at least about 10,000 times as fast as light, if we go through the aether at less than a thousandth of light speed. They can't rule out word as fast as Fleming's fields, as the photons don't come in step well enough. But the word is our idea, put in by hand
(`twins.py`, and `twins_world.js` in the browser, [study](twins.md)).

**Two whole turns** asks whether a ball that holds on to the pairs around it can keep turning without tearing the aether. It can, if the pairs can turn any way and each holds on to its neighbours: they come free again after every two turns, and not after one. The wave of an electron needs two turns as well. But the ball gives off waves, so somebody has to keep turning it, and if it goes too fast the pairs are late.
[The study](belt.md) has the numbers. Run it with `python -m sim.williamson_fleming.belt`.

**Magnetism** asks whether a magnetic field is spinning pairs, as Fleming says. Beside a wire his pairs do keep turning, the way he says and about half as fast at twice the distance, if the charges come at random gaps. But they turn the same way for plus and minus charges, and they sweep both to the same side, and a real magnet does neither.
Neighbours don't pass the turning on either. They shake each other, but as often one way as the other. James Clerk Maxwell's picture of 1861 had wheels that spin between the parts that shift. If we put wheels between Fleming's pairs, they spin just as a compass says (`current.py`, and `current_world.js` in the browser, [study](current.md)).

**Charge as a twist** tries another idea of what a charge is. Pairs don't point at it. They only want to stand as their neighbours do, and a charge is a place round which they make a whole turn, one way for plus and the other way for minus. In a flat world that one rule gives light, charges in whole numbers that push and pull each other, and magnetism with the right sign. Where two strong beams of light cross, new charges can come up, as many plus as minus.
But in real space such a twist runs along a line and not round a point (`twist.py`, and `twist_world.js` in the browser, [study](twist.md)).

**Charge in real space** goes back to pairs that point, but puts in no charge. A charge is a place that all pairs round it point away from or towards. On their own such pairs pull a plus and a minus together almost as hard from far away as from near by. With a wheel between each two neighbours, as in Maxwell's picture of 1861, the field falls to a quarter when the distance doubles, plus and minus pull and two alike push, a moving charge turns the wheels as its magnetic field says, and light that hits light can make new charges.
But an electron made like this would be wider than a proton (`hedgehog.py`, and `hedgehog_world.js` in the browser, [study](hedgehog.md)).

**What makes a charge?** asks what Fleming leaves open. To him, charge is the ability to polarise the aether, which means to make the pairs line up. Here a wave does it that turns the same way everywhere. It winds the wheels between the pairs, and they line the pairs up. So the charge is the wave itself, and it sits in the middle, where the one of our earlier electrons sat about 3 pm off.
The wave is the one that Dirac wrote down in 1928, and it stays in a hole that it makes in the pairs. With an electron's spin and weight it is 1.21 pm in radius, as Fleming expects, and about 15% too strong a magnet. It coasts, and it doesn't topple. But an uneven push tears some of it off, and nothing here says why every electron has the same charge (`polarise.py`, and `polarise_world.js` in the browser, [study](polarise.md)). A weakly bound branch (`loose.py`, [study](loose.md)) matches the electron's measured magnetic moment and survives a radial pulse, but a Cauchy–Schwarz bound forces its radius to 11–15 pm, worsening scattering and still allowing opposite spins to share one hole.

**Whole charges** asks why every charge is the same. Dirac thought that empty space is full: every place with an energy below zero is taken already, by one wave each. Fleming points to that sea too. Here each pair can keep time with the others, or be early or late. Where the pairs along a row turn right round once in that way, exactly one charge gathers, or none if they turn too sharply, but never a part of one. An uneven push doesn't tear any of it off, and two of them push each other away.
In full space a ball of pairs that turn over holds exactly one charge too. But whether it holds itself depends on how we count that sea, and in the plainest way it doesn't. And it looks more like a proton than like an electron, since it needs a partner that weighs the same and has no charge (`whole.py`, and `whole_world.js` in the browser, [study](whole.md)).

**How strong a charge** asks what sets the famous 1/137. Fleming calls a charge a unit polariser: it always lines up the same amount of the aether, so its strength only says how easily the pairs let themselves be lined up. Here a pair is a wave below zero and the empty place above it, and Williamson's loop is how far a field can pull it.
Seen from close by, through fewer pairs, a charge should be stronger. Five readings from CERN and Japan say that it is, and by the right amount, if all pairs take part that have ever been counted. Down to Planck's length those give 67 of the 137 that a real charge needs. With the heavy proton family that Fleming expects, and nobody has seen, it would be 113. No quarks are needed (`strength.py`, and `strength_world.js` in the browser, [study](strength.md)).

**Light and electron** asks if the two are the same stuff. Fleming says that light is made of pairs of an electron and a positron, and Williamson says that an electron is made of light. On one row of pairs over Dirac's full sea, without weight, both are right. In a flash the pairs swing out and come back, and in an electron they go right round, once. An electron next to a positron, pushed together, is a flash.
A soft whole turn makes exactly one electron and nothing else. That has been done in very cold chips, and one turn gives what we work out. Two whole turns in one place cost four times as much as one, which turns out to be the same rule as one wave for each place. The tab shows the row live in 3D, which turns bring pairs along, what was read, where two electrons are found, the smallest flash, and how much of an electron is light (`same.py`, and `same_world.js` in the browser, [study](same.md)).

**A ringing aether** asks if the particle of 125 GeV, which Fleming calls just one more resonance, could be the aether itself that rings. If all pairs hold each other tipped, they ring at twice the weight that they give, as cold metals do. Such a ring holds on to each thing as hard as the thing is heavy, and that was read. But in the simplest sum it rings at 345 GeV, 2.76 times too high. Adding a longer-range pull (`reach.py`, [study](reach.md)) lowers it only to 319.6 GeV for running electricity (leaving electron mass fine-tuned to 2 parts in 10⁴³) and stops at 204.0 GeV even at the critical long-range edge. The tab lets go of 600 waves live, in the aether and in a cold metal (`chime.py`, and `chime_world.js` in the browser, [study](chime.md)).

**Changing places** asks why two electrons can't be in the same place in the same state. Fleming asks which force does that, and it may not take any. Williamson's electron fits together after two rounds and not after one, so after one its wave is upside down. A row of pairs that hold on to each other shows that to change places leaves the same behind as to turn once. So when two that are alike change places, their wave is upside down too, and they can't share a place.
With that one sign and nothing adjusted, helium comes out where it was found, to one part in 9,800 or better. That the wave follows the row is a step that we take on trust. The tab shows the row live in 3D while two balls change places, where the two electrons of helium are, and what atoms would be like if one round were enough (`swap.py`, and `swap_world.js` in the browser, [study](swap.md)).

**A turn in full space** asks what becomes of the whole turn that makes an electron on a row of pairs. In full space it is a wall in which the dials of the pairs go round once. Light that passes it comes out with its swing twisted by 1/137 of a radian, and that has been read off in crystals. In a magnet the wall holds exactly one electron for each line of the field, because there full space falls apart into rows.
But a single flash can't turn the dials for good, and an electron can't be such a turn closed to a ring: its own magnet is far too weak. So its charge must sit in the wave. A magnet does let any pull tip the pairs, which would give an electron weight, but charges hide themselves there, and it comes out far too small unless Fleming's proton family is real. The tab shows the wall in 3D with light going through, the lines of a magnet with their electrons, two flashes that meet, the ring, and the weight in a very strong magnet (`wall.py`, and `wall_world.js` in the browser, [study](wall.md)).

**Inside a flash** goes on with real light in full space. There an electron and a positron open inside the light, go round each other and close again, and which way they go round is which way the light turns. Nothing has to hold them, because they never have the energy to leave. They open about as wide as Williamson's loop.
At CERN muon pairs in light were hit more than 8,000 times. How they share the light's energy comes out right with nothing adjusted, and they weigh in light what they weigh outside, while Fleming says that such pairs have no weight. All kinds of pairs that were counted make up at most half of a flash, just as they give half of a charge's strength. The tab shows the pairs in 3D, the readings with a slider for the weight, and how much of light is pairs (`flash.py`, and `flash_world.js` in the browser, [study](flash.md)).

**Why it has weight** asks what the pairs must do to give an electron its weight. Weight keeps turning a wave over between right and left, and electrons and pions have been read to do just that. If the pairs pull on each other hard enough, they hold each other tipped, and every wave among them turns over. An electron takes one pair's place, and its weight is the energy that this pair can no longer give. Fleming says much the same.
In cold tin and indium, electrons hold each other this way, and the readings fit. But the pull between charges is 144 times too weak to do it in the aether, and we don't know what else pulls. The tab shows a live wave that turns over, 420 sticks that hold each other tipped, what it costs to put an electron in, how hard the pull must be, and what was read of the Higgs (`weight.py`, and `weight_world.js` in the browser, [study](weight.md)).

**82 charges at once** asks if 82 protons do 82 times as much as one, as Fleming's unit polariser should. Nearly: close to many charges the pull is strong, and there the pairs lean a bit more than their share. Muons that fall round mercury, thallium and lead have been read well enough to tell. There the pairs did 98.4 ± 0.3% of what the plain rule gives, and our sum says 98.0%.
In a field that is stronger still, pairs are torn right out. Round a nucleus that would begin at about 170 protons, and nobody has made more than 118. The tab shows the pairs round a nucleus, a falling muon next to the readings, and two plates that pull pairs out as often as they really would (`lean.py`, and `lean_world.js` in the browser, [study](lean.md)).

**The loop in the beat** takes away the hole and the line and looks closely at Dirac's wave by itself. A cloud of it that is half above zero and half below goes round a circle at light speed, and it fits only after two rounds. The wider the cloud, the closer the circle comes to 0.193 pm in radius, which is just the size of Williamson and van der Mark's loop. Nothing has to hold it.
In a full aether an electron can't tremble like that. There its charge is a cloud that goes round any spot where you find some of it, as Victor Weisskopf found in 1939, and half of it is within 0.36 pm. And the loop is always just too small for a collision to show, so the electron looks like a point, as real ones do. The weight is put in, and the wave is Dirac's and not light (`beat.py`, and `beat_world.js` in the browser, [study](beat.md)). Plugging the lab's pair counts (`strength.py`) into the two-loop QED anomaly (`moment.py`, [study](moment.md)) matches the published heavy-matter contribution (`1.859 × 10⁻¹²` vs `1.861 ± 0.007 × 10⁻¹²`) and brings the free wave within `0.015 × 10⁻⁶` of Fan et al. (2023).

**A wave on a loop** asks what could hold Williamson's loop. If the pairs go once from early to late round a line, a wave on that line has no weight, runs along it at light speed, and stays. On a closed loop it fits only after two rounds, and has a spin of ½. A thin loop that costs by its length and weighs as much as an electron is just as strong a magnet, and 0.386 pm in radius. In fuller sums it is about a fifth too strong.
So far the pairs are held still. The wave is Dirac's and not light, and whether the loop holds itself depends on how we count Dirac's sea. In the plainest way it would shrink away (`loop.py`, and `loop_world.js` in the browser, where you can draw your own loop, [study](loop.md)).

**Charge and spin in one** puts a wave into the middle of that charge, one that counts how far the pairs have turned. It stays there and turns on and on. Walk round the charge, and it takes two rounds to fit together, as the light does in Williamson and van der Mark's drawing. One quantum of it has an electron's spin of ½, and without the charge it has none.
With an electron's charge and weight it is about 2 pm in radius, not far from what Fleming expects. Its magnet is about three times too strong with our usual rules, and about right if the wave is held harder. But that is a choice. And its charge sits at one end of the wave, which real electrons show nothing of (`both.py`, and `both_world.js` in the browser, [study](both.md)).

**Push it along** does to that thing what you would do to an electron: push it with an electric field and let it go. It goes on by itself, although no pair goes along with it. Each place hands it on to the next. The faster it goes, the more energy it has, the slower its clock runs and the shorter it gets, as Einstein says. Its clock is the wave.
And as it moves, its wave has stripes, as Louis de Broglie said in 1924 that an electron's must, and as Williamson and van der Mark expected of theirs. With our usual rules they are about 13% too wide (`along.py`, and `along_world.js` in the browser, [study](along.md)).

**Does its spin last?** gives our electron a knock and waits. After a light one it wobbles, but stays upright and keeps nearly all of its spin. A hard one topples it, and from then on it tumbles end over end, as the first American satellite did. The knock has then taken a quarter of its spin or more, for good. If something rubs, it gives up nearly all of it, and is only about 1% lighter then.
A real electron can't do any of that, because its spin comes in steps, and nothing in our rules makes such steps (`topple.py`, [study](topple.md)).

**All alike** asks why every electron has just the same charge and spin. Fleming says that the reason must lie in the aether. So here the aether gives to the wave where there is a fair amount of it, and takes from it everywhere else. Then ones that begin with a fifth of an electron's wave or with twice as much end alike, and one that begins with far too little loses all of it. How much they end with depends on the numbers in our rule. And one that has toppled doesn't get up again.
Such an aether also slows down whatever moves through it. A real electron goes on for ever, so our rule can't be right as it stands (`alike.py`, [study](alike.md)).

**When two meet** puts two of them next to each other and lets go. A plus and a minus pull each other, meet and wipe each other out, and nearly all of their energy goes off as light and other waves, as when an electron meets a positron. That takes pairs that turn opposite ways. If they turn the same way, a lump without a charge stays. Two strong charges that are alike push each other off.
From far off, two with a charge as weak as an electron's do so as well, as hard as Coulomb's law says. But if they come within about 9 pm of each other, they pull each other in and melt into one, and real electrons never do that (`meet.py`, and `meet_world.js` in the browser, [study](meet.md)).

**Keeping two apart** gives them what Fleming says is missing, a second charge that pushes matter away from matter and pulls antimatter in. If it is as strong as the electric one, as in his book, two electrons melt into one just as before. If it is hundreds of times stronger, slow ones turn round and part. But only from about a thousand times on do two weigh less apart than as one.
At two to three times that, it tears each electron apart from inside. And real electrons that are shot at each other show no such push. So something else must keep them apart (`apart.py`, [study](apart.md)).

**Knots of pairs** asks whether Williamson's double loop can hold itself together, if it is made of pairs and not of light. Pairs that point one way then lie on a closed loop, and the loops of any two ways are linked like a chain. If it costs energy to make a field, such a ring keeps its size, and so does a trefoil. The double loop only stands like a pencil on its tip. Shake it, and it seems to come back, but later on it falls over into a ring with two twists. Turning it like a top doesn't help, as waves carry the spin away.
And none of these knots has a charge (`knots.py`, and `knots_world.js` in the browser, [study](knots.md)).

**A ring that turns** asks whether a ring of pairs can keep its spin, as an electron does. If all pairs would rather point up, each has a swing of its own, and waves slower than that can't get away. A ring that turns more slowly then keeps its spin, for the same reason that light stays trapped among the pairs. One that is set turning faster gives off waves until it is slow enough. The double loop falls over even so.
But a ring can only keep a small part of an electron's spin, and it has no charge (`keep.py`, and `keep_world.js` in the browser, [study](keep.md)).

**Pairs only** is the current direction. The pairs carry the whole field (s = 0),
as in Fleming's aether, with no pivot. A limit on alignment and a reach for the van der Waals torque let a
charge hold weak light for 400 T₀. Strong light breaks it, and one quantum at the electron's rate of turning has a third of its energy and twice its spin.
Without a charge, strong light holds itself together for the 400 T₀ tested, like a photon at rest (**No charge**).
It is not secure if pairs get harder to turn as fast as they get harder to line up (`torque_check.py`, run on a
graphics card by `gpu_torque.py`). With a charge the light is still held in that case, and strong light
lasts longer (`charge_torque.py`). But one electron's charge is far too weak to do this for one quantum of light:
it takes between 30 and 60 (`quantum_charge.py`).
Light that holds itself could not be set moving. Shapes that do move shrink and break, or spread (`moving_light.py`).
The main case is now that lining up and turning get harder equally.
A charge can hand its light on from place to place, but only slowly, below about 3.6% of light speed in the main case, and in tiny steps (`handover.py`).
If the charge drains from one place as it builds up at the next, longer steps work too, but they lose more light, and at some even timings they break the pairs (`gradual.py`).
If the new pair brings light of its own, in step with the old, the charge can go a whole wavelength in one step and keep most or all of it (`own_light.py`).
**On the move** in the same tab replays these runs as films (`move_films.py`), with sliders for why there is a speed limit, which timings break the pairs, and why new light must be in step.
Permanent pairs stand in fairly for ones that come and go if each new pair carries on the old one's rotation.
Pairs of mixed rates still let a charge hold its light, as long as none is as slow as the light (`mixed_pairs.py`).
**Which way?** in the same tab asks whether a bare charge sets the pairs round it turning one way, as Fleming says. Here it doesn't
(`one_way.py`, [study](one_way.md)).
See [Pairs only](full_aether.md), `full_aether.py`, `full_aether_runs.py`,
`free_light.py`, `free_light_runs.py` and `renewal_check.py`.
`study_tables.py` works out the study's tables from the recorded runs. Add `--write` to put them in the text.

**Softened pocket** and **Free rings** in the same tab add a twist round the axis. Free rings are exact
but break when pushed. A central charge holds weak twisted light without the pivot for 100 T₀ or
more, while the pairs stay where they are. It slowly breaks up by 400 T₀, and the trap needs bare
space to carry part of the field, which Fleming's aether does not allow.
See [Twisted light](twisted_light.md), `ring_trap.py`, `ring_runs.py` and `shell_runs.py`.

The lab is [on the website](https://saffron-solace-dyj7.here.now/vortex-lab/), with a page that links to every part.
Or open [Vortex lab](output/vortex_lab.html) directly in a modern browser.
It needs no server, network or Python installation for playback.
Open **Research handover** at the top of the page for the measured
retention, three replay shortcuts and the next experiment. The [same
notes in the smaller Pivot lab](output/pivot_lab.html#pivot/handover)
include a downloadable copy of [the study](pivot.md) with commands to
rebuild the lab or resume a recording.

**720° loop** shows the proposed geometry. The same view is available as a
[small standalone lab](output/double_loop.html). Press **Play**, or jump to
**360° · Inside** and **720° · Return**. In **Top** view, the first circuit
brings the white point back to the same azimuth on the inner rim. The second
brings it back to the outer starting point. **Side** view and the moving
cross-section show how the path goes over and under the tube. Drag the
scene or focus it and use the arrow keys to rotate the view.

The lab uses the plan’s positive (2, 1) torus curve as one illustration of
[Williamson & van der Mark (1997), Figs. 1–2 and §4](https://fondationlouisdebroglie.org/AFLB-222/MARK.TEX2.pdf#page=7).
Each path has length one wavelength. Playback inverts cumulative arc length
to maintain constant speed. **Nested paths** shows other possible curves.
**Field ribbon** uses the transverse seed from [geometry.py](geometry.py)
with k = +1 and starting phase π. This example assumes a closed path. It
does not demonstrate a self-confined field or establish spin.

**Compare run** pairs the reference with the most a resolved energy marker
turned in a single late cycle for each of 15 freely evolving 3D runs. Use
**Jump to peak** and then **720° · Return** to distinguish the maximum
excursion from the final displacement. The angle plot uses a common scale
and fraction of a cycle. Each 3D view fits its own path. In the full lab,
**All eight starts** opens the matching table in **Neighbours** and
highlights the start that produced the replay. Expand **How to
read the two turns** for the measured marker, the clock and a CSV export.
Rebuild the standalone view from the committed data with
`python -m sim.williamson_fleming.vortex_lab --loop-only`.

**Pair creation** starts with two photons. Open the
[standalone collision lab](output/collision_lab.html) or use the
[Pair creation tab](output/vortex_lab.html#creation). Press **Play** to see
the approach, the proposed double curl in momentum space and one possible
outgoing pair. Try the 90° preset with the same 720 keV photons. The available
centre-of-momentum energy drops below the two-particle threshold.

**Wave overlap** solves the ideal two-wave problem. **3D tests** compares
colliding packets with the same packets propagated separately. Change the
medium, helicity or launch phase, then select **Interaction** to isolate the
change in the fields. **Two cores?** follows the high-drive case to 24 T₀.
Drag the volume to rotate it and switch between electromagnetic and dipole
energy. **Turns** measures how far markers actually travel around each of
two fixed axes on four meshes. Choose **Path close-up** to see reversals.
The **Side view** options show motion along the beam. Below the angle plot,
compare the longest 3D path with the minimum distance needed to turn 684°
about any fixed axis at least half a grid cell away.

The event calculator, the proposed loops and the classical field solver
answer different questions. The solver never inserts a loop or produces
free charges. The strongest resolved angular excursion at 23–24 T₀ was
12.14°. Even allowing a tilted axis, none of the 4,010 local paths in that
interval covered the minimum distance for a resolved double turn. Late
energy still changes with grid spacing. See
[the collision study](collisions.md) for the controls, limitations, paper
references and reproduction commands. Rebuild the standalone page from the
archived data with `python -m sim.williamson_fleming.vortex_lab --collision-only`.

**Pivot field** tests whether the colliding packets can start the additional
scalar field proposed by Williamson. Open [the tab](output/vortex_lab.html#pivot)
or [the standalone lab](output/pivot_lab.html). In **Formation**, compare
vacuum with and without a supplied pivot, then switch to the lab’s experimental
coupling to nonlinear dipoles. **Interaction alone** subtracts the two fields
from the single-packet runs. The published vacuum equations keep the pivot
at zero for transverse light launched without a pivot.

**Retention** compares the collision with the extra field enabled and
disabled, then removes the second pulse. The sign of the effect changes
with grid spacing. Select **Grid vs time step** and **First crossing**
to find when the two finest grids differ by a chosen amount.
The spatial comparison separates long and short waves
in the dipole kinetic energy. In [Two turns?](output/pivot_lab.html#pivot/motion),
select **Rotate in 3D** and **Play**. In the opening example the arrow
turns −697.1° while the position changes by +7.6°. **Both markers in
3D** follows the two markers selected on 128³ at other grid spacings and
speed cutoffs. **Local period** fits a frequency before 20 T₀ and tests
the next four periods without fitting again.

Try [Free packet](output/pivot_lab.html#pivot/free) at 24 T₀. A straight, unbound wave can keep 99.977%
of its energy inside the interval that long. Jump to 128 T₀ to see it
leave. [Long run](output/pivot_lab.html#pivot/long) follows the nonlinear 3D runs over that same
late interval. Compare the pivot on and off, remove the second pulse,
then choose **Pivot on − off · all grids**. Try **Reversal** on 128³ to
see when the pivot run first falls below its control. Both maps use
one colour scale throughout. With matching helicity the crossover moves
from 30–32 T₀ on 128³ to 54–56 T₀ on 160³ and 88–90 T₀ on 192³.
At 128 T₀ the finest grid retains 3.85% with the pivot and 5.61% without.
The timing and retained energy are still sensitive to grid spacing.
Use **Subtract one-pulse change** to isolate the difference associated
with adding a second packet. Expand **Does moving the absorber change
retention?** for the separate comparison at fixed cell spacing.
See [the equations, measurements and reproduction commands](pivot.md).
Build the standalone page from the archives with
`python -m sim.williamson_fleming.vortex_lab --pivot-only`.

**Neighbours** opens on the interaction that held the most core energy in
the 320 T₀ sweep. Scrub the time window, change grid size, or choose
**Open edges · matched energy** to test the effect of averaging. The
**Sweep** view compares five interactions and a common uncoupled control.
The lab selects recorded simulations. Changing a measurement or a view
never reruns the solver.

**3D tracers** follows energy markers during launch or from 560 to 640 T₀.
Switch to **Dipoles** for a rotating view of 64 measured polarisation
vectors and their local spin. The plots still measure the full 3D core.
**Long runs** compares five 640 T₀ histories. Select a run and scrub any chart
to see its energy split, inward and outward flux and opposing circulation.
**Field lab** contains eight recorded 80 T₀ runs at the same release energy
(5.3) and spacing (0.06 λ₀). To compare the fields, open that tab and try the following.

1. Select **Pin current**, change one setting and scrub the chart to compare retention
   at the same instant. The initial pinned run uses width 0.16, plain fields and a 0.45 ramp.
2. Switch between **Flow**, **Dipoles** and **Energy 3D**. Drag the volume to rotate it.
   Streamlines follow instantaneous projected flux. They cannot establish particle winding.
3. Move **Core radius** to change the measurement for both recordings. Energy outside
   the core can still be inside the box. Net loss includes numerical drift. **Export CSV**
   saves the current run with the selected radius.

The chart uses energy sums from the solver before display quantization. Radius
measurements integrate the central 24³ cells, which contain every selectable sphere.
The study table uses the original 0.45 radius and includes the finer-grid endpoints.
The lab adds two wide-seed, thick-ramp controls to the recorded comparisons.

Rebuild with `python -m sim.williamson_fleming.vortex_lab` from the repository root.
Use `--reuse` after a capture to rebuild from the local cache when editing the HTML template.
It needs a complete capture, and stops if any recording was made with other settings.

## Phase 2f · Can neighbouring dipoles sustain circulation?

The best storage result from the sweep depends strongly on where the
interaction is evaluated on the grid. With **Open pairs** at strength 0.08,
53.24% of release energy remains inside the core at 640 T₀ on 56³.
Evaluating the spring on the original edges gives 5.79%. Matching the
initial energy in the bonds as well as the total launch energy gives 6.95%.
Across 56³, 72³ and 88³, this matched comparison still differs by at least
37 percentage points. All three setups evolve without external drive.

On a smooth travelling wave, both versions approach the predicted phase
and energy speeds with roughly second-order convergence. For the vortex
on 120³, Open edges retains 12.53%, the uncoupled control retains 23.75%
and Open pairs retains 44.24%. Open pairs loses 0.43 points over the final
80 T₀ and the flow averages +0.00021 turns per measured cycle.
Pointing all local currents forward at their measured magnitudes
would yield only 0.01370 turns per cycle. The proposed loop needs two.

In 15 cases with eight late starting phases each, no resolved energy
marker reached 1.9 turns during one measured period. The largest excursion
was 0.284 turns. Even counting all excluded paths as successes gives at
most 17 of 256 markers at a single start, well short of the required 205.
The [experiment report](neighbours.md) explains the grid dependence,
the independent one-cycle tracer test, and the difference between local
dipole rotation and energy travelling around the axis.

To reproduce the complete [comparison](output/neighbours.json) and lab
from the repository root, run

```powershell
python -m sim.williamson_fleming.run_neighbours
python -m sim.williamson_fleming.vortex_lab
```

The first command includes long 3D simulations through 120³ and can take
hours. Add `--reuse` to resume a run of the same solver version. For a
single example, use `python -m sim.williamson_fleming.run_neighbours --stage check --only retained56`.
For a short convergence check, run `python -m sim.williamson_fleming.run_neighbours --stage wave`.
The lab rebuild uses the committed recordings for the other phases.

## Phase 2e · Transport and stability

The improved vortex continues to leak. Loss slows, but none of the five runs
establishes a nonzero plateau. The 80 T₀ mesh agreement does not hold at 640 T₀.
The fixed-box matched runs differ by 3.57 percentage points at the end.

| Core energy / release energy | 80 T₀ | 160 T₀ | 320 T₀ | 640 T₀ |
| --- | ---: | ---: | ---: | ---: |
| Matched, 56³ | 72.88% | 58.44% | 41.88% | 28.16% |
| Matched, 72³ | 72.49% | 57.94% | 40.24% | 26.21% |
| Matched, 88³ | 72.26% | 56.60% | 37.83% | 24.59% |
| Plain, 56³ | 72.39% | 58.83% | 41.40% | 27.45% |
| Matched, wide 72³ | 72.40% | 57.68% | 40.48% | 26.62% |

All use width 0.12, release energy 5.3, core radius 0.45, ramp 0.93 and no
hold, drive or renewal. The 3.36 box expands to 4.32 for the wide case at
the 56³ spacing. That change alone shifts retention by 1.55 points at 640 T₀.
Refining at fixed box size also reduces the time step. These are continuous
runs from release with each checkpoint rounded to the nearest step.

**Where the energy goes.** Over 608–640 T₀ on the 88³ grid, the mean of the
instantaneous mechanical share was 95.87% of core energy. Core retention fell
another 0.73 percentage points. Gross angular transport is the sum of the
magnitudes of both senses of rotation, computed from centred Poynting flux
about z divided by cylindrical radius, integrated and normalized by 2π times
the Yee core energy. For positive magnitudes A and B, cancellation is
`1 − Σ|A − B| / Σ(A + B)`. Splitting signs before summing over space and
taking the absolute difference before averaging over time distinguishes
opposing flows from a whole vortex that reverses. The final 32 T₀ give
96.38% cancellation on 88³, versus 95.51% on 56³. Opposing motion matters
late, but only about 2% cancels over the first 80 T₀ of the matched 56³ run.
The initially low net circulation therefore has another cause.

**Trajectories.** On 56³, seed 256 equal-weight markers from the core energy
distribution at 0 or 560 T₀. Integrate dx/dt = S/u in 3D by midpoint steps
at 32 samples/T₀ using trilinear interpolation of S and u before division.
Retire markers on first exit or at density below 10⁻⁶ of the window's peak
launch density. Exclude paths passing within h/2 of the axis from winding
statistics. Among surviving, resolved paths in the matched run, the median
absolute net turns over 80 T₀ fell from 0.808 (193 paths) to 0.021 (219 paths)
between windows. A 16-sample/T₀ check gave 0.809 and 0.022. Individual extrema
are more sensitive. These markers approximate transport and do not represent
physical particles. The marker counts cannot replace the energy sums.

**Flux audit.** Integrate the two signs of E × B dotted with the outward
normal over 2,048 sphere samples at radius 0.45. The initial radiation pulse
in the plain control is faster than the 0.5 T₀ output clock. For 0–1 T₀,
the lab and CSV replace the raw output samples in columns 5 and 6 (zero-based)
with centred bin averages from `launch_flux.json`, captured every solver step.
In that first period the plain control loses 6.65 points from the core and
the dense flux integral gives 6.54 points. Across each complete record the
integrated net flux agrees with core depletion within 0.3 percentage points.

To regenerate the recordings and offline lab from the repository root, run

```powershell
python -m sim.williamson_fleming.transport
python -m sim.williamson_fleming.launch_flux
python -m sim.williamson_fleming.trace_energy
python -m sim.williamson_fleming.vortex_lab
```

The first three commands write the long histories, launch samples and tracer
windows under `output/`. The fourth embeds those records with the Phase 2d
fields and the committed Phase 2f data. If you change a launch, regenerate
its dipole planes too with `python -m sim.williamson_fleming.run_neighbours --stage planes`.
`transport` also accepts a subset of case names such as `matched88`.

## Modules

### GPU Acceleration
- `gpu_backend.py` — Zero-dependency `ctypes` OpenCL 2.0 runtime with automatic best-GPU discovery, in-process FP32/FP64 kernel caching, and `WF_DEVICE=auto|gpu|cpu` fallback.
- `gpu_solver3d.py`, `gpu_trap.py`, `gpu_ensemble.py` — Fused 3D Yee–Lorentz, softening, absorber, energy-reduction, probe-gathering, and renewal kernels for Phases 2, 2b/2c, and 2d.
- **`gpu_both.py`**: the 3D electron runs (`both.py`, `along.py`, `topple.py`, `alike.py`, `meet.py`, `apart.py`). When two meet, everything stays on the card for the whole run, and only the rows and the pictures come back. A film of two electrons takes seconds now, where it took minutes. An electron and a positron still use the processor for part of each step, so that their counts cancel as exactly as before, and take a minute or two.

### Phase 1 (Calibration, Geometry & 1D/2D Solvers)
- `geometry.py` — `(2σ, η)` torus reference curve, uniform arc-length sampler, minimal-rotation Bishop frame, exact Călugăreanu–White–Fuller ribbon invariants `(Lk, Tw, Wr)` for `k ∈ {+1, 0, +2, −1}`, and Rañada's `(2, 1)` divergence-free knotted null Maxwell benchmark.
- `detector.py` — Blind Section 6 + `S10` closure detector separating propagating energy from dark inter-group modes (`u_dark`), computing sub-cell shifted co-moving return distances `D(Δ)` and `C_E(Δ)`, standing-wave ratio, and azimuthal energy-flux winding `N_φ^flux`.
- `solver_1d.py` — 1D transverse Yee–Lorentz solver (linear & circular polarisation) supporting `s = 1`, explicit `s < 1`, exact `s = 0` (`D = P`) elliptic curl–curl limit (`S3`), nonlinear saturable softening `ζ > 0`, handover rules (`none`, `kappa`, regularised `r2_conserve`, pure-field spin- and dark-mode-aware `em_induced`, `neighbour_induced`; renewal needs `s > 0`, because at exact `s = 0` the constraints fix a renewing group's state), exact Noether momentum `P_can`, optical chirality retention, and Floquet stability checks.
- `solver_2d_cyl.py` — 2D axisymmetric cylindrical `(r, z)` Yee–Lorentz FDTD solver decomposed by cylindrical azimuthal mode `m` (total `J_z = L_z + S_z`), plus the linear 2015 `B17` electro-pivot-magnetic vacuum comparison (`D₄(F₆ + Π) = 0`).
- `calibrate_phase1.py` — Executes the Phase 1 calibration suite, evaluates the locked stop-condition gate, and writes `output/phase1_calibration.json` and `output/phase1_report.html`.

### Phase 2 (Full 3D Yee–Lorentz Solver & Experiment Matrix)
- `solver_3d.py` — Multi-threaded PyTorch CPU 3D Yee–Lorentz solver with collocated Yee-edge dipoles (`S12`), exact variational isotropic saturable softening, exact discrete FFT Yee Helmholtz projection (`‖∇·D‖/‖D‖ < 10⁻¹²` in `float64`), per-cell detuned renewal (`em_induced` vs `r2_conserve`), balanced edge by edge, which is not exact in a nonlinear medium (the measured renewal work is reported), exact Yee-staggered symmetry controls (`mirror_flip`, `field_flip`), 3D linear `B17` pivot comparison (`D₄(F₆ + Π) = 0`), Gauss-sphere flux integrals (`Q_E^(s)`, `Φ_P`), and cylindrical `m`-mode diagnostics.
- `run_phase2.py` — Executes the 26-run 3D matrix (Rañada `(2, 1)` benchmark, Test A neutral curl pulses + symmetry controls, Test A2 head-on circular-photon collisions, Test B supplied double loops `k = +1, 0, +2` + 1-turn ring negative control across plan & dipole media, 3D linear `B17`, and `N = 36 / 48 / 60` mesh convergence, plus automatic `5.0 T₀ + 1%` kick follow-up on high-retention candidates) and writes `output/phase2_results.json` and the interactive `output/phase2_report.html`.

### Phase 2b (Repaired test, trapped states & phase-locked renewal)
- `detector.py` → `scan_field_history` — scores sliding windows with a fixed core, so a loop that forms after release can be recognised. `analyse_field_history` alone compares everything with the first snapshot.
- `seed_gate.py` — checks a supplied loop against the plan's entry conditions, and estimates the limit on how fast light can circulate (about 0.31 turns per period for light with no wavelength shorter than λ₀; a double loop needs 2).
- `trapped_states.py` — starts the energy in the dipoles, optionally holds the total energy fixed while radiation leaves, then measures what stays. Also replaces pairs as their separation passes through zero, with an optional timing error.
- `run_phase2b.py`, `report_phase2b.py` — the 163-run suite and its report, `output/phase2b_report.html`.
- `review_phase2_checks.py` — the earlier checks that prompted Phase 2b.

**Result so far:** softening dipoles can hold energy for tens of periods, and renewal in step with the wave doesn't disturb it. The energy sits in the dipoles and circulates at most 0.08 turns per period, so no double loop has been found. This is a search, not a proof.

### Phase 2c (Central charge & same-sense neighbour coupling)
- `trapped_states.py` → `charge` places a fixed, smeared charge at the centre and lets the aether settle round it; energies and fluxes are then those of the departure from the settled state. `coupling` adds a conservative energy (c_d²/2g)|∇p|² that favours neighbouring pairs pointing the same way.
- `run_phase2c.py`, `report_phase2c.py` — a 395-run search, then long runs of the strongest candidates (picked automatically) on two grids. Report: `output/phase2c_report.html`.

**Result:** a strong central charge in a slow, softening aether holds energy round itself: a weak rotating vortex kept 60% after 10 periods, against 18% without the charge. In a linear aether the charge changes nothing, as it must. Weak same-sense coupling (0.1 c) helps some states and harms others; at 0.3 c or more every state loses its energy. Circulation stays at most 0.18 turns per period in any run that kept a tenth of its energy, and none of the 20 long runs is a double loop. Charged runs in the softest aether (ζ = 0.97) are set aside, because the pair potential isn't convex there. Rerun only the long stage with `--long-only`.

### Phase 2d (Several pairs per cell with fixed lifetimes)
- `pair_ensemble.py` — `EnsembleSim`: each Yee edge holds K pairs at random ages, each living a fixed time and then ending by one of three rules: `gate` (as soon as a successor can take its energy exactly; `death_window` also requires it to be nearly closed), `closure` (only when its ends meet) or `vanish` (on time, taking its energy).
- `run_phase2d.py`, `report_phase2d.py` — 35 runs on Phase 2b's best trapped state. Report: `output/phase2d_report.html`.

**Result:** pairs don't fall into step by themselves. Gated pairs end at almost any point in their swing and the state keeps 0.1–6.5% after 20 periods, against 64% with no renewal. Pairs that end only when their ends meet keep it untouched (63.3–63.7%) for 1–8 pairs and lifetimes of 0.5–2 half-turns. With 4 pairs per cell and a one-half-turn lifetime, of the windows tried (|sin| ≤ 0.01, 0.03, 0.1, 0.3) the widest that kept at least 90% of the no-renewal energy was 0.03, about 1% of a half-turn (58.4% against 63.7%).

### Mesh convergence follow-up

The Phase 2d vortex gives reproducible core energy at fixed time, but continues to decay.
The original reports above use cell-centred fields. Squaring after averaging can hide
energy in neighbouring edges with opposite signs. For example, with the original seed
and no renewal at 20 T₀, the centred estimate rises from 63.72% to 69.41% between
N = 40 and 72. Summing the solver's energy on those same runs gives 77.31% and 76.79%.

The follow-up uses two opt-in changes. `TrapConfig(continuum_peak=True)` normalizes
the vortex1 curl by its analytic peak, avoiding a mesh-dependent maximum of staggered
components. This reduces the 40-to-72 change in release energy from 9% to 0.83%.
`run_trap(cfg, audit_energy=True)` computes energy on Yee edges and faces before
sharing it among adjacent cells. The full map must reproduce the solver total within
0.00001 of release energy. This map covers uncharged runs, including the
single-pair bonds added in Phase 2f.
It includes disordered pair motion. The original circulation and detector metrics
are unchanged, so energy retention alone cannot establish a circulating loop.

| Case | Core at N = 40 | N = 56 | N = 72 | Turns per own period at N = 72 |
| --- | ---: | ---: | ---: | ---: |
| No renewal, 20 T₀ | 75.96% | 75.99% | 75.92% | 0.0688 |
| Closure, 20 T₀ | 75.84% | 75.89% | 75.85% | 0.0687 |
| No renewal, 80 T₀ | 54.59% | 54.48% | 53.72% | 0.0472 |

The check allows at most one percentage point of change in core energy and 0.005
turns per own period on each of the last two refinements. These are screening
tolerances for this seed and RNG, not error bounds. Grid spacing and timestep
shrink together. Both 20 T₀ cases use four pairs per edge. The long control uses
one equivalent pair because without renewal the four trajectories are identical.

From the repository root, reproduce [the short comparison](output/convergence.json)
and [the long control](output/convergence_long.json) with

```powershell
python -m sim.williamson_fleming.run_convergence --output sim/williamson_fleming/output/convergence.json
python -m sim.williamson_fleming.run_convergence --control-only --periods 80 --output sim/williamson_fleming/output/convergence_long.json
```

Use `--legacy-peak` to isolate the effect of the energy diagnostic.

### Longer runs and box size

At 80 T₀, [four-pair closure](output/convergence_closure_long.json) retained
53.40% on N = 72, against 53.72% with no renewal. The difference was under
half a percentage point on all three grids. [Expanding the box](output/convergence_box.json)
at fixed spacing 2.4/56 and absorber thickness 0.45 gave 54.48%, 55.80%,
55.76% and 57.05% for N = 56, 72, 88 and 104. The apparent plateau at N = 88
did not persist. The last change exceeds the one-point tolerance. The box test
keeps the probes aligned, including when the nominal stride is exactly 1.5 cells.

### Equal-energy vortex starts

The [start comparison](output/convergence_starts.json) separates changing the
Gaussian width from changing the initial fields. Each run scales **all** initial
fields together to energy 5.3 (near the original release energy), then evolves
freely with one pair, no renewal, no hold and the same 0.45 core. Narrower
seeds therefore have higher peak polarization. The widths were selected after
an exploratory scan. These are screening results for this medium.

The plain start has E = B = 0. With `match_maxwell=True`, the seed supplies
transverse polarization p and velocity v. For each periodic Yee mode with
discrete squared wavenumber k², set
`E = ω² p / (k² − s ω²)` and `B = curl(v / (k² − s ω²))`.
This solves the Maxwell equations for the prescribed harmonic polarization
at launch. The nonlinear dipoles can change frequency immediately. The option
requires vortex1 below the first nonzero box resonance, without charge or the
older dressed start. No external field sustains the rotation.

| Width and initial fields | Core at 80 T₀, N = 72 | Late rms radius drift | Late turns per own period |
| --- | ---: | ---: | ---: |
| 0.16 plain | 53.87% | 9.23% | 0.0398 |
| 0.16 matched | 56.17% | 14.30% | 0.0490 |
| 0.12 plain | 68.71% | 4.72% | 0.0497 |
| 0.12 matched | 69.74% | 4.20% | 0.0545 |

Late metrics use samples in the final ten measured cycles. Radius drift is
the largest fractional change from the first sample in that window about the
fixed origin. `yee_turns_window` averages the signed, cell-centred azimuthal
flux divided by radius and integrated over the core, normalized by the Yee
core energy and divided by 2π and the measured frequency. The existing
`turns_per_own_period` mesh check still uses centred energy over the last half
of the run. Neither flux measure tests individual marker winding or first return.

The narrow matched start passed both mesh checks at 80 T₀. It still lost
15.0 percentage points in the final ten cycles. [Expanding the box at spacing
2.4/40](output/convergence_starts_box.json) raised retention from 70.78% to
73.72% across N = 40, 56, 72 and 88. Both narrow starts failed the box check.
At [160 T₀ on N = 56](output/convergence_duration.json), the plain and matched
starts retained 55.17% and 54.59%. Matching still helped late circulation
(0.0158 vs 0.0386 turns), far below the two-turn target. The most useful gain
was from concentrating the seed. A stable double loop remains unresolved.

Reproduce these runs from the repository root with

```powershell
python -m sim.williamson_fleming.run_convergence --periods 80 --output sim/williamson_fleming/output/convergence_closure_long.json
python -m sim.williamson_fleming.run_convergence --control-only --spacing-n 56 --grids 56 72 88 104 --periods 80 --output sim/williamson_fleming/output/convergence_box.json
python -m sim.williamson_fleming.run_convergence --compare-starts --output sim/williamson_fleming/output/convergence_starts.json
python -m sim.williamson_fleming.run_convergence --compare-starts --sizes 0.12 --spacing-n 40 --grids 40 56 72 88 --output sim/williamson_fleming/output/convergence_starts_box.json
python -m sim.williamson_fleming.run_convergence --compare-starts --sizes 0.12 --periods 160 --grids 56 --output sim/williamson_fleming/output/convergence_duration.json
```

### Separating absorber effects from box size

Two changes to the boundary give different information.

1. [Extend the original ramp at full damping](output/convergence_padding.json).
   In the original 0.16 control at spacing 2.4/56, keep the loss profile
   unchanged everywhere in the original box. Add 0, 0.343 or 0.686 per face
   beyond the ramp at its maximum damping rate. Retention is 54.482%, 53.943%
   and 53.942%. Moving the periodic boundary farther out changes the result
   much less than moving the entire absorber. This test alone cannot identify
   the direction of energy flow.
2. [Broaden the cubic ramp](output/convergence_absorber.json) from 0.45 to
   0.93 at spacing 0.06. Add eight cells on each face to keep the onset fixed
   relative to each of the first three thin-layer boxes. For width 0.12,
   the matched start now retains 72.88%, 72.40% and 73.08% as the onset moves
   outwards. Both starts pass the two successive box checks. This changes the
   entire damping profile, so the absolute increase need not be physical.

The [independent mesh test](output/convergence_thick_mesh.json) holds the box
at 3.36 and the ramp at 0.93, with damping starting at 0.75 along each axis.
The coarsest mesh is also the smallest domain of the preceding box test.
Both starts passed the original retention and circulation tolerances on both
axes of refinement at 80 T₀.

| Start | Core N = 56 | N = 72 | N = 88 | Late rms drift, N = 88 | Late turns, N = 88 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Plain | 72.39% | 71.44% | 71.24% | 4.99% | 0.0491 |
| Matched | 72.88% | 72.49% | 72.26% | 4.67% | 0.0555 |

Use the thicker ramp for further checks on this vortex. The matched start
still fell from 86.32% to 72.26% over the late window. The 160 T₀ result
above used the thinner ramp. Phase 2e extends the thick mesh test to 640 T₀
and measures signed flux. The periodic matched field changes with box size,
so retain the plain start as a control.

```powershell
python -m sim.williamson_fleming.run_convergence --control-only --periods 80 --spacing-n 56 --grids 56 72 88 --pad-absorber --output sim/williamson_fleming/output/convergence_padding.json
python -m sim.williamson_fleming.run_convergence --compare-starts --sizes 0.12 --spacing-n 40 --grids 56 72 88 --absorber 0.93 --output sim/williamson_fleming/output/convergence_absorber.json
python -m sim.williamson_fleming.run_convergence --compare-starts --sizes 0.12 --box 3.36 --grids 56 72 88 --absorber 0.93 --output sim/williamson_fleming/output/convergence_thick_mesh.json
```

## Running

```powershell
# Run all unit tests
python -m unittest discover -s sim/williamson_fleming/tests -v

# Run Phase 1 calibration and generate JSON + HTML reports
python -m sim.williamson_fleming.calibrate_phase1

# Run Phase 2 3D matrix and generate JSON + interactive HTML report (~42s on RX 7900 GRE)
python -m sim.williamson_fleming.run_phase2

# Run Phase 2b, or only rebuild its report
python -m sim.williamson_fleming.run_phase2b
python -m sim.williamson_fleming.run_phase2b --report

# Run Phase 2c, or only rebuild its report
python -m sim.williamson_fleming.run_phase2c
python -m sim.williamson_fleming.run_phase2c --report

# Run Phase 2d (~1.5 minutes on RX 7900 GRE), or only rebuild its report
python -m sim.williamson_fleming.run_phase2d
python -m sim.williamson_fleming.run_phase2d --report
```
