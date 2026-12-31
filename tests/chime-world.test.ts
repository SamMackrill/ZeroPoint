import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
// @ts-expect-error The lab's browser code is plain JavaScript.
import { ChimeWorld } from '../sim/williamson_fleming/chime_world.js';

const data = JSON.parse(readFileSync(new URL('../sim/williamson_fleming/output/chime.json', import.meta.url), 'utf8'));
const { read, planck, weight } = data.set;

/** The mean weight after a while, how fast it rings next to twice that, and how far it swings early and late */
function watch(kind: string, start: number) {
  const sea = new ChimeWorld.Sea(kind, weight).tip(start);
  const got: number[] = [];
  for (let i = 0; i < 4000; i++) { got.push(sea.weight() / weight); sea.step(); }
  const late = got.slice(1000), mean = late.reduce((a, b) => a + b, 0) / late.length;
  const up: number[] = [];
  for (let i = 1; i < late.length; i++) if (late[i - 1]! < mean && late[i]! >= mean) up.push(i - 1 + (mean - late[i - 1]!) / (late[i]! - late[i - 1]!));
  const beat = (up.at(-1)! - up[0]!) / (up.length - 1) * .1;
  const swing = (from: number) => { const q = got.slice(from, from + 252); return (Math.max(...q) - Math.min(...q)) / 2; };
  let off = 0;
  for (let i = 0; i < sea.n; i++) off = Math.max(off, Math.abs(Math.hypot(sea.x[i], sea.y[i], sea.z[i]) - 1));
  return { mean, rate: 2 * Math.PI / beat / 2 / (mean * weight), early: swing(63), last: swing(3748), off };
}

describe('an aether that rings', () => {
  it('stays as it is if nobody touches it', () => {
    const sea = new ChimeWorld.Sea('aether', weight).step(500);
    expect(sea.weight() / weight).toBeCloseTo(1, 9);
  });

  it('rings at twice the weight, on and on in the aether and ever weaker in a cold metal', () => {
    for (const kind of ['aether', 'metal']) for (const start of [.8, .9, 1.1]) {
      const python = data.lets.find((q: [string, number]) => q[0] === kind && q[1] === start);
      const { mean, rate, early, last, off } = watch(kind, start);
      expect(mean).toBeCloseTo(python[2], 2);
      expect(rate).toBeCloseTo(1, 2);
      expect(early / python[4]).toBeCloseTo(1, 1);
      expect(last / python[6]).toBeCloseTo(1, 1);
      expect(off).toBeLessThan(1e-5);
    }
  });

  it('answers a push as Python says, and most of all at twice the weight', () => {
    const rates = [...Array.from({ length: 49 }, (_, i) => .02 + .02 * i), .99, .995, .999, 1.001, 1.005, 1.01, ...Array.from({ length: 50 }, (_, i) => 1.02 + .02 * i)];
    for (const kind of ['aether', 'metal']) {
      expect(data.curves[kind]).toHaveLength(rates.length);
      rates.forEach((rate, i) => expect(ChimeWorld.answer(kind, rate, 1 / weight) / data.curves[kind][i]).toBeCloseTo(1, 4));
      const top = data.curves[kind].indexOf(Math.max(...data.curves[kind]));
      expect(Math.abs(rates[top]! - 1)).toBeLessThan(.002);
    }
  });

  it('rings as the heaviest kind of pair says', () => {
    const kinds = read.kinds.map(([, m]: [string, number]) => [m, 1]);
    expect(ChimeWorld.several(kinds, planck)).toBeCloseTo(data.real[0][0], 2);
    expect(ChimeWorld.several(kinds, planck) / 2 / read.kinds.at(-1)[1]).toBeCloseTo(1, 3);
    expect(ChimeWorld.several(kinds.slice(0, -1), planck)).toBeCloseTo(data.real[2][0], 3);
    expect(ChimeWorld.several([[1, 1], [.5, 5]], 1e4) / 2).toBeCloseTo(data.mixed['5'][24], 3);
  });
});
