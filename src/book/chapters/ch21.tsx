// Chapter 21: Æther and Michelson-Morley (PDF pp. 153–161). Figure 21-1.
import { useState } from 'react';
import { Arrow, Choice, Diagram, Line, PlayBar, Readout, Remark, Slider, Stage, T, deg, fmt, polar, usePlayback } from '../kit';
import { Pg, Q } from '../prose';
import type { ChapterContent } from '../types';
import { ScientistLink } from '../../papertrails/PaperTrailsLink';

const W = 720;

/** The angle a swimmer must head into a current of speed v (as a fraction of their own speed) to cross straight, in degrees. */
export const headingAngle = (v: number) => deg(Math.asin(Math.min(0.999, v)));

/** How much longer the crossing was expected to take in a stream: the ratio of the slanted distance a to the straight distance b. */
export const expectedSlowing = (v: number) => 1 / Math.sqrt(1 - Math.min(0.999, v) ** 2);

/** Equal arms in one time coordinate. Time is in b/c₀ and distance is in b. */
export function armTimes(beta: number) {
  const outward = 1 / (1 - beta), back = 1 / (1 + beta);
  return { outward, back, along: outward + back, across: 2 * expectedSlowing(beta) };
}

/** Fraction of the arm reached, with a turn at the mirror and a stop at the source. */
export function armPosition(time: number, outward: number, back: number) {
  return time < outward ? time / outward : Math.max(0, 1 - (time - outward) / back);
}

/** Figure 21-1: compare the stream calculation with Fleming’s proposed equal times. */
function AetherStream() {
  const [v, setV] = useState(0.5);
  const [model, setModel] = useState<'kinetic' | 'zero-point'>('kinetic');
  const play = usePlayback({ speed: 0.4 });
  const H = 380, x0 = 96, yTop = 96, yBottom = 276, b = yBottom - yTop, alpha = headingAngle(v);
  const stream = model === 'kinetic', times = armTimes(stream ? v : 0);
  const elapsed = play.t % (times.along + 0.6);
  const across = armPosition(elapsed, times.across / 2, times.across / 2);
  const along = armPosition(elapsed, times.outward, times.back);
  const ax = x0 + Math.tan((alpha * Math.PI) / 180) * b;
  // The stream arrows sit low on the right, where the heading a never reaches across the slider's range. The α label sits
  // inside the angle when it is wide, and just outside it, beyond a, when it is too narrow to hold it.
  const alphaAt = alpha >= 24 ? 90 - alpha / 2 : 90 - alpha - 12;
  return <Diagram stage={
    <Stage w={W} h={H} label={`Two equal arms. ${stream ? "Stream calculation" : "Fleming’s assumed null result"}. In units of b/c₀ the return times are ${fmt(times.across, 4)} across and ${fmt(times.along, 4)} along.`}>
      <line x1={52} y1={yTop} x2={474} y2={yTop} className="bk-s-text" strokeWidth="4"/><line x1={52} y1={yBottom} x2={474} y2={yBottom} className="bk-s-text" strokeWidth="4"/>
      {/* The stream runs against the heading a, as the current does against the swimmer, who heads into it to cross straight. */}
      {stream && v > 0 && <>
        {[200, 224, 248].map(y => <Arrow key={y} x1={464} y1={y + 10} x2={464 - 30 - 60 * v} y2={y + 10} tone="faint" w={1.6} />)}
        <T x={464} y={yBottom + 26} anchor="end" size="sm">æther stream, <tspan fontStyle="italic">υ</tspan></T>
      </>}
      <Line d={`M${x0} ${yBottom} L${x0} ${yTop}`} tone="accent" w={2}/><T x={x0 - 12} y={(yTop + yBottom) / 2} tone="accent" anchor="end" italic>b</T>
      {stream && v > 0 && <>
        <Arrow x1={x0} y1={yBottom} x2={ax} y2={yTop} tone="mark" w={2} dash="6 4" head={11}/><T x={(x0 + ax) / 2 + 12} y={(yTop + yBottom) / 2} tone="mark" anchor="start" italic>a</T>
        {/* The angle α between the straight path b and the heading a, marked with its arc. */}
        <path d={`M${polar(x0, yBottom, 46, 90)[0]} ${polar(x0, yBottom, 46, 90)[1]} A46 46 0 0 1 ${polar(x0, yBottom, 46, 90 - alpha)[0]} ${polar(x0, yBottom, 46, 90 - alpha)[1]}`} className="bk-s-mark" fill="none" strokeWidth="1.6"/>
        <T x={polar(x0, yBottom, 64, alphaAt)[0]} y={polar(x0, yBottom, 64, alphaAt)[1] + 5} tone="mark" anchor="start" size="sm" italic>α</T>
        <T x={x0 - 12} y={yBottom - 16} tone="mark" anchor="end" size="sm">α = {fmt(alpha, 3)}°</T>
      </>}
      <circle cx={x0} cy={yBottom - across * b} r={7} className="bk-f-mark"/>
      {/* The along-stream track has the exact same length b as the across-stream track. */}
      <line x1={506} y1={yBottom} x2={506 + b} y2={yBottom} className="bk-s-accent" strokeWidth="2"/><circle cx={506 + along * b} cy={yBottom} r={7} className="bk-f-e"/>
      <T x={506 + b / 2} y={yBottom + 24} size="sm">equal arm b</T>
      <T x={506 + b / 2} y={yBottom + 42} size="sm">out and back</T>
      <T x={596} y={136} size="sm" tone="mark">across: {elapsed >= times.across ? 'back' : 'on its way'}</T><T x={596} y={160} size="sm" tone="e">along: {elapsed >= times.along ? 'back' : 'on its way'}</T>
    </Stage>}>
    <Choice label="Return times" value={model} onChange={setModel} options={[{ value: 'kinetic', label: 'A stream' }, { value: 'zero-point', label: 'Fleming’s null result' }]}/>
    <Slider label="Speed of the æther past the apparatus" value={v} min={0} max={0.9} step={0.01} onChange={setV} show={x => `${fmt(x, 2)} c`}/>
    <PlayBar play={play} label="the two signals"/>
    <Readout label="Slanted path a, against b" value={model === 'kinetic' ? `${fmt(expectedSlowing(v), 4)} ×` : 'not relevant'}/>
    <Readout label="Across and back" value={`${fmt(times.across, 5)} b/c₀`} tone="force"/>
    <Readout label="Along and back" value={`${fmt(times.along, 5)} b/c₀`} tone="e"/>
    <Readout label="Extra time along the stream" value={`${fmt(times.along - times.across, 4)} b/c₀`}/>
    <Remark>{stream ? 'The outward leg against the stream takes longer than the return leg saves. At nonzero speed the signal along the stream returns last.' : 'Fleming proposes equal return times for a shared source and detector frame. Here the equality is assumed.'}</Remark>
  </Diagram>;
}

