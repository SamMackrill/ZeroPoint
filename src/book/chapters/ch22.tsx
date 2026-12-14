// Chapter 22: Relativity is Not Special (PDF pp. 162–175). Figures 22-1 to 22-3.
import { useRef, useState } from 'react';
import { Arrow, Diagram, Drag, Line, PlayBar, Readout, Remark, Slider, Spin, Stage, Still, T, Zepton, clamp, fmt, pathThrough, polar, rng, usePlayback } from '../kit';
import { Eq, Frac, Pg, Q, Sqrt, V } from '../prose';
import type { ChapterContent } from '../types';
import { PendulumClock } from './shared';

const W = 720;

/** The speed of light relative to a frame moving at V through the zero-point field, outward and on the way back (Equations 22-6 and 22-7), in units of c₀. */
export const lightFromFrame = (V: number) => ({ forward: 1 - V, back: 1 + V, arithmeticMean: 1, roundTrip: 1 - V ** 2 });

/** Figure 22-1: a photon emitted from a frame that moves through the zero-point field. */
function MovingFrameLight() {
  const [V, setV] = useState(0.3);
  const play = usePlayback({ speed: 0.3 });
  const H = 340, x0 = 80, L = 560, y1 = 110, y2 = 230, cycle = 1.4, speeds = lightFromFrame(V);
  // Hold briefly at the finished construction, and show it finished before first play (e.g. reduced motion).
  const u = !play.playing && play.t === 0 ? 1 : Math.min(1, (play.t % cycle) / 1);
  // In the zero-point field's frame the photon goes at c₀ and frame A at V. The photon reaches the far wall when u = 1.
  const photon = x0 + L * u, frame = x0 + L * V * u;
  return <Diagram stage={
    <Stage w={W} h={H} label={`A photon in the zero-point field's rest frame, moving at c₀, and a frame A moving at ${fmt(V, 2)} c₀. Relative to A the photon moves at ${fmt(speeds.forward, 3)} c₀ going out and ${fmt(speeds.back, 3)} c₀ coming back.`}>
      <line x1={x0} y1={50} x2={x0} y2={H - 50} className="bk-s-muted" strokeWidth="5"/><line x1={x0 + L} y1={50} x2={x0 + L} y2={H - 50} className="bk-s-muted" strokeWidth="5"/>
      <line x1={frame} y1={60} x2={frame} y2={170} className="bk-s-mark" strokeWidth="5"/><T x={frame} y={48} tone="mark" size="lg">A</T>
      {frame - x0 > 18 && <><Arrow x1={x0} y1={y1} x2={frame} y2={y1} tone="mark" w={2.4}/><T x={(x0 + frame) / 2} y={y1 + 22} tone="mark" italic>V</T></>}
      <Arrow x1={frame} y1={y1} x2={photon} y2={y1} tone="e" w={2.4}/>{photon - frame > 68 && <T x={(frame + photon) / 2} y={y1 - 12} tone="e" size="sm">c′ = c₀ − V</T>}
      <Arrow x1={x0} y1={y2} x2={photon} y2={y2} tone="text" w={2.4}/>{photon - x0 > 50 && <T x={(x0 + photon) / 2} y={y2 + 24} tone="text" size="sm">c = c₀</T>}
      <circle cx={photon} cy={y1} r={6} className="bk-f-e"/><circle cx={photon} cy={y2} r={6} className="bk-f-text"/>
      <T x={W / 2} y={H - 14} size="sm">both drawn in the zero-point field’s rest frame, over the same time</T>
    </Stage>}>
    <Slider label="Velocity of frame A, V" value={V} min={0} max={0.8} step={0.01} onChange={setV} show={v => `${fmt(v, 2)} c₀`}/>
    <PlayBar play={play} label="the photon"/>
    <Readout label="Light relative to A, going out" value={`${fmt(speeds.forward, 3)} c₀`} tone="e"/>
    <Readout label="Reflected, coming back" value={`${fmt(speeds.back, 3)} c₀`} tone="e"/>
    <Readout label="Arithmetic mean of speeds" value={`${speeds.arithmeticMean} c₀`}/>
    <Readout label="Equal legs, distance ÷ time" value={`${fmt(speeds.roundTrip, 5)} c₀`}/>
    <Readout label="Zepton rotation already used" value={`${fmt(180 * V, 3)}° of 180°`}/>
    <Remark>Equal distances take unequal times. The slower leg carries more weight in the round-trip speed.</Remark>
  </Diagram>;
}

