import { readFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

const lab = new URL('../../sim/williamson_fleming/output/vortex_lab.html', import.meta.url);
const loop = new URL('double_loop.html', lab);

test('the 720° reference closes after two axial turns and one tube turn offline', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(loop.href);
  const axis = page.locator('#axisAngle');
  const tube = page.locator('#tubeAngle');
  const seek = page.locator('#loopRange');
  await expect(axis).toHaveText('0°');
  await expect(tube).toHaveText('0°');
  await page.locator('#loopViews').getByText('Top').click();
  await page.locator('#loopCanvas').press('ArrowDown');
  await expect(page.locator('#loopViews [aria-pressed=true]')).toHaveCount(0);
  await page.locator('#loopViews').getByText('3D').click();
  // Independent arc-length calibration with geometry.build_torus_curve at s/λ = 1/4.
  await seek.fill('250');
  await expect(axis).toHaveText('144°');
  await expect(tube).toHaveText('72°');
  await page.locator('#loopBeta').fill('60');
  await expect(axis).toHaveText('124.9°');
  await page.locator('#loopStops').getByText(/360°/).click();
  await expect(axis).toHaveText('360°');
  await expect(tube).toHaveText('180°');
  await expect(page.locator('#loopCaption')).toContainText('inner rim');
  for (const guide of ['family', 'ribbon', 'bare', 'torus']) {
    await page.locator('#loopGuide').selectOption(guide);
    await expect(seek).toHaveValue('500');
  }
  await page.locator('#loopSpeed').selectOption('2');
  await seek.fill('990');
  await page.locator('#loopPlay').click();
  await expect(axis).toHaveText('720°');
  await expect(tube).toHaveText('360°');
  await expect(page.locator('#loopPlay')).toContainText('Replay');
  await page.getByText('Compare run', { exact: true }).click();
  await expect(page.locator('#loopRun option')).toHaveCount(15);
  await expect(page.locator('#loopRun')).toHaveValue('control88');
  await expect(page.locator('#loopPeak')).toContainText('102.1°');
  await expect(page.locator('#measuredAngle')).toHaveText('101.5°');
  await page.locator('#loopPeak').click();
  await expect(page.locator('#measuredAngle')).toHaveText('102.1°');
  await expect(page.locator('#loopTrend')).toBeVisible();
  await seek.press('End');
  await page.locator('#loopNotes summary').click();
  const download = page.waitForEvent('download');
  await page.locator('#loopCSV').click();
  const rows = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(rows).toHaveLength(130);
  expect(rows[1]).toMatch(/^control88,3,faces,128,166,/);
  const turns = rows.slice(1).map(row => Number(row.split(',').at(-1)));
  expect(Math.max(...turns.map(Math.abs))).toBeCloseTo(0.28373503, 7);
  expect(turns.at(-1)).toBeCloseTo(101.460596 / 360, 6);
  await page.locator('#loopRun').selectOption('retained56');
  await expect(page.locator('#measuredAngle')).toHaveText('−16.7°');
  await expect(page.locator('#loopFinding')).toContainText('53.24%');
  await page.setViewportSize({ width: 360, height: 780 });
  for (const button of ['Compare run', 'Proposed loop']) {
    await page.getByRole('button', { name: button, exact: true }).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
  expect(errors).toEqual([]);
});

test('each replay opens the exact starting phase that produced it', async ({ page, context }) => {
  const archive = JSON.parse(await readFile(new URL('neighbours.json', lab), 'utf8'));
  await page.setViewportSize({ width: 375, height: 812 });
  await context.setOffline(true);
  await page.goto(lab.href);
  await page.locator('#loopMode').getByText('Compare run').click();
  const runs = Object.keys(archive.check).filter(key => archive.check[key].winding?.peak_path);
  expect(runs).toHaveLength(15);
  for (const key of runs) {
    const w = archive.check[key].winding;
    const { current, steps, cohort } = w.peak_path;
    const rate = w.steps.indexOf(steps);
    const peak = w.cohorts[cohort][current][rate].max_excursion;
    await page.locator('#loopRun').selectOption(key);
    await page.locator('#loopPeak').click();
    const angle = (await page.locator('#measuredAngle').innerText()).replace('−', '-');
    expect(Math.abs(parseFloat(angle))).toBeCloseTo(360 * peak, 1);
    await page.locator('#loopInspect').click();
    await expect(page.locator('#bondLaw')).toHaveValue(key.replace(/\d+$/, ''));
    await expect(page.locator('#bondTest')).toHaveValue(key.replace(/^\D+/, ''));
    await expect(page.locator('#turnFlow')).toHaveValue(current + rate);
    await expect(page.locator('#turnRows tr').nth(cohort)).toHaveAttribute('data-replay', '');
    await expect(page.locator('#turnRows [data-replay]')).toContainText(peak.toFixed(4));
    await page.locator('#turnReplay').click();
    await expect(page.locator('#loopRun')).toHaveValue(key);
    await expect(page.locator('#axisAngle')).toHaveText('720°');
  }
});

test('compare neighbour interactions offline and follow their recorded energy tracers', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(lab.href);
  const nav = page.getByRole('navigation', { name: 'Lab view' });
  await expect(page.locator('#loopLab')).toBeVisible();
  await page.locator('#loopPlay').click();
  await nav.getByText('Neighbours').click();
  await expect(page.locator('#loopPlay')).toHaveText(/Play/);
  await expect(page.locator('#neighbours')).toBeVisible();
  await expect(page.locator('#bondClock')).toHaveText('560–640 T₀');
  await page.locator('#bondWave summary').click();
  await expect(page.locator('#waveErrors tr')).toHaveCount(4);
  await expect(page.locator('#waveErrors tr').last()).toContainText('64³');
  await page.locator('#bondWave summary').click();
  await page.locator('#bondGrid').press('ArrowRight');
  await expect(page.locator('#bondTest')).toHaveValue('72');
  await page.locator('#bondLaw').selectOption('equal');
  await expect(page.locator('#gridNote')).toContainText('matched edges');
  await expect(page.locator('#bondContext')).toContainText('match the initial bond energy');
  await page.locator('#bondMode').getByText('Shells').click();
  await expect(page.locator('#shellNote')).toContainText('kinetic energy');
  await page.locator('#bondMode').getByText('Grids').click();
  await page.locator('#bondLaw').selectOption('native');
  await page.locator('#bondTest').selectOption('120');
  await expect(page.locator('#gridNote')).toContainText('120³');
  await expect(page.locator('#bondWinding')).toBeHidden();
  await page.locator('#bondMetric').selectOption('core_kinetic_variance');
  await page.locator('#bondTest').selectOption('Double');
  await expect(page.locator('#bondContext')).toContainText('FP64');
  await expect(page.locator('#bondTrace')).toBeHidden();
  await page.locator('#bondMetric').selectOption('turns_per_period');
  await page.locator('#bondLaw').selectOption('active');
  await page.locator('#bondTest').selectOption('88');
  await expect(page.locator('#bondContext')).toContainText('88³');
  await expect(page.locator('#bondTrace')).toBeHidden();
  await expect(page.locator('#cycleGross')).toHaveText(/^0\.\d+$/);
  await page.locator('#turnFlow').selectOption('faces1');
  await expect(page.locator('#turnLimit')).toContainText('205 of 256');
  await page.locator('#turnReplay').click();
  await expect(page.locator('#loopRun')).toHaveValue('active88');
  await expect(page.locator('#loopPeak')).toContainText('72.5°');
  await expect(page.locator('#axisAngle')).toHaveText('720°');
  await nav.getByText('Neighbours').click();
  await expect(page.locator('#turnFlow')).toHaveValue('faces1');
  await page.locator('#bondWinding summary').click();
  await expect(page.locator('#turnRows tr')).toHaveCount(8);
  const windingDownload = page.waitForEvent('download');
  await page.locator('#turnExport').click();
  const cycles = (await readFile(await (await windingDownload).path(), 'utf8')).trim().split(/\r?\n/);
  expect(cycles[0]).toContain('max_excursion');
  expect(cycles.filter(row => row.startsWith('active88,') && row.includes(',faces,64,'))).toHaveLength(8);
  await page.locator('#bondFlow').press('ArrowLeft');
  await expect(page.locator('#bondClock')).toHaveText('480–560 T₀');
  await expect(page.locator('#bondMetric')).toHaveValue('core_end');
  await expect(page.locator('#bondCycle')).toBeHidden();
  await page.locator('#bondSeek').press('End');
  await page.locator('#bondTest').selectOption('56');
  await page.locator('#bondTrace').click();
  await expect(page.locator('#startChoice')).toHaveValue('active');
  await expect(page.locator('#traceWindow')).toHaveValue('_late');
  await expect(page.locator('#expPlay')).toBeEnabled();
  await expect(page.locator('#orbitCount')).toContainText('/ 256');
  await page.locator('#replayView').getByText('Dipoles').click();
  await expect(page.locator('#orbitCount')).toContainText('8 × 8 cells');
  await page.locator('#fluxMethod').selectOption('sphere');
  await expect(page.locator('#crossingUnits')).toContainText('full-window error');
  await page.locator('#fluxMethod').selectOption('faces');
  await page.locator('#replayView').getByText('Energy paths').click();
  await page.locator('#traceWindow').selectOption('');
  await expect(page.locator('#expPlay')).toBeEnabled();
  await nav.getByText('Long runs').click();
  await expect(page.locator('#stability')).toBeVisible();
  await nav.getByText('Field lab').click();
  await expect(page.locator('#fieldLab')).toBeVisible();
  await nav.getByText('Neighbours').click();
  await page.getByRole('button', { name: /Sweep · 320/ }).click();
  await page.locator('#bondLaw').selectOption('angle');
  await page.locator('#bondTest').selectOption('0.045');
  await expect(page.locator('#bondClock')).toHaveText('240–320 T₀');
  await expect(page.locator('#bondFlowBar')).toBeVisible();
  const download = page.waitForEvent('download');
  await page.locator('#bondExport').click();
  const rows = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(rows[0]).toContain('em_transport');
  expect(rows[0]).toContain('initial_core_bonds');
  expect(rows).toHaveLength(1 + 86 * 4);
  expect(rows.some(row => row.startsWith('screen,angle_0.045,angle,0.045,'))).toBe(true);
  expect(rows.every(row => row.split(',').length === rows[0].split(',').length)).toBe(true);
  await page.setViewportSize({ width: 375, height: 812 });
  expect((await nav.boundingBox())!.height).toBeLessThan(80);
  await page.locator('#bondMetric').selectOption('forward');
  await page.locator('#bondTest').selectOption('0');
  await expect(page.locator('#bondChange')).toHaveText('Reference');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  expect(errors).toEqual([]);
});

