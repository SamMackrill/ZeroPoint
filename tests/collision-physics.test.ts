import { describe, expect, it } from 'vitest';
import { collisionPhysics as pair } from '../sim/williamson_fleming/collision_physics.js';
import { collisionVolume as volume } from '../sim/williamson_fleming/collision_volume.js';

describe('real two-photon kinematics', () => {
  it('uses invariant energy, including the parallel and threshold limits', () => {
    const m = pair.mass;
    expect(pair.event(720, 720, 90, 90).state).toBe('below');
    expect(pair.event(720, 720, 180, 90).w).toBe(1440);
    expect(pair.event(10000, 10000, 0, 90)).toMatchObject({ w: 0, state: 'below', outgoing: null });
    expect(pair.event(900, 200, 180, 90).outgoing).toBeNull();
    for (const [a, b, angle] of [[m, m, 180], [2*m, m/2, 180], [2*m, 2*m, 60]]) {
      const limit = pair.event(a, b, angle, 90);
      expect(limit).toMatchObject({ state: 'threshold', speed: 0, sigma: 0 });
      expect(limit.outgoing![0]).toEqual(limit.outgoing![1]);
    }
    expect(() => pair.event(0, 511, 180, 90)).toThrow();
    expect(() => pair.event(600, 610, 181, 90)).toThrow();
  });

  it('conserves the lab four-momentum and both lepton masses for boosted events', () => {
    for (const [a,b] of [[720,720],[1350,370],[520,1400],[1900,1800]]) {
      for (const angle of [37, 90, 120, 150, 180]) {
        for (const scatter of [0, 47, 90, 150, 180]) {
          const { incoming, outgoing, state } = pair.event(a,b,angle,scatter);
          if (state !== 'open') continue;
          for (const [energy, px, py] of outgoing!) {
            expect(energy).toBeGreaterThanOrEqual(pair.mass - 1.e-9);
            expect(energy ** 2 - px ** 2 - py ** 2).toBeCloseTo(pair.mass ** 2, 7);
          }
          for (const i of [0, 1, 2]) {
            expect(outgoing![0][i]+outgoing![1][i]).toBeCloseTo(incoming[0][i]+incoming[1][i], 8);
          }
        }
      }
    }
  });

  it('has the unpolarised Breit–Wheeler area scale and a maximum above threshold', () => {
    expect(pair.crossSection(pair.threshold)).toBe(0);
    expect(pair.crossSection(1440)).toBeCloseTo(170.052, 3);
    expect(pair.crossSection(1400)).toBeLessThan(pair.crossSection(1440));
    expect(pair.crossSection(3000)).toBeLessThan(pair.crossSection(1440));
  });
});

describe('exact circular plane waves', () => {
  it('distinguishes spatially coherent and cancelling E·B at zero net flux', () => {
    for (const same of [true, false]) {
      let net = 0, magnitude = 0;
      for (let i = 0; i < 128; i++) {
        const { energy, dot, flow } = pair.waves(i/128, .125, same);
        expect(energy).toBeCloseTo(2, 12);
        expect(flow).toBeCloseTo(0, 12);
        net += dot/128;
        magnitude += Math.abs(dot)/128;
      }
      expect(net).toBeCloseTo(same ? 1 : 0, 12);
      expect(magnitude).toBeGreaterThan(.63);
    }
  });

  it('recovers the single-wave limit and the imbalance flux at arbitrary phase', () => {
    for (const ratio of [0,.25,.5,1,1.5]) {
      const { energy, dot, flow } = pair.waves(.22,.13,true,65,ratio);
      expect(energy).toBeCloseTo(1+ratio*ratio, 12);
      expect(flow).toBeCloseTo((1-ratio*ratio)/energy, 12);
      if (ratio === 0) expect(dot).toBeCloseTo(0, 12);
    }
  });
});

describe('projection of the recorded energy density', () => {
  it('measures the central chord and volume of a uniform cube under rotation', () => {
    const n = 12, side = 151;
    const density = new Float32Array(n**3).fill(2);
    for (const [yaw, pitch] of [[0,0], [Math.PI/2,0], [.81,.56], [.58,-.22], [1.2,Math.PI/2]]) {
      const view = volume.basis(yaw,pitch);
      const p = volume.project(density,n,view,side);
      const length = n/Math.max(...view.front.map(Math.abs));
      expect(p[(p.length-1)/2]).toBeCloseTo(2*length, 5);
      const total = p.reduce((a,b) => a+b,0)*3*n*n/(side*side);
      expect(total/(2*n**3)).toBeCloseTo(1, 1);
      expect(p[0]).toBe(0);
    }
  });

  it('keeps +z to the right and +x above the origin at the side view', () => {
    const n = 8, size = 81, values = new Float32Array(n**3);
    for (let x=0; x<n; x++) for (let y=0; y<n; y++) for (let z=0; z<n; z++) {
      values[(x*n+y)*n+z] = 2*x + z;
    }
    const p = volume.project(values,n,volume.basis(0,0),size);
    const centre = (p.length-1)/2;
    const delta = Math.sqrt(3)*n/size;
    expect(p[centre]).toBeCloseTo(3*(n-1)*n/2, 5);
    expect(p[centre+1]-p[centre]).toBeCloseTo(n*delta, 4);
    expect(p[centre-size]-p[centre]).toBeCloseTo(2*n*delta, 4);
  });
});