/** The wavelength of light emitted forward from a frame moving at V, relative to its wavelength in the zero-point field's frame (Figure 22-2). */
export const emittedWavelength = (V: number) => 1 - V;

/**
 * Figure 22-2: the wavelength of light from a moving source, shortened by the distance the source moves. Over each period
 * frame A moves from the left wall a distance λ₀V/c₀, while the light's front goes the whole wavelength λ₀ at c₀; so the
 * light from A fits one shortened wavelength, λ′, between A and the far wall, and the light at rest a whole λ₀.
 */
function WavelengthContraction() {
  const [V, setV] = useState(0.3);
  const play = usePlayback({ speed: 0.35 });
  const H = 340, x0 = 70, L = 560, y1 = 110, y2 = 240, ratio = emittedWavelength(V), xEnd = x0 + L * V;
  // One period, then a moment's hold showing the finished picture, then the next period from the left wall.
  // Before it has ever played (as with reduced motion, which starts paused) the figure shows the finished construction;
  // paused partway through a period, it shows that moment.
  const cycle = 1.4, u = !play.playing && play.t === 0 ? 1 : Math.min(1, (play.t % cycle) / 1), front = x0 + L * u, xa = x0 + L * V * u;
  /** A wave of spatial period `period` from `from` to the light's front, its crest pinned to the front so it is emitted, not slid. */
  const wave = (from: number, period: number, y: number) => from >= front - 1 ? '' : pathThrough(Array.from({ length: 81 }, (_, i) => { const x = from + ((front - from) * i) / 80; return [x, y - 22 * Math.sin((2 * Math.PI * (front - x)) / period)] as const; }));
  return <Diagram stage={
    <Stage w={W} h={H} label={`One wavelength of light in the zero-point field's rest frame, and above it light from frame A, which moves at ${fmt(V, 2)} c₀. In one period A moves ${fmt(V, 2)} of a wavelength, so its light holds one wavelength ${fmt(ratio, 3)} times as long.`}>
      <line x1={x0} y1={50} x2={x0} y2={H - 40} className="bk-s-muted" strokeWidth="5"/><line x1={x0 + L} y1={50} x2={x0 + L} y2={H - 40} className="bk-s-muted" strokeWidth="5"/>
      {/* Where A will be after one period: drag it to set the velocity. */}
      <Drag x={xEnd} y={115} onMove={nx => setV(Math.round(clamp((nx - x0) / L, 0, 0.8) * 100) / 100)} bounds={{ x0, y0: 115, x1: x0 + 0.8 * L, y1: 115 }} label="Where frame A is after one period" step={L * 0.02}>
        <line x1={xEnd} y1={60} x2={xEnd} y2={170} className="bk-s-mark" strokeWidth="3" strokeDasharray="4 4" opacity={0.6}/>
      </Drag>
      <line x1={xa} y1={60} x2={xa} y2={170} className="bk-s-mark" strokeWidth="5"/><T x={xa} y={48} tone="mark" size="lg">A</T>
      {u < 1 && V > 0.01 && <Arrow x1={xa + 12} y1={44} x2={xa + 38} y2={44} tone="motion" w={2}/>}
      {u >= 1 && V > 0.03 && <><Arrow x1={x0} y1={y1 + 50} x2={xEnd} y2={y1 + 50} both tone="mark" w={1.6} head={7}/><T x={(x0 + xEnd) / 2} y={y1 + 72} tone="mark" size="sm">λ₀V/c₀</T></>}
      <Line d={wave(xa, L * ratio, y1)} tone="e" w={2}/>
      {u >= 1 && <><Arrow x1={xEnd} y1={y1 + 50} x2={x0 + L} y2={y1 + 50} both tone="e" w={1.6} head={7}/><T x={(xEnd + x0 + L) / 2} y={y1 + 72} tone="e" size="sm">λ′ = λ₀ − λ₀V/c₀</T></>}
      <Line d={wave(x0, L, y2)} tone="text" w={2}/>
      {u >= 1 && <><Arrow x1={x0} y1={y2 + 44} x2={x0 + L} y2={y2 + 44} both tone="text" w={1.6} head={7}/><T x={x0 + L / 2} y={y2 + 66} tone="text" size="sm">λ = λ₀</T></>}
    </Stage>}>
    <Slider label="Velocity of frame A, V" value={V} min={0} max={0.8} step={0.01} onChange={setV} show={v => `${fmt(v, 2)} c₀`}/>
    <PlayBar play={play} label="frame A and its light"/>
    <Readout label="Distance A moves in one period" value={`${fmt(V, 2)} λ₀`}/>
    <Readout label="Wavelength from A, λ′" value={`${fmt(ratio, 3)} λ₀`} tone="e"/>
    <Readout label="Frequency, by a clock at rest in the field" value="unchanged"/>
    <Readout label="Frequency required for f × λ′ = c₀" value={`${fmt(1 / ratio, 3)} ×`}/>
    <Readout label="Target product f × λ′" value="c₀" tone="good"/>
    <Remark>The required multiplier is 1/(1 − V/c₀). Compare it with the clock factor γ below. They differ for every nonzero speed on this slider.</Remark>
  </Diagram>;
}

