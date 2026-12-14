import { describe, expect, it } from 'vitest';
import { inductionEvents } from '../src/experiments/light/definition';
import { DEFAULT_LIGHT, DEFAULT_LIGHT_VIEW, ENERGY_EV, LIGHT_DT, LIGHT_END_TICK, LIGHT_MODEL, LightSimulation, TIME_SECONDS, absorption, fieldAt, hopTicks, isHandoff, lightReadout, pairAt, pairCount, pairIndexAt, pairStartTick, pairWavelength, parseLightFile, runEndTick, runStart, polarizationAxis, seriesAt, seriesPairs, sourceX, validateLightParameters, validateLightState, waveAt, type LightParameters } from '../src/light/model';

describe('illustrative light induction model', () => {
  it('uses half-wavelength events, alternating half-turns and symmetric lobes about fixed centres', () => {
    for (const direction of [1, -1] as const) for (const wavelength of [1, 1.7, 2, 4]) {
      const p = { ...DEFAULT_LIGHT, wavelength, direction }, interval = hopTicks(p);
      expect(interval * LIGHT_DT).toBeCloseTo(wavelength / 2, 12);
      for (let index = 0; index < 3; index++) {
        const start = pairAt(p, index * interval, index), middle = pairAt(p, (index + .5) * interval, index), end = pairAt(p, (index + 1) * interval, index);
        expect(middle.centre).toBe(start.centre); expect(end.centre).toBe(start.centre);
        expect(Math.abs(end.angle - start.angle)).toBeCloseTo(Math.PI);
        expect(Math.sign(end.angle - start.angle)).toBe((index % 2 ? -1 : 1) * direction);
        const left = middle.direction.map((v, j) => (j ? 0 : middle.centre) - v * middle.separation / 2);
        const right = middle.direction.map((v, j) => (j ? 0 : middle.centre) + v * middle.separation / 2);
        expect((left[0] + right[0]) / 2).toBeCloseTo(middle.centre, 12);
        expect((left[1] + right[1]) / 2).toBeCloseTo(0, 12); expect((left[2] + right[2]) / 2).toBeCloseTo(0, 12);
      }
    }
  });
  it('opens each pair to its wavelength, half the photon wavelength, across the path at midlife', () => {
    for (const wavelength of [1, 1.7, 2, 4]) {
      const p = { ...DEFAULT_LIGHT, wavelength }, interval = hopTicks(p);
      expect(pairWavelength(p)).toBe(wavelength / 2);
      for (let index = 0; index < 4; index++) {
        const start = pairAt(p, index * interval, index), middle = pairAt(p, (index + .5) * interval, index), end = pairAt(p, (index + 1) * interval, index);
        expect(start.separation).toBe(0); expect(end.separation).toBe(0); expect(middle.separation).toBeCloseTo(wavelength / 2, 12); expect(middle.peak).toBe(wavelength / 2);
        // Every pair is born along the path and ends reversed; at midlife it lies along the polarization axis.
        [1, 0, 0].forEach((v, j) => { expect(start.direction[j]).toBeCloseTo(v, 12); expect(end.direction[j]).toBeCloseTo(-v, 12); });
        const polarity = index % 2 ? -1 : 1;
        expect(middle.polarity).toBe(polarity); expect(middle.axial).toBeCloseTo(0, 12); expect(middle.transverse).toBeCloseTo(polarity, 12);
        polarizationAxis(p).forEach((v, j) => expect(middle.direction[j]).toBeCloseTo(polarity * v, 12));
        // The lobes never reach beyond the pair's own half-wavelength cell along the path.
        for (let tick = index * interval; tick <= (index + 1) * interval; tick++) { const pair = pairAt(p, tick, index); expect(Math.abs(pair.axial) * pair.separation / 2).toBeLessThanOrEqual(wavelength / 4 + 1e-12); }
      }
    }
  });
  it('takes the field from the active pair: one polarity per pair, zero at each hand-off, reversing for the next', () => {
    for (const direction of [1, -1] as const) {
      const p = { ...DEFAULT_LIGHT, wavelength: 2, direction }, interval = hopTicks(p);
      for (let index = 0; index < 5; index++) {
        const polarity = index % 2 ? -1 : 1;
        for (let tick = index * interval; tick < (index + 1) * interval; tick++) {
          const pair = pairAt(p, tick, index), field = waveAt(p, tick * LIGHT_DT, pair.centre);
          // At the pair's own centre the field is the transverse part of its moment: orientation times opening.
          expect(field.electric).toBeCloseTo(pair.transverse * pair.separation / pair.peak, 10);
          expect(field.magnetic).toBeCloseTo(direction * field.electric, 12);
          expect(Math.sign(field.electric) * polarity).toBeGreaterThanOrEqual(0);
        }
        expect(waveAt(p, index * interval * LIGHT_DT, pairAt(p, index * interval, index).centre).electric).toBeCloseTo(0, 12);
        expect(waveAt(p, (index + .5) * interval * LIGHT_DT, pairAt(p, 0, index).centre).electric).toBeCloseTo(polarity, 12);
      }
    }
  });
  it('lets the field fall with the inverse square of distance from the active pair, in every direction', () => {
    const p = { ...DEFAULT_LIGHT, wavelength: 2 }, centre = pairAt(p, 60, 0).centre, core = p.wavelength / 4;
    const at = (dx: number, dy: number, dz: number) => fieldAt(p, .5, [centre + dx, dy, dz]).electric;
    expect(at(0, 0, 0)).toBeCloseTo(1, 12); expect(at(core, 0, 0)).toBeCloseTo(.5, 12);
    expect(at(0, core, 0)).toBeCloseTo(at(core, 0, 0), 12); expect(at(0, 0, core)).toBeCloseTo(at(core, 0, 0), 12);
    // Far from the pair the product of field and squared distance levels off.
    expect(at(0, 8, 0) * 64).toBeCloseTo(at(0, 16, 0) * 256, 2);
    expect(fieldAt(p, .5, [centre, 3, 0]).envelope).toBeGreaterThan(0);
  });
  it('keeps the magnetic field on the rotation axis and E x B along the direction of travel', () => {
    const cross = (a: number[], b: number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    for (const direction of [1, -1] as const) for (const polarization of [0, 35, 90]) {
      const p = { ...DEFAULT_LIGHT, direction, polarization }, interval = hopTicks(p), e = polarizationAxis(p), b = cross([1, 0, 0], e);
      for (let index = 0; index < 4; index++) {
        const early = pairAt(p, index * interval + 20, index), late = pairAt(p, index * interval + 40, index), field = waveAt(p, (index * interval + 30) * LIGHT_DT, early.centre);
        const axis = cross(early.direction, late.direction), magnetic = b.map(v => v * field.magnetic), electric = e.map(v => v * field.electric);
        // Right-hand grip: B points along the rotation axis.
        expect(axis[0] * magnetic[0] + axis[1] * magnetic[1] + axis[2] * magnetic[2]).toBeGreaterThan(0);
        expect(early.sense).toBe(Math.sign(axis[0] * b[0] + axis[1] * b[1] + axis[2] * b[2]));
        const poynting = cross(electric, magnetic);
        expect(Math.sign(poynting[0])).toBe(direction); expect(poynting[1]).toBeCloseTo(0, 12); expect(poynting[2]).toBeCloseTo(0, 12);
      }
    }
  });
  it('advances at c in either direction with exact event stepping and a bounded exit', () => {
    for (const direction of [-1, 1] as const) {
      const m = new LightSimulation(); m.configure({ ...DEFAULT_LIGHT, wavelength: 1.7, direction, offset: .8 });
      m.step(17); m.next(); expect(m.state.tick).toBe(102);
      const d = lightReadout(m.state);
      expect((d.x - sourceX(m.state.parameters)) / d.time).toBeCloseTo(direction);
      expect(d.time * 250e-9 / (d.time * TIME_SECONDS)).toBeCloseTo(299792458, 5);
      m.step(LIGHT_END_TICK); expect(m.state.tick).toBe(LIGHT_END_TICK); m.next(); expect(m.state.tick).toBe(LIGHT_END_TICK);
      expect(lightReadout(m.state).finished).toBe(true);
    }
  });
  it('transfers a single energy budget without multiplying energy by handoff count', () => {
    const m = new LightSimulation();
    for (let tick = 0; tick <= LIGHT_END_TICK; tick++) {
      m.seek(tick); const d = lightReadout(m.state);
      expect(d.energy).toBe(ENERGY_EV / DEFAULT_LIGHT.wavelength);
      expect(d.pairEnergy + d.fieldEnergy + d.departedEnergy).toBeCloseTo(d.energy, 12);
      if (tick < LIGHT_END_TICK) expect(d.pairEnergy).toBe(d.fieldEnergy);
      else { expect(d.pairEnergy).toBe(0); expect(d.departedEnergy).toBe(d.energy); }
    }
  });
  it('replays saved states and checkpoints identically, independently of step batches', () => {
    const a = new LightSimulation(); a.configure({ ...DEFAULT_LIGHT, wavelength: 2.3, polarization: 65, phase: 90, direction: -1 }); a.step(137);
    const file = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: a.snapshot(), view: DEFAULT_LIGHT_VIEW }));
    const b = new LightSimulation(); b.restore(file.state);
    a.step(400); for (let i = 0; i < 400; i++) b.step();
    expect(b.snapshot()).toEqual(a.snapshot()); expect(lightReadout(b.state)).toEqual(lightReadout(a.state));
    const checkpoint = a.snapshot(); a.seek(0); expect(checkpoint.tick).toBe(537);
  });
  it('rejects incompatible, nonfinite and out-of-range state without mutating the sequence', () => {
    const m = new LightSimulation(); m.step(123); const before = m.snapshot();
    for (const bad of [NaN, Infinity, -1, 1441, 1.5]) expect(() => m.seek(bad)).toThrow();
    for (const wavelength of [0, .9, 4.1, 1.01, NaN]) expect(() => m.configure({ ...DEFAULT_LIGHT, wavelength })).toThrow();
    expect(() => validateLightParameters({ ...DEFAULT_LIGHT, direction: 0 })).toThrow();
    expect(() => validateLightState({ ...before, model: 'medium-lifecycle/2' })).toThrow();
    expect(() => parseLightFile('{}')).toThrow();
    expect(() => parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: before, view: { ...DEFAULT_LIGHT_VIEW, fields: 1 } }))).toThrow();
    expect(m.snapshot()).toEqual(before);
  });
  it('rotates the pair plane with polarization and reverses the magnetic projection with travel direction', () => {
    const a = pairAt(DEFAULT_LIGHT, 60, 0), b = pairAt({ ...DEFAULT_LIGHT, polarization: 90 }, 60, 0);
    expect(b.direction[0]).toBeCloseTo(a.direction[0]); expect(b.direction[2]).toBeCloseTo(a.direction[1]); expect(b.direction[1]).toBeCloseTo(0);
    const p = { ...DEFAULT_LIGHT, phase: 0 };
    expect(waveAt(p, .5, -5.5).electric).toBeCloseTo(1, 12); expect(waveAt(p, 1.5, -4.5).electric).toBeCloseTo(-1, 12);
    expect(waveAt({ ...p, direction: -1 }, .5, 5.5).magnetic).toBeCloseTo(-1, 12);
    expect(waveAt(p, 1, -5.5).envelope).toBe(0);
    expect(waveAt(p, 12, 6).electric).toBe(0); expect(waveAt(p, .5, 6.5).envelope).toBe(0);
  });
  it('opens model 1 and 2 files, which hold the same state without an absorber, and marks them as upgraded', () => {
    const m = new LightSimulation(); m.configure({ ...DEFAULT_LIGHT, wavelength: 3, phase: 45 }); m.step(200);
    const current = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: m.snapshot(), view: DEFAULT_LIGHT_VIEW }));
    for (const model of ['light-induction/1', 'light-induction/2']) {
      const { absorber: _none, ...parameters } = m.snapshot().parameters;
      const old = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: { ...m.snapshot(), model, parameters }, view: DEFAULT_LIGHT_VIEW }));
      expect(old.migrated).toBe(true); expect(old.state).toEqual(current.state); expect(old.state.model).toBe(LIGHT_MODEL); expect(old.state.parameters.absorber).toBe(false);
    }
    expect(current.migrated).toBe(false);
    // A current file must say whether there is a wall.
    const { absorber: _missing, ...incomplete } = m.snapshot().parameters;
    expect(() => parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: { ...m.snapshot(), parameters: incomplete }, view: DEFAULT_LIGHT_VIEW }))).toThrow('The absorber must be on or off.');
    expect(() => parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: { ...m.snapshot(), model: 'light-induction/0' }, view: DEFAULT_LIGHT_VIEW }))).toThrow();
  });
  it('has no physical dependence on render layers or playback state', () => {
    const model = new LightSimulation(); model.step(60); const before = model.snapshot();
    const saved = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: before, view: Object.fromEntries(Object.keys(DEFAULT_LIGHT_VIEW).map(k => [k, false])) }));
    expect(saved.state).toEqual(before); expect(saved.state.model).toBe(LIGHT_MODEL);
    model.configure({ ...DEFAULT_LIGHT, wavelength: 4 }); expect(model.state.tick).toBe(0);
    expect(lightReadout(model.state).energy).toBeCloseTo(lightReadout(before).energy / 2);
  });
});

