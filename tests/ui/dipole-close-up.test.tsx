// @vitest-environment jsdom
import { render } from '@testing-library/react';
import { describe, expect, it } from 'vitest';
import { DipoleCloseUp } from '../../src/experiments/medium/DipoleCloseUp';
import { FOCUS_DISTANCE, focusDistance, type PickedDipole } from '../../src/rendering/FieldRenderer';

const PICKED: PickedDipole = { slot: 3, generation: 2, frequency: 1, age: .5, lifetime: 1, separation: .3, position: [0, 0, 0] };
/** Endpoints of the line from negative to positive in the plane of the turn. */
function lobes(picked: PickedDipole) {
  const line = render(<DipoleCloseUp picked={picked}/>).container.querySelector('line')!;
  return ['x1', 'y1', 'x2', 'y2'].map(attr => Number(line.getAttribute(attr)));
}

describe('Medium dipole close-up and focus', () => {
  it('turns about a fixed centre, with maximum separation halfway through the turn', () => {
    for (const age of [0, .25, .5, .75, 1]) {
      const [x1, y1, x2, y2] = lobes({ ...PICKED, age });
      expect(x1 + x2).toBeCloseTo(320);
      expect(y1 + y2).toBeCloseTo(178);
      expect(Math.hypot(x2 - x1, y2 - y1)).toBeCloseTo(122 * Math.sin(Math.PI * age));
      if (age > 0 && age < 1) expect(Math.atan2(y1 - y2, x2 - x1)).toBeCloseTo(Math.PI * age);
    }
    expect(lobes({ ...PICKED, separation: 0 })).toEqual([160, 89, 160, 89]);
  });
  it('backs the focused camera off until the widest pair fits, whichever way it lies', () => {
    const fov = 43, fits = (span: number, aspect: number) => 2 * focusDistance(span, fov, aspect) * Math.tan(fov * Math.PI / 360) * Math.min(1, aspect);
    expect(focusDistance(0, fov, 1.6)).toBe(FOCUS_DISTANCE); expect(focusDistance(.3, fov, 1.6)).toBe(FOCUS_DISTANCE);
    for (const aspect of [.5, 1, 1.6]) for (const span of [.3, 2, 6.4]) expect(fits(span, aspect)).toBeGreaterThan(span);
    expect(focusDistance(6.4, fov, 1.6)).toBeGreaterThan(FOCUS_DISTANCE);
    expect(focusDistance(6.4, fov, .5)).toBeGreaterThan(focusDistance(6.4, fov, 1.6));
  });
});