/** When two photons sent opposite ways round a body of circumference 1 meet the emitter again, in units of the time light takes to go round, for a rim speed v (in units of c). */
export const sagnacTimes = (v: number) => ({ against: 1 / (1 + v), with: 1 / (1 - v) });

/** Figure 22-3: the Sagnac effect. The photon sent against the rotation meets the emitter first. */
function Sagnac() {
  const [v, setV] = useState(0.25);
  const play = usePlayback({ speed: 0.35 });
  const H = 400, cx = 235, cy = 200, R = 108, times = sagnacTimes(v), span = times.with + 0.35;
  // Keep light speed constant on screen whatever v is; before first play (or under reduced motion), show the moment the against-photon arrives.
  const t = !play.playing && play.t === 0 ? times.against : play.t % span;
  // Angles in turns: the emitter goes round at v, each photon at 1, in the frame that does not rotate.
  const emitter = v * t, pWith = Math.min(t, times.with), pAgainst = -Math.min(t, times.against);
  const at = (turns: number, r: number) => polar(cx, cy, r, turns * 360);
  const arc = (to: number, r: number) => {
    const steps = Math.max(60, Math.ceil(Math.abs(to) * 90));
    return pathThrough(Array.from({ length: steps }, (_, i) => at((to * i) / (steps - 1), r)));
  };
  return <Diagram stage={
    <Stage w={W} h={H} label={`A sphere rotating with a rim speed of ${fmt(v, 2)} of the speed of light, and an emitter on its surface that sends one photon each way round. The photon sent against the rotation is detected after ${fmt(times.against, 3)} of the time light takes to go round, and the other after ${fmt(times.with, 3)}.`}>
      <circle cx={cx} cy={cy} r={R} className="bk-body bk-body-plain"/>
      {/* Faint rotating spokes on the sphere so its turning shows while playing. */}
      {[0, 90, 180, 270].map(a => { const [x1, y1] = polar(cx, cy, 32, emitter * 360 + a), [x2, y2] = polar(cx, cy, R - 8, emitter * 360 + a); return <line key={a} x1={x1} y1={y1} x2={x2} y2={y2} className="bk-s-muted" strokeWidth="1.5" strokeDasharray="4 6" opacity={0.55}/>; })}
      {v > 0.01 && <Still><Spin x={cx} y={cy} r={22} ccw sweep={250} tone="text" w={2.4}/><T x={cx + 30} y={cy - 18} tone="text" italic>ω</T></Still>}
      <Line d={arc(pWith, R + 34)} tone="text" w={2}/><Line d={arc(pAgainst, R + 18)} tone="mark" w={2} opacity={0.75}/>
      <circle cx={at(pWith, R + 34)[0]} cy={at(pWith, R + 34)[1]} r={6} className="bk-f-text"/>
      <circle cx={at(pAgainst, R + 18)[0]} cy={at(pAgainst, R + 18)[1]} r={6} className="bk-f-mark"/>
      <circle cx={at(emitter, R)[0]} cy={at(emitter, R)[1]} r={8} className="bk-f-accent"/>
      <T x={460} y={90} anchor="start" size="sm" tone="accent">● emitter and detector</T>
      <T x={460} y={118} anchor="start" size="sm" tone="mark">● sent against the rotation</T><T x={474} y={136} anchor="start" size="sm" tone="mark">{t >= times.against ? 'detected' : 'on its way'}</T>
      <T x={460} y={168} anchor="start" size="sm" tone="text">● sent with the rotation</T><T x={474} y={186} anchor="start" size="sm" tone="text">{t >= times.with ? 'detected' : 'on its way'}</T>
    </Stage>}>
    <Slider label="Speed of the surface, υ" value={v} min={0} max={0.6} step={0.01} onChange={setV} show={x => `${fmt(x, 2)} c`}/>
    <PlayBar play={play} label="the photons"/>
    <Readout label="Against the rotation: detected at" value={`${fmt(times.against, 4)} T₀`}/>
    <Readout label="With the rotation: detected at" value={`${fmt(times.with, 4)} T₀`}/>
    <Readout label="Apparent speeds from the surface" value={`${fmt(1 + v, 3)} c and ${fmt(1 - v, 3)} c`} tone="e"/>
    <Remark>{v < 0.01 ? 'With no rotation the two photons return together.' : 'The speed of the photons does not change; one really does travel a shorter distance than the other.'}</Remark>
  </Diagram>;
}