const creation = new URL('collision_lab.html', lab);

test('the offline pair event separates the threshold, a chosen outcome and the two curls', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(creation.href);
  const moments = page.locator('#colStops');
  await expect(page.locator('#pairEnergy')).toHaveText('1.440');
  await expect(page.locator('#pairArea')).toHaveText('170.05 mb');
  await moments.getByText('Overlap').click();
  await expect(page.locator('#colTitle')).toContainText('proposal');
  await page.locator('#colRange').fill('500');
  await expect(page.locator('#colTime')).toHaveText('360° / 720°');
  await moments.getByText('720° curl').click();
  await expect(page.locator('#colTime')).toHaveText('720° / 720°');
  await moments.getByText('Outgoing').click();
  await expect(page.locator('#colCaption')).toContainText('209.0 and 209.0 keV');
  await page.locator('#pairModel').selectOption('pass');
  await expect(moments.getByText('720° curl')).toHaveCount(0);
  await expect(page.locator('#pairScatter')).toBeDisabled();
  await expect(page.locator('#colTime')).toHaveText('Transmission');
  await page.locator('#pairModel').selectOption('loop');
  await page.locator('#pairPreset').selectOption('cross');
  await expect(page.locator('#pairGate')).toContainText('Below threshold');
  await expect(page.locator('#pairEnergy')).toHaveText('1.018');
  await expect(page.locator('#pairArea')).toHaveText('0.00 mb');
  await expect(page.locator('#pairVelocity')).toHaveText('—');
  await page.locator('#beamAngle').press('ArrowRight');
  await expect(page.locator('#pairGate')).toContainText('Above threshold');
  await page.locator('#pairPreset').selectOption('rest');
  await expect(page.locator('#pairGate')).toContainText('Threshold');
  await expect(page.locator('#pairVelocity')).toHaveText('0.000 c');
  await page.locator('#pairPreset').selectOption('unequal');
  await expect(page.locator('#pairAudit')).toContainText('1720.00 keV');
  await page.locator('#beamAngle').press('Home');
  await expect(page.locator('#pairEnergy')).toHaveText('0.000');
  await expect(page.locator('#colTime')).toHaveText('Parallel');
  await page.locator('#pairPreset').selectOption('head');
  await page.locator('#colPlay').click();
  await expect(page.locator('#colTime')).toHaveText('Approaching');
  await page.locator('#collisionMode').getByRole('button', { name: 'Wave overlap' }).click();
  await expect(page.locator('#colPlay')).toContainText('Play');
  await expect(page.locator('#waveFlux')).toHaveText('0.000');
  await expect(page.locator('#waveNet')).toHaveText('1.000');
  await page.locator('#waveHand').getByText('Opposite helicity').click();
  await expect(page.locator('#waveNet')).toHaveText('0.000');
  await expect(page.locator('#waveLocal')).toHaveText('0.637');
  await page.locator('#waveRatio').fill('0');
  await expect(page.locator('#waveFlux')).toHaveText('1.000');
  await page.locator('#wavePhase').fill('-81');
  await page.locator('#waveToTrial').click();
  await expect(page.locator('#trialPhase')).toHaveValue('-90');
  await expect(page.locator('#trialHand [aria-pressed=true]')).toHaveText('Opposite helicity');
  await expect(page.locator('#trialStatus')).toBeHidden();
  expect(errors).toEqual([]);
});

