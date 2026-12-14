// Behaviour of individual companion diagrams that a reader relies on, beyond the book's numbers.
import { describe, expect, it } from 'vitest';
import { DEBYE_FAR, DEBYE_NEAREST, debyeMotion } from '../src/book/chapters/ch03';
import { PAIR_CYCLE, pairLife, sightedBySeek } from '../src/book/chapters/ch04';
import { percentOfPeak } from '../src/book/kit';
import { dwellAngle, meanOffset } from '../src/book/chapters/ch06';
import { channelFlow, circleRadii, deflectionPath, fieldLineXs } from '../src/book/chapters/ch07';
import { vortexCells } from '../src/book/chapters/ch08';
import { wallaceShift } from '../src/book/chapters/ch09';
import { COIL_LENGTH, COIL_RADIUS, COIL_ZEPTONS, SEEDS, ZEPTON_COUNTS, coilField, coilFieldLine, linesForCurrent } from '../src/book/three/coil-math';
import { PATCH_AREA, SPHERE_LINES, evenDirections, patchAngle } from '../src/book/three/sphere-math';
import { bodyVelocity, pushOfDrag, speedOfLight } from '../src/book/chapters/ch10';
import { spinRate } from '../src/book/chapters/ch11';
import { orbitCycle, precessingRadius, starZeptonAngle, turnOrbitPoint } from '../src/book/chapters/ch12';
import { orbitsToDouble, snapSpeed, speedName } from '../src/book/chapters/ch19';
import { pairDirection } from '../src/book/chapters/ch05';
import { PATH_START, centralX, photonTrace, photonTurn } from '../src/book/three/photon-math';
import { dividingRadius } from '../src/book/chapters/ch13';
import { zeptonFacing } from '../src/book/chapters/ch15';
import { dragOf, halfTurn } from '../src/book/chapters/ch20';