/** The energy of matter moving at v relative to the zero-point field's rest frame, relative to its rest energy (Equation 22-13). */
export const energyFactor = (v: number) => 1 / Math.sqrt(1 - v * v);

/** The zero-point field behind the clocks: zeptons in a loose lattice, each at a scattered resting angle, in two lanes, leaving a line under each clock for its name. */
const CLOCK_FIELD = (() => { const random = rng(2201); return Array.from({ length: 19 * 10 }, (_, k) => ({ x: 18 + (k % 19) * 38 + (Math.floor(k / 19) % 2) * 19, y: 22 + Math.floor(k / 19) * 40, rest: random() * 180 })).filter(z => z.x < 712 && z.y !== 182 && z.y !== 382); })();

/** Explorer: a clock moving through the zero-point field gains energy and runs slow (Equations 22-13 and 22-15). */
function MovingClock() {
  const [v, setV] = useState(0.6);
  const play = usePlayback();
  // What the clocks and the field have done so far, built up frame by frame so that changing the speed changes only rates.
  const state = useRef({ t: 0, rest: 0, moving: 0, travelled: 0, turned: CLOCK_FIELD.map(() => 0), spin: CLOCK_FIELD.map(() => 0) });
  const now = state.current, gamma = energyFactor(v), lane = 370, H = 400;
  if (play.t < now.t) Object.assign(now, { rest: 0, moving: 0, travelled: 0, turned: CLOCK_FIELD.map(() => 0), spin: CLOCK_FIELD.map(() => 0) });
  const dt = Math.max(0, Math.min(0.05, play.t - now.t));
  // The moving clock crosses the stage at a speed in proportion to v, coming round again at the left.
  const x = -50 + ((220 + now.travelled) % (W + 100));
  // Zeptons near the moving clock are spun up as its matter passes, one way above its middle and the other below, the
  // faster the clock goes; behind it they slowly spin down again. They stay where they are. The field round the clock
  // at rest is left as it is.
  // Rightward-moving matter spins zeptons counter-clockwise above its middle (dy < 0 -> +angle) and clockwise below (dy > 0 -> -angle), as in Figures 6-14, 10-2 and 11-4.
  CLOCK_FIELD.forEach((z, i) => {
    if (z.y < 200) return;
    const dy = z.y - (lane - 70), drive = -720 * v * Math.sign(dy || 1) * Math.exp(-Math.hypot(z.x - x, dy) / 70), held = Math.abs(drive) > Math.abs(now.spin[i]);
    now.spin[i] += (drive - now.spin[i]) * Math.min(1, dt * (held ? 4 : 0.7));
    now.turned[i] += now.spin[i] * dt;
  });
  Object.assign(now, { t: play.t, rest: now.rest + dt * 0.5, moving: now.moving + (dt * 0.5) / gamma, travelled: now.travelled + dt * 150 * v });
  // A pendulum's swing and the beats it has counted, from the swings it has made.
  const swing = (phase: number) => 22 * Math.sin(2 * Math.PI * phase), beats = (phase: number) => Math.floor(phase * 2);
  return <Diagram stage={
    <Stage w={W} h={H} label={`Two pendulum clocks in the zero-point field: one at rest, one moving through it at ${fmt(v, 2)} c₀, turning the zeptons it passes. The moving clock has ${fmt(gamma, 3)} times the energy and runs at ${fmt(1 / gamma, 3)} of the rate.`}>
      {CLOCK_FIELD.map((z, i) => <Zepton key={i} x={z.x} y={z.y} angle={z.rest + now.turned[i]} len={14} oval={false} signs={false} opacity={0.45}/>)}
      <line x1={0} y1={200} x2={W} y2={200} className="bk-s-faint"/>
      <PendulumClock x={220} y={180} swing={swing(now.rest)} beats={beats(now.rest)} tone="text"/>
      <T x={220} y={192} size="sm">at rest in the zero-point field</T>
      <PendulumClock x={x} y={lane} swing={swing(now.moving)} beats={beats(now.moving)} tone="mark"/>
      <T x={x} y={392} size="sm" tone="mark">moving at {fmt(v, 2)} c₀</T>
    </Stage>}>
    <Slider label="Velocity of the clock" value={v} min={0} max={0.98} step={0.01} onChange={setV} show={x => `${fmt(x, 2)} c₀`}/>
    <PlayBar play={play} label="the clocks"/>
    <Readout label="Energy, E′/E₀" value={`${fmt(gamma, 4)} ×`} tone="force"/>
    <Readout label="Rate of the moving clock" value={`${fmt(1 / gamma, 4)} ×`} tone="bad"/>
    <Remark>This is not a time dilation of space: it is a change in clock rate, due to the change in energy of the matter the clock is made from as it moves through the zero-point field.</Remark>
  </Diagram>;
}