test('the collision replay compares both solo controls, switches media and exports the underlying series', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(creation.href);
  await page.locator('#collisionMode').getByText('3D tests').click();
  await expect(page.locator('#trialStatus')).toBeHidden();
  await expect(page.locator('#trialRows tr')).toHaveCount(24);
  await expect(page.locator('#trialRows button')).toHaveCount(16);
  await expect(page.locator('#trialKept')).toHaveText('95.90%');
  for (const map of ['dot', 'residual', 'spin', 'energy']) {
    await page.locator('#trialMap').selectOption(map);
    await expect(page.locator('#trialMetric')).toHaveValue(
      ({ dot: 'dot', residual: 'residual', spin: 'turn', energy: 'region' })[map]!
    );
  }
  await page.locator('#colStops').getByText('Late').click();
  await expect(page.locator('#trialKept')).toHaveText('8.67%');
  await expect(page.locator('#trialApart')).toHaveText('7.04%');
  await page.locator('#trialPhase').selectOption('90');
  await expect(page.locator('#trialKept')).toHaveText('8.36%');
  await page.locator('#colStops').getByText('Peak overlap').click();
  await page.locator('#trialSource').selectOption('vacuum');
  await expect(page.locator('#trialPhase')).toBeHidden();
  await expect(page.locator('#trialNet')).toHaveText('0.6997');
  await page.locator('#trialHand').getByText('Opposite helicity').click();
  await expect(page.locator('#trialNet')).toHaveText('0.0000');
  await expect(page.locator('#trialAbs')).toHaveText('0.5162');
  await page.locator('#trialMap').selectOption('residual');
  await expect(page.locator('#trialStatus')).toBeHidden();
  await expect(page.locator('#trialDelta')).toHaveText(/e-7/);
  const downloaded = page.waitForEvent('download');
  await page.locator('#colCSV').click();
  const file = await downloaded;
  expect(file.suggestedFilename()).toBe('collision_vacuum_opposite.csv');
  const rows = (await readFile(await file.path(), 'utf8')).trim().split(/\r?\n/);
  expect(rows[0]).toContain('apart,overlap,dot,abs_dot,flux,residual');
  expect(rows.length).toBeGreaterThan(161);
  expect(Math.max(...rows.slice(1).map(r => Number(r.split(',')[11])))).toBeLessThan(1.e-6);
  await page.locator('#trialNotes .cCompare summary').click();
  await page.locator('#trialRows button').last().click();
  await expect(page.locator('#trialPhase')).toHaveValue('-90');
  await expect(page.locator('#trialStatus')).toBeHidden();
  await expect(page.locator('#trialRows tr[aria-current=true]')).toHaveCount(1);
  await page.setViewportSize({ width: 340, height: 780 });
  for (const source of ['renew', 'linear', 'weak', 'soft']) {
    await page.locator('#trialSource').selectOption(source);
    await expect(page.locator('#trialStatus')).toBeHidden();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(340);
  }
  expect(errors).toEqual([]);
});