// Fleming: a photon "is always absorbed all at once" (book ch. 19), and "the field energy gets absorbed along with the
// energy of the central quantum particle pair dipole" (Photons §6).
describe('absorption at a wall', () => {
  const wall = { ...DEFAULT_LIGHT, absorber: true };
  const at = (parameters: typeof wall, tick: number) => lightReadout({ model: LIGHT_MODEL, tick, parameters });
  it('has no wall, and so no absorption, unless asked for', () => {
    expect(absorption(DEFAULT_LIGHT)).toBeNull();
    expect(runEndTick(DEFAULT_LIGHT)).toBe(LIGHT_END_TICK);
    expect(at(DEFAULT_LIGHT, LIGHT_END_TICK)).toMatchObject({ absorbed: false, wall: null, absorbedEnergy: 0 });
  });
  it('stands the wall where the last whole pair in the window ends its half wavelength', () => {
    expect(absorption(wall)).toEqual({ tick: 1440, pair: 11, x: 6 });
    expect(absorption({ ...wall, direction: -1 })).toEqual({ tick: 1440, pair: 11, x: -6 });
    // 1.7 L pairs do not divide the window: 14 complete, and the wall stands a little short of the edge.
    const odd = { ...wall, wavelength: 1.7 }, end = absorption(odd)!;
    expect(end.pair).toBe(13); expect(end.tick).toBe(14 * hopTicks(odd)); expect(end.x).toBeCloseTo(-6 + 14 * 0.85, 12);
    expect(end.tick).toBeLessThan(LIGHT_END_TICK);
    // The pair start angle moves every hand-off, and the wall with them.
    const turned = { ...wall, phase: 90 }, shifted = absorption(turned)!;
    expect(shifted).toEqual({ tick: 1380, pair: 11, x: 5.5 });
    expect(pairAt(turned, shifted.tick - 1, shifted.pair).active).toBe(true);
  });
  it('absorbs the whole budget at one tick, the field with the central pair', () => {
    for (const p of [wall, { ...wall, wavelength: 1.7 }, { ...wall, wavelength: 3.3, phase: 45, direction: -1 as const }]) {
      const end = absorption(p)!, before = at(p, end.tick - 1), after = at(p, end.tick);
      expect(before).toMatchObject({ absorbed: false, absorbedEnergy: 0 });
      expect(before.pairEnergy).toBe(before.energy / 2); expect(before.fieldEnergy).toBe(before.energy / 2);
      expect(after).toMatchObject({ absorbed: true, pairEnergy: 0, fieldEnergy: 0, departedEnergy: 0 });
      expect(after.absorbedEnergy).toBe(after.energy);
      expect(after.x).toBeCloseTo(end.x, 12);
      // Nothing leaves by the window when the wall has taken it, and the budget balances at every tick.
      for (let tick = 0; tick <= LIGHT_END_TICK; tick += 7) { const d = at(p, tick); expect(d.pairEnergy + d.fieldEnergy + d.absorbedEnergy + d.departedEnergy).toBeCloseTo(d.energy, 12); }
      expect(at(p, LIGHT_END_TICK)).toMatchObject({ absorbed: true, departedEnergy: 0 });
      expect(at(p, LIGHT_END_TICK).x).toBeCloseTo(end.x, 12);
    }
  });
  it('leaves no field anywhere and no pair once the photon is absorbed', () => {
    const p = { ...wall, wavelength: 1.7 }, end = absorption(p)!, last = pairAt(p, end.tick - hopTicks(p) / 2, end.pair);
    expect(last.active).toBe(true);
    expect(fieldAt(p, (end.tick - hopTicks(p) / 2) * LIGHT_DT, [last.centre, 1, 0]).envelope).toBeGreaterThan(0);
    for (const tick of [end.tick, end.tick + 1, LIGHT_END_TICK - 1]) {
      expect(pairAt(p, tick, end.pair).active).toBe(false);
      expect(pairAt(p, tick, end.pair + 1).active).toBe(false);
      for (const x of [last.centre, 0, -5, end.x]) expect(fieldAt(p, tick * LIGHT_DT, [x, 0.5, 0]).envelope).toBe(0);
      expect(at(p, tick).index).toBe(end.pair);
    }
  });
  it('steps Next from the last induction to the absorption, then to the end of the timeline', () => {
    const p = { ...wall, wavelength: 1.7 }, end = absorption(p)!, m = new LightSimulation();
    m.configure(p); m.seek(end.tick - hopTicks(p) + 3);
    m.next(); expect(m.state.tick).toBe(end.tick);
    m.next(); expect(m.state.tick).toBe(LIGHT_END_TICK);
    m.next(); expect(m.state.tick).toBe(LIGHT_END_TICK);
  });
  it('opens files saved before the light-cone layer with the cone shown', () => {
    const { cone: _none, ...older } = DEFAULT_LIGHT_VIEW, m = new LightSimulation(); m.configure(wall);
    const saved = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: m.snapshot(), view: { ...older, pairs: false } }));
    expect(saved.view).toEqual({ ...DEFAULT_LIGHT_VIEW, pairs: false, cone: true });
    expect(() => parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: m.snapshot(), view: { ...DEFAULT_LIGHT_VIEW, cone: 'yes' } }))).toThrow('Invalid cone layer setting.');
  });
  it('traces the series behind the front: alternating every half wavelength, one sign per pair, nothing ahead', () => {
    for (const direction of [1, -1] as const) for (const phase of [0, 90, 270]) {
      const p = { ...DEFAULT_LIGHT, direction, phase }, tick = 900, time = tick * LIGHT_DT, front = sourceX(p) + direction * time;
      const pairs = seriesPairs(p, tick);
      expect(pairs.length).toBeGreaterThan(5);
      for (const pair of pairs) {
        // At each pair's centre the record is that pair's peak field, with its polarity.
        const s = seriesAt(p, time, pair.centre)!;
        expect(s.index).toBe(pair.index); expect(s.electric).toBeCloseTo(pair.polarity, 9);
        expect(pair.polarity).toBe(pairAt(p, tick, pair.index).polarity);
      }
      for (let i = 1; i < pairs.length; i++) expect(pairs[i].polarity).toBe(-pairs[i - 1].polarity);
      // The active pair joins the series once the front has passed its centre.
      const active = lightReadout({ model: LIGHT_MODEL, tick, parameters: p }).index;
      for (const pair of pairs) expect(pair.behind).toBe(active - pair.index);
      expect(pairs.at(-1)!.index).toBe(pairAt(p, tick, active).progress >= .5 ? active : active - 1);
      // Zero at a hand-off between two pairs, and nothing recorded ahead of the front or before the source.
      const handoff = (pairs[0].centre + pairs[1].centre) / 2;
      expect(seriesAt(p, time, handoff)!.electric).toBeCloseTo(0, 9);
      expect(seriesAt(p, time, front + direction * .05)).toBeNull();
      expect(seriesAt(p, time, sourceX(p) - direction * .05)).toBeNull();
    }
  });
  it('keeps the series once the photon has been absorbed, up to the wall', () => {
    const p = { ...wall }, end = absorption(p)!, time = LIGHT_END_TICK * LIGHT_DT;
    expect(seriesPairs(p, LIGHT_END_TICK).at(-1)!.index).toBe(end.pair);
    expect(seriesAt(p, time, end.x - .3)).not.toBeNull();
    expect(seriesAt(p, time, end.x + .05)).toBeNull();
  });
  it('opens files saved before the series layer with the series shown', () => {
    const { series: _none, ...older } = DEFAULT_LIGHT_VIEW, m = new LightSimulation();
    const saved = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: m.snapshot(), view: { ...older, fields: false } }));
    expect(saved.view).toEqual({ ...DEFAULT_LIGHT_VIEW, fields: false, series: true });
    expect(() => parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: m.snapshot(), view: { ...DEFAULT_LIGHT_VIEW, series: 1 } }))).toThrow('Invalid series layer setting.');
  });
  it('keeps the wall in saved files and rejects a missing or malformed setting', () => {
    const m = new LightSimulation(); m.configure(wall); m.step(300);
    const saved = parseLightFile(JSON.stringify({ format: 'zeropoint-light', version: 1, state: m.snapshot(), view: DEFAULT_LIGHT_VIEW }));
    expect(saved.migrated).toBe(false); expect(saved.state.parameters.absorber).toBe(true);
    expect(() => validateLightParameters({ ...wall, absorber: 'yes' })).toThrow('The absorber must be on or off.');
  });
});