describe('book companion: diagrams', () => {
  it('Figure 8-1: Descartes’s vortex cells tile the engraving’s frame without gaps or overlaps', () => {
    const area = (p: [number, number][]) => Math.abs(p.reduce((a, [x, y], i) => { const [u, v] = p[(i + 1) % p.length]; return a + x * v - u * y; }, 0)) / 2;
    const cells = vortexCells();
    // Every cell lies inside the frame, no two overlap, and together they fill it: so there are no gaps either.
    for (const c of cells) {
      expect(c.length).toBeGreaterThanOrEqual(3);
      for (const [x, y] of c) { expect(x).toBeGreaterThanOrEqual(-1e-6); expect(x).toBeLessThanOrEqual(900 + 1e-6); expect(y).toBeGreaterThanOrEqual(-1e-6); expect(y).toBeLessThanOrEqual(1360 + 1e-6); }
    }
    // The cells are convex (each is the frame cut by half-planes), so their overlap is one clipped by the other's edges.
    const overlap = (p: [number, number][], q: [number, number][]) => {
      const turn = Math.sign(q.reduce((a, [x, y], i) => { const [u, v] = q[(i + 1) % q.length]; return a + x * v - u * y; }, 0));
      let out = p;
      q.forEach(([ax, ay], i) => {
        const [bx, by] = q[(i + 1) % q.length], side = ([x, y]: [number, number]) => turn * ((bx - ax) * (y - ay) - (by - ay) * (x - ax));
        const next: [number, number][] = [];
        out.forEach((cur, k) => {
          const prev = out[(k + out.length - 1) % out.length], sc = side(cur), sp = side(prev);
          if (sc >= 0 !== sp >= 0) { const f = sp / (sp - sc); next.push([prev[0] + f * (cur[0] - prev[0]), prev[1] + f * (cur[1] - prev[1])]); }
          if (sc >= 0) next.push(cur);
        });
        out = next;
      });
      return out.length < 3 ? 0 : area(out);
    };
    for (let i = 0; i < cells.length; i++) for (let j = i + 1; j < cells.length; j++) expect(overlap(cells[i], cells[j])).toBeLessThan(1);
    expect(cells.reduce((a, c) => a + area(c), 0)).toBeCloseTo(900 * 1360, -2);
  });

  it('Figure 7-2: idle wheels between vortices turning together only turn; between rows that differ they travel', () => {
    expect(channelFlow(0.6, 0.6)).toBe(0);
    expect(channelFlow(0.8, -0.8)).toBeCloseTo(0.8, 9); // along A–B: the current
    expect(channelFlow(0.2, 0.8)).toBeLessThan(0); // an outer row lagging: the drift runs the other way
  });

  it('Figure 7-1: the lines of force grow in number with strength, and the circles spread out as 1/r', () => {
    expect(fieldLineXs(0.7)).toHaveLength(6); // as printed
    expect(fieldLineXs(0)).toHaveLength(0);
    expect(circleRadii(1)).toHaveLength(5);
    expect(circleRadii(0.5).length).toBeLessThan(circleRadii(1).length);
    expect(circleRadii(-1)).toEqual(circleRadii(1)); // the direction does not change the count
    const r = circleRadii(1), ratios = r.slice(1).map((v, i) => v / r[i]);
    for (const q of ratios) expect(q).toBeCloseTo(ratios[0], 1); // a constant ratio: density falling as 1/r
  });

  it('Figure 6-18: the coil’s field runs to the north pole on the right inside, and back the other way outside', () => {
    expect(coilField(0, 0)[0]).toBeGreaterThan(0); // inside, along +x: north to the right, as the caption says
    expect(coilField(0, COIL_RADIUS * 1.75)[0]).toBeLessThan(0); // outside, the opposite way (p. 59)
    expect(Math.abs(coilField(0, 0)[1])).toBeLessThan(1e-6); // on the axis, straight along it
    // A line from inside the coil leaves the right-hand end and comes back on the outside.
    const line = coilFieldLine(0, 0.35), xs = line.map(([x]) => x);
    expect(Math.max(...xs)).toBeGreaterThan(COIL_LENGTH / 2);
    expect(Math.max(...line.map(([, rho]) => rho))).toBeGreaterThan(COIL_RADIUS);
    // The field lines drawn follow the current: none when off, more as it rises, all of them at full current either way.
    expect(linesForCurrent(0)).toBe(0);
    expect(linesForCurrent(0.1)).toBe(1);
    expect(linesForCurrent(0.5)).toBe(SEEDS.length / 2);
    expect(linesForCurrent(-1)).toBe(SEEDS.length);
    // Every zepton the control can show has a place; those inside the coil spin about a field along +x.
    expect(COIL_ZEPTONS).toHaveLength(ZEPTON_COUNTS.many);
    for (const [x, rho] of COIL_ZEPTONS) {
      if (rho < COIL_RADIUS * 0.7) expect(coilField(x, rho)[0], `inside at ${x}, ${rho}`).toBeGreaterThan(0);
      else expect(rho, `outside at ${x}`).toBeGreaterThan(COIL_RADIUS * 1.3); // clear of the wire
    }
  });

  it('Figure 6-4: the lines come from every direction evenly, and the patch keeps one area as the sphere grows', () => {
    const dirs = evenDirections(SPHERE_LINES);
    for (const [x, y, z] of dirs) expect(Math.hypot(x, y, z)).toBeCloseTo(1, 9);
    const mean = dirs.reduce((m, [x, y, z]) => [m[0] + x, m[1] + y, m[2] + z], [0, 0, 0]).map(v => v / dirs.length);
    expect(Math.hypot(...mean)).toBeLessThan(0.05); // no direction favoured
    for (const r of [1, 2, 3.56]) expect(2 * Math.PI * r * r * (1 - Math.cos(patchAngle(r)))).toBeCloseTo(PATCH_AREA, 9);
  });

  it('Figure 6-1: an atom’s electron moves smoothly and always forward, lingering on the far side as the free electron nears', () => {
    for (const share of [0, 0.4, 0.92]) {
      let last = dwellAngle(-10, share);
      for (let psi = -10; psi < 10; psi += 0.01) {
        const angle = dwellAngle(psi, share);
        expect(angle - last, `share ${share}, psi ${psi}`).toBeGreaterThanOrEqual(0); // forward only
        expect(angle - last, `share ${share}, psi ${psi}`).toBeLessThan(25); // no jumps
        last = angle;
      }
    }
    expect(meanOffset(0)).toBeCloseTo(0, 6); // with no free charge the atom is neutral on average
    expect(meanOffset(0.4)).toBeGreaterThan(0.2);
    expect(meanOffset(0.92)).toBeGreaterThan(meanOffset(0.4));
  });

  it('Figure 4-9: each pair turns its half-turn and is gone before the next forms, so the charges never jump', () => {
    let last = -1;
    for (let t = 0; t < PAIR_CYCLE; t += 0.001) {
      const { turned, presence } = pairLife(t, true);
      if (t < 1) { expect(turned).toBeGreaterThanOrEqual(last); last = turned; } // one pair turns one way only
      else expect(presence).toBe(0); // between pairs nothing is drawn
    }
    expect(pairLife(PAIR_CYCLE - 1e-9, true).presence).toBe(0);
    expect(pairLife(0.5, true).presence).toBe(1);
    expect(pairLife(1, false)).toEqual({ turned: 180, presence: 1 }); // paused at the end of the turn
    expect(pairLife(1.07, false).presence).toBe(0); // between pairs, the gap stays empty
    expect(pairLife(0.5, false).presence).toBe(1);
    expect(pairLife(0.03, true).presence).toBeCloseTo(0.5, 9); // paused mid-fade, the fade is kept
    expect(pairLife(0, false).presence).toBe(1); // set to 0° by hand, the pair is shown
    // Sought while playing, then paused mid-fade: the seek did not mark the pair as shown in full, so the fade is kept.
    const sought = sightedBySeek(true);
    expect(pairLife(0.03, false || !sought).presence).toBeCloseTo(0.5, 9);
    expect(sightedBySeek(false)).toBe(true);
  });

  it('Figure 4-9: the field readouts keep one width as the value changes', () => {
    const widths = new Set(Array.from({ length: 101 }, (_, i) => percentOfPeak(i / 100).length));
    expect([...widths]).toHaveLength(1);
  });

  it('Figure 3-1: released dipoles part in I with shrunken moments and close in II with grown ones', () => {
    for (let r0 = 1.9; r0 <= 3.6; r0 += 0.05) { // the slider's range and step
      const one = debyeMotion('I', 0.8, r0), two = debyeMotion('II', 0.8, r0);
      expect(one.at(-1)!.r).toBeGreaterThanOrEqual(DEBYE_FAR);
      expect(one.slice(1).every(f => f.p < 1), `r0 ${r0}`).toBe(true);
      expect(two.at(-1)!.r - two.at(-1)!.p).toBeLessThanOrEqual(DEBYE_NEAREST);
      expect(two.slice(1).every(f => f.p > 1), `r0 ${r0}`).toBe(true);
      // Responsive dipoles part more slowly in I, and close faster in II, than rigid ones would.
      const rigidI = debyeMotion('I', 0, r0), rigidII = debyeMotion('II', 0, r0), at = (fs: typeof one, i: number) => Math.abs(fs[Math.min(i, fs.length - 1)].r - r0);
      expect(at(one, 30)).toBeLessThan(at(rigidI, 30));
      expect(at(two, 30)).toBeGreaterThan(at(rigidII, 30));
    }
  });

  it('Figure 7-3: at every slider setting the moving charge passes the fixed one, away if positive, toward if negative', () => {
    const body: [number, number] = [320, 190];
    for (let offset = 110; offset <= 200; offset += 5) { // the slider's range and step
      for (const q of [1, -1]) {
        const path = deflectionPath([body[0] + offset, 380], [0, -1.4], body, q * 40), [ex, ey] = path.at(-1)!;
        expect(ey, `offset ${offset}, charge ${q}`).toBeLessThan(body[1]); // it goes on past, not back
        expect(Math.sign(ex - (body[0] + offset)), `offset ${offset}, charge ${q}`).toBe(q);
        // Never so close that the zeptons between the two are squeezed out: room for a few between the glyphs.
        const nearest = Math.min(...path.map(([x, y]) => Math.hypot(x - body[0], y - body[1])));
        expect(nearest, `offset ${offset}, charge ${q}`).toBeGreaterThan(95);
      }
    }
  });

  it('Figure 12-5: successive perihelia are one turn plus the chosen advance apart', () => {
    for (const advance of [0, 0.06, 0.15]) {
      // Search the second orbit for its perihelion (the smallest radius) and measure how far past one turn it falls.
      let best = 0, least = Infinity;
      for (let i = 0; i <= 20000; i++) { const th = Math.PI + (i / 20000) * 2 * Math.PI * 1.2, r = precessingRadius(th, 120, 0.55, advance); if (r < least) { least = r; best = th; } }
      expect((best / (2 * Math.PI) - 1) * 360, `advance ${advance}`).toBeCloseTo(advance * 360, 0);
    }
  });

  it('Figure 10-2: however much momentum, the velocity reads below c', () => {
    expect(speedOfLight(bodyVelocity(1, 2))).toBe('0.45 c');
    expect(speedOfLight(bodyVelocity(20, 1))).toBe('0.9988 c');
    expect(speedOfLight(bodyVelocity(500, 1))).toMatch(/^0\.99999\d* c$/);
    expect(speedOfLight(bodyVelocity(1e6, 1))).toBe('within a billionth of c');
  });

  it('Figure 9-2: Wallace’s detector settles 26 arc minutes apart between poles aligned and opposed, and not at all with the wheels still', () => {
    expect(wallaceShift('aligned', 1, 0) - wallaceShift('opposed', 1, 0)).toBeCloseTo(26);
    expect(wallaceShift('turning', 1, 180)).toBeCloseTo(wallaceShift('opposed', 1, 0));
    expect(wallaceShift('turning', 0, 37)).toBe(0);
  });

  it('Figure 10-2: a drag along the matter pushes harder the further it goes, up to a full push either way', () => {
    expect(pushOfDrag(0)).toBe(0);
    expect(pushOfDrag(45)).toBeCloseTo(0.5);
    expect(pushOfDrag(-300)).toBe(-1);
  });

  it('Figure 11-5: a body flicked by hand keeps the speed it was given, to the slider’s step, up to full either way', () => {
    expect(spinRate(0)).toBe(0);
    expect(spinRate(1)).toBe(0);
    expect(spinRate(40)).toBeCloseTo(0.5);
    expect(spinRate(-1000)).toBe(-1);
  });

  it('Figure 19-1: the speed slider settles on, and names, the speeds the chapter gives', () => {
    expect(speedName(snapSpeed(0.05))).toBe('1 c (delayed force)');
    expect(speedName(snapSpeed(6.8))).toMatch(/^7 × 10.* c \(Laplace\)$/);
    expect(speedName(snapSpeed(10.3))).toMatch(/\(Van Flandern\)$/);
    expect(speedName(snapSpeed(3))).not.toMatch(/\(/);
    expect(speedName(11.5)).toBe('∞ (no delay: Newton)');
    // At c the Earth's orbit doubles in about 1200 years, as Van Flandern gives (Phys. Lett. A 250, §3.1).
    expect(orbitsToDouble(1)).toBeGreaterThan(1190);
    expect(orbitsToDouble(1)).toBeLessThan(1210);
    // From a named speed, an arrow-key step moves on rather than being pulled back.
    const laplace = snapSpeed(6.8);
    expect(snapSpeed(6.9, laplace)).toBe(6.9);
    expect(snapSpeed(6.8, laplace)).toBe(6.8);
  });

  it('Figure 12-8: a zepton turns its antimatter end toward a star near it, and keeps its own direction far from both', () => {
    const z = { x: 300, y: 200, rest: 0 };
    // Its own direction (here 0°) still tugs a little, so it lies within a few degrees of the star.
    expect(Math.abs(starZeptonAngle(z, [{ x: 300, y: 160 }]) - 90)).toBeLessThan(5);
    expect(Math.abs(Math.abs(starZeptonAngle({ ...z, rest: 90 }, [{ x: 260, y: 200 }])) - 180)).toBeLessThan(5);
    expect(Math.abs(starZeptonAngle({ ...z, rest: 30 }, [{ x: 3000, y: 200 }]) - 30)).toBeLessThan(15);
  });

  it('Figure 12-6: each orbit is the last turned on by a fixed advance, closed without the force and joining without a jump', () => {
    expect(Math.abs(orbitCycle(0).advance)).toBeLessThan(1e-3);
    const { points, advance } = orbitCycle(0.03);
    expect(advance).toBeGreaterThan(0.01);
    // The last point of one orbit and the first of the next, turned on, are one small step apart.
    const last = points[points.length - 1], first = turnOrbitPoint(points[0], advance);
    const step = Math.hypot(points[1].x - points[0].x, points[1].y - points[0].y);
    expect(Math.hypot(first.x - last.x, first.y - last.y)).toBeLessThan(step * 1.5);
  });

  it('x15-1: the two kinds of zepton together carry E in their + ends and M in their matter ends', () => {
    const up = [0, -1] as const, sum = (E: number, M: number) => {
      const e = zeptonFacing('electron', up, E, M), p = zeptonFacing('proton', up, E, M);
      // Matter ends: both kinds' facings. Positive ends: the proton-like matter end, the electron-like antimatter end.
      return { matter: e[0] + p[0], electric: p[0] - e[0] };
    };
    expect(sum(0, 0).matter).toBeCloseTo(0);
    expect(sum(0, 0).electric).toBeCloseTo(0);
    expect(sum(0.5, 0).matter).toBeCloseTo(0);
    expect(sum(0.5, 0).electric).toBeGreaterThan(0);
    expect(sum(0, -0.5).electric).toBeCloseTo(0);
    expect(sum(0, -0.5).matter).toBeLessThan(0);
    // Fully turned, a zepton lies along the field.
    expect(zeptonFacing('proton', up, 1, 0)[0]).toBe(1);
    expect(zeptonFacing('electron', up, 1, 0)[0]).toBe(-1);
  });

  it('x20-2: a dragged half-turn takes the same time, held back first and catching up after, never turning back', () => {
    for (const n of [1, 1.333, 1.515, 2.417]) {
      const drag = dragOf(n);
      expect(halfTurn(0, drag)).toBe(0);
      expect(halfTurn(1, drag)).toBeCloseTo(1);
      for (let u = 0; u < 1; u += 0.01) expect(halfTurn(u + 0.01, drag)).toBeGreaterThanOrEqual(halfTurn(u, drag));
    }
    expect(dragOf(1)).toBe(0);
    expect(halfTurn(0.25, dragOf(1.515))).toBeLessThan(0.25);
  });

  it('Figures 5-2 and 19-2: the transverse moment and magnetic axis reverse together for +x travel', () => {
    for (const n of [0, 1, 2, 3]) {
      const sense = n % 2 === 0 ? 1 : -1;
      for (const u of [0, 0.25, 0.5, 0.75, 1]) {
        const [x, y] = pairDirection(u, sense < 0, 0);
        const angle = photonTurn(n, u) * Math.PI / 180;
        expect(x).toBeCloseTo(Math.cos(angle));
        expect(y).toBeCloseTo(Math.sin(angle));
        expect(photonTrace((n + u) / 2)).toBeCloseTo(y * Math.sin(Math.PI * u));
      }
      expect(photonTrace(n / 2 + 0.25)).toBeCloseTo(sense);
    }
  });

  it('Figure 19-2: each central zepton sits at the midpoint of its half-wavelength interval', () => {
    expect(centralX(0)).toBeCloseTo(PATH_START + 0.25, 9);
    expect(centralX(1)).toBeCloseTo(PATH_START + 0.75, 9);
  });

  it('Figure 13-1: half the mass of a uniform sphere lies inside ~0.794 R', () => {
    expect(dividingRadius(0.5)).toBeCloseTo(0.7937, 3);
  });
});