const chapter: ChapterContent = {
  n: 22,
  summary: <>
    <p>If light is made of the æther, its frame of reference is the æther. <Q>The zero-point field is light’s frame of reference</Q>, and that frame is one fixed frame, for which Fleming’s candidate is the rest frame of the cosmic background radiation (<Pg n={163}/>). Space itself is flat and transforms in the plain Galilean way; it does not contract and has no clock.</p>
    <p>What changes with motion is light and matter. A photon emitted from a moving frame travels at <V>c</V><sub>0</sub> through the field, so relative to its source it is slower one way and faster the other, with an arithmetic mean of <V>c</V><sub>0</sub>. Fleming takes this to be the round-trip speed. Its wavelength is contracted, and the clocks of the moving frame run slow because moving matter has more energy (<Pg n={166}/>, <Pg n={172}/>).</p>
  </>,
  items: [
    {
      kind: 'figure', id: '22-1', page: 166, section: 'Frame Transformations of Light', title: 'Light from a moving frame',
      caption: 'The lower arrow is a photon moving relative to the zero-point field rest frame at the speed of light c₀ and the upper arrow is a photon emitted from rest frame A moving at velocity V with respect to the zero-point field rest frame.',
      Diagram: MovingFrameLight,
      text: <>
        <p><Q>The speed of light is transmitted in the zero-point field rest frame, regardless of what frame it is emitted from.</Q> In a frame moving at <V>V</V> through the field (<Pg n={165}/>):</p>
        <Eq n="22-6"><V>c</V>′ = <V>c</V><sub>0</sub> − <V>V</V></Eq>
        <p>The zeptons account for it: having to reflect a frame moving at <V>V</V>, <Q>they will have rotated by an average amount of 180 x V/c<sub>0</sub> degrees. The remaining amount of rotation they have left is 180 x (c<sub>0</sub>-V)/c<sub>0</sub> degrees</Q>. On return he adds the frame’s speed and concludes <Q>The average two-way velocity of light in a roundtrip is c<sub>0</sub></Q> (<Pg n={166}/>, <Pg n={167}/>).</p>
      </>,
      tryThis: ['Watch the upper arrow: the photon and frame A leave together, and the gap between them opens at c₀ − V.', 'Raise V: the outward speed relative to A falls and the return speed rises by the same amount.', 'Set V to zero: A is at rest in the field and sees c₀ both ways.'],
      notes: <p>The readouts are Equations 22-6 and 22-7, which the text gives for low velocities. The animation shows the outward leg. For equal arm lengths L, divide 2L by L/(c₀ − V) + L/(c₀ + V) in one time coordinate. The result is c₀(1 − V²/c₀²). This <a href="../docs/fleming-field-guide.html#roundtrip">check</a> extrapolates the stated speeds, including at large slider values.</p>,
    },
    {
      kind: 'figure', id: '22-2', page: 167, title: 'A shorter wavelength, not a shorter space',
      caption: 'The lower double arrow is a wavelength in the zero-point field rest frame at c₀ and the upper arrow is a photon emitted from rest frame A moving at velocity V with respect to the zero-point field rest frame.',
      Diagram: WavelengthContraction,
      text: <>
        <p>Let the outer walls be one wavelength apart in the field’s rest frame. Frame A <Q>moves a distance that equates to the wavelength times the ratio of V/c<sub>0</sub>. The wavelength of light emitted from a source on the moving rest frame is then shortened by that amount</Q> (<Pg n={167}/>).</p>
        <p>Seen from the field’s frame the frequency is the same for both photons: <Q>there are an identical number of wavelengths in the two photons</Q>. The observer on A measures <V>c</V><sub>0</sub> all the same, <Q>because the clocks in his frame of reference run slow, making the frequency appear higher</Q>. <Q>This is in no way saying that the time of space is running slow</Q>; <Q>it is purely clock slowing</Q> (<Pg n={168}/>).</p>
      </>,
      tryThis: ['Watch a period: A moves on while its light goes out at c₀, so the light from A ends up squeezed between A and the far wall.', 'Drag the dashed marker, where A is after one period, or raise V: the upper wave is squeezed into what is left of the distance, and still holds exactly one wavelength.', 'At V = 0.5 c₀ the wavelength halves. Compare the required frequency multiplier of 2 with γ ≈ 1.155 in the clock diagram.'],
      notes: <p>The text gives the ratio by which A’s frequency appears higher as <Q>c<sub>0</sub>/V</Q>. For the product of frequency and wavelength to come to <V>c</V><sub>0</sub>, as the same sentence says it does, the ratio must be <V>c</V><sub>0</sub>/(<V>c</V><sub>0</sub> − <V>V</V>), and that is what the readout uses.</p>,
    },
    {
      kind: 'figure', id: '22-3', page: 170, section: 'The Sagnac Effect', title: 'Round a rotating body, both ways',
      caption: 'The Sagnac Effect shown with a gray rotating sphere in the center with a light emitter at the surface represented by the black dot. It simultaneously emits two photons, one in the direction of rotation and one in the opposite direction. The photon sent in the opposite direction is detected back at the emitter first.',
      Diagram: Sagnac,
      text: <>
        <p><Q>The velocity of both photons is c with respect to the Earth non-rotating rest frame, but not with respect to the emitter/detector. As the sphere continues to rotate, the photon sent in the direction opposite from the rotation is detected first. From the perspective of the observer on the surface, it appears that this photon traveled at c + υ</Q>; the other <Q>appears to travel at the velocity c - υ</Q>, <Q>and so it arrives noticeably later</Q> (<Pg n={169}/>, <Pg n={170}/>).</p>
        <p>Fleming’s point is that the effect needs a standard frame, here the Earth’s non-rotating one, <Q>which Special Relativity does not allow for</Q>, and that it behaves <Q>in a manner consistent with the Galilean frame transformations at low velocities</Q>.</p>
      </>,
      tryThis: ['Run it: both photons go round at the same speed, but the emitter moves to meet one and away from the other.', 'Raise the speed of the surface and the two arrival times separate further.', 'Set it to zero: they arrive together.'],
      notes: <p>The surface speeds on the slider are enormous, so the effect can be seen in one circuit; the Earth’s equator moves at about 1.5 millionths of c. Times are in units of the time light takes to go once round.</p>,
    },
    {
      kind: 'explorer', id: 'x22-1', page: 171, section: 'Transformations of Energy, Mass, and Time', title: 'Why a moving clock runs slow',
      Diagram: MovingClock,
      text: <>
        <p>Matter moving through the field has its rest energy plus <Q>the total kinetic and inertial energy it gains due to the velocity of the reference frame</Q>. The transformation for energy, and with it for the rate of a physical clock, is (<Pg n={171}/>, <Pg n={172}/>):</p>
        <Eq n="22-13"><V>E</V>′ = <Frac top={<><V>E</V><sub>0</sub></>} bottom={<Sqrt>1 − <Frac top={<><V>υ</V>²</>} bottom={<><V>c</V><sub>0</sub>²</>}/></Sqrt>}/></Eq>
        <Eq n="22-15">Δ<V>t</V><sub>0</sub> = <Frac top={<>Δ<V>t</V>′</>} bottom={<Sqrt>1 − <Frac top={<><V>υ</V>²</>} bottom={<><V>c</V><sub>0</sub>²</>}/></Sqrt>}/></Eq>
        <p><Q>Time rate change is ultimately due to the change in energy of the matter that the clock is made from.</Q> A particle need not contract to gain energy: the wavelengths its shell excludes (chapter 16) are simply more energetic (<Pg n={172}/>, <Pg n={173}/>).</p>
      </>,
      tryThis: ['Let the two clocks run and compare their hands.', 'Raise the velocity toward c₀: the energy climbs without limit and the moving clock nearly stops.', 'At everyday speeds the two cannot be told apart, which is why first-order formulas serve for GPS.'],
    },
  ],
};
export default chapter;