describe('light pair start angle', () => {
  const ANGLES = [0, 45, 90, 180, 270, 360];
  const cross = (a: readonly number[], b: readonly number[]) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a: readonly number[], b: readonly number[]) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

  it('only chooses where in the cycle the run begins: the first pair has already turned through it', () => {
    for (const wavelength of [1, 1.7, 2, 4]) for (const phase of ANGLES) {
      const p = { ...DEFAULT_LIGHT, wavelength, phase }, duration = hopTicks(p), { elapsed, flips } = runStart(p), first = pairAt(p, 0, 0);
      expect(elapsed).toBeGreaterThanOrEqual(0); expect(elapsed).toBeLessThan(duration);
      expect((flips + elapsed / duration) * 180).toBeCloseTo(phase, -Math.log10(180 / duration) - .31);
      expect(first.active).toBe(true); expect(first.progress).toBeCloseTo(elapsed / duration, 12);
      expect(first.polarity).toBe(flips % 2 ? -1 : 1);
      expect(lightReadout({ model: LIGHT_MODEL, tick: 0, parameters: p }).index).toBe(0);
    }
    const quarter = pairAt({ ...DEFAULT_LIGHT, phase: 90 }, 0, 0), half = pairAt({ ...DEFAULT_LIGHT, phase: 180 }, 0, 0), full = pairAt({ ...DEFAULT_LIGHT, phase: 360 }, 0, 0);
    expect(quarter.axial).toBeCloseTo(0, 12); expect(quarter.transverse).toBeCloseTo(1, 12); expect(quarter.separation).toBeCloseTo(quarter.peak, 12);
    expect(half.progress).toBe(0); expect(half.polarity).toBe(-1); expect(full).toEqual(pairAt(DEFAULT_LIGHT, 0, 0));
  });

  it('gives every pair the same half-turn, polarity, B axis and E x B direction at every start angle', () => {
    for (const direction of [1, -1] as const) for (const phase of ANGLES) {
      const p = { ...DEFAULT_LIGHT, direction, phase }, duration = hopTicks(p);
      for (let index = 1; index < 4; index++) {
        const born = pairStartTick(p, index), start = pairAt(p, born, index), middle = pairAt(p, born + duration / 2, index), end = pairAt(p, born + duration, index);
        [direction, 0, 0].forEach((v, j) => { expect(start.direction[j]).toBeCloseTo(v, 12); expect(end.direction[j]).toBeCloseTo(-v, 12); });
        expect(start.separation).toBe(0); expect(end.separation).toBe(0); expect(middle.separation).toBeCloseTo(p.wavelength / 2, 12);
        polarizationAxis(p).forEach((v, j) => expect(middle.direction[j]).toBeCloseTo(middle.polarity * v, 12));
        expect(middle.polarity).toBe(-pairAt(p, 0, index - 1).polarity);
        expect(lightReadout({ model: LIGHT_MODEL, tick: born + duration / 2, parameters: p }).x).toBeCloseTo(middle.centre, 12);
      }
      for (const polarization of [0, 35, 90]) {
        const pol: LightParameters = { ...p, polarization }, e = polarizationAxis(pol), b = cross([1, 0, 0], e);
        let nonzero = 0;
        for (let tick = 0; tick < 720; tick += 23) {
          const index = pairIndexAt(pol, tick), pair = pairAt(pol, tick, index), later = pairAt(pol, tick + 1, index), field = waveAt(pol, tick * LIGHT_DT, pair.centre);
          if (direction * (pair.centre - (pol.offset - direction * 6)) < 0) continue;
          expect(field.electric).toBeCloseTo(pair.transverse * pair.separation / pair.peak, 10);
          expect(Math.sign(field.electric) * pair.polarity).toBeGreaterThanOrEqual(0);
          if (Math.abs(field.electric) < 1e-6 || later.progress <= pair.progress) continue;
          nonzero++;
          const axis = cross(pair.direction, later.direction), magnetic = b.map(v => v * field.magnetic), electric = e.map(v => v * field.electric);
          expect(dot(axis, magnetic)).toBeGreaterThan(0);
          expect(pair.sense).toBe(Math.sign(dot(axis, b)));
          const poynting = cross(electric, magnetic);
          expect(Math.sign(poynting[0])).toBe(direction); expect(poynting[1]).toBeCloseTo(0, 12); expect(poynting[2]).toBeCloseTo(0, 12);
        }
        expect(nonzero).toBeGreaterThan(15);
      }
    }
  });

  it('extinguishes the field at every hand-off and steps Next from any tick', () => {
    for (const phase of ANGLES) {
      const p = { ...DEFAULT_LIGHT, wavelength: 1.7, phase }, events = inductionEvents(p);
      expect(events.length).toBe(pairCount(p) - 1);
      events.forEach((event, i) => {
        expect(event.tick).toBe(pairStartTick(p, i + 1)); expect(event.tick).toBeGreaterThan(0); expect(event.tick).toBeLessThan(LIGHT_END_TICK);
        expect(isHandoff(p, event.tick)).toBe(true); expect(isHandoff(p, event.tick + 1)).toBe(false);
        expect(pairIndexAt(p, event.tick)).toBe(i + 1); expect(pairIndexAt(p, event.tick - 1)).toBe(i);
        expect(waveAt(p, event.tick * LIGHT_DT, 0).envelope).toBeCloseTo(0, 12);
      });
      expect(isHandoff(p, 0)).toBe(false);
    }
    for (const phase of [0, 45, 270]) {
      const m = new LightSimulation(); m.configure({ ...DEFAULT_LIGHT, wavelength: 1.7, phase });
      const ticks = inductionEvents(m.state.parameters).map(event => event.tick);
      m.next(); expect(m.state.tick).toBe(ticks[0]);
      m.step(17); m.next(); expect(m.state.tick).toBe(ticks[1]);
      m.seek(ticks[ticks.length - 1]); m.next(); expect(m.state.tick).toBe(LIGHT_END_TICK);
    }
  });
});