const chapter: ChapterContent = {
  n: 21,
  summary: <>
    <p>Students are taught that the Michelson-Morley experiment disproved the æther. Fleming’s reading is that it disproved one theory of how the æther carries light: the theory that light is swept along by it as a swimmer is by a stream. The null result concerns the difference between two round trips. That <Q>does not say anything about the existence of æther, only that their theory of light propagation being somehow affected by a velocity relative to the æther rest frame was incorrect</Q> (<Pg n={155}/>).</p>
    <p>Zeptons do not act on a photon kinetically, any more than <ScientistLink id="fatio">Fatio</ScientistLink>’s corpuscles act on a planet. Of the three ways to read the null result, he takes the second: <Q>there is an æther, it is zero-point energy which is consistent with Einstein-Hopf, and the result is as expected</Q>. He argues that this needs no length contraction (<Pg n={159}/>).</p>
  </>,
  items: [
    {
      kind: 'figure', id: '21-1', page: 154, section: 'Maxwell’s Conjecture', title: 'Swimming across the æther',
      caption: 'A beam of light crosses between two walls along path b, but because of the æther direction and velocity υ shown by arrow, the effective distance is thought to be a. And angle α is shown between the two paths.',
      Diagram: AetherStream,
      text: <>
        <p><Q>You can get the idea by imagining yourself swimming across a stream. You have to swim at an angle into the current to make it across in a straight line.</Q> <Q>You would try to swim along line a, but your actual path is b.</Q> <Q>If the angle α were 45 degrees, the length of a would be about ~1.4 times b</Q>, so the current makes you appear to swim slower. Fleming treats the time changes along the stream as cancelling (<Pg n={154}/>, <Pg n={155}/>).</p>
        <p>The experiment found no difference. Fleming’s explanation: <Q>There is no mechanism for æther to push a photon to one side as envisioned through kinetic gas theory.</Q> <Q>As long as the light source and sensor are in the same frame of reference</Q>, <Q>the time it takes for the photon to travel a two-way trip between the two will be determined by the speed of light as measured in that frame of reference</Q> (<Pg n={158}/>, <Pg n={159}/>).</p>
      </>,
      tryThis: ['With the æther as a stream, run the two signals: at nonzero speed the one sent across returns first.', 'Set the speed so that α is 45° (about 0.71 c) and check that a is 1.4 times b.', 'Select Fleming’s null result. Both signals now return together by construction.'],
      notes: <>
        <p>The drawing follows the printed transverse triangle. For the timing check, hold both arm lengths b fixed and use one clock. With β = V/c₀, the two legs along the stream take 1/(1 − β) and 1/(1 + β) in units of b/c₀. Together they take 2/(1 − β²), compared with 2/√(1 − β²) across. The cancellation in the text holds only to first order. See the <a href="../docs/fleming-field-guide.html#roundtrip">field guide’s return calculation</a>.</p>
        <p>The speeds on the slider are far beyond the Earth’s 30 km/s (0.0001 c), for which the expected difference was about five parts in a billion.</p>
      </>,
    },
  ],
};
export default chapter;