test('the 3D search follows both helicities on two grids with no network access', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const archive = JSON.parse(await readFile(new URL('collisions.json', lab), 'utf8'));
  await context.setOffline(true);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.goto(lab.href+'#creation');
  await expect(page.locator('#creationLab')).toBeVisible();
  await page.locator('#collisionMode').getByText('Two cores?').click();
  await expect(page.locator('#followGap')).toHaveText('Touching');
  await expect(page.locator('#trialStatus')).toBeHidden();
  const scene = page.locator('#colScene');
  const view = () => scene.evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const initial = await view();
  await scene.press('ArrowLeft');
  expect(await view()).not.toBe(initial);
  await page.locator('#followZoom').click();
  await page.locator('#followBoxes').click();
  await expect(page.locator('#followBoxes')).toHaveText('Show boxes');
  await page.locator('#followReset').click();
  expect(await view()).toBe(initial);
  for (const layer of ['em', 'dip', 'planes', 'total']) {
    await page.locator('#followView').selectOption(layer);
    await expect(page.locator('#followReset')).toBeVisible({ visible: layer !== 'planes' });
  }
  for (const grid of ['follow64', 'follow80']) {
    await page.locator('#followSource').selectOption(grid);
    for (const hand of ['same', 'opposite']) {
      await page.locator('#followHand').getByText(hand === 'same' ? 'Same helicity' : 'Opposite helicity').click();
      await expect(page.locator('#trialStatus')).toBeHidden();
      const { rows } = archive.follow[grid+'_'+hand];
      const weaker = archive.followColumns.indexOf('weaker');
      await expect(page.locator('#followKept')).toHaveText((rows.at(-1)[weaker]*100).toFixed(3)+'%');
      await page.locator('#colStops').getByText('Launch').click();
      await expect(page.locator('#followKept')).toHaveText((rows[0][weaker]*100).toFixed(3)+'%');
      await page.locator('#colRange').press('End');
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
    }
  }
  for (const metric of ['lateEnergy', 'latePair']) {
    await page.locator('#followMetric').selectOption(metric);
    await expect(page.locator('#trialLegend span')).toHaveCount(4);
    await expect(page.locator('#trialLegend [aria-current="true"]')).toHaveText('80³ opposite');
  }
  await page.locator('#followMetric').selectOption('gross');
  await page.locator('#followGain').selectOption('5');
  const download = page.waitForEvent('download');
  await page.locator('#colCSV').click();
  const csv = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(csv[0]).toBe(archive.followColumns.join(','));
  expect(csv.length).toBe(archive.follow.follow80_opposite.rows.length+1);
  await page.locator('#colPlay').click();
  await page.locator('#pages').getByText('720° loop').click();
  await expect(page.locator('#colPlay')).toContainText('Play');
  await page.locator('#pages').getByText('Pair creation').click();
  await page.locator('#creationLab').getByText('How the papers relate to this experiment').click();
  await page.locator('#pairOpenLoop').click();
  await expect(page.locator('#loopLab')).toBeVisible();
  await page.evaluate(() => { location.hash = 'loop'; });
  await page.evaluate(() => { location.hash = 'creation'; });
  await expect(page.locator('#creationLab')).toBeVisible();
  expect(errors).toEqual([]);
});

