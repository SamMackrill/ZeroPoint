import { describe, expect, it, vi } from 'vitest';
import { Medium } from '../src/model/Medium';
import { DEFAULT_PARAMETERS } from '../src/model/types';

describe('Medium B worker', () => {
  it('advances, rewinds, and batches catch-up beyond Medium.step’s 10,000-tick limit', async () => {
    const replies: unknown[] = [];
    const scope = { postMessage: vi.fn((reply: unknown) => replies.push(reply)), onmessage: null as null | ((event: { data: unknown }) => void) };
    vi.stubGlobal('self', scope);
    try {
      await import('../src/simulation/compareWorker');
      const checkpoint = new Medium(7, { ...DEFAULT_PARAMETERS, birthRate: 50 }).serialize();
      scope.onmessage!({ data: { type: 'pin', checkpoint } });
      // Real stepping for small advance and deterministic rewind to the pinned checkpoint.
      scope.onmessage!({ data: { type: 'advance', tick: 15 } });
      const at15 = replies.at(-1);
      expect(at15).toMatchObject({ type: 'diagnostics', tick: 15, diagnostics: { tick: 15 } });
      scope.onmessage!({ data: { type: 'advance', tick: 5 } });
      expect(replies.at(-1)).toMatchObject({ type: 'diagnostics', tick: 5, diagnostics: { tick: 5 } });
      // Verify >10,000-tick catch-up splits into <=10,000-tick Medium.step calls without burning 250M loop iterations.
      const batches: number[] = [];
      const spy = vi.spyOn(Medium.prototype, 'step').mockImplementation(function (this: Medium, steps = 1) {
        if (!Number.isInteger(steps) || steps < 1 || steps > 10_000) throw new Error('Invalid step count.');
        batches.push(steps);
        this.tick += steps;
      });
      try {
        scope.onmessage!({ data: { type: 'advance', tick: 25_005 } });
        expect(batches).toEqual([10_000, 10_000, 5_000]);
        expect(replies.at(-1)).toMatchObject({ type: 'diagnostics', tick: 25_005, diagnostics: { tick: 25_005 } });
      } finally { spy.mockRestore(); }
    } finally { vi.unstubAllGlobals(); }
  });
});