test('collision markers replay the largest resolved turns in both boxes on all four grids', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  const archive = JSON.parse(await readFile(new URL('collision_paths.json', lab), 'utf8'));
  await page.goto(creation.href);
  await page.locator('#collisionMode').getByText('Two cores?').click();
  await page.locator('#followSource').selectOption('follow80');
  await page.locator('#followHand').getByText('Opposite helicity').click();
  await page.locator('#colStops').getByText('8 T₀').click();
  await page.locator('#followMarkers').click();
  await expect(page.locator('#markerSource')).toHaveValue('80');
  await expect(page.locator('#markerWindow')).toHaveValue('0');
  await expect(page.locator('#markerPeak')).toHaveText('40.33°');
  await page.locator('#markerNotes .cCompare summary').click();
  await expect(page.locator('#markerRows tr')).toHaveCount(8);
  await page.locator('#markerFrame').selectOption('detail');
  await page.locator('#markerMetric').selectOption('target');
  await page.setViewportSize({ width: 340, height: 760 });
  for (const w of [0, 1]) {
    await page.locator('#markerWindow').selectOption(String(w));
    for (const [key, index] of Object.keys(archive.runs).map((key, i) => [key, i] as const)) {
      const cohort = archive.runs[key].cohorts[w];
      const peak = Math.max(...cohort.tracks.map((t: { fine: { max_excursion: number } }) => t.fine.max_excursion))*360;
      await page.locator('#markerRows button').nth(index).click();
      await expect(page.locator('#markerPeak')).toHaveText(peak.toFixed(2)+'°');
      const a = cohort.tracks[0].fine, b = cohort.tracks[1].fine;
      const longest = Math.max(a.longest, b.longest);
      await expect(page.locator('#markerLongest')).toContainText(longest.toFixed(4));
      await expect(page.locator('#markerMinimum')).toContainText(a.min_length.toFixed(4));
      await expect(page.locator('#markerTravel')).toContainText(String(a.local + b.local));
      await page.locator('#colStops').getByText('Largest turn').click();
      const readings = await page.locator('#markerOne,#markerTwo').allTextContents();
      const actual = readings.map(v => Math.abs(parseFloat(v.replace('−', '-'))));
      expect(Math.max(...actual)).toBeCloseTo(peak, 2);
      expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(340);
    }
  }
  for (const projection of ['xz', 'yz']) {
    await page.locator('#markerFrame').selectOption(projection);
    await expect(page.locator('#colTitle')).toContainText(projection[0]+'–z');
    await expect(page.locator('#colCaption')).toContainText('3D distance');
  }
  await page.locator('#markerFrame').selectOption('axis');
  await page.locator('#markerMetric').selectOption('angles');
  await expect(page.locator('#markerPeak')).toHaveText('12.14°');
  await page.locator('#colRange').press('Home');
  await expect(page.locator('#markerOne')).toHaveText('0.00°');
  const download = page.waitForEvent('download');
  await page.locator('#colCSV').click();
  const rows = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(rows).toHaveLength(1+2*(archive.steps+1));
  expect(rows[0]).toContain('distance_3d_lambda0,centre_x,centre_y,centre_z,degrees');
  const firstPath = rows.slice(1, archive.steps+2).map(row => row.split(',').map(Number));
  let length = 0;
  for (const [index, sample] of firstPath.entries()) {
    if (index) length += Math.hypot(...sample.slice(4, 7).map((v, j) => v-firstPath[index-1][4+j]));
    expect(sample[7]).toBeCloseTo(length, 10);
  }
  const angles = rows.slice(1).map(row => Math.abs(Number(row.split(',').at(-1))));
  expect(Math.max(...angles)).toBeCloseTo(12.142475, 5);
  await page.locator('#collisionMode').getByText('3D tests').click();
  await expect(page.locator('#trialStatus')).toBeHidden();
  await expect(page.locator('#trialConfig')).toContainText('64³');
  expect(errors).toEqual([]);
});
