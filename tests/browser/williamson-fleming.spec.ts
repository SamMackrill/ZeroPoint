import { readFile } from 'node:fs/promises';
import { expect, test, type Page } from '@playwright/test';

const lab = new URL('../../sim/williamson_fleming/output/vortex_lab.html', import.meta.url);
const loop = new URL('double_loop.html', lab);

// For tests that wait on a live run: on a busy machine its worker can take a while.
const patient = expect.configure({ timeout: 60_000 });

/** Opens one of the trapped-light labs by the name on its button, going through the chapters until it shows. */
async function openLab(page: Page, name: string) {
  const button = page.locator('#blLabs').getByText(name, { exact: true });
  for (const chapter of await page.locator('#blChapters button').all()) {
    if (await button.isVisible()) break;
    await chapter.click();
  }
  await button.click();
}

test('the 720° reference closes after two axial turns and one tube turn offline', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(loop.href);
  await expect(page.getByRole('heading', { level: 1, name: 'The 720° loop' })).toBeVisible();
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
  await page.goto(lab.href+'#loop');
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
  await page.goto(lab.href+'#loop');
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
  await page.locator('#expPlay').click();
  await expect(page.locator('#expPlay')).toHaveText('Ⅱ Pause');
  await page.locator('#expPlay').click();
  await expect(page.locator('#expPlay')).toHaveText('▶ Play');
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
  // Chromium can switch raster backends after a canvas readback. Compare
  // channels in the browser so subpixel rounding doesn't fail a correct reset.
  const initial = await scene.evaluateHandle((c: HTMLCanvasElement) =>
    c.getContext('2d')!.getImageData(0, 0, c.width, c.height));
  const meanChange = () => scene.evaluate((c: HTMLCanvasElement, before: ImageData) => {
    if (c.width !== before.width || c.height !== before.height) throw Error('Canvas dimensions changed');
    const pixels = c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data;
    let sum = 0;
    for (let i = 0; i < pixels.length; i++) sum += Math.abs(pixels[i] - before.data[i]);
    return sum / pixels.length;
  }, initial);
  await scene.press('ArrowLeft');
  expect(await meanChange()).toBeGreaterThan(1);
  await page.locator('#followZoom').click();
  await page.locator('#followBoxes').click();
  await expect(page.locator('#followBoxes')).toHaveText('Show boxes');
  await page.locator('#followReset').click();
  await expect(page.locator('#followBoxes')).toHaveText('Hide boxes');
  await expect(page.locator('#followZoom')).toHaveText('Zoom 2×');
  expect(await meanChange()).toBeLessThan(0.05);
  await initial.dispose();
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

const pivotPage = new URL('pivot_lab.html', lab);

test('the pivot field opens from pair creation and survives rapid switches and navigation', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(lab.href+'#creation');
  await page.locator('#pairOpenPivot').click();
  await expect(page.locator('#pivotLab')).toBeVisible();
  await expect(page.locator('#pages [aria-pressed=true]')).toHaveText('Pivot field');
  // Leave a pending gzip decode and return to that same recording immediately.
  await page.evaluate(() => {
    const medium = document.querySelector<HTMLSelectElement>('#pvMedium')!;
    const buttons = document.querySelectorAll<HTMLButtonElement>('#pvMode button');
    medium.value = 'seed';
    medium.dispatchEvent(new Event('change'));
    buttons[1].click();
    buttons[0].click();
  });
  await expect(page.locator('#pvLoad')).toBeHidden();
  await expect(page.locator('#pvPlay')).toBeEnabled();
  await page.locator('#pvStops').getByText('Launch').click();
  await expect(page.locator('#pvMeasures b').first()).toHaveText('12.333%');
  await page.locator('#pvPlay').click();
  await expect(page.locator('#pvPlay')).toContainText('Pause');
  await page.locator('#pages').getByText('720° loop').click();
  await expect(page.locator('#pvPlay')).toContainText('Play');
  await expect(page.locator('#pivotLab')).toBeHidden();
  await page.evaluate(() => { location.hash = 'pivot'; });
  await expect(page.locator('#pivotLab')).toBeVisible();
  await expect(page.locator('#pvMedium')).toHaveValue('seed');
  for (const width of [320, 390, 680, 681, 1120]) {
    await page.setViewportSize({ width, height: 780 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  expect(errors).toEqual([]);
});

test('the offline pivot view distinguishes supplied, generated and null signals', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(pivotPage.href);
  const medium = page.locator('#pvMedium');
  const measures = page.locator('#pvMeasures b');
  const archive = JSON.parse(await readFile(new URL('pivot.json', lab), 'utf8'));
  await expect(page.locator('#pvLoad')).toBeHidden();
  for (const id of ['vacuum', 'seed', 'absorber', 'linear', 'weak', 'open', 'soft']) {
    await medium.selectOption(id);
    await expect(page.locator('#pvLoad')).toBeHidden();
    await expect(page.locator('#pvPlay')).toBeEnabled();
    if (id === 'vacuum' || id === 'linear') {
      await expect(measures.first()).toHaveText('≈0%');
      await expect(measures.nth(2)).toHaveText('≈0%');
    }
    if (id === 'seed') {
      await page.locator('#pvMetric').selectOption('sectors');
      await expect(page.locator('#pvSample')).toContainText('Longitudinal E');
    }
  }
  await page.locator('#pvStops').getByText('Peak Π', { exact: true }).click();
  await expect(measures.first()).toHaveText('11.202%');
  await expect(measures.nth(2)).toHaveText('8.289%');
  await page.locator('#pvMetric').selectOption('signs');
  await expect(page.locator('#pvSample')).toContainText('5.601%');
  await page.locator('#pvPlane').selectOption('1');
  await page.locator('#pvCompare').selectOption('difference');
  await page.locator('#pvArrows').selectOption('extra');
  await expect(page.locator('#pvRightLabel')).toHaveText('Interaction ΔΠ');
  await page.locator('#pvRight').click();
  await expect(page.locator('#pvPointer')).toContainText('x, y');
  await page.locator('#pvHand').getByText('Opposite helicity').click();
  await expect(page.locator('#pvLoad')).toBeHidden();
  await page.locator('#pvFormInfo summary').first().click();
  await expect(page.locator('#pvFormRows tr')).toHaveCount(Object.keys(archive.runs).length/2);
  const download = page.waitForEvent('download');
  await page.locator('#pvCSV').click();
  const csv = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(csv[0]).toBe(archive.columns.join(','));
  expect(csv.length).toBe(archive.runs.soft_opposite.rows.length+1);
  expect(csv[57].split(',')[4]).toBe(String(archive.runs.soft_opposite.rows[56][4]));
  await page.locator('#pvFormRows').getByText('Vacuum', { exact: true }).click();
  await expect(medium).toHaveValue('vacuum');
  expect(errors).toEqual([]);
});

test('pivot retention compares paired launches, spatial scales and raw data', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(pivotPage.href);
  await page.locator('#pvMode').getByText('Retention').click();
  const archive = JSON.parse(await readFile(new URL('pivot_paths.json', lab), 'utf8'));
  await page.locator('#pvLongInfo summary').first().click();
  await page.locator('#pvSpatial summary').click();
  const grids = Object.keys(archive.runs).filter(k => k.endsWith('_on_same')).map(k => k.split('_')[0]);
  await expect(page.locator('#pvLongRows tr')).toHaveCount(grids.length);
  await expect(page.locator('#pvModeRows tr')).toHaveCount(grids.length);
  await expect(page.locator('#pvModeChart')).toBeVisible();
  const atEnd = (id: string) => archive.runs[id+'_on_same'].rows.at(-1)[1];
  const halfDelta = Math.abs(atEnd('192')-atEnd('half192'))*100;
  await expect(page.locator('#pvLongControl')).toContainText('At 192³, halving the step changes retention by '+halfDelta.toFixed(4));
  await page.locator('#pvGrid').selectOption('half192');
  await expect(page.locator('#pvMeta')).toContainText('192³ · half step');
  await page.locator('#pvRetainMetric').selectOption('spread');
  await expect(page.locator('#pvSample')).toContainText('192³ half step '+halfDelta.toFixed(4)+' pp');
  await page.locator('#pvThreshold').selectOption('5');
  await expect(page.locator('#pvCrossing')).toBeDisabled();
  await page.locator('#pvThreshold').selectOption('0.5');
  await page.locator('#pvCrossing').click();
  await expect(page.locator('#pvTime')).toHaveText('9.000 T₀');
  await page.locator('#pvSpreadLaw').selectOption('off');
  await page.locator('#pvCrossing').click();
  await expect(page.locator('#pvTime')).toHaveText('7.250 T₀');
  const gapsDownload = page.waitForEvent('download');
  await page.locator('#pvCSV').click();
  const gaps = (await readFile(await (await gapsDownload).path(), 'utf8')).trim().split(/\r?\n/);
  expect(gaps.length).toBe(1+archive.times.length);
  const lastGap = gaps.at(-1)!.split(',').map(Number);
  expect(lastGap[0]).toBe(0);
  expect(lastGap.slice(2, 4)).toEqual(['192','half192'].map(k => archive.runs[k+'_off_same'].rows.at(-1)[0]));
  expect(lastGap[9]).toBeCloseTo(100*Math.abs(lastGap[6]-lastGap[5]), 10);
  await page.locator('#pvStops').getByText('24 T₀').click();
  await page.locator('#pvGrid').selectOption('128');
  await page.locator('#pvBand').selectOption('long');
  await expect(page.locator('#pvModeValue')).toContainText('0.2851%');
  await page.locator('#pvRetainMetric').selectOption('field-grid');
  await expect(page.locator('#pvSpread')).toBeHidden();
  await expect(page.locator('#pvSample')).toContainText('On 1.224%');
  await page.locator('#pvRetainMetric').selectOption('dipole-grid');
  await expect(page.locator('#pvSample')).toContainText('On 9.187%');
  await page.locator('#pvRetainMetric').selectOption('added');
  const change = (flag: string) => archive.runs['128_'+flag+'_same'].rows.at(-1)[1]
    - archive.single['128_'+flag].rows.at(-1)[1];
  const contrast = 100*(change('on')-change('off'));
  await expect(page.locator('#pvSample')).toContainText('Difference '+contrast.toFixed(3).replace('-', '−')+' pp');
  await page.locator('#pvRetainMetric').selectOption('grid');
  await page.locator('#pvBand').selectOption('grid');
  await expect(page.locator('#pvModeValue')).toContainText('2.3726%');
  for (const grid of grids) {
    await page.locator('#pvGrid').selectOption(grid);
    const last = archive.runs[grid+'_on_same'].rows.at(-1);
    await expect(page.locator('#pvMeasures b').first()).toHaveText((100*last[1]).toFixed(3)+'%');
    await expect(page.locator('#pvModeRows tr[aria-current=true]')).toHaveCount(1);
  }
  await page.locator('#pvHand').getByText('Opposite helicity').click();
  await page.locator('#pvGrid').selectOption('64');
  for (const flag of ['on','off']) {
    await page.locator('#pvRetainMetric').selectOption('single-'+flag);
    const one = archive.single['64_'+flag].rows.at(-1)[1];
    const two = archive.runs['64_'+flag+'_opposite'].rows.at(-1)[1];
    await expect(page.locator('#pvSample')).toContainText('One '+(100*one).toFixed(3)+'%');
    await expect(page.locator('#pvSample')).toContainText('Two '+(100*two).toFixed(3)+'%');
  }
  const control = page.waitForEvent('download');
  await page.locator('#pvSingleCSV').click();
  const singles = (await readFile(await (await control).path(), 'utf8')).trim().split(/\r?\n/);
  expect(singles.length).toBe(1+2*grids.length*archive.times.length);
  await page.locator('#pvStops').getByText('8 T₀').click();
  await page.locator('#pvRetainMetric').selectOption('charge');
  await expect(page.locator('#pvSample')).toContainText('Mean since launch');
  await page.locator('#pvRetainMetric').selectOption('late');
  await expect(page.locator('#pvSample')).toBeHidden();
  const download = page.waitForEvent('download');
  await page.locator('#pvCSV').click();
  const csv = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(csv.length).toBe(1+2*archive.times.length);
  expect(csv[1]).toBe([1, ...archive.runs['64_on_opposite'].rows[0]].join(','));
  expect(csv.at(-1)).toBe([0, ...archive.runs['64_off_opposite'].rows.at(-1)].join(','));
  const spectrum = page.waitForEvent('download');
  await page.locator('#pvModesCSV').click();
  const powers = (await readFile(await (await spectrum).path(), 'utf8')).trim().split(/\r?\n/);
  expect(powers.length).toBe(1+2*grids.length*archive.runs['64_on_same'].spectrum.length);
  expect(powers[0]).toBe(['trial','pivot_enabled',...archive.spectrum_columns].join(','));
  expect(errors).toEqual([]);
});

test('pivot motion separates current direction, physical travel and electric twist', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.setViewportSize({ width: 340, height: 780 });
  await page.goto(pivotPage.href);
  await page.locator('#pvMode').getByText('Two turns?').click();
  await expect(page.locator('#pvGrid')).toHaveValue('128');
  await expect(page.locator('#pvWindow')).toHaveValue('1');
  await expect(page.locator('#pvMeta')).toContainText('marker 123');
  await expect(page.locator('#pvMeasures b').first()).toHaveText('7.6°');
  await expect(page.locator('#pvMeasures b').nth(1)).toHaveText('−697.1°');
  await page.locator('#pvTurnInfo').getByText('How many paths qualify?').click();
  await expect(page.locator('#pvTurnRows tr')).toHaveCount(6);
  const archive = JSON.parse(await readFile(new URL('pivot_paths.json', lab), 'utf8'));
  await page.locator('#pvWindow').selectOption('0');
  await page.locator('#pvGrid').selectOption('48');
  await expect(page.locator('#pvProjection')).toHaveValue('yz');
  await page.locator('#pvAngle').selectOption('phase');
  await expect(page.locator('#pvPointer')).toContainText('maximum phase difference');
  const first = archive.runs['48_on_same'].cohorts[0].tracks[0];
  const example = first.views.yz.example;
  const download = page.waitForEvent('download');
  await page.locator('#pvCSV').click();
  const lines = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(lines.length).toBe(archive.steps+2);
  const last = lines.at(-1)!.split(',');
  expect(last[1]).toBe('yz');
  expect(last.slice(2,12).map(Number)).toEqual(first.points[example.marker].at(-1));
  expect(Number(last[17])).toBeCloseTo(-260.4, 1);
  await page.locator('#pvProjection').selectOption('xy');
  await page.locator('#pvNear').click();
  const end = await page.locator('#pvMeasures b').allTextContents();
  const degrees = (s: string) => Math.abs(parseFloat(s.replace('−','-')));
  expect(degrees(end[1])).toBeGreaterThan(684);
  expect(degrees(end[1])).toBeLessThan(756);
  expect(degrees(end[0])).toBeLessThan(360);
  await page.locator('#pvOpenPair').click();
  await expect(page.locator('#pvRepeat')).toHaveAttribute('open', '');
  const check = JSON.parse(await readFile(new URL('pivot_refinement.json', lab), 'utf8'));
  await expect(page.locator('#pvRepeatRows tr')).toHaveCount(2*Object.keys(check.runs).length);
  await expect(page.locator('#pvRepeatChart')).toBeVisible();
  await page.locator('#pvRepeatGrid').selectOption('192');
  const separation = page.locator('#pvPairDistance');
  await expect(separation).toContainText('0.4089 λ₀');
  const view = page.locator('#pvPairCanvas');
  const pairView = () => view.evaluate((el: HTMLCanvasElement) => el.toDataURL());
  const firstView = await pairView();
  await view.press('ArrowLeft');
  expect(await pairView()).not.toBe(firstView);
  await expect(separation).toContainText('0.4089 λ₀');
  await page.locator('#pvPairHome').click();
  const slider = page.locator('#pvPairSeek');
  const steps = check.runs['192'].tracks[0].native.steps;
  await expect(slider).toHaveAttribute('max', String(steps));
  await slider.press('Home');
  await expect(separation).toContainText('0.2751 λ₀');
  await page.locator('#pvPairPlay').click();
  await expect.poll(async () => Number(await slider.inputValue())).toBeGreaterThan(0);
  await page.locator('#pvPairPlay').click();
  await slider.press('End');
  await expect(separation).toContainText('0.4089 λ₀');
  await page.locator('#pvRepeatMetric').selectOption('direction');
  await expect(page.locator('#pvRepeatReadout')).toContainText('Box 2 · unresolved');
  await page.locator('#pvFloor').selectOption('0.001');
  await expect(page.locator('#pvRepeatReadout')).not.toContainText('unresolved');
  await page.locator('#pvFloor').selectOption('0.05');
  await expect(page.locator('#pvRepeatChart')).toBeHidden();
  await expect(page.locator('#pvRepeatResult')).toContainText('in 0 of');
  await page.locator('#pvRepeatMetric').selectOption('position');
  await expect(page.locator('#pvRepeatReadout')).toContainText('Box 1 · 7.4°');
  await page.locator('#pvRepeatMetric').selectOption('gap');
  await expect(page.locator('#pvRepeatReadout')).toContainText('0.120 λ₀ from start');
  await page.locator('#pvFloor').selectOption('0.01');
  const paths = page.waitForEvent('download');
  await page.locator('#pvPointsCSV').click();
  const raw = (await readFile(await (await paths).path(), 'utf8')).trim().split(/\r?\n/);
  const secondTrack = check.runs['192'].tracks[1].native;
  expect(raw.length).toBe(1+2*(secondTrack.steps+1));
  expect(raw.at(-1)!.split(',').slice(5).map(Number)).toEqual(secondTrack.points.at(-1));
  await page.locator('#pvRate').selectOption('128');
  await expect(slider).toHaveAttribute('max','128');
  await page.locator('#pvTwo').click();
  await expect(page.locator('#pvGrid')).toHaveValue('128');
  await expect(page.locator('#pvProjection')).toHaveValue('yz');
  await expect(page.locator('#pvMeasures b').nth(1)).toHaveText('−687.3°');
  await page.locator('#pvSpace').click();
  await expect(page.locator('#pvClosure')).toContainText('ends 0.110 λ₀ from its start');
  const drawing = () => page.locator('#pvRight').evaluate((el: HTMLCanvasElement) => el.toDataURL());
  const original = await drawing();
  await page.locator('#pvLeft').press('ArrowRight');
  expect(await drawing()).not.toBe(original);
  await expect(page.locator('#pvMeasures b').nth(1)).toHaveText('−687.3°');
  await page.locator('#pvHome').click();
  await page.locator('#pvFlat').click();
  await expect(page.locator('#pvClosure')).toBeHidden();
  const fixed = page.waitForEvent('download');
  await page.locator('#pvRepeatCSV').click();
  const csv = (await readFile(await (await fixed).path(), 'utf8')).trim().split(/\r?\n/);
  expect(csv.length).toBe(1+2*Object.keys(check.runs).length*(check.rates.length+1));
  await page.locator('#pvProjection').selectOption('xy');
  await page.locator('#pvGrid').selectOption('48');
  await page.locator('#pvLaw').selectOption('on');
  await page.locator('#pvHand').getByText('Same helicity').click();
  await page.locator('#pvBox').selectOption('1');
  await page.locator('#pvWindow').selectOption('3');
  await expect(page.locator('#pvNoTrace')).toBeVisible();
  await expect(page.locator('#pvCSV')).toBeDisabled();
  await expect(page.locator('#pvPlayer')).toBeHidden();
  await page.locator('#pvEarlier').click();
  await expect(page.locator('#pvPlayer')).toBeVisible();
  await page.locator('#pvWindow').selectOption('3');
  await page.locator('#pvMode').getByText('Formation').click();
  await expect(page.locator('#pvCSV')).toBeEnabled();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(340);
  expect(errors).toEqual([]);
});

test('the pivot period comparison predicts only from the early interval and exports the split', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const data = JSON.parse(await readFile(new URL('pivot_return.json', lab), 'utf8'));
  await context.setOffline(true);
  await page.goto(pivotPage.href);
  await page.locator('#pvMode').getByText('Local period').click();
  await expect(page.locator('#pvInterval')).toHaveText('Test interval');
  await page.locator('#pvClockInfo summary').first().click();
  await expect(page.locator('#pvClockRows tr')).toHaveCount(4);
  await page.locator('#pvClockInfo summary').nth(1).click();
  await expect(page.locator('#pvForecastRows tr')).toHaveCount(data.grids.length*4);
  await page.locator('#pvLaw').selectOption('off');
  await page.locator('#pvHand').getByText('Opposite helicity').click();
  await page.locator('#pvBox').selectOption('1');
  for (const grid of data.grids) {
    await page.locator('#pvGrid').selectOption(String(grid));
    const record = data.runs[grid+'_off_opposite'].probes[1];
    await expect(page.locator('#pvCycleRows tr')).toHaveCount(record.cycles.length);
    await expect(page.locator('#pvMeasures b').first()).toHaveText((1/record.full.frequency).toFixed(4)+' T₀');
    await expect(page.locator('#pvMeasures b').nth(3)).toHaveText((100*record.full.returns[1].field.error).toFixed(1)+'%');
  }
  await page.locator('#pvZoom').selectOption('end');
  await page.locator('#pvClockMetric').selectOption('scan');
  await expect(page.locator('#pvLegend')).toContainText('Fraction explained');
  await page.locator('#pvClockMetric').selectOption('error');
  await page.locator('#pvSeek').press('Home');
  await expect(page.locator('#pvZoom')).toHaveValue('all');
  await expect(page.locator('#pvInterval')).toHaveText('Fitting interval');
  const download = page.waitForEvent('download');
  await page.locator('#pvCSV').click();
  const lines = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(lines.length).toBe(2*data.split+2);
  expect(lines[data.split].split(',')[0]).toBe('fit');
  expect(lines[data.split+1].split(',')[0]).toBe('test');
  for (const width of [320,412,680,1180]) {
    await page.setViewportSize({ width, height: 830 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
  }
  expect(errors).toEqual([]);
});

test('a freely travelling packet first lingers and then leaves the measurement interval', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const archive = JSON.parse(await readFile(new URL('pivot_wave.json', lab), 'utf8'));
  await context.setOffline(true);
  await page.setViewportSize({ width: 320, height: 760 });
  await page.goto(pivotPage.href);
  const modes = page.locator('#pvMode');
  await modes.getByText('Retention').click();
  await page.locator('#pvSpatial summary').click();
  await page.locator('#pvSlow').click();
  await expect(modes.locator('[aria-pressed=true]')).toHaveText('Free packet');
  await expect(page.locator('#pvHand')).toBeHidden();
  await expect(page.locator('#pvProfile')).toBeVisible();
  const measures = page.locator('#pvMeasures b');
  await expect(measures.first()).toHaveText('99.993%');
  await expect(measures.nth(1)).toHaveText('99.977%');
  await page.locator('#pvPacketInfo summary').first().click();
  await expect(page.locator('#pvPacketRows tr')).toHaveCount(Object.keys(archive.waves.short.runs).length);
  await page.locator('#pvStops').getByText('128 T₀').click();
  await expect(measures.first()).toHaveText('0.002%');
  await expect(measures.nth(1)).toHaveText('<0.001%');
  const short = archive.waves.short;
  for (const factor of ['1','2','4','8','16','32']) {
    await page.locator('#pvSpacing').selectOption(factor);
    await expect(measures.nth(2)).toHaveText(short.runs[factor].rows.at(-1)[2].toFixed(3));
  }
  await page.locator('#pvPacketMetric').selectOption('2');
  await page.locator('#pvStops').getByText('Grid half out').click();
  await expect(page.locator('#pvPacketCaption')).toContainText('56 T₀');
  await page.locator('#pvWavelength').selectOption('long');
  await expect(page.locator('#pvSpacing')).toHaveValue('32');
  await page.locator('#pvStops').getByText('24 T₀').click();
  await expect(measures.nth(2)).toHaveText(archive.waves.long.runs['32'].rows.at(-1)[2].toFixed(3));
  const download = page.waitForEvent('download');
  await page.locator('#pvCSV').click();
  const csv = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
  expect(csv.length).toBe(1+Object.keys(archive.waves.long.runs).length*archive.waves.long.times.length);
  expect(csv.at(-1)!.split(',').slice(-4).map(Number)).toEqual(archive.waves.long.runs.continuum.rows.at(-1));
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  await modes.getByText('Formation').click();
  await expect(page.locator('#pvHand')).toBeVisible();
  await expect(page.locator('#pvGrid')).toBeHidden();
  expect(errors).toEqual([]);
});

test('the offline handover restores key comparisons and exports the exact study', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  const archive = JSON.parse(await readFile(new URL('pivot_escape.json', lab), 'utf8'));
  const grid = archive.grids.at(-1);
  const notes = await readFile('sim/williamson_fleming/pivot.md', 'utf8');
  for (const edition of [lab, pivotPage]) {
    await page.goto(edition.href);
    const summary = page.locator('#pvHandover summary');
    await expect(summary).toBeVisible();
    await summary.click();
    await expect(page.locator('#pvHandoverRows tr')).toHaveCount(archive.grids.length);
    await expect(page.locator('#pvHandoverResult')).toContainText(grid+'³');
    await expect(page.locator('#pvHandoverResult')).toContainText('88–90 T₀ on 192³');
    await expect(page.locator('#pvWallResult')).toContainText('0.01962% to 0.00196%');
    const download = page.waitForEvent('download');
    await page.locator('#pvStudy').click();
    expect(await readFile(await (await download).path(), 'utf8')).toBe(notes);
    await page.locator('#pvResumeMotion').click();
    await expect(page.locator('#pvSpace')).toHaveAttribute('aria-pressed', 'true');
    await expect(page.locator('#pvMeta')).toContainText('marker 123');
    await page.locator('#pvHand').getByText('Opposite helicity').click();
    await summary.click();
    await page.locator('#pvResumeGap').click();
    await expect(page.locator('#pvSpread')).toBeVisible();
    await expect(page.locator('#pvHand [aria-pressed=true]')).toHaveText('Same helicity');
    await page.goto(edition.href+'#pivot/handover');
    await expect(page.locator('#pvHandover')).toHaveAttribute('open', '');
    await page.locator('#pvResumeLong').click();
    await expect(page.locator('#pvGrid')).toHaveValue(String(grid));
    await expect(page.locator('#pvEscapeMetric')).toHaveValue('change');
    await expect(page.locator('#pvSeek')).toHaveValue(String(archive.times.length-1));
  }
  expect(errors).toEqual([]);
});

test('the study links open the same experiment in either offline edition', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  for (const edition of [lab, pivotPage]) {
    for (const [id, title] of [['motion', 'Two turns?'], ['long', 'Long run'], ['free', 'Free packet'],
                               ['period', 'Local period'], ['retention', 'Retention'], ['formation', 'Formation']]) {
      await page.goto(edition.href+'#pivot/'+id);
      await expect(page.locator('#pivotLab')).toBeVisible();
      await expect(page.locator('#pvMode [aria-pressed=true]')).toHaveText(title);
      await expect(page.locator('#pvLoad')).toBeHidden();
    }
  }
  expect(errors).toEqual([]);
});

test('long runs follow the same 3D energy budget through 128 periods', async ({ page, context }) => {
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  const archive = JSON.parse(await readFile(new URL('pivot_escape.json', lab), 'utf8'));
  const previous = JSON.parse(await readFile(new URL('pivot_paths.json', lab), 'utf8'));
  const grids: number[] = archive.grids;
  await context.setOffline(true);
  await page.goto(pivotPage.href);
  const modes = page.locator('#pvMode');
  await modes.getByText('Retention').click();
  await page.locator('#pvGrid').selectOption(String(grids[0]));
  await page.locator('#pvLongInfo summary').last().click();
  await page.locator('#pvFollow').click();
  await expect(modes.locator('[aria-pressed=true]')).toHaveText('Long run');
  await expect(page.locator('#pvGrid')).toHaveValue(String(grids[0]));
  const stats = page.locator('#pvMeasures b');
  const pct = (x: number) => x > 0 && x < .000005 ? '<0.001%' : (100*x).toFixed(3)+'%';
  await page.locator('#pvEscapeInfo summary').first().click();
  await expect(page.locator('#pvEscapeRows tr')).toHaveCount(grids.length);
  await page.locator('#pvGrid').selectOption('128');
  await page.locator('#pvEscapeMetric').selectOption('change');
  await expect(page.locator('#pvSample')).toContainText('128³ +1.304 pp');
  await page.locator('#pvStops').getByText('Reversal').click();
  await expect(page.locator('#pvInsight')).toContainText('30 and 32 T₀');
  await expect(page.locator('#pvSample')).toContainText('128³ −');
  await expect(page.locator('#pvSeek')).toHaveValue(String(archive.times.indexOf(32)));
  await page.locator('#pvGrid').selectOption('160');
  await page.locator('#pvEscapeMetric').selectOption('contrast');
  await expect(page.locator('#pvInsight')).toContainText('46 and 48 T₀');
  await page.locator('#pvStops').getByText('Reversal').click();
  await expect(page.locator('#pvSeek')).toHaveValue(String(archive.times.indexOf(48)));
  await page.locator('#pvStops').getByText('24 T₀').click();
  await expect(page.locator('#pvSample')).toContainText('160³ +1.142 pp');
  await page.locator('#pvLaunch').selectOption('single');
  await expect(page.locator('#pvEscapeMetric')).toHaveValue('change');
  await expect(page.locator('#pvEscapeMetric [value="contrast"]')).toBeDisabled();
  await page.locator('#pvLaunch').selectOption('both');
  await page.locator('#pvStops').getByText('24 T₀').click();
  await page.locator('#pvEscapeMetric').selectOption('region');
  for (const grid of grids) {
    await page.locator('#pvGrid').selectOption(String(grid));
    await expect(page.locator('#pvLoad')).toBeHidden();
    await expect(stats.first()).toHaveText(pct(previous.runs[grid+'_on_same'].rows.at(-1)[1]));
    await expect(page.locator('#pvEscapeRows tr[aria-current=true]')).toHaveCount(1);
  }
  const last = grids.at(-1);
  await page.locator('#pvStops').getByText('128 T₀').click();
  await page.locator('#pvRight').click();
  await expect(page.locator('#pvPointer')).toContainText('Off ≈');
  await page.locator('#pvHand').getByText('Opposite helicity').click();
  await expect(stats.nth(1)).toHaveText(pct(archive.runs[last+'_off_opposite'].rows.at(-1)[1]));
  await page.locator('#pvLaunch').selectOption('single');
  await expect(page.locator('#pvHand')).toBeHidden();
  await expect(stats.first()).toHaveText(pct(archive.runs[last+'_on_single'].rows.at(-1)[1]));
  await page.locator('#pvEscapeMetric').selectOption('relative');
  await expect(page.locator('#pvSample')).toContainText('Of 24 T₀');
  await page.locator('#pvEscapeInfo summary').nth(1).click();
  await expect(page.locator('#pvEscapeBands tr')).toHaveCount(2*archive.ends.length);
  await page.locator('#pvEscapeInfo summary').nth(2).click();
  const window: number[][] = archive.runs[last+'_on_single'].spectrum.at(-1);
  const integral = (k: number) => window.slice(1).reduce((sum, r, i) =>
    sum+(r[0]-window[i][0])*(r[k]+window[i][k])/2, 0);
  const gradients = page.locator('#pvGradientRows tr').nth(2*(archive.ends.length-1));
  await expect(gradients.locator('td').nth(2)).toHaveText((100*integral(6)/integral(5)).toFixed(2)+'%');
  await page.locator('#pvEscapeBands button').first().click();
  await expect(page.locator('#pvSeek')).toHaveValue('0');
  await page.locator('#pvEscapeMetric').selectOption('grids-on');
  await expect(page.locator('#pvLegend span')).toHaveCount(grids.length);
  // The wall check stays at the same physical spacing and launch even
  // while the main maps show a single pulse on another grid.
  await page.locator('#pvWall summary').click();
  const wallKey = archive.wall_grid+'_on_same';
  const normal = archive.runs[wallKey], wide = archive.wider[wallKey];
  const wall = page.locator('#pvWallRows tr').first().locator('td');
  await expect(wall.nth(1)).toHaveText((100*normal.rows[0][1]).toFixed(4)+'%');
  await expect(wall.nth(2)).toHaveText((100*wide.rows[0][1]).toFixed(4)+'%');
  await page.locator('#pvStops').getByText('128 T₀').click();
  await expect(page.locator('#pvWallTime')).toContainText('128 T₀');
  await expect(wall.nth(2)).toHaveText((100*wide.rows.at(-1)[1]).toFixed(4)+'%');
  const wallDownload = page.waitForEvent('download');
  await page.locator('#pvWallCSV').click();
  const boxCSV = (await readFile(await (await wallDownload).path(), 'utf8')).trim().split(/\r?\n/);
  expect(boxCSV).toHaveLength(1+4*archive.times.length);
  expect(boxCSV[1+archive.times.length]).toBe([192,6.48,'same',1,wide.audit.U0,...wide.rows[0]].join(','));
  const bands = page.locator('#pvWallBands tr').nth(4).locator('td');
  await expect(bands.nth(2)).toHaveText('0.01962%');
  await expect(bands.nth(3)).toHaveText('0.00196%');
  const bandDownload = page.waitForEvent('download');
  await page.locator('#pvWallSpectra').click();
  const bandCSV = (await readFile(await (await bandDownload).path(), 'utf8')).trim().split(/\r?\n/);
  const samplesPerBox = wide.spectrum.flat().length;
  expect(bandCSV).toHaveLength(1+4*samplesPerBox);
  expect(bandCSV[2*samplesPerBox]).toBe([192,6.48,'same',1,wide.audit.U0,128,...wide.spectrum.at(-1).at(-1)].join(','));
  await page.setViewportSize({ width: 320, height: 740 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
  for (const spectra of [true, false]) {
    const download = page.waitForEvent('download');
    await page.locator(spectra ? '#pvEscapeCSV' : '#pvCSV').click();
    const csv = (await readFile(await (await download).path(), 'utf8')).trim().split(/\r?\n/);
    const first = archive.runs[grids[0]+'_on_same'];
    const samples = spectra ? first.spectrum.flat() : first.rows;
    expect(csv.length).toBe(1+samples.length*Object.keys(archive.runs).length);
    expect(csv[1].split(',').slice(spectra ? 5 : 4).map(Number)).toEqual(samples[0]);
  }
  await modes.getByText('Formation').click();
  await expect(page.locator('#pvLoad')).toBeHidden();
  await expect(page.locator('#pvHand')).toBeVisible();
  await expect(page.locator('#pvHeatScale')).toBeHidden();
  expect(errors).toEqual([]);
});

test('trapped light opens first and replays the recorded patches and pulses offline', async ({ page, context }) => {
  test.setTimeout(180_000);     // it goes through every recording, which takes a slow machine over a minute
  const archive = JSON.parse(await readFile(new URL('self_trap.json', lab), 'utf8'));
  const rings = JSON.parse(await readFile(new URL('ring_trap.json', lab), 'utf8'));
  const total = archive.columns.indexOf('total');
  const pairs = JSON.parse(await readFile(new URL('full_aether.json', lab), 'utf8'));
  const handover = JSON.parse(await readFile(new URL('handover.json', lab), 'utf8'));
  const gradual = JSON.parse(await readFile(new URL('gradual.json', lab), 'utf8'));
  const born = JSON.parse(await readFile(new URL('own_light.json', lab), 'utf8'));
  const mixed = JSON.parse(await readFile(new URL('mixed_pairs.json', lab), 'utf8'));
  const moving = JSON.parse(await readFile(new URL('moving_light.json', lab), 'utf8'));
  const left = (key: string) => {
    const run = archive.runs[key];
    return run.rows.at(-1)[total] / run.U0;
  };
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href);
    await expect(page.locator('#ballLab')).toBeVisible();
    await expect(page.locator('#blTitle')).toHaveText('How close are we to an electron?');
    await openLab(page, 'Pairs only');
    await expect(page.locator('#blTitle')).toHaveText('Light held by the pairs alone');
    await expect(page.locator('#blPairFreq')).toHaveText(pairs.shells[0].f.toFixed(2));
    await expect(page.locator('#blPairRows')).toContainText('broke');
    await expect(page.locator('#blRenewRows tr')).toHaveCount(13);
    await expect(page.locator('#blCarryRows tr')).toHaveCount(30);
    await expect(page.locator('#blStepRows tr')).toHaveCount(9);
    await expect(page.locator('#blTradeRows tr')).toHaveCount(7);
    const [begin] = handover.runs['glide/0.03'].rows, end = handover.runs['glide/0.03'].rows.at(-1);
    const near = handover.columns.indexOf('near');
    await expect(page.locator('#blCarryRows tr').nth(3).locator('td').nth(4)).toHaveText(
      (100 * end[near] / begin[near]).toFixed(0) + '%');
    await expect(page.locator('#blFadeRows tr')).toHaveCount(gradual.halfway.length);
    await expect(page.locator('#blWalkRows tr')).toHaveCount(6);
    await expect(page.locator('#blWalkRows tr').nth(2).locator('td')).toHaveText(['2%', '98%', 'pairs broke', '67%', '–']);
    await expect(page.locator('#blBeatRows tr')).toHaveCount(8);
    await expect(page.locator('#blBeatRows tr').nth(0).locator('td')).toHaveText(['0.046', '2.3', '97%', '0.02×']);
    await expect(page.locator('#blBeatRows tr').nth(4).locator('td')).toHaveText(['0.0574', '2.87', 'pairs broke', '–']);
    await expect(page.locator('#blBeatRows tr').nth(6).locator('td').nth(1)).toHaveText('2.5 on average, at random');
    const fade = (row: number, cell: number) => page.locator('#blFadeRows tr').nth(row).locator('td').nth(cell);
    const [launched] = gradual.runs['one/0.2/20'].rows, energy = (name: string) => gradual.columns.indexOf(name);
    await expect(fade(2, 5)).toHaveText(
      (100 * gradual.runs['one/0.2/20'].held / (launched[energy('energy')] - launched[energy('bare_energy')])).toFixed(0) + '%');
    await expect(fade(2, 1)).toHaveText('pairs broke');
    await expect(fade(4, 5)).toHaveText('can’t tell');
    await expect(fade(6, 1)).toHaveText('mixed up');
    await expect(fade(5, 8)).toHaveText('over 500, to cross');
    await expect(page.locator('#blLateRows tr')).toHaveCount(6);
    await expect(page.locator('#blBornRows tr')).toHaveCount(10);
    const birth = (row: number, cell: number) => page.locator('#blBornRows tr').nth(row).locator('td').nth(cell);
    const [first] = born.runs['follow/2'].rows;
    await expect(birth(2, 3)).toHaveText(
      (100 * born.runs['follow/2'].held / (first[energy('energy')] - first[energy('bare_energy')])).toFixed(0) + '%');
    await expect(birth(0, 2)).toHaveText('pairs broke');
    await expect(birth(0, 4)).toHaveText('–');
    await expect(birth(8, 3)).toHaveText('mixed up');
    await expect(birth(2, 4)).toHaveText('20%');
    await expect(birth(5, 4)).toHaveText('under 0.1%');
    await expect(page.locator('#blLateRows tr').nth(4).locator('td')).toHaveText(['1/2 turn', '99%', '4.8×', '2.3×']);
    await openLab(page, 'No charge');
    await expect(page.locator('#blFreeRows tr')).toHaveCount(11);
    await expect(page.locator('#blTorqueRows tr')).toHaveCount(17);
    await expect(page.locator('#blOneRows tr')).toHaveCount(20);
    await expect(page.locator('#blMoveRows tr')).toHaveCount(24);
    const travel = (launch: string) => page.locator('#blMoveRows tr').filter({ hasText: launch }).locator('td').nth(2);
    const [start] = moving.runs['speed/0.05'].rows;
    await expect(travel('Started at 5% of light speed')).toHaveText((60 * start[3] / start[1]).toFixed(1));
    await expect(travel('Shape made for 5% of light speed, both grow')).toHaveText('10.0');
    await expect(page.locator('#blHeldRows tr')).toHaveCount(18);
    await page.locator('#blFreeSeek').press('End');
    await expect(page.locator('#blFreeClock')).toHaveText('200 T₀');
    await openLab(page, 'Softened pocket');
    await expect(page.locator('#blTitle')).toHaveText('Light held round a charge');
    await expect(page.locator('#blShellFreq')).toHaveText('6.26');
    await page.locator('#blPattern').getByText('No twist').click();
    await expect(page.locator('#blShellSpin')).toHaveText('0');
    await openLab(page, 'Free rings');
    await expect(page.locator('#blRingRows tr')).toHaveCount(
      Object.keys(rings.runs).filter(key => key.startsWith('free/')).length);
    await page.locator('#blRingSeek').press('End');
    await expect(page.locator('#blRingClock')).toHaveText('60 T₀');
    await openLab(page, 'Inside the patch');
    await expect(page.locator('#blTitle')).toHaveText('Light that holds itself in');
    await expect(page.locator('#blFreq')).toHaveText('6.89');
    await expect(page.locator('#blFate')).toContainText('at 400 T₀');
    await page.locator('#blPick').press('Home');
    await expect(page.locator('#blFreq')).toHaveText('5.59');
    await page.locator('#blTerm').getByText('Light E × B').click();
    await expect(page.locator('#blTermNote')).toContainText('sloshes');
    await openLab(page, 'Does it last?');
    await expect(page.locator('#blRows tr')).toHaveCount(4);
    await page.locator('#blHolds').getByText('Pivot off').click();
    await page.locator('#blSeek').press('End');
    await expect(page.locator('#blKept')).toHaveText("0.0%");
    await page.locator('#blMeasure').getByText('Energy left').click();
    await expect(page.locator('#blKept')).toHaveText((100 * left('hold/nopivot')).toFixed(1) + '%');
    await openLab(page, 'From pulses');
    await page.locator('#blLaunch').getByText('One weak pulse').click();
    await page.locator('#blPulseSeek').press('End');
    await expect(page.locator('#blPulseKept')).toHaveText(archive.runs['meet/weak160'].rows.at(-1)[total].toFixed(3));
    for (const width of [1100, 900, 360]) {
      await page.setViewportSize({ width, height: 800 });
      for (const chapter of await page.locator('#blChapters button').all()) {
        await chapter.click();
        for (const button of await page.locator('#blLabs button:visible').all()) {
          await button.click();
          await expect(button).toHaveAttribute('aria-pressed', 'true');
          expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(width);
        }
      }
    }
    await page.setViewportSize({ width: 1280, height: 720 });
  }
  await page.locator('#ballLab summary').filter({ hasText: 'What this does' }).click();
  const download = page.waitForEvent('download');
  await page.locator('#blCSV').click();
  const csv = await readFile(await (await download).path(), 'utf8');
  for (const run of ['pairs hold/64', 'renewal exact', 'free light coarse/hold', 'torque longer/hold', 'charge and torque hold/1', 'one quantum both/1', 'moving kick/1', 'handover glide/0.01', 'gradual one/0.1/10', 'own light follow/2'])
    expect(csv).toContain(`\n${run},0,`);
  for (const table of ['lasting', 'slow', 'brief', 'apart']) expect(csv).toContain(`\n${mixed[table][0].join(',')}\n`);
  const ways = JSON.parse(await readFile(new URL('one_way.json', lab), 'utf8'));
  for (const row of [ways.leaning[0], [100, ...['rest', 'turning', 'same'].map(kind => ways.fading[kind][100])]]) expect(csv).toContain(`\n${row.join(',')}\n`);
  const slow = gradual.runs['one/0.1/10'];
  expect(csv).toContain(`\ngradual one/0.1/10,${slow.held},${slow.rough},,${slow.rest}\n`);
  const fresh = born.runs['steady/1'];
  expect(csv).toContain(`\nown light steady/1,,,${fresh.failed},${fresh.rest}\n`);
  expect(csv).toContain(`\n${gradual.halfway[0].join(',')},${gradual.ceiling}\n`);
  expect(csv).toContain(`\n${gradual.ringing[0].join(',')}\n`);
  // Williamson's loop, and light slowed near a charge
  const loop = JSON.parse(await readFile(new URL('double_loop.json', lab), 'utf8')), slowLight = JSON.parse(await readFile(new URL('slow_light.json', lab), 'utf8')), slowRuns = JSON.parse(await readFile(new URL('slow_pairs.json', lab), 'utf8')).runs;
  for (const row of [loop.spin[0], ['ring', ...loop.left.ring], ['both', ...loop.slowed.both[6]], ['electric', ...loop.slowed.electric.at(-1)],
    ['share', 1, .9, 'through', 2, 1, ...slowLight.runs['share/1/0.9/through/2'][10].slice(0, 2), slowLight.ceiling],
    ['share', 1, .9, 'round', 1, 1, '', '', slowLight.ceiling], ['share', 1, 'through', 2, .9, slowLight.limits['share/1/through/2']],
    ['slowed_light last/1/0.02/128', ...slowRuns['last/1/0.02/128'].rows.at(-1)], ['slowed_light glide/1/0.004', ...slowRuns['glide/1/0.004'].rows.at(-1)]]) expect(csv).toContain(`\n${row.join(',')}\n`);
  const made = JSON.parse(await readFile(new URL('letting_go.json', lab), 'utf8'));
  for (const run of ['base', 'turn/180', 'long/0.8/90.0']) expect(csv).toContain(`\n${[run, ...made.runs[run]].join(',')}\n`);
  const twist = JSON.parse(await readFile(new URL('twist.json', lab), 'utf8'));
  expect(csv).toContain(`\npushed_on_a_finer_grid,${twist.set.fields.at(-1)},${5 * twist.pushedfine.length},${twist.pushedfine.at(-1)}\n`);
  expect(csv).toContain(`\nmeet,${['apart', 'time', 'fast', 'before', 'after', 'light', 'left'].map(k => twist.meet[k]).join(',')}\n`);
  const fallen = JSON.parse(await readFile(new URL('fall.json', lab), 'utf8')).runs, [path, { seen, says }] = Object.entries<any>(fallen).find(([, run]) => run.seen)!;
  expect(csv).toContain(`\nfalling_light_path,time,x_by_rays,y_by_rays,x_by_waves,y_by_waves\n${[path, seen[0][0], ...says[0].slice(1), ...seen[0].slice(1)].join(',')}\n`);
  await page.goto(lab.href + '#ball/pulses');
  await expect(page.locator('#blBeam')).toBeVisible();
  await page.locator('#pages').getByText('720° loop').click();
  await expect(page.locator('#ballLab')).toBeHidden();
  expect(errors).toEqual([]);
});

test('the overview answers each question and opens the lab behind it', async ({ page, context }) => {
  const expect = patient;
  test.setTimeout(180_000);
  const one = JSON.parse(await readFile(new URL('quantum_charge.json', lab), 'utf8'));
  const { films } = JSON.parse(await readFile(new URL('move_films.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href);
    await expect(page.locator('#blTitle')).toHaveText('How close are we to an electron?');
    const cards = page.locator('.blCard');
    await expect(cards).toHaveCount(59);
    await expect(page.locator('#blCards h2')).toHaveCount(8);
    // What an electron has to do comes first, and each line opens its lab
    const needs = page.locator('#blNeeds a');
    await expect(needs).toHaveCount(14);
    const count = page.locator('#blCount');
    const model = page.locator('#blNeedModel');
    const filters = page.locator('#blNeedFilters button');
    const shown = page.locator('#blNeeds li:visible');
    await expect(count).toContainText('Showing 14 of 14 checks.');
    await expect(filters).toHaveText(['All 14', 'Shown 5', 'Partial 8', 'Open 1']);
    await expect(page.locator('#blStoryRing')).toHaveText('345.0 GeV, 2.76 times the measured 125.1 GeV');
    await filters.last().click();
    await expect(shown).toHaveCount(1);
    await expect(shown.locator('a')).toHaveAttribute('href', '#ball/weight/put');
    // Switching models clears the previous outcome, even when the new model has no such result.
    await model.selectOption({ label: 'Free Dirac wave' });
    await expect(filters.first()).toHaveAttribute('aria-pressed', 'true');
    await expect(filters.last()).toBeDisabled();
    await expect(shown.locator('a')).toHaveAttribute('href', '#ball/beat/hit');
    await model.selectOption({ label: 'Charge from the wave' });
    await expect(filters).toHaveText(['All 4', 'Shown 1', 'Partial 3', 'Open 0']);
    await filters.nth(2).focus();
    await page.keyboard.press('Enter');
    await expect(shown).toHaveCount(3);
    await expect(shown.locator('small')).toHaveText(Array(3).fill('Charge from the wave'));
    await model.selectOption({ label: 'All models' });
    await expect(shown).toHaveCount(14);
    for (let i = 0; i < 14; i++) {
      await page.goto(edition.href + '#ball/story');
      const [view, part] = (await needs.nth(i).getAttribute('href'))!.slice('#ball/'.length).split('/');
      await needs.nth(i).click();
      await expect(page.locator('#blView_' + view)).toBeVisible();
      expect(new URL(page.url()).hash).toBe(`#ball/${view}/${part}`);
    }
    await page.goto(edition.href + '#ball/story');
    // The background is folded away until someone opens it
    const back = page.locator('.blBack');
    await expect(back).toHaveCount(4);
    await expect(back.first().locator('.blCard').first()).toBeHidden();
    for (let i = 0; i < 4; i++) await back.nth(i).locator('summary').click();
    await expect(back.first().locator('.blCard').first()).toBeVisible();
    await expect(page.locator('#blWilliamson tr')).toHaveCount(5);
    await expect(page.locator('#blStoryPlay')).toHaveText(/Play/);
    await expect(cards.filter({ hasText: 'after 100 T₀' }).first()).toContainText(`${(100 * films['tiny/2'].light.at(-1)[1]).toFixed(0)}% is still there after 100 T₀`);
    const looks = () => page.locator('#blGoal').evaluate((c: HTMLCanvasElement) => c.toDataURL());
    const still = await looks();
    await page.locator('#blStoryPlay').click();
    await expect.poll(looks).not.toBe(still);
    // While the overview is paused, scrolling paints the cards again, but nothing in them goes on
    for (const live of ['knots/double', 'keep/held', 'nuclei/hit']) {
      const card = page.locator(`.blCard[href="#ball/${live}"]`), look = () => card.locator('canvas').evaluate((c: HTMLCanvasElement) => c.toDataURL());
      await card.scrollIntoViewIfNeeded();
      const first = await look();
      await expect.poll(look).not.toBe(first);
      await page.locator('#blStoryPlay').evaluate((b: HTMLButtonElement) => b.click());
      await expect(page.locator('#blStoryPlay')).toHaveText(/Play/);
      const paused = await look();
      for (let k = 0; k < 8; k++) await page.evaluate(() => { window.dispatchEvent(new Event('scroll')); });
      expect(await look()).toBe(paused);
      await page.locator('#blStoryPlay').evaluate((b: HTMLButtonElement) => b.click());
    }
    // It has to read well on a phone
    const size = page.viewportSize()!;
    await page.setViewportSize({ width: 390, height: 844 });
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await page.setViewportSize(size);
    for (let i = 0; i < await cards.count(); i++) {
      await page.goto(edition.href + '#ball/story');
      const target = (await cards.nth(i).getAttribute('href'))!.slice('#ball/'.length), [view, part] = target.split('/');
      await cards.nth(i).click();
      await expect(page.locator('#blView_' + view)).toBeVisible();
      await expect(page.locator('#blView_story')).toBeHidden();
      if (target === 'move/jump') {
        await expect(page.locator('#blMoveLight')).toHaveValue('new');
        await expect(page.locator('#blMoveVerdict')).toContainText('exactly in step');
      } else if (target === 'make/free') {
        await expect(page.locator('#blMakeCount')).toHaveText('None');
        await expect(page.locator('#blMakePlay')).toHaveText(/Play/);
      } else if (target === 'make/whole') {
        await expect(page.locator('#blMakeFar')).toHaveText('0.60 λ₀');
        await expect(page.locator('#blMakePlay')).toHaveText(/Play/);
      } else if (view === 'twist') {
        await expect(page.locator('#blTwistLeft')).toContainText('%');
      } else if (view === 'hedgehog') {
        await expect(page.locator('#blHogLeft')).toContainText('%');
      } else if (view === 'knots') {
        await expect(page.locator('#blKnotLeft')).toHaveText('2');
      } else if (view === 'keep') {
        await expect(page.locator('#blKeepHoldOut')).toContainText('once in 13');
      } else if (view === 'both') {
        await expect(page.locator('#blBothLeft')).toHaveText('100%');
      } else if (view === 'along') {
        await expect(page.locator('#blAlongRows tr')).toHaveCount(3);
      } else if (view === 'meet') {
        await expect(page.locator('#blMeetWho')).toHaveValue('vanish');
        await expect(page.locator('#blMeetTurn')).toHaveText('9');
      } else if (view === 'apart') {
        await expect(page.locator('#blApartSay')).toContainText('part again');
      } else if (view === 'topple') {
        await expect(page.locator('#blToppleSay')).toContainText('still tumbling');
      } else if (view === 'polarise') {
        await expect(page.locator('#blPolariseSay')).toContainText('It sits in the very middle');
      } else if (view === 'chime') {
        await expect(page.locator('#blChimeRing')).toHaveText('345.0 GeV');
      } else if (view === 'swap') {
        await expect(page.locator('#blSwapWave')).toHaveText('upside down');
      } else if (view === 'wall') {
        await expect(page.locator('#blWallMagnetSay')).toContainText('each line holds exactly one electron');
      } else if (view === 'flash') {
        await expect(page.locator('#blFlashFlySay')).toContainText('This light turns to the right');
      } else if (view === 'same') {
        await expect(page.locator('#blSameRowSay')).toContainText('Two whole turns, one each way');
      } else if (view === 'weight') {
        await expect(page.locator('#blHeavyGives')).toHaveText('68%');
      } else if (view === 'lean') {
        await expect(page.locator('#blLeanMore')).toHaveText('0.42%');
      } else if (view === 'strength') {
        await expect(page.locator('#blUnitStrong')).toHaveText('1/67');
      } else if (view === 'beat') {
        await expect(page.locator('#blTremSay')).toContainText('the wave is upside down');
      } else if (view === 'loop') {
        await expect(page.locator('#blRailSay')).toContainText('It follows the loop round every bend');
      } else if (view === 'whole') {
        await expect(page.locator('#blWholeSay')).toContainText('exactly one wave more');
      } else if (view === 'alike') {
        await expect(page.locator('#blAlikeSay')).toContainText('you can’t tell them apart');
      } else if (view === 'nuclei') {
        await expect(page.locator('#blNucFastOut')).toHaveText('25% of light speed');
      } else if (view === 'belt') {
        await expect(page.locator('#blBeltSay')).toContainText('after 2 turns');
      } else if (view === 'push') {
        await expect(page.locator(`#blPushPair [data-k=${part === 'pair' ? 'unlike' : 'one'}]`)).toHaveAttribute('aria-pressed', 'true');
        await expect(page.locator('#blPushPlay')).toHaveText(/Play/);
      } else if (view === 'atom') {
        await expect(page.locator('#blAtomLightOut')).toHaveText('a quantum of 0.00005');
        await expect(page.locator('#blAtomPlay')).toHaveText(/Play/);
      } else if (view === 'two') {
        await expect(page.locator('#blTwoLight')).toHaveValue('same');
        await expect(page.locator('#blTwoPlay')).toHaveText(/Play/);
      } else if (view === 'glass') {
        await expect(page.locator('#blGlassShape')).toHaveValue('block');
        await expect(page.locator('#blGlassPlay')).toHaveText(/Play/);
      } else if (view === 'fall') {
        await expect(page.locator('#blFallTry')).toHaveValue('drop');
        await expect(page.locator('#blFallPlay')).toHaveText(/Play/);
      } else if (view === 'shade') {
        await expect(page.locator('#blShadeDo')).toHaveValue('keep');
        await expect(page.locator('#blShadePlay')).toHaveText(/Play/);
      } else if (view === 'kinds') {
        await expect(page.locator('#blKindsPair')).toHaveValue('mix');
        await expect(page.locator('#blKindsPlay')).toHaveText(/Play/);
      } else if (view === 'pass') {
        await expect(page.locator('#blPassLook')).toHaveValue('two');
        await expect(page.locator('#blPassPlay')).toHaveText(/Play/);
      } else if (view === 'drop') {
        await expect(page.locator('#blDropKind')).toHaveValue('alone');
        await expect(page.locator('#blDropPlay')).toHaveText(/Play/);
      } else if (view === 'current') {
        await expect(page.locator('#blCurSign')).toHaveValue('1');
        await expect(page.locator('#blCurPlay')).toHaveText(/Play/);
      } else if (view === 'twins') {
        await expect(page.locator('#blTwinRule')).toHaveValue('told');
        await expect(page.locator('#blTwinPlay')).toHaveText(/Play/);
      } else if (view === 'slits') {
        await expect(page.locator('#blSlitMany')).toHaveValue('2000');
        await expect(page.locator('#blSlitPlay')).toHaveText(/Play/);
      } else if (view === 'casimir') {
        await expect(page.locator('#blCasThroughOut')).toHaveText('perfect mirrors');
        await expect(page.locator('#blCasBallPlay')).toHaveText(/Play/);
      } else if (view === 'spin') {
        await expect(page.locator('#blWhirlWeight')).toHaveValue('0.5');
        await expect(page.locator('#blWhirlPlay')).toHaveText(/Play/);
      } else if (view === 'drag') {
        await expect(page.locator('#blDragPower')).toHaveValue('0');
        await expect(page.locator('#blDragPlay')).toHaveText(/Play/);
      } else if (view === 'wind') {
        await expect(page.locator('#blWindKind')).toHaveValue('passed');
        await expect(page.locator('#blWindPlay')).toHaveText(/Play/);
      } else if (view === 'live') await expect(page.locator(`#blLiveKind [data-k=${part}]`)).toHaveAttribute('aria-pressed', 'true');
      else if (target === 'slow/lasts') await expect(page.locator('#blLastSay')).toContainText('It stays.');
      else if (view === 'slow') await expect(page.locator('#blSlowHeld')).toHaveText('Yes');
      else if (part) await expect(page.locator('#ball_' + part)).toBeInViewport();
    }
    // Go back with the button, not the browser. The same card still opens the same view.
    await page.goto(edition.href + '#ball/pairs');
    await page.locator('#blMode [data-k=story]').click();
    await cards.nth(0).click();
    await expect(page.locator('#blView_chime')).toBeVisible();
  }
  // How many electron charges it takes to hold one quantum of light
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/free/quantum');
  const charge = page.locator('#blOneCharge'), note = page.locator('#blOneNote');
  for (const [beta, kind] of [['1', 'both'], ['0', 'alone']]) {
    await page.locator('#blOneBeta').selectOption(beta);
    for (const [i, z] of [0, 1, 30, 60, 100, 300].entries()) {
      await charge.fill(String(i));
      await expect(page.locator('#blOneChargeOut')).toHaveText(String(z));
      const run = one.runs[`${kind}/${z}`];
      if (!run) {
        await expect(note).toContainText('didn’t run 60');
        expect(await page.locator('#blOneChart').evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(false);
        continue;
      }
      await expect(note).toContainText(`reached ${Math.max(...run.rows.map((row: number[]) => row[2])).toFixed(2)} λ₀`);
    }
  }
  await page.locator('#blFreeSeek').press('Home');
  await page.locator('#blOnePlay').click();
  await expect.poll(async () => parseFloat(await page.locator('#blOneClock').innerText())).toBeGreaterThan(5);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });   // some systems' fonts are wider
  for (const view of ['#ball/free', '#ball/story']) {
    await page.goto(new URL('trapped_light.html', lab).href + view);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
  expect(errors).toEqual([]);
});

test('the live world answers to its controls', async ({ page, context }) => {
  test.setTimeout(120_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  const kept = async () => parseFloat(await page.locator('#blLiveKept').innerText());
  const clock = async () => parseFloat(await page.locator('#blLiveClock').innerText());
  const say = page.locator('#blLiveSay'), kind = (k: string) => page.locator(`#blLiveKind [data-k=${k}]`);
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href + '#ball/live');
    await page.locator('#blLivePace').selectOption('50');
    await expect.poll(clock, { timeout: 30_000 }).toBeGreaterThan(2);
    // Carried slowly, the light keeps up. The charge has gone somewhere, and the page says how fast.
    await expect(say).toContainText('of light speed');
    expect(await kept()).toBeGreaterThan(85);
    // A jump asked for before the new world has been seen would start from the old one's charge, so it is ignored.
    const was = await clock();
    await page.evaluate(() => { for (const id of ['blLiveAgain', 'blLiveJump']) document.getElementById(id)!.click(); });
    await expect(page.locator('#blLiveAuto')).toHaveAttribute('aria-pressed', 'true');
    await page.waitForFunction(t => parseFloat(document.getElementById('blLiveClock')!.textContent!) < t, was);
    // It jumps with light of its own, then without.
    await page.locator('#blLiveJump').click();
    await expect(say).toContainText('brought its own light');
    await expect.poll(kept).toBeGreaterThan(75);
    await page.locator('#blLiveLate').selectOption('none');
    await page.locator('#blLiveJump').click();
    await expect(say).toContainText('arrived bare');
    await expect.poll(kept).toBeLessThan(25);
  }
  await kind('unlike').click();
  await expect(page.locator('#blLiveAuto')).toBeHidden();
  await page.locator('#blLiveCap').fill('8');
  await page.locator('#blLiveMeet').click();
  await expect(say).toContainText('have met', { timeout: 40_000 });
  // Pairs that line up 95% of the way round two charges this close can't also take the other's pull.
  await kind('alike').click();
  await expect(page.locator('#blLiveTwoKey')).toBeVisible();
  await expect(page.locator('#blLiveAlignOut')).toHaveText('60%');
  await page.locator('#blLiveAlign').fill('6');
  await expect(say).toContainText('past full alignment');
  await page.locator('#blLiveAgain').click();
  await kind('none').click();
  await expect(page.locator('#blLiveAlignBar')).toBeHidden();
  await expect.poll(kept, { timeout: 20_000 }).toBeLessThan(60);
  // Arrow keys send a charge off, and time can be stopped.
  const old = await clock();
  await kind('one').click();
  await expect.poll(clock, { timeout: 20_000 }).toBeLessThan(old);     // the new world is on show
  await page.locator('#blLiveStage').focus();
  await page.keyboard.press('ArrowRight');
  await expect(page.locator('#blLiveAuto')).toHaveAttribute('aria-pressed', 'false');
  await expect(say).toContainText('of light speed. ');
  await page.locator('#blLivePlay').click();
  await page.waitForTimeout(400);     // a picture may still be on its way
  const at = await clock();
  await page.waitForTimeout(400);
  expect(await clock()).toBe(at);
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Williamson’s loop shows what each recorded launch keeps, and what a slower path would', async ({ page, context }) => {
  test.setTimeout(90_000);
  const { runs, slowed, spin, left } = JSON.parse(await readFile(new URL('double_loop.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const names: Record<string, (string | null)[]> = {
    3: ['free/3', 'charge/3', 'ring'], 2: ['free/2', 'charge/2'], 1: ['free/1', 'charge/1'],
    strong: ['strong', 'strong/charge', 'ring/strong'], back: ['back', 'back/charge'], held: [null, 'held'],
  };
  const hearts = ['none', 'charge', 'ring'], light = page.locator('#blLoopLight'), kept = page.locator('#blLoopKept');
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href + '#ball/williamson');
    for (const [shape, row] of Object.entries(names)) for (const [i, name] of row.entries()) {
      if (!name) continue;
      // Choose the middle first: it falls back to their loop if this light wasn't launched with it.
      await page.locator(`#blLoopHeart [data-k=${hearts[i]}]`).click();
      await light.selectOption(shape);
      await expect(page.locator(`#blLoopHeart [data-k=${hearts[i]}]`)).toHaveAttribute('aria-pressed', 'true');
      await page.locator('#blLoopSeek').fill('1000');
      const run = runs[name];
      // The held light's film stops after 2 T₀, and its clock counts its own turns.
      const last = shape === 'held' ? run.rows.find((row: number[]) => row[0] === 2) : run.rows.at(-1);
      const end = Math.min(1, Math.max(0, last[2] / run.rows[0][1]));
      await expect(page.locator('#blLoopClock')).toHaveText(`${(last[0] * (shape === 'held' ? run.f : 1 / run.config.wavelength)).toFixed(2)} turns`);
      expect(Math.abs(parseFloat(await kept.innerText()) - 100 * end)).toBeLessThanOrEqual(.51);
    }
    await expect(page.locator('#blLoopSay')).toContainText('After 19.4 turns 99.7% is still there');
    // The held light was only launched with a charge, so any other middle goes back to their loop.
    await light.selectOption('held');
    await page.locator('#blLoopHeart [data-k=ring]').click();
    await expect(light).toHaveValue('3');
    await expect(page.locator('#blLoopWhy')).toContainText(`mostly turns ${left.ring[2].toFixed(2)} times in each T₀`);
    await expect(page.locator('#blLoopSpin')).toContainText(`carries ${spin[0][1].toFixed(2)} ħ`);
    await expect(page.locator('#blLoopSpin')).toContainText(`only ${Math.abs(spin[0][3]).toFixed(3)} ħ is left`);
    await expect(page.locator('#blLoopRows tr')).toHaveCount(10);
    for (const [i, [times, ...shares]] of slowed.both.entries()) {
      await page.locator('#blLoopSlow').fill(String(i));
      await expect(page.locator('#blLoopSlowOut')).toHaveText(times === 1 ? 'as fast as outside' : `${times}× slower`);
      if (shares.at(-1) >= .01) await expect(page.locator('#blLoopSlowKept')).toHaveText(`${(100 * shares.at(-1)).toFixed(0)}%`);
    }
  }
  // A link that names the charge doesn't start the film for someone who asked for less motion.
  await page.goto(lab.href + '#ball/williamson/charge');
  await expect(page.locator('#blLoopHeart [data-k=charge]')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('#blLoopPlay')).toHaveText(/Play/);
  // It plays, stops at the end, and turns when asked.
  await page.locator('#blLoopSeek').press('Home');
  await page.locator('#blLoopPlay').click();
  await expect.poll(async () => parseFloat(await page.locator('#blLoopClock').innerText())).toBeGreaterThan(.1);
  await page.locator('#blLoopPlay').click();
  const look = () => page.locator('#blLoopStage').evaluate((c: HTMLCanvasElement) => c.toDataURL()), before = await look();
  await page.locator('#blLoopStage').press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('slow light shows which light a charge can hold at every setting', async ({ page, context }) => {
  test.setTimeout(90_000);
  const { runs, dials, limits, ceiling } = JSON.parse(await readFile(new URL('slow_light.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const lights = ['round/1', 'through/1', 'through/2', 'through/3', 'through/4', 'through/5'];
  const dial = page.locator('#blSlowDial'), held = page.locator('#blSlowHeld'), say = page.locator('#blSlowSay');
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href + '#ball/slow');
    await expect(page.locator('#blSlowRows tr')).toHaveCount(6);
    await expect(page.locator('#blSlowRows tr').first()).toContainText(limits['share/1/round/1'].toFixed(2));
    for (const [rule, align] of [['share/1', '0.9'], ['barrier/0', '0.6']]) {
      await page.locator('#blSlowRule').selectOption(rule);
      await page.locator('#blSlowAlign').selectOption(align);
      for (const [i, light] of lights.entries()) {
        await page.locator(`#blSlowLight [data-k="${i}"]`).click();
        for (const at of [0, 5, 10, 15, 20]) {
          await dial.fill(String(at));
          const run = runs[`${rule}/${align}/${light}`][at];
          await expect(held).toHaveText(run ? 'Yes' : 'No');
          if (run) await expect(say).toContainText(`turns ${run[0].toFixed(run[0] < ceiling + .02 ? 4 : 2)} times in each T₀`);
          // Once the magnetic constant has risen by 1 or more, no long wave is faster than light.
          await expect(page.locator('#blSlowSpeedSay')).toContainText(dials[at] < 1 ? 'faster than light does far away' : 'No long wave beats light speed');
        }
      }
    }
  }
  const look = () => page.locator('#blSlowStage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await dial.fill('0');
  const still = await look();
  await page.locator('#blSlowPlay').click();
  await expect.poll(look).not.toBe(still);
  await page.locator('#blSlowPlay').click();
  const before = await look();
  await page.locator('#blSlowStage').press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('light on a film is sorted by how many crests go round', async () => {
  const code = await readFile(new URL('../slow_runs.js', lab), 'utf8');
  const start = code.indexOf('  function sortCrests('), end = code.indexOf('  const BARS=');
  const sortCrests = new Function(`${code.slice(start, end)};return sortCrests`)() as (parts: Float32Array[], side: number, frame: number, x0: number) => number[];
  // In-and-out light with these crests and strengths, on a sheet whose charge sits x0 cells in. Negative crests go backwards.
  const side = 27, film = (x0: number, waves: [number, number][]) => {
    const parts = [0, 1, 2, 3].map(() => new Float32Array(2 * side * side));
    for (let p = 0; p < side; p++) for (let q = 0; q < side; q++) {
      const x = p - x0, y = q - 13, a = side * side + p * side + q, f = Math.atan2(y, x), R = Math.hypot(x, y);
      for (const [k, size] of waves) for (const [i, turn] of [[0, 0], [2, Math.PI / 2]]) {
        const v = size * R * Math.exp(-R * R / 60) * Math.cos(k * f - turn);
        parts[i][a] += v * Math.cos(f);
        parts[i + 1][a] += v * Math.sin(f);
      }
    }
    return parts;
  };
  const near = (got: number[], want: Record<number, number>) => got.forEach((v, i) => expect(Math.abs(v - (want[i] ?? 0)), `part ${i} is ${v}`).toBeLessThan(.02));
  for (const x0 of [13, 12.6]) {
    near(sortCrests(film(x0, [[4, 1]]), side, 1, x0), { 5: 1 });
    near(sortCrests(film(x0, [[-4, 1]]), side, 1, x0), { 0: 1 });
    near(sortCrests(film(x0, [[4, 2], [2, 1]]), side, 1, x0), { 5: .8, 3: .2 });
    near(sortCrests(film(x0, [[4, 1], [-3, 1]]), side, 1, x0), { 5: .5, 0: .5 });
  }
});

test('slowed light can be watched in 3D, round a still charge and a moving one', async ({ page, context }) => {
  const expect = patient;
  test.setTimeout(180_000);
  const { runs, films } = JSON.parse(await readFile(new URL('slow_pairs.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const left = page.locator('#blLastLeft'), say = page.locator('#blLastSay'), seek = page.locator('#blLastSeek'), stage = page.locator('#blLastStage');
  const look = () => stage.evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const percent = (v: number) => `${(100 * v).toFixed(0)}%`;
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href + '#ball/slow/lasts');
    await expect(page.locator('#blSlowShape')).toBeHidden();
    // Round a still charge, on the finest grid that light of each strength was run on
    for (const [i, key] of ['last/1/0.02/128', 'last/1/0.03/160', 'last/1/0.05/160'].entries()) {
      await page.locator('#blLastSize').fill(String(i));
      await expect(page.locator('#blLastHonest')).toContainText(`on a grid of ${runs[key].config.n}³`);
      await expect(left).toHaveText('100%');
      const end = films[key].t.at(-1);
      await seek.fill(String(end));
      const row = runs[key].rows.findLast((r: number[]) => r[0] <= end + 1e-9);
      expect(Math.abs(parseFloat(await left.innerText()) - 100 * row[1])).toBeLessThan(3);
      await expect(say).toContainText(runs[key].tenth_gone === null ? 'It stays.' : `gone by ${runs[key].tenth_gone.toFixed(0)} T₀`);
    }
    await page.locator('#blLastWay [data-k="moving"]').click();
    for (const slows of [true, false]) {
      await page.locator('#blLastSlow').setChecked(slows);
      for (const [i, jump] of ['0.001', '0.002', '0.004', '0.006', '0.01', '0.02', '0.03'].entries()) {
        const run = runs[`gentle/${slows ? 1 : 0}/${jump}`], kept = run.rows.at(-1)[3];
        await page.locator('#blLastSpeed').fill(String(i));
        await expect(page.locator('#blLastSpeedOut')).toHaveText(`${[1, 2, 4, 6, 10, 20, 30][i]}% of light speed`);
        await expect(say).toContainText(run.failed !== null ? `After ${run.failed.toFixed(1)} T₀ the charge has reached` : kept < .01 ? 'almost none of the light is near it' : kept < .5 ? `only ${percent(kept)} of the light is near it` : `${percent(kept)} of the light is near it`);
        await expect(page.locator('#blLastPlay')).toBeEnabled();
        await expect(page.locator('#blLastNoFilm')).toBeHidden();
      }
    }
    const hefts = ['0.001', '0.002', '0.004', '0.006', '0.01'].filter(d => runs[`gentle/1/${d}`].heft && runs[`gentle/0/${d}`].heft);
    await expect(page.locator('#blLastHeftRows tr')).toHaveCount(hefts.length);
    await expect(page.locator('#blLastHeftRows tr').first()).toHaveText(`1%${runs['gentle/1/0.001'].heft[0].toFixed(1)}${runs['gentle/0/0.001'].heft[0].toFixed(1)}−${Math.abs(runs['gentle/1/0.001'].heft[1]).toFixed(0)}+${runs['gentle/0/0.001'].heft[1].toFixed(0)}`);
    await expect(page.locator('#blLastHeft')).toContainText('as if its mass were negative');
    await expect(page.locator('#blLastCrests tr')).toHaveCount(6);
    await expect(page.locator('#blLastLoop')).toContainText(percent(runs['loop/1'].rows.at(-1)[1]));
  }
  // The film plays, and can be looked at from another side
  await page.locator('#blLastSlow').setChecked(true);
  await page.locator('#blLastSpeed').fill('1');
  await expect(page.locator('#blLastCrestBars')).toHaveAttribute('aria-label', 'Crests going round: 4 100%');
  const still = await look();
  await page.locator('#blLastPlay').click();
  await expect.poll(async () => parseFloat(await page.locator('#blLastClock').innerText())).toBeGreaterThan(1);
  await page.locator('#blLastPlay').click();
  const before = await look();
  expect(before).not.toBe(still);
  await stage.press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await page.locator('#blSlowPart [data-k="shape"]').click();
  await expect(page.locator('#blSlowHeld')).toBeVisible();
  await page.locator('#blSlowPart [data-k="runs"]').click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('a charge with no mass can be pushed, and carries on by itself', async ({ page, context }) => {
  const expect = patient;
  test.setTimeout(300_000);
  const read = async (name: string) => JSON.parse(await readFile(new URL(name, lab), 'utf8')), round = await read('push3d.json'), flat = await read('inertia.json');
  const worlds = [
    { name: 'round', data: round, hardest: round.runs[round.pushes.at(-1)[1]], rest: 'A ball of charge at rest', same: 'aim/1.31' },
    { name: 'flat', data: flat, hardest: flat.runs[`force/${flat.forces.at(-1)}`], rest: 'A charge at rest', same: 'force/0.032' },
  ];
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blPushSay'), play = page.locator('#blPushPlay'), stage = page.locator('#blPushStage');
  const time = async () => parseFloat(await page.locator('#blPushClock').innerText()), speed = async () => parseFloat(await page.locator('#blPushSpeed').innerText());
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href + '#ball/push');
    for (const { name, data, hardest, rest, same } of worlds) {
      // It opens in 3D. The flat world is a press away.
      if (name === 'round') await expect(page.locator('#blPushWorld [data-k=round]')).toHaveAttribute('aria-pressed', 'true');
      else await page.locator('#blPushWorld [data-k=flat]').click();
      await expect(page.locator('#blPushRows tr')).toHaveCount(data.checks.length);
      await expect(page.locator('#blPushFastSay')).toContainText(`only gets it to ${hardest.speed.toFixed(2)} c`);
      await expect(page.locator('#blPushFastSay')).toContainText(`${Math.round(100 * (hardest.top - 1))}% past light speed`);
      await expect(say).toContainText(rest);
      // Nothing runs until it is asked to, for someone who asked for less movement.
      if (name === 'round') await expect(play).toHaveText(/Play/);
      // Slowly during the push, which is short, so that a busy machine still catches it.
      const pace = page.locator('#blPushPace');
      await pace.selectOption('0.5');
      await page.locator('#blPushHard').click();
      await expect(say).toContainText('You are');
      // Then at a set pace, so that it's read soon after the push. Flat out, it can be 70 T₀ on by then, and the edges have slowed it.
      await pace.selectOption('2');
      await expect(say).toContainText('Nobody is pushing now, and it carries on', { timeout: 60_000 });
      // Its speed ripples by up to 8% as it goes, so take the average over a few T₀. A busy machine looks at uneven times, so each look counts for as long as it stands for.
      const now = await time(), looks: [number, number][] = [[now, await speed()]];
      await expect.poll(async () => { const t = await time(); looks.push([t, await speed()]); return t; }, { timeout: 60_000, intervals: [100] }).toBeGreaterThan(now + 6);
      await play.click();
      const went = looks.slice(1).reduce((sum, [t, v], i) => sum + (t - looks[i]![0]) * (v + looks[i]![1]) / 2, 0), average = went / (looks.at(-1)![0] - looks[0]![0]);
      expect(Math.abs(average / data.runs[same].speed - 1)).toBeLessThan(.08);
    }
  }
  // A link to the flat world starts that world afresh, even when the round one is running.
  await page.locator('#blPushWorld [data-k=round]').click();
  await expect.poll(time, { timeout: 60_000 }).toBeGreaterThan(2);
  await page.evaluate(() => { location.hash = '#ball/push/flat'; });
  await expect(page.locator('#blPushWorld [data-k=flat]')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(time).toBeLessThan(1);
  // Pressing beside the charge pulls it that way until you let go.
  await page.locator('#blPushAgain').click();
  await expect(say).toContainText('A charge at rest');
  await page.locator('#blPushPace').selectOption('1');
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width * .8, box.y + box.height * .3);
  await page.mouse.down();
  await expect(say).toContainText('You are pushing');
  await expect.poll(speed, { timeout: 30_000 }).toBeGreaterThan(.1);
  await page.mouse.up();
  await expect(say).toContainText('Nobody is pushing now');
  // The arrow keys do the same.
  await stage.focus();
  await page.keyboard.down('ArrowLeft');
  await expect(say).toContainText('You are pushing');
  await page.keyboard.up('ArrowLeft');
  await expect(say).toContainText('Nobody is pushing now');
  // Rules that slow it down or stop it
  for (const [button, words] of [['#blPushStuckShow', 'waits so long between jumps'], ['#blPushLoseShow', 'Each jump settles where the energy is lowest']] as const) {
    await page.locator(button).click();
    await page.locator('#blPushPace').selectOption('50');
    await expect(say).toContainText(words, { timeout: 60_000 });
  }
  // Two charges, with nobody pushing
  await page.locator('#blPushMeetShow').click();
  await expect(page.locator('#blPushPair [data-k=unlike]')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.locator('#blPushHow')).toHaveValue('keep');
  await expect(say).toContainText('They met and cancelled', { timeout: 30_000 });
  await expect(page.locator('#blPushSpeed')).toHaveText('None left');
  await expect(page.locator('#blPushTwoSay')).toContainText(`meet after ${flat.met.toFixed(2)} T₀`);
  await page.locator('#blPushPair [data-k=alike]').click();
  await expect(say).toContainText('as far apart as this flat world has room for', { timeout: 30_000 });
  await expect(play).toHaveText(/Play/);
  // An arrow key starts them again and pulls one of them at once.
  await stage.focus();
  await page.keyboard.down('ArrowRight');
  await expect(say).toContainText('You are pulling one of them');
  await page.keyboard.up('ArrowRight');
  await expect(say).toContainText('Nobody is pushing');
  // In 3D it can also slow light, which makes it heavier, and two still charges can be weighed against each other at any distance.
  await page.locator('#blPushWorld [data-k=round]').click();
  await expect(page.locator('#blPushSlowRows tr')).toHaveCount(round.slowed.length);
  await page.locator('#blPushSlowShow').click();
  await expect(page.locator('#blPushSlow')).toBeChecked();
  await expect(say).toContainText('You are');
  for (const [far, kind, words] of [['0.8', 'unlike', 'pull together'], ['1', 'alike', 'push apart']] as const) {
    await page.locator('#blPushKind').selectOption(kind);
    await page.locator('#blPushFar').fill(far);
    const law = page.locator('#blPushLawNow');
    await expect(law).toContainText(words);
    const times = parseFloat((await law.innerText()).match(/with ([\d.]+) times/)![1]!);
    expect(Math.abs(times - round.law[kind][round.law.gaps.indexOf(+far)])).toBeLessThan(.02);
  }
  await page.locator('#blPushKind').selectOption('unlike');
  await page.locator('#blPushFar').fill('0.8');
  await page.locator('#blPushLawGo').click();
  await expect(say).toContainText('They met and cancelled', { timeout: 60_000 });
  // A strange font in a narrow window must not push the page out sideways.
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('light that turns pairs too far leaves charge, live', async ({ page, context }) => {
  const expect = patient;
  test.setTimeout(300_000);     // it runs as fast as the machine can, and a busy one is slow
  const { runs, long, shares, wipe, whole } = JSON.parse(await readFile(new URL('letting_go.json', lab), 'utf8'));
  const freed = JSON.parse(await readFile(new URL('whole_pairs.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const left = page.locator('#blMakeLeft'), say = page.locator('#blMakeSay'), play = page.locator('#blMakePlay');
  const time = async () => parseFloat(await page.locator('#blMakeClock').innerText()), share = async () => parseFloat(await left.innerText());
  const past = (t: number) => expect.poll(time, { timeout: 90_000 }).toBeGreaterThan(t);
  for (const edition of [lab, new URL('trapped_light.html', lab)]) {
    await page.goto(edition.href + '#ball/make');
    await expect(page.locator('#blMakeLongRows tr')).toHaveCount(long.length);
    await expect(page.locator('#blMakeRows tr')).toHaveCount(6);
    await expect(page.locator('#blMakeStrongSay')).toContainText(`left ${(100 * runs['strength/0.9'][0]).toFixed(0)}% of each kind`);
    // Nothing runs until it is asked to, for someone who asked for less movement.
    await expect(play).toHaveText(/Play/);
    await expect(left).toHaveText('0%');
    await page.locator('#blMakePace').selectOption('50');
    await play.click();
    await past(2.5);
    expect(Math.abs(await share() - 100 * runs.base[0])).toBeLessThan(1.6);
    await expect(say).toContainText('the charge has stayed');
  }
  // A second ring adds to what is there. Starting again clears it.
  await page.locator('#blMakeSame').click();
  await expect(say).toContainText('two rings');
  await page.locator('#blMakeAgain').click();
  await expect(say).not.toContainText('two rings');
  // Weak light, a field that goes round in circles, and pairs that never let go
  await page.locator('#blMakeSize').fill(String(shares.indexOf(.3)));
  await past(2.5);
  await expect(left).toHaveText('0%');
  await expect(say).toContainText('No pair was turned past the limit');
  await page.locator('#blMakeSize').fill(String(shares.length - 1));
  await page.locator('#blMakeShape [data-k="0"]').click();
  await past(2.5);
  await expect(say).toContainText('No ends are left over');
  expect(await share()).toBeLessThan(.5);
  await page.locator('#blMakeShape [data-k="1"]').click();
  await page.locator('#blMakeLimit').selectOption('');
  await expect(say).toContainText('past full alignment', { timeout: 90_000 });
  await expect(play).toHaveText(/Play/);
  await page.locator('#blMakeLimit').selectOption('0.8');
  await past(.5);
  // The circle on the charts follows the settings.
  const chart = (id: string) => page.locator(id).evaluate((c: HTMLCanvasElement) => c.toDataURL()), before = await chart('#blMakeWay');
  await page.locator('#blMakeTurn').fill('6');
  await expect(page.locator('#blMakeTurnOut')).toHaveText('¾ turn');
  await expect.poll(() => chart('#blMakeWay')).not.toBe(before);
  // It goes when there is a charge to start with, since those runs had none.
  const marked = await chart('#blMakeWay');
  await page.locator('#blMakeNear').selectOption('0.4');
  await expect.poll(() => chart('#blMakeWay')).not.toBe(marked);
  // Light sent past a charge breaks it up. The buttons bring back the careful runs' settings.
  await page.locator('#blMakeHitShow').click();
  await expect(page.locator('#blMakeNear')).toHaveValue('0.4');
  await expect(page.locator('#blMakeTurn')).toHaveValue('2');
  await expect(left).toBeHidden();
  await past(3);
  expect(Math.abs(parseFloat(await page.locator('#blMakeKept').innerText()) - 100 * runs.hit[4])).toBeLessThan(2.1);
  await expect(say).toContainText('out of its place');
  await expect(page.locator('#blMakeHitSay')).toContainText(`${(100 * (1 - runs.hit[4])).toFixed(0)}% of the charge out of its place`);
  // Charge made by light can be wiped away by weaker rings.
  await page.locator('#blMakeWipeShow').click();
  await expect(left).toBeVisible();
  await expect(say).toContainText('Wiping. 0 of 8 rings sent');
  await expect(say).toContainText(/Wiping\. [2-7] of 8 rings sent/, { timeout: 90_000 });
  await expect(page.locator('#blMakeWipeSay')).toContainText(`from ${(100 * wipe[0]).toFixed(0)}% down to ${(100 * wipe.at(-1)).toFixed(0)}%`);
  // A charge that stays whole is drawn in to the middle of the light instead.
  const far = page.locator('#blMakeFar');
  await expect(far).toBeHidden();
  await page.locator('#blMakeWholeShow').click();
  await expect(far).toHaveText('0.60 λ₀');
  await expect(page.locator('#blMakeWhole')).toHaveValue('1');
  await expect(page.locator('#blMakeWipe')).toBeDisabled();
  await expect(page.locator('#blMakeChart')).toHaveAttribute('aria-label', /How far the charge is from the middle/);
  await expect(say).toContainText('moves all of it', { timeout: 90_000 });
  await expect(say).toContainText('all in one piece', { timeout: 90_000 });
  await past(7);
  await play.click();
  // Rings go in every 4 T₀. Wherever it stopped, the charge is between where the careful run left it after this ring and after the one before.
  const [at, off] = await page.evaluate(() => ['#blMakeClock', '#blMakeFar'].map(q => parseFloat((document.querySelector(q) as HTMLElement).innerText)));
  const after = [[0, .6], ...whole.after.base].map(p => Math.hypot(...(p as [number, number]))), ring = Math.min(Math.floor(at! / 4), 5);
  expect(off).toBeLessThan(after[ring]! + .03);
  expect(off).toBeGreaterThan(after[ring + 1]! - .03);
  await expect(page.locator('#blMakeWholeSay')).toContainText(`after ten ${Math.hypot(...(whole.after.base[9] as [number, number])).toFixed(2)} λ₀`);
  // It needs a limit well above what the charge lines up by itself.
  const limits = () => page.locator('#blMakeLimit option:not([disabled])').evaluateAll(o => o.map(q => (q as HTMLOptionElement).value));
  expect(await limits()).toEqual(['0.8', '0.7', '0.6', '']);
  await page.locator('#blMakeLimit').selectOption('0.6');
  await page.locator('#blMakeNear').selectOption('0.6');
  await expect(page.locator('#blMakeLimit')).toHaveValue('0.8');
  expect(await limits()).toEqual(['0.8', '']);
  await page.locator('#blMakeNear').selectOption('0.4');
  await page.locator('#blMakeWhole').selectOption('');
  await expect(far).toBeHidden();
  await expect(page.locator('#blMakeKept')).toBeVisible();
  // Light can free whole charges in pairs, and bring them back together.
  const count = page.locator('#blMakeCount'), pick = page.locator('#blMakeLinesPick'), lines = await chart('#blMakeLines');
  await expect(count).toBeHidden();
  await expect(page.locator('#blMakeFreeRows tr')).toHaveCount(freed.checks.length);
  await expect(page.locator('#blMakeStairsSay')).toContainText('At 65% one pair comes free');
  await pick.selectOption('round');
  expect(await chart('#blMakeLines')).not.toBe(lines);
  await expect(page.locator('#blMakeLinesSay')).toContainText(`They meet at ${freed.events.round[1][0].toFixed(1)} T₀`);
  // They are there for only 4 T₀, which a busy machine can miss between two looks. So take it slowly, and stop it to look.
  await page.locator('#blMakePace').selectOption('0.25');
  await page.locator('#blMakeMeetShow').click();
  await expect(count).toHaveText('None');
  await expect(page.locator('#blMakeNear')).toHaveValue('0');
  await expect(page.locator('#blMakeWhole')).toHaveValue('1');
  await expect(count).toHaveText('1 of each kind', { timeout: 90_000 });
  await past(2.5);
  await play.click();
  await expect(say).toContainText('one whole charge of each kind');
  await play.click();
  await page.locator('#blMakePace').selectOption('50');
  await expect(count).toHaveText('None', { timeout: 90_000 });
  await past(6.5);
  await expect(say).toContainText('They met and cancelled');
  await page.locator('#blMakeSize').fill(String(shares.indexOf(.6)));
  await expect(say).toContainText(/Ends for 7\d% of a whole charge gathered/, { timeout: 90_000 });
  await expect(count).toHaveText('None');
  // With a small charge there from the start, a strong ring frees two more.
  await page.locator('#blMakeSize').fill(String(shares.length - 1));
  await page.locator('#blMakeNear').selectOption('0.2');
  await expect(far).toHaveText('0.60 λ₀');
  await expect(count).toHaveText('2 negative, 1 positive', { timeout: 90_000 });
  await expect(far).toBeHidden();
  await past(3);
  await expect(say).toContainText('The one that was here first is still there');
  await play.click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('electrons fall into a nucleus without random light, and hover in a cloud with it', async ({ page, context }) => {
  test.setTimeout(180_000);
  const data = JSON.parse(await readFile(new URL('atom.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blAtomSay'), mean = page.locator('#blAtomMean'), play = page.locator('#blAtomPlay'), pace = page.locator('#blAtomPace'), stage = page.locator('#blAtomStage');
  const time = async () => parseFloat(await page.locator('#blAtomClock').innerText()), past = (t: number) => expect.poll(time, { timeout: 90_000 }).toBeGreaterThan(t);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/atom');
  await expect(page.locator('#blTitle')).toHaveText('Why doesn’t the electron fall in?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blAtomRows tr')).toHaveCount(Object.keys(data.runs).length);
  await expect(page.locator('#blAtomQuantum')).toContainText(data.runs['light/0.00005'].light.toFixed(3));
  // With no random light they fall in.
  await page.locator('#blAtomFallShow').click();
  await expect(page.locator('#blAtomLightOut')).toHaveText('none');
  await expect(say).toContainText('We push each one sideways');
  await expect(say).toContainText('They are going round', { timeout: 30_000 });
  await pace.selectOption('1000');
  await expect(say).toContainText('They have fallen in. Going round made light', { timeout: 60_000 });
  expect(parseFloat(await mean.innerText())).toBeLessThan(.03);
  // In weak light they hover, and the cloud is as big as in the careful runs.
  await page.locator('#blAtomSomeShow').click();
  await pace.selectOption('1000');
  await expect(say).toContainText('They don’t settle, and they haven’t fallen in', { timeout: 90_000 });
  await past(50);
  expect(Math.abs(parseFloat(await mean.innerText()) / data.runs['light/0.00005'].mean - 1)).toBeLessThan(.12);
  // Turning the light up starts the count again once the clouds have followed. How often they jump can be changed as it goes too.
  await page.locator('#blAtomLight').fill('4');
  await expect(say).toContainText('We wait 20 T₀ before we start the average');
  const before = await time();
  await page.locator('#blAtomWait').selectOption('0.005');
  await past(before + 1);
  // In strong light they get away, unless it is the same all over the atom.
  await page.locator('#blAtomMuchShow').click();
  await pace.selectOption('1000');
  await expect(say).toContainText('got away so far', { timeout: 120_000 });
  await page.locator('#blAtomEvenShow').click();
  await expect(page.locator('#blAtomKind')).toHaveValue('even');
  await pace.selectOption('1000');
  await expect(say).toContainText('They don’t settle, and they haven’t fallen in', { timeout: 90_000 });
  // One atom by itself. A click starts it from there, and a drag only turns the view.
  await play.click();
  await pace.selectOption('2');
  await page.locator('#blAtomMany').selectOption('1');
  await page.locator('#blAtomLight').fill('0');
  await expect(play).toHaveText(/Play/);
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 20, { steps: 4 });
  await page.mouse.up();
  await expect(play).toHaveText(/Play/);
  await stage.click({ position: { x: box.width * .75, y: box.height / 2 } });
  await expect(play).toHaveText(/Pause/);
  await expect(say).toContainText('they swing to and fro');
  await play.click();
  // The keyboard does the same.
  const look = () => stage.evaluate((c: HTMLCanvasElement) => c.toDataURL()), before2 = await look();
  await stage.focus();
  await page.keyboard.press('ArrowRight');
  expect(await look()).not.toBe(before2);
  await expect(play).toHaveText(/Play/);
  await page.keyboard.press('6');
  await expect(play).toHaveText(/Pause/);
  await expect.poll(async () => parseFloat(await mean.innerText())).toBeGreaterThan(.5);
  await play.click();
  await expect(page.locator('#blAtomFreeSay')).toContainText(`${data.free.pull[0][1].at(-1)[1].toFixed(0)} λ₀ however often it jumps`);
  expect(errors).toEqual([]);
});

test('two atoms pull on each other in the same random light, and push in light of their own', async ({ page, context }) => {
  test.setTimeout(240_000);
  const { runs } = JSON.parse(await readFile(new URL('two_atoms.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blTwoSay'), meter = page.locator('#blTwoMeter'), of = page.locator('#blTwoMeterOf'), play = page.locator('#blTwoPlay'), pace = page.locator('#blTwoPace'), stage = page.locator('#blTwoStage'), slow = { timeout: 90_000 };
  const time = async () => parseFloat(await page.locator('#blTwoClock').innerText()), past = (t: number) => expect.poll(time, slow).toBeGreaterThan(t);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/two');
  await expect(page.locator('#blTitle')).toHaveText('Do two atoms pull on each other?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blTwoRows tr')).toHaveCount(Object.keys(runs).length);
  await expect(page.locator('#blTwoQuantum')).toContainText(`Quantum mechanics says ${runs['gap/0.8'].says.toFixed(2)}`);
  // In the same light they pull, as hard as in the careful runs.
  await page.locator('#blTwoSameShow').click();
  await pace.selectOption('1000');
  await expect(say).toContainText('They pull on each other, though neither has any charge left over', slow);
  await past(400);
  await play.click();
  const [pull, off] = (await meter.innerText()).split('±').map(parseFloat) as [number, number];
  expect(Math.abs(pull - runs['gap/0.8'].jumps)).toBeLessThan(4 * off + .01);
  // Dragging turns the view, and does not start it.
  const look = () => stage.evaluate((c: HTMLCanvasElement) => c.toDataURL()), before = await look();
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 90, box.y + box.height / 2 + 30, { steps: 4 });
  await page.mouse.up();
  expect(await look()).not.toBe(before);
  await expect(play).toHaveText(/Play/);
  const dragged = await look();
  await stage.focus();
  await page.keyboard.press('ArrowLeft');
  expect(await look()).not.toBe(dragged);
  // Far apart the pull is too weak to make out.
  await page.locator('#blTwoApart').fill('2');
  await play.click();
  await expect(say).toContainText('The pull is lost among the jolts at this distance', slow);
  // In light of their own they push, unless they are close and held loosely.
  await page.locator('#blTwoOwnShow').click();
  await expect(of).toHaveText('How hard they push each other away');
  await pace.selectOption('1000');
  await expect(say).toContainText('They push each other away', slow);
  await page.locator('#blTwoHold').selectOption('0.4');
  await expect(say).toContainText('They pull, even with light of their own', slow);
  await expect(of).toHaveText('How hard they pull on each other');
  // A rod that is let go turns until it points at the other atom.
  await page.locator('#blTwoRodShow').click();
  await expect(of).toHaveText('The second rod points');
  await pace.selectOption('1000');
  await expect(say).toContainText('swung round until it points at the first atom', slow);
  await page.locator('#blTwoFree').uncheck();
  await page.locator('#blTwoTurn').fill('45');
  await expect(of).toHaveText('Twist on the second rod');
  await expect(say).toContainText('is twisted towards the line between the atoms', slow);
  // With no random light nothing happens.
  await page.locator('#blTwoNoneShow').click();
  await expect(say).toContainText('Nothing moves');
  await past(1);
  await expect(meter).toHaveText('0');
  await play.click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('films of a moving charge show each recorded run, and the reasons agree with the solver', async ({ page, context }) => {
  const read = async (name: string) => JSON.parse(await readFile(new URL(name, lab), 'utf8'));
  const { films } = await read('move_films.json');
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/pairs');
  await page.locator('#blToMove').click();
  await expect(page.locator('#blTitle')).toHaveText('Nothing slides. The pattern forms again further on');
  const kept = page.locator('#blMoveKept'), seek = page.locator('#blMoveSeek'), verdict = page.locator('#blMoveVerdict');
  const way = (name: string) => page.locator('#blMoveWay').getByText(name, { exact: true }).click();
  const shown = () => page.locator('#blMoveStage').evaluate((canvas: HTMLCanvasElement) => {
    const { data } = canvas.getContext('2d')!.getImageData(0, 0, canvas.width, canvas.height);
    let lit = 0, sum = 0;
    for (let i = 0; i < data.length; i += 4) if (data[i] > 120) { lit++; sum += (i / 4) % canvas.width; }
    return { lit, across: sum / lit / canvas.width };
  });
  const ends = async (name: string) => {
    const last = films[name].light.at(-1);
    await seek.press('End');
    await expect(kept).toHaveText(last[1] > 1.08 ? 'can’t tell' : (100 * last[1]).toFixed(0) + '%');
    await expect(page.locator('#blMoveClock')).toHaveText(last[0].toFixed(1) + ' T₀');
    await expect.poll(async () => (await shown()).lit).toBeGreaterThan(500);
  };
  for (const [i, speed] of [.5, 1, 2, 3, 4, 6].entries()) {
    await page.locator('#blMoveSpeed').fill(String(i));
    await expect(page.locator('#blMoveSpeedOut')).toHaveText(speed + '% of light speed');
    await ends('tiny/' + speed);
  }
  await expect(verdict).toContainText('Too fast. Above 3.6% of light speed');
  await way('Longer steps');
  for (const [step, pace] of [['0.05', '1'], ['0.1', '1'], ['0.2', '1'], ['0.1', '2'], ['0.05', '2']]) {
    await page.locator('#blMovePace').selectOption('1');
    await page.locator('#blMoveStep').selectOption(step);
    await page.locator('#blMovePace').selectOption(pace);
    await ends(`long/${step}/${pace}`);
  }
  await expect(verdict).toContainText(`After ${films['long/0.05/2'].failed.toFixed(0)} T₀ some pairs are pushed past full alignment`);
  await page.locator('#blMoveStep').selectOption('0.2');
  await expect(page.locator('#blMovePace')).toHaveValue('1');
  await way('One jump');
  await ends('jump/old');
  await expect(verdict).toContainText('arrives without its light');
  await page.locator('#blMoveLight').selectOption('follow');
  await seek.press('Home');
  const before = await shown();
  await ends('jump/follow');
  await expect(verdict).toContainText((100 * films['jump/follow'].light.at(-1)[1]).toFixed(0) + '% is there at the end');
  expect((await shown()).across).toBeGreaterThan(before.across + .1);        // the light has gone to the right with the charge
  await page.locator('#blMoveLight').selectOption('new');
  for (const [i, late] of [0, .0625, .125, .25, .5, .75].entries()) {
    await page.locator('#blMoveLate').fill(String(i));
    await ends('jump/' + late);
  }
  await page.locator('#blMoveLate').fill('0');
  // This charge goes over in a single step at 1 T₀, so just before that it is all still in the old place.
  await seek.fill('0.9');
  await expect(page.locator('#blMoveGone')).toHaveText('0.00 λ₀');
  await seek.fill('1');
  await expect(page.locator('#blMoveGone')).toHaveText('1.00 λ₀');
  await way('Four jumps');
  await ends('four/follow');
  await expect(page.locator('#blMoveGone')).toHaveText('4.00 λ₀');
  await page.locator('#blMoveOrder').selectOption('random');
  await ends('four/random');
  await way('Tiny steps');
  await seek.press('Home');
  await page.locator('#blMovePlay').click();
  await expect.poll(async () => parseFloat(await page.locator('#blMoveClock').innerText())).toBeGreaterThan(2);
  await page.locator('#blMovePlay').click();
  await page.locator('#blMoveSide').click();
  await expect(page.locator('#blMoveSide')).toHaveText('At an angle');

  // The speed limit is where the light's line first meets the curve of waves in open space.
  const { trade } = await read('handover.json');
  for (const [law, align, limit] of trade) {
    await page.locator('#blLimitLaw').selectOption(law);
    await page.locator('#blLimitAlign').selectOption(String(align));
    await page.locator('#blLimitSpeed').fill(String(Math.ceil(1000 * limit + 1) / 10));
    await expect(page.locator('#blLimitNote')).toContainText(`Above the limit of ${(100 * limit).toFixed(1)}%`);
    await page.locator('#blLimitSpeed').fill(String(Math.max(0, Math.floor(1000 * limit - 1) / 10)));
    await expect(page.locator('#blLimitNote')).toContainText('no way out');
  }
  // The most ringing that builds_up() in gradual.py expects, in units of the light's energy.
  for (const [time, most] of [[2.3, 'under 0.01'], [2.46, 'at most 15'], [2.5, 'at most 7.9'], [2.87, 'at most 28'], [2.9, 'at most 0.5']]) {
    await page.locator('#blBeatTime').fill(String(time));
    await expect(page.locator('#blBeatNote')).toContainText(`${most}× the light’s energy`);
  }
  await page.locator('#blBeatRandom').check();
  await expect(page.locator('#blBeatNote')).toContainText('no swing is fed for long');
  await page.locator('#blStepLate').fill('0.5');
  await expect(page.locator('#blStepNote')).toContainText('4.0× the energy');
  await page.locator('#blStepLate').fill('0');
  await expect(page.locator('#blStepNote')).toContainText('Nothing is left behind');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });   // some systems' fonts are wider
  for (const name of ['Tiny steps', 'Longer steps', 'One jump', 'Four jumps']) {
    await way(name);
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
  expect(errors).toEqual([]);
});

test('mixed pairs worked out in the page agree with the recorded results', async ({ page, context }) => {
  const mixed = JSON.parse(await readFile(new URL('mixed_pairs.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/pairs');
  const say = (left: number) => left < .01 ? 'under 1%' : (100 * left).toFixed(0) + '%';
  const spread = page.locator('#blMixSpread'), left = page.locator('#blMixLeft');
  await expect(page.locator('#blMixRows tr')).toHaveCount(mixed.lasting.length / 2);
  await expect(page.locator('#blMixBrief tr')).toHaveCount(mixed.brief.length);
  await expect(page.locator('#blMixKeep')).toBeDisabled();
  for (const law of ['share', 'barrier']) {
    await page.locator('#blMixLaw').selectOption(law);
    for (const [, width, , , , strength] of mixed.lasting.filter((row: [string]) => row[0] === law)) {
      await spread.fill(String(Math.round(100 * width)));
      await expect(left).toHaveText(say(strength));
    }
  }
  // Pairs that come and go: the light fades at the rate worked out in mixed_pairs.py, with nothing else going on.
  await spread.fill('10');
  await page.locator('#blMixLife').selectOption('0.5');
  await expect(page.locator('#blMixKeep')).toBeEnabled();
  const row = mixed.brief.find((r: number[]) => r[0] === .1 && r[1] === .5);
  const lost = { share: { spin: row[2], energy: row[4] }, barrier: { spin: .016471, energy: .019576 } };   // share of its energy, each turn
  for (const law of ['share', 'barrier'] as const) {
    await page.locator('#blMixLaw').selectOption(law);
    for (const keep of ['spin', 'energy'] as const) {
      await page.locator('#blMixKeep').selectOption(keep);
      // The page gives the strongest light in the last 10 T0 of 100, so what is left after 90.
      const expected = 100 * (1 - lost[law][keep]) ** (90 * mixed.laws[law][0] / 2);
      await expect.poll(async () => Math.abs(parseFloat(await left.innerText()) - expected)).toBeLessThan(1);
    }
  }
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('pairs round a bare charge lose a shared direction, with the default forces and the strongest', async ({ page, context }) => {
  const ways = JSON.parse(await readFile(new URL('one_way.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/turn');
  await expect(page.locator('#blTitle')).toHaveText('Do the pairs all turn one way?');
  await expect(page.locator('#blTurnRows tr')).toHaveCount(ways.dragged.length);
  await expect(page.locator('#blTurnRows tr').first().locator('td').nth(1)).toHaveText((100 * ways.dragged[0][1][0]).toFixed(1) + '%');
  await expect(page.locator('#blTurnJoin tr')).toHaveCount(ways.joined.length);
  await expect(page.locator('#blTurnSizes tr')).toHaveCount(ways.sizes.length);
  const count = page.locator('#blTurnCount'), turning = async () => (await count.innerText()).split('·').map(Number);
  const [right, left] = await turning();
  // Of 60 pairs, a few may have formed this instant and not be turning yet.
  expect(right + left).toBeLessThanOrEqual(60);
  expect(Math.min(right, left)).toBeGreaterThan(5);
  await expect(page.locator('#blTurnPlay')).toHaveText(/Play/);
  // All of them start clockwise. Pairs that come and go soon stop agreeing.
  await page.locator('#blTurnStart').click();
  await expect(page.locator('#blTurnPlay')).toHaveText(/Pause/);
  await expect.poll(async () => (await turning())[1], { timeout: 15000 }).toBeGreaterThan(14);
  await page.locator('#blTurnPlay').click();
  await page.locator('#blTurnPush').fill('5');
  await page.locator('#blTurnDrag').fill('10');
  await expect(page.locator('#blTurnPushOut')).toHaveText('5.0');
  await page.locator('#blTurnStart').click();
  await expect.poll(async () => (await turning())[1], { timeout: 15000 }).toBeGreaterThan(14);
  await page.locator('#blTurnPlay').click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });   // some systems' fonts are wider
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('light goes slower in glass, bends, and comes back from a mirror', async ({ page, context }) => {
  test.setTimeout(300_000);
  const { runs, live } = JSON.parse(await readFile(new URL('glass.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blGlassSay'), meter = page.locator('#blGlassMeter'), of = page.locator('#blGlassMeterOf'), sum = page.locator('#blGlassSum'), play = page.locator('#blGlassPlay'), pace = page.locator('#blGlassPace'), stage = page.locator('#blGlassStage'), slow = { timeout: 120_000 };
  const read = async () => parseFloat(await meter.innerText());
  const look = (id = 'blGlassStage') => page.evaluate(id => (document.getElementById(id) as HTMLCanvasElement).toDataURL(), id);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/glass');
  await expect(page.locator('#blTitle')).toHaveText('Why does light go slower in glass?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blGlassRows tr')).toHaveCount(Object.keys(runs).filter(k => !/^(rows|fine)/.test(k)).length - 1);
  // In a block it goes as much slower as the sum says.
  await page.locator('#blGlassBlockShow').click();
  await pace.selectOption('1000');
  await expect(meter).toContainText('× slower', slow);
  const want = live.slower[live.holds.indexOf(26)][live.colours.indexOf(1)];
  await expect(sum).toContainText(`Our sum says ${want.toFixed(2)}, as in window glass`);
  await expect.poll(async () => Math.abs(await read() / want - 1), slow).toBeLessThan(.015);
  await play.click();
  // Dragging and the arrow keys turn the view, and do not start it. The menu changes what is shown.
  let before = await look();
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 20, { steps: 4 });
  await page.mouse.up();
  expect(await look()).not.toBe(before);
  before = await look();
  await stage.focus();
  await page.keyboard.press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await page.locator('#blGlassSee').selectOption('give');
  await expect(say).toContainText('only what the electrons give off');
  before = await look();
  await page.locator('#blGlassAtoms').uncheck();
  expect(await look()).not.toBe(before);
  await expect(play).toHaveText(/Play/);
  // A prism bends it about as far as Snell's law says.
  await page.locator('#blGlassPrismShow').click();
  await pace.selectOption('1000');
  await expect(of).toHaveText('The light is bent by');
  await expect(meter).toContainText('°', slow);
  const snell = parseFloat((await sum.innerText()).match(/(\d+)°/)![1]!);
  await expect.poll(async () => Math.abs(await read() - snell), slow).toBeLessThanOrEqual(2);
  // A lens brings it together.
  await page.locator('#blGlassLensShow').click();
  await pace.selectOption('1000');
  await expect(meter).toContainText('× stronger', slow);
  await expect.poll(read, slow).toBeGreaterThan(2.5);
  // With the springs cut nothing gets through.
  await page.locator('#blGlassCutShow').click();
  await pace.selectOption('1000');
  await expect(page.locator('#blGlassHold')).toBeDisabled();
  await expect(say).toContainText('The light bounces off', slow);
  await expect(meter).toContainText('%', slow);
  await expect.poll(read, slow).toBeLessThanOrEqual(2);
  // One atom, and flashes.
  await page.locator('#blGlassOneShow').click();
  await expect(meter).toHaveText('1');
  await page.locator('#blGlassSee').selectOption('strong');
  await page.locator('#blGlassFlash').check();
  await expect(page.locator('#blGlassSee')).toHaveValue('now');
  await expect(page.locator('#blGlassSee option[value=strong]')).toBeDisabled();
  await expect(of).toHaveText('One flash at a time');
  await play.click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('slow light makes trapped light fall, bends free light, and turns a path on', async ({ page, context }) => {
  test.setTimeout(300_000);
  const { runs, mercury } = JSON.parse(await readFile(new URL('fall.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blFallSay'), meter = page.locator('#blFallMeter'), of = page.locator('#blFallMeterOf'), sum = page.locator('#blFallSum'), play = page.locator('#blFallPlay'), pace = page.locator('#blFallPace'), stage = page.locator('#blFallStage'), slow = { timeout: 120_000 };
  const read = async () => parseFloat(await meter.innerText());
  const look = () => page.evaluate(() => (document.getElementById('blFallStage') as HTMLCanvasElement).toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/fall');
  await expect(page.locator('#blTitle')).toHaveText('Does slow light make things fall?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blFallRows tr')).toHaveCount(Object.keys(runs).length);
  await expect(page.locator('#blFallTests tr')).toHaveCount(4);
  await expect(page.locator('#blFallTests')).toContainText(`${mercury[1].toFixed(0)}″`);
  // Sizes that shrink half as much as light slows: it falls as a stone does.
  await page.locator('#blFallDropShow').click();
  await pace.selectOption('1000');
  await expect(of).toHaveText('Next to the stone, it has fallen');
  await expect(meter).toContainText('× as far', slow);
  await expect.poll(async () => Math.abs(await read() - 1), slow).toBeLessThanOrEqual(.1);
  await expect(say).toContainText('They fall side by side', slow);
  await expect(sum).toContainText('That was when the stone got to the ball', slow);
  expect(Math.abs(await read() - 1)).toBeLessThanOrEqual(.1);
  await play.click();
  // Dragging and the arrow keys turn the view, and do not start it.
  let before = await look();
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 20, { steps: 4 });
  await page.mouse.up();
  expect(await look()).not.toBe(before);
  before = await look();
  await stage.focus();
  await page.keyboard.press('ArrowLeft');
  expect(await look()).not.toBe(before);
  before = await look();
  await page.locator('#blFallPairs').uncheck();
  expect(await look()).not.toBe(before);
  await expect(play).toHaveText(/Play/);
  // Sizes that stay the same: it falls twice as fast. Sizes that shrink as much as light slows: it stays.
  await page.locator('#blFallSameShow').click();
  await pace.selectOption('1000');
  await expect(meter).toContainText('× as far', slow);
  expect(await read()).toBeGreaterThan(1.7);
  await page.locator('#blFallShrink').selectOption('2');
  await expect(meter).toHaveText('0.0 × as far', slow);
  await expect(say).toContainText('It stays where it is');
  // Free light has to start nearer by, and the readout says so in both ways.
  await page.locator('#blFallFar').fill('5');
  await page.locator('#blFallTry').selectOption('past');
  await expect(page.locator('#blFallFarOut')).toHaveText('3.5 λ₀');
  await expect(page.locator('#blFallFar')).toHaveAttribute('aria-valuetext', '3.5 λ₀');
  // Free light goes past and bends.
  await page.locator('#blFallPastShow').click();
  await pace.selectOption('1000');
  await expect(of).toHaveText('The light has been turned by');
  await expect(page.locator('#blFallShrinkBar')).toBeHidden();
  await expect.poll(read, slow).toBeGreaterThan(15);
  expect(parseFloat((await sum.innerText()).match(/turn by (\d+)°/)![1]!)).toBe(Math.round(runs['past/0.2/3'].far));
  // Round and round: the path turns on, by more than it would for a weak pull.
  await page.locator('#blFallRoundsShow').click();
  await pace.selectOption('1000');
  await expect(of).toHaveText('At each round, the path turns on by');
  await expect(meter).toContainText('°', slow);
  expect(await read()).toBeGreaterThan(parseFloat((await sum.innerText()).match(/(\d+)°/)![1]!));
  await page.locator('#blFallThrowShow').click();
  await expect(of).toHaveText('Away from the stone’s path');
  await play.click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('two bodies in random light are pushed together only while they keep it', async ({ page, context }) => {
  test.setTimeout(300_000);
  const { runs, live, earth } = JSON.parse(await readFile(new URL('shadow.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blShadeSay'), meter = page.locator('#blShadeMeter'), of = page.locator('#blShadeMeterOf'), sum = page.locator('#blShadeSum'), play = page.locator('#blShadePlay'), pace = page.locator('#blShadePace'), stage = page.locator('#blShadeStage'), slow = { timeout: 120_000 };
  const read = async () => (await meter.innerText()).replaceAll('−', '-').split(' and ').map(parseFloat);
  const look = () => page.evaluate(() => (document.getElementById('blShadeStage') as HTMLCanvasElement).toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/shade');
  await expect(page.locator('#blTitle')).toHaveText('Could a push from all sides be gravity?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blShadeRows tr')).toHaveCount(Object.keys(runs).length);
  await expect(page.locator('#blShadeTests tr')).toHaveCount(5);
  await expect(page.locator('#blShadeTests tr').first()).toContainText(runs['keep/4'].pull[0].toFixed(2));
  await expect(page.locator('#blShadeEarthSay')).toContainText(`${(earth.suns / 1e9).toFixed(0)} thousand million Suns`);
  // Light from the left: the second one stands in the shadow of the first.
  await page.locator('#blShadeSideShow').click();
  await pace.selectOption('1000');
  await expect(of).toHaveText('Push on the first and on the second');
  await expect.poll(async () => { const [a, b] = await read(); return a! > 1.2 && b! < .6 * a!; }, slow).toBe(true);
  // From all sides, bodies that keep it are pushed together.
  await page.locator('#blShadeKeepShow').click();
  await expect(of).toHaveText('They are pushed together by');
  await expect(sum).toContainText('Our sum says ' + live.kinds.keep.at(-1)[live.apart.indexOf(4)][0].toFixed(2));
  await expect.poll(async () => (await read())[0]!, slow).toBeGreaterThan(.03);
  await expect(say).toContainText('each stands in the other’s shadow');
  await play.click();
  // Dragging and the arrow keys turn the view, and do not start it.
  let before = await look();
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 20, { steps: 4 });
  await page.mouse.up();
  expect(await look()).not.toBe(before);
  before = await look();
  await stage.focus();
  await page.keyboard.press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await expect(play).toHaveText(/Play/);
  // More gets through: the sum says a weaker push.
  await page.locator('#blShadeTakes').fill('4');
  await expect(page.locator('#blShadeTakesOut')).toHaveText('73%');
  await expect(sum).toContainText('Our sum says 0.00');
  // What gives the light back is not pushed. Mirrors have nothing to let through.
  await page.locator('#blShadeEvenShow').click();
  await expect(sum).toContainText('Our sum says 0.00');
  await expect(say).toContainText('gives back just as much', slow);
  await page.locator('#blShadeDo').selectOption('mirror');
  await expect(page.locator('#blShadeTakesBar')).toBeHidden();
  await expect(say).toContainText('Mirrors send light on', slow);
  await page.locator('#blShadeOneShow').click();
  await expect(of).toHaveText('Push on the left one, and on the right one');
  await expect(sum).toContainText('Our sum says 0.11 and 0.00');
  // Let them go: they take in heat, and move.
  await page.locator('#blShadeGoShow').click();
  await pace.selectOption('1000');
  await expect(of).toHaveText('Gap between them');
  await expect(meter).toHaveText('2.4 λ₀');
  await expect(meter).not.toHaveText('2.4 λ₀', slow);
  await expect(sum).toContainText('as much energy as each is worth itself');
  await play.click();
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('one electron-like and one proton-like pair do not feel each other, and a sea of both does not push far', async ({ page, context }) => {
  test.setTimeout(240_000);
  const { balls, ours } = JSON.parse(await readFile(new URL('kinds.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blKindsSay'), meter = page.locator('#blKindsMeter'), sum = page.locator('#blKindsSum'), play = page.locator('#blKindsPlay'), stage = page.locator('#blKindsStage'), matter = page.locator('#blKindsMatter');
  const look = () => page.evaluate(() => (document.getElementById('blKindsStage') as HTMLCanvasElement).toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/kinds');
  await expect(page.locator('#blTitle')).toHaveText('Do two kinds of pairs push further than one?');
  await expect(play).toHaveText(/Play/);
  // One of each kind: every push has its pull, and it stays so as they turn and move apart.
  await expect(meter).toHaveText('0%');
  let before = await look();
  await play.click();
  await expect.poll(look).not.toBe(before);
  await play.click();
  await expect(meter).toHaveText('0%');
  await page.locator('#blKindsFar').fill('4');
  await expect(page.locator('#blKindsFarOut')).toHaveText('4.0 lengths');
  await expect(meter).toHaveText('0%');
  const [push, pull] = (await sum.innerText()).match(/\d+\.\d+/g)!;
  expect(push).toBe(pull);
  // A weaker matter force leaves part of the electric one. So do two of a kind.
  await matter.fill('0');
  await expect(page.locator('#blKindsMatterOut')).toHaveText('0%');
  await expect(meter).not.toHaveText('0%');
  await expect(say).toContainText('two plain electric dipoles');
  await matter.fill('4');
  await page.locator('#blKindsPair').selectOption('electron');
  await expect(meter).not.toHaveText('0%');
  await expect(say).toContainText('what is left fades fast');
  // Dragging and the arrow keys turn the view, and do not start it.
  before = await look();
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 20, { steps: 4 });
  await page.mouse.up();
  expect(await look()).not.toBe(before);
  before = await look();
  await stage.focus();
  await page.keyboard.press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await expect(play).toHaveText(/Play/);
  // The sea of both, with two bodies in it
  await expect(page.locator('#blKindsLine')).toHaveAttribute('aria-label', /^How the force/);
  await page.locator('#blKindsSeaShow').click();
  await expect(page.locator('#blKindsLine')).toHaveAttribute('aria-label', /^How the energy/);
  await expect(page.locator('#blKindsPairBar')).toBeHidden();
  const weaker = (apart: number, strong: string) => (balls[strong][ours.apart.indexOf(apart)] / balls[strong][ours.apart.indexOf(2 * apart)]).toFixed(0) + ' × less';
  await expect(meter).toHaveText(weaker(6, '1.0'));
  before = await look();
  await expect.poll(look, { timeout: 30_000 }).not.toBe(before);
  await play.click();
  await page.locator('#blKindsGap').fill('8');
  await expect(meter).toHaveText(weaker(8, '1.0'));
  await matter.fill('2');
  await expect(meter).toHaveText(weaker(8, '0.5'));
  await expect(say).toContainText('it fades as fast');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('slowness handed on from pair to pair pulls to where a star is now, and orbits last', async ({ page, context }) => {
  test.setTimeout(300_000);
  const { runs, orbits } = JSON.parse(await readFile(new URL('passing.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const say = page.locator('#blPassSay'), meter = page.locator('#blPassMeter'), sum = page.locator('#blPassSum'), play = page.locator('#blPassPlay'), stage = page.locator('#blPassStage'), pace = page.locator('#blPassPace'), slow = { timeout: 120_000 };
  const look = () => page.evaluate(() => (document.getElementById('blPassStage') as HTMLCanvasElement).toDataURL());
  const read = async () => parseFloat(await meter.innerText());
  const clock = async () => parseFloat(await page.locator('#blPassClock').innerText());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/pass');
  await expect(page.locator('#blTitle')).toHaveText('Does gravity have to be faster than light?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blPassRows tr')).toHaveCount(9);
  // A star appears: the news goes at light speed, and creeps if pairs only take the average.
  await pace.selectOption('3');
  await page.locator('#blPassGrowShow').click();
  // Not too far, as some of the machines that run this are slow.
  await expect.poll(read, slow).toBeGreaterThan(10);
  await play.click();
  expect(Math.abs((await read()) - (await clock()))).toBeLessThanOrEqual(2);
  await page.locator('#blPassStop').click();
  await expect(page.locator('#blPassMeterOf')).toHaveText('The news that it is gone has got');
  await play.click();
  // Pairs that forget: what it says changes too.
  await page.locator('#blPassForget').fill('2');
  await expect(say).toContainText('forgets a little');
  await expect(sum).toContainText('About 10 light-seconds away');
  await page.locator('#blPassInkShow').click();
  await expect.poll(clock, slow).toBeGreaterThan(60);
  expect(await read()).toBeLessThan(10);
  await expect(say).toContainText('like ink in water');
  // A star on the move: the pull points at it, until it stops.
  await page.locator('#blPassMoveShow').click();
  await expect(meter).toHaveText('at the star');
  await expect(sum).toContainText('further back');
  await expect.poll(clock, slow).toBeGreaterThan(12);
  await expect(meter).toHaveText('at the star');
  await pace.selectOption('0.35');
  await page.locator('#blPassStop').click();
  await expect(page.locator('#blPassSpeedOut')).toHaveText('0% of light speed');
  await expect(meter).toContainText('ahead of it', slow);
  await expect(say).toContainText('The star has stopped');
  await pace.selectOption('3');
  await expect(meter).toHaveText('at the star', slow);
  await play.click();
  // Dragging and the arrow keys turn the view, and do not start it.
  let before = await look();
  await stage.scrollIntoViewIfNeeded();
  const box = (await stage.boundingBox())!;
  await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  await page.mouse.down();
  await page.mouse.move(box.x + box.width / 2 + 60, box.y + box.height / 2 + 20, { steps: 4 });
  await page.mouse.up();
  expect(await look()).not.toBe(before);
  before = await look();
  await stage.focus();
  await page.keyboard.press('ArrowLeft');
  expect(await look()).not.toBe(before);
  await expect(play).toHaveText(/Play/);
  // Two stars stay together when they are drawn to slow pairs, and fly apart when drawn to where the other was.
  await page.locator('#blPassOldShow').click();
  await expect(page.locator('#blPassRushBar')).toBeHidden();
  await expect(sum).toContainText('They have flown apart', slow);
  await expect(play).toHaveText(/Play/);
  await page.locator('#blPassTwoShow').click();
  const turns = async () => parseFloat((await sum.innerText()).replace(/^After /, ''));
  await expect.poll(turns, slow).toBeGreaterThanOrEqual(1);
  expect(Math.abs((await read()) - runs['circle/' + orbits[2]][2][1])).toBeLessThan(.5);
  await play.click();
  await page.locator('#blPassPlanetShow').click();
  await expect(say).toContainText('figure 19-1');
  await expect(sum).toContainText('It has flown off', slow);
  await expect(play).toHaveText(/Play/);
  // Play starts again once it is all over.
  await play.click();
  await expect(sum).not.toContainText('It has flown off');
  await play.click();
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const download = page.waitForEvent('download');
  await page.locator('#blCSV').click();
  const rows = (await readFile(await (await download).path(), 'utf8')).split('\n');
  for (const [name, count] of [['circle/0.15', runs['circle/0.15'].length], ['rush', runs.rush.length], ['moving/0.3', 9], ['stopped', runs.stopped.length], ['flow/0.15', 1], ['front', runs.front.length], ['forget/10', runs['forget/10'].length], ['grow', runs.grow.settled.length + runs.grow.half.length]])
    expect(rows.filter(row => row.startsWith(name + ',') || row.startsWith('orbits,' + name + ',')), name).toHaveLength(count);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('patches of light fall alike only if pairs hand on their swing, and then get shorter when pushed', async ({ page, context }) => {
  test.setTimeout(300_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const meter = page.locator('#blDropMeter'), sum = page.locator('#blDropSum'), say = page.locator('#blDropSay'), play = page.locator('#blDropPlay'), pace = page.locator('#blDropPace'), slow = { timeout: 120_000 };
  const clock = async () => parseFloat(await page.locator('#blDropClock').innerText());
  const numbers = async () => (await meter.innerText()).match(/[\d.]+/g)?.map(Number) as [number, number] ?? [0, 0];
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/drop');
  await expect(page.locator('#blTitle')).toHaveText('Do all things fall alike?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blDropRows tr')).toHaveCount(6);
  await expect(page.locator('#blDropSpeedBar')).toBeHidden();
  await pace.selectOption('2.5');
  // Pairs that hand their swing on: both patches keep up with the stone.
  await page.locator('#blDropPassedShow').click();
  await expect.poll(clock, slow).toBeGreaterThan(9);
  for (const v of await numbers()) expect(Math.abs(v - 1)).toBeLessThan(.03);
  // Pairs that keep it to themselves: both beat the stone, the strong one by more.
  await page.locator('#blDropAloneShow').click();
  await expect(sum).toContainText('strong patch was down after', slow);
  await expect.poll(async () => (await sum.innerText()).match(/after/g)!.length, slow).toBe(3);
  const [weak, strong] = await numbers();
  expect(weak).toBeGreaterThan(1.12);
  expect(strong).toBeGreaterThan(weak + .08);
  await expect(play).toHaveText(/Play/);
  // Play drops them again once they are all down.
  const down = await clock();
  await play.click();
  await expect.poll(clock).toBeLessThan(down);
  // Pairs that keep their pace: nothing falls.
  await page.locator('#blDropSameShow').click();
  await expect.poll(clock, slow).toBeGreaterThan(6);
  for (const v of await numbers()) expect(v).toBeLessThan(.05);
  await expect(page.locator('#blDropSlowOut')).toHaveText('not at all');
  // Lowered slowly, it shrinks by itself, and stops at the bottom.
  await page.locator('#blDropLowerShow').click();
  await expect(play).toHaveText(/Play/, slow);
  expect(Math.abs((await numbers())[0] - 71)).toBeLessThanOrEqual(3);
  await expect(sum).toContainText('2.00 times slower');
  // Pushed along, it gets shorter. The other sort gets longer.
  await page.locator('#blDropRushShow').click();
  await expect(page.locator('#blDropSlowBar')).toBeHidden();
  await expect.poll(clock, slow).toBeGreaterThan(9);
  await play.click();
  expect(Math.abs((await numbers())[0] - 80)).toBeLessThanOrEqual(3);
  await expect(say).toContainText('Nobody told it to shrink');
  await page.locator('#blDropApartShow').click();
  await expect.poll(async () => (await numbers())[0], slow).toBeGreaterThan(106);
  await expect(say).toContainText('gets longer');
  // Pushed too fast it loses its light, and the show ends. A new patch starts whole.
  await expect(meter).toHaveText('it let go', slow);
  await expect(sum).toContainText('half of it had got away');
  await expect(play).toHaveText(/Play/, slow);
  await page.locator('#blDropKind').selectOption('passed');
  await expect(meter).toHaveText('100% as long');
  await expect(page.locator('#blDropClock')).toHaveText('0.0 T₀');
  await page.locator('#blDropSpeed').fill('0');
  await expect(say).toContainText('Push it with the slider');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('a room of mirrors feels the aether rush by, unless it is made to get shorter', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const meter = page.locator('#blWindMeter'), sum = page.locator('#blWindSum'), say = page.locator('#blWindSay'), play = page.locator('#blWindPlay'), slow = { timeout: 90_000 };
  const strong = async () => parseFloat(await meter.innerText());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/wind');
  await expect(page.locator('#blTitle')).toHaveText('Could we feel the aether rush by?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blWindRows tr')).toHaveCount(18);
  await expect(page.locator('#blWindTurnBar')).toBeHidden();
  await page.locator('#blWindPace').selectOption('2.5');
  // A room that keeps its shape: the flash comes back blurred.
  await page.locator('#blWindKeptShow').click();
  await expect(sum).toContainText('7.50 T₀ to the front and back, and 6.00 T₀ to the side');
  await expect(play).toHaveText(/Play/, slow);
  await expect(meter).toContainText('as far as at rest');
  await expect(page.locator('#blWindTold')).toContainText('The light is back');
  expect(Math.abs(await strong() - 29)).toBeLessThanOrEqual(3);
  await expect(say).toContainText('can feel the aether rush by');
  // Play starts a new flash once the last one is over.
  await play.click();
  await expect(meter).toContainText('T₀');
  await expect(page.locator('#blWindTold')).toHaveText('The light is on its way.');
  // One that gets shorter: just as at rest.
  await page.locator('#blWindPassedShow').click();
  await expect(play).toHaveText(/Pause/);
  await expect(play).toHaveText(/Play/, slow);
  expect(Math.abs(await strong() - 100)).toBeLessThanOrEqual(2);
  await expect(sum).toContainText('6.00 T₀ to any mirror and back, just as it does at rest');
  // Two arms. Turned halfway into the wind they agree, and past that the other one is late.
  await page.locator('#blWindArmsShow').click();
  await expect(play).toHaveText(/Play/, slow);
  await expect(meter).toHaveText('1.50 T₀ apart');
  for (const [turn, text] of [['45', '6.79 T₀ along either arm and back. At rest it takes 6.00 T₀'], ['90', '6.00 T₀ along the first arm and back, and 7.50 T₀ along the second']]) {
    await page.locator('#blWindTurn').fill(turn!);
    await expect(page.locator('#blWindTurnOut')).toHaveText(turn + '°');
    await expect(page.locator('#blWindClock')).toHaveText('0.0 T₀');
    await expect(sum).toContainText(text!);
  }
  await page.locator('#blWindHiddenShow').click();
  await expect(play).toHaveText(/Play/, slow);
  await expect(meter).toHaveText('at once');
  // Seen from the aether, the room goes past.
  await page.locator('#blWindPastShow').click();
  await expect(page.locator('#blWindNote')).toContainText('the room rushes past them');
  await expect(play).toHaveText(/Play/, slow);
  // Patches among pairs that keep their swing don't hold together above 30%.
  await page.locator('#blWindAloneShow').click();
  await expect(page.locator('#blWindSpeed')).toHaveAttribute('max', '30');
  await expect(page.locator('#blWindSpeedOut')).toHaveText('30% of light speed');
  await page.locator('#blWindKind').selectOption('kept');
  await expect(page.locator('#blWindSpeed')).toHaveAttribute('max', '60');
  await page.locator('#blWindSpeed').fill('0');
  await expect(say).toContainText('Now let the room go');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('atoms race through random light, and only the aether’s own light leaves them their speed', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const one = page.locator('#blDragOne'), two = page.locator('#blDragTwo'), say = page.locator('#blDragSay'), sum = page.locator('#blDragSum'), told = page.locator('#blDragTold'), play = page.locator('#blDragPlay'), clock = page.locator('#blDragClock'), slow = { timeout: 100_000 };
  const speeds = async () => [parseFloat(await one.innerText()), parseFloat(await two.innerText())];
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/drag');
  await expect(page.locator('#blTitle')).toHaveText('Would the aether slow us down?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blDragRows tr')).toHaveCount(20);
  await page.locator('#blDragPace').selectOption('3');
  // Warm light slows its swarm, and the aether's own light doesn't.
  await page.locator('#blDragRaceShow').click();
  await expect(say).toContainText('hardly brakes them. Every wave of warm light');
  await expect(play).toHaveText(/Pause/);
  await expect(play).toHaveText(/Play/, slow);
  await expect(clock).toHaveText('160 T₀');
  const [kept, warm] = await speeds();
  expect(Math.abs(kept! - 58)).toBeLessThanOrEqual(14);
  expect(warm!).toBeLessThan(28);
  await expect(sum).toContainText('After 160 T₀ the middle atom above is');
  await expect(told).toContainText('in warm light');
  await expect(told).toContainText(`goes at ${kept}% of light speed in the aether’s light, and at ${warm}%`);
  await expect(page.locator('#blDragStage')).toHaveAttribute('aria-label', /round the upper one is as strong from every side, and round the lower one .*times as strong from/);
  // Play starts a new race once one is over.
  await play.click();
  await expect(told).toHaveText('');
  await expect.poll(async () => parseFloat(await clock.innerText())).toBeLessThan(100);
  // Without its shortest waves the aether's light brakes too.
  await page.locator('#blDragShortShow').click();
  await expect(say).toContainText('So the aether’s light brakes too');
  await expect(page.locator('#blDragOneOf')).toHaveText('aether’s light, cut short');
  await expect(page.locator('#blDragSpeedOut')).toHaveText('80% of light speed');
  await play.click();
  await expect(play).toHaveText(/Play/);
  // A new setting starts over.
  for (const [power, text] of [['2', 'faster and faster'], ['1', 'still has its short waves']]) {
    await page.locator('#blDragPower').fill(power!);
    await expect(say).toContainText(text!);
    await expect(clock).toHaveText('0 T₀');
  }
  await expect(say).toContainText('We left out');
  // At rest, what is above and below still isn't the same.
  await page.locator('#blDragSpeed').fill('0');
  await expect(say).toContainText('Without its shortest waves it also brakes');
  await expect(say).not.toContainText('by chance');
  await page.locator('#blDragSpeed').fill('80');
  await page.locator('#blDragShort').selectOption('5');
  await expect(say).toContainText('the two only differ by chance');
  await page.locator('#blDragPower').fill('2');
  await expect(say).toContainText('faster and faster');
  await page.locator('#blDragSpeed').fill('0');
  await expect(say).toContainText('the jostling runs away');
  await expect(page.locator('#blDragMeterOf')).toHaveText('Half of the atoms go slower than');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('random light keeps pairs turning, with the same spin on average whatever they are like', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const one = page.locator('#blWhirlOne'), two = page.locator('#blWhirlTwo'), say = page.locator('#blWhirlSay'), told = page.locator('#blWhirlTold'), sum = page.locator('#blWhirlSum'), play = page.locator('#blWhirlPlay'), clock = page.locator('#blWhirlClock'), slow = { timeout: 100_000 };
  const spins = async () => [parseFloat(await one.innerText()), parseFloat(await two.innerText())];
  const finish = async () => {
    await expect(play).toHaveText(/Pause/);
    await expect(play).toHaveText(/Play/, slow);
    await expect(clock).toHaveText('400 T₀');
    return spins();
  };
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/spin');
  await expect(page.locator('#blTitle')).toHaveText('What keeps the pairs turning?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blWhirlRows tr')).toHaveCount(12);
  await page.locator('#blWhirlPace').selectOption('40');
  // From rest, usual pairs and pairs that are easy to turn both settle near ℏ.
  await page.locator('#blWhirlWeightShow').click();
  await expect(say).toContainText('go round twice as fast');
  for (const spin of await finish()) expect(Math.abs(spin! - 1)).toBeLessThan(0.25);
  await expect(told).toContainText('Done. The average spin is');
  await expect(told).toContainText('where our sum says 1.00 ℏ');
  await expect(page.locator('#blWhirlMeterOf')).toHaveText('Average spin of a pair, over the last 100 T₀');
  await expect(page.locator('#blWhirlOften')).toHaveAttribute('aria-label', /Half of the usual pairs have less than 0\.\d ℏ/);
  await expect(sum).toContainText('Along the line from us');
  // In warm light the ones that are easy to turn get less.
  await page.locator('#blWhirlWarmShow').click();
  await expect(told).toHaveText('');
  await expect(say).toContainText('the same energy on average');
  const [usual, easy] = await finish();
  expect(Math.abs(usual! - 1)).toBeLessThan(0.25);
  expect(Math.abs(easy! - 0.71)).toBeLessThan(0.18);
  // Matter that gives nothing back stops them, and so does the dark.
  await page.locator('#blWhirlTakesShow').click();
  await expect(page.locator('#blWhirlTwoOf')).toHaveText('matter that only takes');
  expect((await finish())[1]).toBeLessThan(0.4);
  await page.locator('#blWhirlDarkShow').click();
  await expect(say).toContainText('Nothing gets it going again');
  for (const spin of await finish()) expect(spin!).toBeLessThan(0.4);
  // A new setting starts over.
  await page.locator('#blWhirlStart').fill('0');
  await expect(clock).toHaveText('0 T₀');
  await expect(say).toContainText('nothing turns');
  await page.locator('#blWhirlLight').selectOption('aether');
  await page.locator('#blWhirlWeight').fill('1');
  await expect(say).toContainText('only differ by chance');
  await expect(page.locator('#blWhirlTwoOf')).toHaveText('just the same');
  await expect(page.locator('#blWhirlWait')).toHaveText('');
  await page.locator('#blWhirlWeight').fill('2');
  await expect(page.locator('#blWhirlWait')).toContainText('to settle');
  // Matter that only takes spoils the balance in warm light too, so nothing is promised there.
  await page.locator('#blWhirlLight').selectOption('warm');
  await page.locator('#blWhirlNear').selectOption('takes');
  await expect(say).toContainText('the balance is lost');
  await expect(say).not.toContainText('more spin');
  await page.locator('#blWhirlLight').selectOption('dark');
  await page.locator('#blWhirlStart').fill('3');
  await expect(say).toContainText('slowed even more');
  await expect(page.locator('#blWhirlNote')).not.toContainText('random light');
  await page.locator('#blWhirlLight').selectOption('aether');
  await page.locator('#blWhirlWeight').fill('1');
  await page.locator('#blWhirlCharge').fill('2');
  await page.locator('#blWhirlNear').selectOption('gives');
  await expect(say).toContainText('makes up for it');
  await expect(page.locator('#blWhirlTwoOf')).toHaveText('twice the charge, matter close by');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('light pushes two plates together, and would hold protons only if they were mirrors', async ({ page, context }) => {
  test.setTimeout(480_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const slow = { timeout: 180_000 }, play = page.locator('#blCasPlay'), clock = page.locator('#blCasClock'), left = page.locator('#blCasLeft'), say = page.locator('#blCasSay');
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/casimir');
  await expect(page.locator('#blTitle')).toHaveText('Could light hold a nucleus together?');
  await expect(play).toHaveText(/Play/);
  await expect(clock).toHaveText('0 T₀');
  await expect(page.locator('#blCasBallsPart')).toBeHidden();
  await expect(page.locator('#blCasRows tr')).toHaveCount(8);
  // Close together, the light outside wins by as much as the sum says.
  const counted = async () => {
    await expect(play).toHaveText(/Pause/);
    await expect(clock).toHaveText('2000 T₀', slow);
    const words = await left.innerText(), [, push, off] = words.match(/([\d.−]+), give or take ([\d.]+)/)!.map(x => parseFloat(x.replace('−', '-'))), sum = parseFloat(words.match(/our sum says ([\d.]+), together/i)![1]!);
    expect(Math.abs(push! - sum)).toBeLessThan(2.5 * off!);
    // It only says which way the plates are pushed if chance can't have done it.
    expect(words).toContain(push! > off! ? 'pushes the plates together' : 'too little to tell');
    return parseFloat(await page.locator('#blCasOne').innerText());
  };
  await page.locator('#blCasCloseShow').click();
  await expect(page.locator('#blCasGapOut')).toHaveText('0.50 λ₀ apart');
  const usual = await counted();
  await expect(page.locator('#blCasTold')).toContainText('Our sum says 0.327.');
  // Shorter waves push far harder, but what is left over hardly changes.
  await page.locator('#blCasQuickShow').click();
  await expect(say).toContainText('on both sides alike');
  expect(await counted() / usual).toBeGreaterThan(3.5);
  await play.click();
  await expect(play).toHaveText(/Play/);
  await page.locator('#blCasGap').fill('2');
  await expect(clock).toHaveText('0 T₀');
  await page.locator('#blCasQuick').selectOption('1.25');
  await expect(say).toContainText('hardly a push');
  // Two mirror balls: close up the light wins.
  await page.locator('#blCasKind [data-k=balls]').click();
  await expect(page.locator('#blCasPlatesPart')).toBeHidden();
  const net = page.locator('#blCasNet'), words = page.locator('#blCasBallSay'), told = page.locator('#blCasBallTold');
  await expect(page.locator('#blCasPull')).toHaveText('277 N');
  await expect(net).toContainText('pull is 8.6 times as strong');
  await page.locator('#blCasApart').fill('1');
  await expect(net).toContainText('push between their charges is');
  await page.locator('#blCasThrough').fill('3');
  await expect(words).toContainText('open shell');
  await expect(words).toContainText('still grows as the balls get closer');
  // Thrown hard enough, mirrors get over the hill. Real protons bounce off.
  await page.locator('#blCasThrowShow').click();
  await expect(told).toContainText('got over the hill', slow);
  await expect(page.locator('#blCasBallPlay')).toHaveText(/Pause/);
  await page.locator('#blCasRealShow').click();
  await expect(told).toHaveText('');
  await expect(words).toContainText('Real protons hardly notice light');
  await expect(told).toContainText('threw them back', slow);
  await page.locator('#blCasBallPlay').click();
  await page.locator('#blCasThrough').fill('0');
  await page.locator('#blCasThrow').fill('0.3');
  await page.locator('#blCasThrowNow').click();
  await expect(told).toContainText('threw them back', slow);
  // Another throw needs another start, so moving the slider ends this one.
  await page.locator('#blCasThrow').fill('0.6');
  await expect(told).toHaveText('');
  await expect(page.locator('#blCasBallClock')).toHaveText('held still');
  // Shells that stop the pairs: about as strong as the nuclear force near by, too strong far out.
  await page.locator('#blCasPairsShow').click();
  await expect(page.locator('#blCasPull')).toHaveText('324 N');
  await expect(page.locator('#blCasStrong')).toHaveText('386 N');
  await expect(words).toContainText('0.8 to 1.3 times the nuclear force');
  await expect(page.locator('#blCasThroughOut')).toHaveText('waves under 0.7 fm go through');
  await page.locator('#blCasReachShow').click();
  await expect(words).toContainText('take away 15% of the push');
  await page.locator('#blCasSlow').fill('6');
  await expect(page.locator('#blCasSlowOut')).toContainText('half a pion');
  await expect(words).toContainText('0.1 to 1.2 times');
  await page.locator('#blCasWhat').selectOption('light');
  await expect(page.locator('#blCasSlowBar')).toBeHidden();
  // The slider for waves of pairs ends sooner. What it says goes along when it has to move.
  await page.locator('#blCasThrough').fill('8');
  await expect(page.locator('#blCasThroughOut')).toHaveText('waves under 100 fm go through');
  await page.locator('#blCasWhat').selectOption('pairs');
  await expect(page.locator('#blCasThroughOut')).toHaveText('waves under 30 fm go through');
  await page.locator('#blCasWhat').selectOption('light');
  await page.locator('#blCasThrough').fill('12');
  await expect(page.locator('#blCasThroughOut')).toHaveText('real protons');
  await page.locator('#blCasWhat').selectOption('pairs');
  await expect(page.locator('#blCasThroughOut')).toHaveText('waves under 0.7 fm go through');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  for (const kind of ['plates', 'balls']) {
    await page.locator(`#blCasKind [data-k=${kind}]`).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
  expect(errors).toEqual([]);
});

test('Photons go through two slits one by one and make fringes, unless they take no notice of the wave', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const slow = { timeout: 90_000 }, play = page.locator('#blSlitPlay'), say = page.locator('#blSlitSay'), next = page.locator('#blSlitNext'), dots = page.locator('#blSlitDots');
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/slits');
  await expect(page.locator('#blTitle')).toHaveText('Do two slits need fields faster than light?');
  // With motion turned down it waits, but shows a wave that is on its way.
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blSlitClock')).not.toHaveText('0.0 turns');
  await expect(next).toHaveText('3.2');
  await expect(page.locator('#blSlitRows tr')).toHaveCount(5);
  // One at a time: each photon makes one dot, or the wall takes it.
  await page.locator('#blSlitOneShow').click();
  await expect(play).toHaveText(/Pause/);
  await page.locator('#blSlitPace').selectOption('12');
  await expect.poll(async () => +(await dots.innerText()), slow).toBeGreaterThan(1);
  await expect(page.locator('#blSlitTold')).toContainText(/made a dot|The wall took|missed the screen/, slow);
  // Thousands: the bars on the screen follow the light.
  await page.locator('#blSlitManyShow').click();
  await page.locator('#blSlitPace').selectOption('12');
  await expect.poll(async () => +(await dots.innerText()).replace(',', ''), slow).toBeGreaterThan(500);
  await expect(page.locator('#blSlitSum')).toContainText('No central pair has gone faster than light');
  await play.click();
  await expect(play).toHaveText(/Play/);
  // Faster sideways: further apart. The curve for other settings is worked out here.
  await page.locator('#blSlitSide').fill('1.5');
  await expect(next).toHaveText('7.9');
  await expect(say).toContainText('2.5 times as far');
  await expect(dots).toHaveText('0');
  await page.locator('#blSlitSide').fill('1');
  await page.locator('#blSlitApart').fill('3.25');
  await expect(page.locator('#blSlitApartOut')).toHaveText('3.3 waves apart');
  await expect(next).toHaveText('2.9', slow);
  await page.locator('#blSlitApart').fill('3');
  await page.locator('#blSlitGlass').selectOption('0.5');
  await expect(say).toContainText('by half a turn');
  await expect(next).toHaveText('–');
  await page.locator('#blSlitGlass').selectOption('any');
  await expect(say).toContainText('wash out');
  await page.locator('#blSlitOpen').selectOption('upper');
  await expect(page.locator('#blSlitGlass')).toBeDisabled();
  await expect(say).toContainText('With one slit');
  await page.locator('#blSlitStraightShow').click();
  await expect(say).toContainText('two stripes');
  await expect(page.locator('#blSlitGlass')).toHaveValue('0');
  await page.locator('#blSlitHopsShow').click();
  await expect(say).toContainText('a row of pairs');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Twin photons only do as real ones do if word goes faster than light', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const slow = { timeout: 90_000 }, play = page.locator('#blTwinPlay'), say = page.locator('#blTwinSay'), other = page.locator('#blTwinOther'), same = page.locator('#blTwinSame');
  const share = async (part: typeof other) => parseFloat(await part.innerText());
  const counted = async () => {
    await page.locator('#blTwinPace').selectOption('many');
    if (/Play/.test(await play.innerText())) await play.click();
    await expect.poll(async () => +(await page.locator('#blTwinSum').innerText()).match(/counted ([\d,]+)/)![1]!.replace(',', ''), slow).toBeGreaterThan(4000);
    await play.click();
    await expect(play).toHaveText(/Play/);
  };
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/twins');
  await expect(page.locator('#blTitle')).toHaveText('Is this where fields must be faster than light?');
  await expect(play).toHaveText(/Play/);
  await expect(page.locator('#blTwinRows tr')).toHaveCount(5);
  await expect(page.locator('#blTwinLateRows tr')).toHaveCount(7);
  await expect(page.locator('#blTwinDayPart')).toBeHidden();
  // Each by its own chance: they don't even agree when the filters stand alike.
  await counted();
  expect(Math.abs(await share(same) - 75)).toBeLessThan(5);
  expect(Math.abs(await share(other) - 37.5)).toBeLessThan(5);
  // Cards always agree then, but never get below a third.
  await page.locator('#blTwinRule').selectOption('cards');
  await expect(page.locator('#blTwinDeck')).toBeVisible();
  await expect(say).toContainText('33.3% in the long run');
  await counted();
  await expect(same).toHaveText('100%');
  expect(Math.abs(await share(other) - 33.3)).toBeLessThan(5);
  await page.locator('#blTwinDeck [data-k="7"]').click();
  await expect(say).toContainText('42.9% in the long run');
  // Word at light speed is too late. Faster word does it.
  await page.locator('#blTwinLightShow').click();
  await expect(say).toContainText('never catches the right photon');
  await page.locator('#blTwinToldShow').click();
  await expect(say).toContainText('the two do as real ones do');
  await counted();
  await expect(same).toHaveText('100%');
  expect(Math.abs(await share(other) - 25)).toBeLessThan(4);
  await page.locator('#blTwinLate').fill('0');
  await expect(say).toContainText('No word is fast enough for that');
  await page.locator('#blTwinLate').fill('0.5');
  await expect(say).toContainText('50 times light speed it gets');
  await page.locator('#blTwinSpeed').fill('8');
  await expect(say).toContainText('would have to be 41 times');
  // A day of looking.
  await page.locator('#blTwinDayShow').click();
  await expect(page.locator('#blTwinFiltersPart')).toBeHidden();
  await expect(page.locator('#blTwinLost')).toHaveText('all couples');
  await expect(page.locator('#blTwinDaySay')).toContainText('75 minutes a day');
  await expect(page.locator('#blTwinDayPlay')).toHaveText(/Pause/);
  await page.locator('#blTwinDayPlay').click();
  await page.locator('#blTwinSpread').selectOption('0');
  await expect(page.locator('#blTwinLost')).toHaveText('75 minutes');
  await page.locator('#blTwinWind').selectOption('30');
  await expect(page.locator('#blTwinLost')).toHaveText('24 hours');
  // A button that sets everything afresh also does so for the part that isn't shown.
  await page.locator('#blTwinToldShow').click();
  await counted();
  await expect(same).toHaveText('100%');
  await page.locator('#blTwinDayShow').click();
  await page.locator('#blTwinKind [data-k=filters]').click();
  await expect(page.locator('#blTwinRule')).toHaveValue('chance');
  await counted();
  expect(Math.abs(await share(same) - 75)).toBeLessThan(5);
  // Word as fast as Fleming's fields would hardly ever be late, as the photons don't come in step well enough.
  await page.locator('#blTwinFlemingShow').click();
  await expect(page.locator('#blTwinLost')).toHaveText('one couple in 140,000');
  await expect(page.locator('#blTwinDaySay')).toContainText('20 billion times light speed');
  await page.locator('#blTwinTilt').selectOption('90');
  await expect(page.locator('#blTwinLost')).toHaveText('one couple in 140,000');
  await page.locator('#blTwinSpread').selectOption('0');
  await expect(page.locator('#blTwinLost')).toHaveText('24 hours');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  for (const kind of ['day', 'filters']) {
    await page.locator(`#blTwinKind [data-k=${kind}]`).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
  expect(errors).toEqual([]);
});

test('Spinning pairs beside a wire cannot tell plus from minus, and Maxwell’s wheels can', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blCur${id}`), stop = async () => {
    await expect(at('Play')).toHaveText(/Pause/);
    await at('Play').click();
    await expect(at('Play')).toHaveText(/Play/);
  };
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/current');
  await expect(page.locator('#blTitle')).toHaveText('Is magnetism spinning pairs?');
  await expect(at('Play')).toHaveText(/Play/);
  // Nothing moves by itself, but there is something to see.
  await expect(at('Left')).toHaveText('out ⊙');
  await expect(at('Stage')).toHaveAttribute('aria-label', /a row of charges/);
  await expect(page.locator('#blCurCheck tbody tr')).toHaveCount(6);
  await expect(page.locator('#blCurRateRows tr')).toHaveCount(6);
  await expect(page.locator('#blCurTwistRows tr')).toHaveCount(5);
  await expect(page.locator('#blCurOneRows tr')).toHaveCount(6);
  // One slow charge turns a pair half round.
  await at('OneShow').click();
  await stop();
  expect(Math.abs(parseFloat(await at('Left').innerText()) - 180)).toBeLessThan(25);
  await expect(at('Gaps')).toBeHidden();
  // Beside a wire Fleming's rule and a compass agree for plus charges.
  await at('WireShow').click();
  await stop();
  await expect(at('Left')).toHaveText('out ⊙');
  await expect(at('Right')).toHaveText('out ⊙');
  await expect(at('Say')).toContainText('a compass agrees');
  // For minus charges they don't.
  await at('MinusShow').click();
  await stop();
  await expect(at('Left')).toHaveText('out ⊙');
  await expect(at('Right')).toHaveText('in ⊗');
  await at('MoreShow').click();
  await stop();
  await expect(at('CrowdOut')).toHaveText('4 for each step');
  await expect(at('Say')).toContainText('four times as many');
  await at('EvenShow').click();
  await stop();
  await expect(at('Left')).toHaveText('none');
  await expect(at('Say')).toContainText('With even gaps');
  // Into spinning pairs: both kinds of charge go to the same side.
  await at('IntoShow').click();
  await stop();
  await expect(at('Left')).toContainText('left');
  await expect(at('Right')).toContainText('left');
  await expect(at('Stage')).toHaveAttribute('aria-label', /pairs that turn/);
  await expect(at('Crowd')).toBeHidden();
  await at('Spin').fill('-1');
  await expect(at('Left')).toContainText('right');
  await expect(at('Right')).toContainText('right');
  // Maxwell's wheels turn round with the sign.
  await at('WheelsShow').click();
  await stop();
  await expect(at('Left')).toHaveText('out ⊙');
  await at('Sign').selectOption('-1');
  await expect(at('Left')).toHaveText('in ⊗');
  await expect(at('Right')).toHaveText('in ⊗');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  for (const kind of ['wheels', 'into', 'beside']) {
    await page.locator(`#blCurKind [data-k=${kind}]`).click();
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  }
  expect(errors).toEqual([]);
});

test('A ball that keeps turning winds up flat pairs, and others come free after two turns', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blBelt${id}`);
  const turned = async () => parseFloat((await at('Left').innerText()).replace('−', '-')), held = async () => parseFloat(await at('Right').innerText());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/belt');
  await expect(page.locator('#blTitle')).toHaveText('Can a ball keep turning without tearing the aether?');
  await expect(at('FreeRows').locator('tr')).toHaveCount(8);
  await expect(at('CostRows').locator('tr')).toHaveCount(5);
  // With reduced motion each run goes straight to its end. After two turns the ball stays where it is.
  await expect(at('Say')).toContainText('It stays where it is, after 2 turns.');
  expect(Math.abs(await turned() - 2)).toBeLessThan(.03);
  expect(await held()).toBeLessThan(.03);
  // After one turn it goes all the way back, and after one and a quarter on to two.
  await at('OneShow').click();
  await expect(at('Say')).toContainText('It went all the way back.');
  expect(Math.abs(await turned())).toBeLessThan(.03);
  await at('MoreShow').click();
  await expect(at('Say')).toContainText('It went on by itself to 2 turns.');
  // Flat pairs wind it all the way back from two turns, and pairs that line up are free after one.
  await at('FlatShow').click();
  await expect(at('Say')).toContainText('It went all the way back.');
  await at('LineShow').click();
  await expect(at('Say')).toContainText('It stays where it is, after 1 turn.');
  await expect(at('ShowRow')).toBeHidden();
  // Held still after one turn, pairs that hold on keep their twist.
  await at('OneShow').click();
  await at('Then').selectOption('stay');
  await expect(at('Say')).toContainText('Held still after 1 turn. The twist is still there.');
  expect(Math.abs(await held() - 1)).toBeLessThan(.05);
  await at('Free').click();
  await expect(at('Say')).toContainText('It went all the way back.');
  // Without end, side by side.
  await at('CompareShow').click();
  await expect(at('GoalOut')).toHaveText('without end');
  await expect(at('ThenRow')).toBeHidden();
  await expect(at('Key').locator('span')).toHaveCount(4);
  await expect(at('Play')).toHaveText(/Pause/);
  await at('Play').click();
  await at('Free').click();
  await expect(at('Say')).toContainText('Let go, the first ball went back to where it began. The second came to rest at');
  // Three kinds go on playing. A run picked then goes to its end too, and stays there.
  await at('CompareShow').click();
  await expect(at('Play')).toHaveText(/Pause/);
  await at('TwoShow').click();
  await expect(at('Play')).toHaveText(/Play/);
  await page.waitForTimeout(300);
  await expect(at('Say')).toContainText('It stays where it is, after 2 turns.');
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('A charge that is a twist in the pairs can be led about, held, let go and made from light', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blTwist${id}`);
  const read = async (id: string) => parseFloat((await at(id).innerText()).replace('−', '-'));
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/twist');
  await expect(page.locator('#blTitle')).toHaveText('What if a charge is a twist in the pairs?');
  await expect(at('PullRows').locator('tr')).toHaveCount(4);
  await expect(at('SideRows').locator('tr')).toHaveCount(4);
  await expect(at('BeamRows').locator('tr')).toHaveCount(8);
  await expect(at('TurnRows').locator('tr')).toHaveCount(4);
  await expect(at('ShapeRows').locator('tr')).toHaveCount(5);
  await expect(at('Fastest')).toHaveText(/^9\d%$/);
  await expect(at('Say')).toContainText('We lead the charge to and fro.');
  // With reduced motion each run starts where there is something to see.
  await at('MeetShow').click();
  await expect(at('Left')).toHaveText('gone');
  await expect(at('Say')).toContainText('They have met, and both are gone.');
  await at('BeamsShow').click();
  await expect(at('Say')).toContainText('Where the beams cross');
  expect(await read('Left')).toBeGreaterThan(1);
  expect(await read('Right')).toBe(await read('Left'));
  await at('AloneShow').click();
  await expect(at('Say')).toContainText('One beam on its own.');
  expect(await read('Left')).toBe(0);
  // Pairs above a wire turn the way that a compass says, and the other way for minus charges.
  await at('RowShow').click();
  await expect(at('Right')).toHaveText('out ⊙');
  await expect(at('Left')).toHaveText('out ⊙');
  await expect(at('SpeedRow')).toBeVisible();
  await expect(at('ApartRow')).toBeHidden();
  await at('MinusShow').click();
  await expect(at('Right')).toHaveText('in ⊗');
  await expect(at('Left')).toHaveText('in ⊗');
  // Your own: they are held until you let them go, you can put in more, and lead one about.
  await at('FreeShow').click();
  await expect(at('Say')).toContainText('We hold them where they are');
  await at('Plus').click();
  await expect(at('Right')).toHaveText('3');
  await at('Stage').focus();
  await page.keyboard.press('ArrowUp');
  await expect(at('Play')).toHaveText(/Pause/);
  await at('Hold').click();
  await expect(at('Hold')).toHaveText('Hold them all');
  await expect(at('Say')).toContainText('Now they push and pull each other as they like.');
  await at('Kind').selectOption('meet');
  await at('Kind').selectOption('free');
  await expect(at('Say')).toContainText('We hold them where they are');
  // If you take a hand in one of our runs, it no longer says what we saw.
  await at('ApartShow').click();
  await at('Stage').focus();
  await page.keyboard.press('ArrowRight');
  await expect(at('Say')).toContainText('You took a hand in it');
  await page.keyboard.press('Escape');
  await at('Again').click();
  await expect(at('Say')).toContainText(/Two alike push|They have gone/);
  await at('PlatesShow').click();
  await expect(at('Say')).toContainText(/Far-off plates|The push stays the same|By now it hardly|It has reached/);
  await at('Play').click();
  await expect(at('Play')).toHaveText(/Play/);
  await page.setViewportSize({ width: 360, height: 780 });
  await page.addStyleTag({ content: '#ballLab *{font-family:monospace!important}' });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('A charge in real space can be turned round, led about, sent through a ring of wheels and made from light', async ({ page, context }) => {
  test.setTimeout(240_000);
  const errors: string[] = [], slow = { timeout: 60_000 };
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blHog${id}`);
  const read = async (id: string) => parseFloat((await at(id).innerText()).replace('−', '-'));
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/hedgehog');
  await expect(page.locator('#blTitle')).toHaveText('Can a charge be nothing but the way that the pairs point?');
  for (const [id, rows] of [['Drop', 4], ['Field', 8], ['Pull', 3], ['Turn', 3], ['Beam', 6]] as const) await expect(at(id + 'Rows').locator('tr')).toHaveCount(rows);
  await expect(at('Fastest')).toHaveText(/^8\d%$/);
  await expect(at('Say')).toContainText('We lead the charge to and fro.', slow);
  // The arrow keys turn the picture. With Shift they lead the charge, and Escape lets it go.
  const before = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks()).not.toBe(before);
  await expect(at('Play')).toHaveText(/Play/);
  // Escape lets go of it too while we lead it for you.
  await page.keyboard.press('Escape');
  await expect(at('Say')).toContainText('You let go, and it goes on by itself.');
  await page.keyboard.press('Shift+ArrowUp');
  await expect(at('Play')).toHaveText(/Pause/);
  await expect(at('Say')).toContainText('You lead the charge.');
  await page.keyboard.press('Escape');
  await expect(at('Say')).toContainText('You let go, and it goes on by itself.');
  // With reduced motion each run starts where there is something to see.
  await at('MeetShow').click();
  await expect(at('Say')).toContainText('Pairs point away from the plus', slow);
  await expect.poll(() => read('Left'), slow).toBeLessThan(7.5);
  await expect(at('Play')).toHaveText(/Play/);
  await expect(at('SignRow')).toBeHidden();
  await at('ApartShow').click();
  await expect(at('Say')).toContainText('Two alike push', slow);
  await expect.poll(() => read('Left'), slow).toBeGreaterThan(6);
  // All the wheels of a ring turn together, one way for a plus and the other way for a minus.
  await at('ThrowShow').click();
  await expect(at('Say')).toContainText('Now it goes through the ring', slow);
  const plus = await read('Right');
  expect(plus).toBeGreaterThan(.7);
  expect(plus).toBeLessThan(2);
  await at('MinusShow').click();
  await expect(at('Say')).toContainText('Now it goes through the ring', slow);
  expect(Math.abs(await read('Right') + plus)).toBeLessThan(.25);
  // Two strong beams of light make charges, and one alone doesn't.
  await at('AloneShow').click();
  await expect(at('Say')).toContainText('One beam on its own.', slow);
  expect(await read('Left')).toBe(0);
  await at('BeamsShow').click();
  await at('Strong').fill('8');
  await expect(at('StrongOut')).toHaveText('0.8');
  await at('Play').click();
  await expect.poll(() => read('Right'), slow).toBeGreaterThan(0);
  // Without wheels they rush together. There are no wheels to draw then. When all is over, we can play it again.
  for (const show of ['pairs', 'lines', 'turning']) await at('Show').selectOption(show);
  await at('Kind').selectOption('bare');
  await expect(at('Show')).toHaveValue('all');
  await expect(at('Show').locator('option:disabled')).toHaveCount(2);
  if (/Pause/.test(await at('Play').innerText())) await at('Play').click();
  await expect(at('Say')).toContainText('There are no wheels here', slow);
  await at('Pace').selectOption('2');
  await at('Play').click();
  await expect(at('Say')).toContainText('Gone already.', slow);
  await expect(at('Play')).toHaveText(/Play/, slow);
  // A charge can be dragged, and it goes on when it is let go.
  await at('LeadShow').click();
  await expect(at('Say')).toContainText('We lead the charge to and fro.', slow);
  await expect(at('Show').locator('option:disabled')).toHaveCount(0);
  await at('Stage').scrollIntoViewIfNeeded();
  await expect.poll(async () => {
    const box = (await at('Stage').boundingBox())!;
    for (let i = 3; i < 18; i++) for (const y of [.4, .5, .6]) {
      await page.mouse.move(box.x + box.width * i / 20, box.y + box.height * y);
      if (await at('Stage').evaluate((c: HTMLCanvasElement) => c.style.cursor) === 'grab') return true;
    }
    return false;
  }, slow).toBe(true);
  await page.mouse.down();
  await expect(at('Say')).toContainText('You lead the charge.');
  await page.mouse.up();
  await expect(at('Say')).toContainText('You let go, and it goes on by itself.');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a charge that holds a wave has a spin, takes two rounds to fit, and loses its spin with its charge, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 90_000 };
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blBoth${id}`);
  const read = async (id: string) => parseFloat(await at(id).innerText());
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/both');
  await expect(page.locator('#blTitle')).toHaveText('Can one thing have a charge and an electron’s spin?');
  await expect(at('Rows').locator('tr')).toHaveCount(7);
  // With reduced motion it is worked out until the pairs have turned a few times.
  await expect(at('Say')).toContainText('The turning makes a magnetic field', slow);
  await expect(at('Left')).toHaveText('100%');
  expect(await read('Right')).toBeGreaterThan(88);
  await expect(at('Play')).toHaveText(/Play/);
  // The arrow keys turn the picture.
  const before = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks()).not.toBe(before);
  // Walk round it: upside down after one round, and as it was after two.
  await at('WalkShow').click();
  await expect(at('Show')).toBeDisabled();
  await at('Round').fill('360');
  await expect(at('Right')).toHaveText('upside down');
  await expect(at('Say')).toContainText('It doesn’t fit yet.');
  await at('Round').fill('720');
  await expect(at('Right')).toHaveText('upright');
  await expect(at('Say')).toContainText('After two rounds everything fits');
  // Without the charge the pairs turn as much, but there is no spin.
  await at('BareShow').click();
  await expect(at('Say')).toContainText('So there is no spin.', slow);
  await expect(at('Left')).toHaveText('100%');
  await expect(at('Right')).toHaveText('0%');
  // A jolt doesn't break it.
  await at('JoltShow').click();
  await expect(at('Say')).toContainText('it doesn’t fall apart', slow);
  expect(await read('Right')).toBeGreaterThan(80);
  await at('Runs').click();
  await expect(at('Show')).toHaveValue('runs');
  await expect(at('Say')).toContainText('The streaks show which way energy runs.', slow);
  await at('Charge').selectOption('electron');
  await expect.poll(() => read('Right'), slow).toBeGreaterThan(80);
  // It moves when we press Play.
  await at('Charge').selectOption('small');
  await at('Show').selectOption('ribbon');
  const still = await looks();
  await at('Play').click();
  await expect.poll(looks, slow).not.toBe(still);
  await at('Play').click();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a charge with a wave in it goes on when nobody pushes, its clock runs slow, and its wave has stripes, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blAlong${id}`);
  const read = async (id: string) => parseFloat(await at(id).innerText());
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/along');
  await expect(page.locator('#blTitle')).toHaveText('Does our electron do what a real one does when you push it?');
  await expect(at('Rows').locator('tr')).toHaveCount(3);
  // With reduced motion it is worked out until it has gone on by itself for a while. We aim at 30% of light speed, where Einstein's clock runs at 95%.
  await expect(at('Say')).toContainText('The plates are off, and it goes on by itself.', slow);
  expect(await read('Left')).toBeGreaterThan(25);
  expect(await read('Left')).toBeLessThan(33);
  expect(await read('Right')).toBeGreaterThan(92);
  expect(await read('Right')).toBeLessThan(98);
  await expect(at('Play')).toHaveText(/Play/);
  // Pushed back just as hard, it stops, and its clock keeps up again.
  await at('StopShow').click();
  await expect(at('Say')).toContainText('It has stopped, and its clock keeps up again.', slow);
  await expect.poll(() => read('Left'), slow).toBeLessThan(4);
  expect(await read('Right')).toBeGreaterThan(97);
  // The electron's wave has stripes once it moves, and they get narrower the faster it goes.
  await at('WaveShow').click();
  await expect(at('PushBar')).toBeHidden();
  await expect(at('Line')).toHaveAttribute('aria-label', /de Broglie/);
  await expect(at('Fast')).toHaveValue('2');
  const wide = await read('Left');
  expect(wide / await read('Right')).toBeGreaterThan(1.05);
  expect(wide / await read('Right')).toBeLessThan(1.2);
  await at('Fast').selectOption('3');
  expect(await read('Left')).toBeLessThan(.8 * wide);
  await at('Fast').selectOption('0');
  await expect(at('Left')).toHaveText('none');
  await at('Fast').selectOption('1');
  const still = await looks();
  await at('Play').click();
  await expect.poll(looks, slow).not.toBe(still);
  await at('Play').click();
  // Each part has a link of its own
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/along/stop');
  await expect(at('StopShow')).toHaveAttribute('aria-pressed', 'true');
  await expect(at('Line')).toHaveAttribute('aria-label', /how fast its clock runs/);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a plus and a minus with a wave in each vanish in light, two strong ones push, and two electrons melt into one, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { runs } = JSON.parse(await readFile(new URL('meet.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blMeet${id}`);
  const read = async (id: string) => parseFloat(await at(id).innerText());
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/meet');
  await expect(page.locator('#blTitle')).toHaveText('Do two of our electrons do what two real ones do?');
  // With reduced motion it is worked out to the end: they have met, and most of their energy has gone.
  await expect(at('Left')).toHaveText('together', slow);
  await expect.poll(() => read('Right'), slow).toBeLessThan(35);
  // If their counts add up, they meet as well.
  await at('Same').check();
  await expect(at('Say')).toContainText('The counts added up', slow);
  // Two alike go off from each other, and keep their energy.
  await at('ApartShow').click();
  await expect(at('Same')).toBeHidden();
  await expect(at('Say')).toContainText('They push each other apart', slow);
  await expect.poll(() => read('Left'), slow).toBeGreaterThan(9);
  expect(await read('Right')).toBeGreaterThan(90);
  // The films of the long runs tell the same as their numbers.
  await at('WeakShow').click();
  await expect(at('LiveBar')).toBeHidden();
  const energy = runs.vanish.rows.map((r: number[]) => r[1]);
  await at('Film').fill('1000');
  await expect(at('Say')).toContainText('Nearly all of their energy has gone off');
  expect(await read('Right')).toBeCloseTo(100 * energy.at(-1) / energy[0], -.5);
  await expect(at('Gone')).toHaveText(`${(100 - 100 * energy.at(-1) / energy[0]).toFixed(0)}%`);
  await at('Who').selectOption('alike');
  const before = await looks();
  await at('Film').fill('700');
  await expect(at('Say')).toContainText('They have melted into one');
  expect(await looks()).not.toBe(before);
  expect(await read('Right')).toBeGreaterThan(90);
  await at('Who').selectOption('stay');
  await at('Film').fill('700');
  await expect(at('Say')).toContainText('A lump without a charge stays');
  // From far off they do as Coulomb's law says, and nearer than about 9 pm two alike pull each other in.
  expect(await read('Within')).toBeLessThan(12);
  await expect(at('Turn')).toHaveText('9');
  const still = await looks();
  await at('Play').click();
  await expect.poll(looks, slow).not.toBe(still);
  await at('Play').click();
  // Each part has a link of its own
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/meet/alike');
  await expect(at('Who')).toHaveValue('alike');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('an electron stays upright after a light knock, tumbles after a hard one, and gives up its spin if it rubs, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { set, films, checks } = JSON.parse(await readFile(new URL('topple.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blTopple${id}`);
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const spin = (row: number[]) => Math.hypot(...['jx', 'jy', 'jz'].map(k => row[set.rows.indexOf(k)]));
  const left = (name: string) => (100 * spin(films[name].rows.at(-1)) / spin(films[name].before)).toFixed(0) + '%';
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/topple/hard');
  await expect(page.locator('#blTitle')).toHaveText('Can our electron lose its spin?');
  // With reduced motion each film stands at its end. This one has fallen over, and goes on turning.
  await expect(at('Say')).toContainText('It is still tumbling');
  await expect(at('Left')).toHaveText(left('hard'));
  const hard = await looks();
  await at('Film').fill('0');
  await expect(at('Left')).toHaveText('100%');
  await expect(at('Say')).toContainText('Its charge sits at one end');
  await expect.poll(looks, slow).not.toBe(hard);
  await at('LightShow').click();
  await expect(at('Say')).toContainText('it is upright, and has kept');
  await expect(at('Left')).toHaveText(left('light'));
  // If it rubs, hardly any of its spin is left.
  await at('RubbedShow').click();
  await expect(at('Top')).toContainText('something that takes its spin');
  await expect(at('Say')).toContainText('lighter');
  await expect(at('Left')).toHaveText(left('rubbed'));
  expect(parseFloat(left('rubbed'))).toBeLessThan(parseFloat(left('hard')) / 2);
  await at('StrongShow').click();
  await expect(at('Top')).toContainText('4.6 times as strong');
  await expect(at('Say')).toContainText('It hasn’t toppled');
  // The picture turns under the arrow keys, and moves when we press Play.
  const front = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks()).not.toBe(front);
  // The film goes on, and not just the specks in it
  await at('Film').fill('0');
  const time = async () => parseFloat(await at('Right').innerText());
  expect(await time()).toBe(0);
  await at('Play').click();
  await expect.poll(time, slow).toBeGreaterThan(20);
  await at('Play').click();
  // Everything that the charts draw on is in the file that one can save
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const [saved] = await Promise.all([page.waitForEvent('download'), page.locator('#blCSV').click()]);
  const lines = (await readFile(await saved.path(), 'utf8')).split(/\r?\n/), over = lines.filter(line => line.startsWith('spin_over_time,'));
  for (const run of ['knock_0.6', 'slow_rubbing', 'grid_coarse', 'grid_finest']) expect(over.filter(line => line.split(',')[1] === run).length).toBeGreaterThan(5);
  expect(new Set(lines.filter(line => line.startsWith('spin_after_a_knock,rules,')).map(line => line.split(',').slice(4, 6).join('/')))).toEqual(new Set(['2.5/3', '1/8', '6/8']));
  // One line in the chart for each grid, and the texts have their numbers.
  await expect(at('GridsKey').locator('span')).toHaveCount(checks.length - 1);
  for (const id of ['Why', 'Gone', 'Who', 'Fine']) await expect(at(id)).toContainText(/\d/);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/topple/light');
  await expect(at('LightShow')).toHaveAttribute('aria-pressed', 'true');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a wave that turns polarises the aether, and so it is a charge, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { set, still, films, pushes, lines, strong } = JSON.parse(await readFile(new URL('polarise.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blPolarise${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  // The card on the front page shows the usual one, whatever is set in the lab later on.
  const card = () => page.locator('.blCard[href="#ball/polarise/minus"] canvas').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  const cover = await card();
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/polarise/minus');
  await expect(page.locator('#blTitle')).toHaveText('What polarises the aether?');
  await expect(at('Left')).toHaveText(`${still.pm.toFixed(2)} pm`);
  await expect(at('Right')).toHaveText(still.g.toFixed(2));
  await expect(at('Say')).toContainText('That is a minus charge');
  // Turned the other way it is a positron. If it only swings, it has no charge.
  const electron = await looks('Stage'), marked = await looks('Map');
  await at('Plus').click();
  await expect(at('Say')).toContainText('That is a plus charge');
  expect(await looks('Stage')).not.toBe(electron);
  await at('Swing').click();
  await expect(at('Say')).toContainText('It has no charge');
  await expect(at('Right')).toHaveText('0');
  expect(await looks('Map')).not.toBe(marked);
  await at('Minus').click();
  expect(await looks('Map')).toBe(marked);
  // Other rules are worked out on the spot, and come out as in the long sums.
  const other = lines.find((q: { pull: number; firm: number }) => q.pull === 10 && q.firm === .5);
  await at('Pull').fill('10');
  await at('Firm').fill('5');
  await expect(at('Left')).toHaveText(`${other.pm.toFixed(2)} pm`);
  await expect(at('Right')).toHaveText(other.g.toFixed(2));
  const heavy = strong.find((q: { pull: number; firm: number; charge: number }) => q.pull === 10 && q.firm === .5 && Math.round(q.charge) === 8);
  await at('Charge').fill('8');
  await expect(at('Left')).toHaveText(`${heavy.pm.toFixed(2)} pm`);
  await expect(at('Say')).toContainText('and so it is bigger');
  await at('Charge').fill('0.5');
  await expect(at('Say')).toContainText('a hair smaller');
  // With nine times the charge ours would weigh less if it ran free, but it is still there.
  await at('Usual').click();
  await at('Charge').fill('9');
  await expect(at('Say')).toContainText('not for good');
  await expect(at('Left')).toHaveText(`${strong.find((q: { pull: number; charge: number }) => q.pull === set.pull && Math.round(q.charge) === 9).pm.toFixed(2)} pm`);
  // If they hardly act on each other, nothing holds the wave.
  await at('Charge').fill('1');
  await at('Pull').fill('4');
  await at('Firm').fill('8');
  await expect(at('Left')).toHaveText('–');
  await expect(at('Say')).toContainText('nothing holds the wave');
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  expect(await card()).toBe(cover);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/polarise/minus');
  await at('Usual').click();
  await expect(at('Left')).toHaveText(`${still.pm.toFixed(2)} pm`);
  await at('Ball').fill('4.6');
  await expect(at('BallOut')).toHaveText('4.6 pm');
  // The picture turns under the arrow keys.
  const front = await looks('Stage');
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Stage')).not.toBe(front);
  // In the flat world the wheels are wound when the charges part, and all is as before once they are together again.
  await expect(at('FlatSay')).toContainText('Now they cancel');
  await at('Split').click();
  await expect(at('FlatSay')).toContainText('wherever you drag them', slow);
  const plain = await looks('Flat');
  await at('Wheels').click();
  await expect(at('Wheels')).toHaveAttribute('aria-pressed', 'true');
  expect(await looks('Flat')).not.toBe(plain);
  await at('Join').click();
  await expect(at('FlatSay')).toContainText('Now they cancel', slow);
  // With reduced motion each film stands at its end.
  const left = (name: string) => (100 * films[name].rows.at(-1)[set.rows.indexOf('count')]).toFixed(0) + '%';
  for (const [name, button, words] of [['even', 'EvenShow', 'It stays whole'], ['half', 'HalfShow', 'has torn off'], ['twist', 'TwistShow', 'has torn off'], ['apart', 'ApartShow', 'too much for it']] as const) {
    await at(button).click();
    await expect(at(button)).toHaveAttribute('aria-pressed', 'true');
    await expect(at('Kept')).toHaveText(left(name));
    await expect(at('FilmSay')).toContainText(words);
  }
  const over = await looks('Film');
  await at('Seek').fill('0');
  await expect(at('Kept')).toHaveText('100%');
  await expect(at('SeekOut')).toHaveText('0 zs');
  await expect.poll(() => looks('Film'), slow).not.toBe(over);
  // The texts have their numbers, and the charts something on them.
  for (const id of ['MapSay', 'MapMore', 'Two', 'Fine']) await expect(at(id)).toContainText(/\d/);
  await expect(at('Rows').locator('tr')).toHaveCount(9);
  for (const id of ['Line', 'Counts', 'Map', 'Loose', 'Pulse']) expect(await at(id).evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(true);
  // The weakly bound branch matches the real electron's magnetic moment at the cost of swelling to 11-15 pm.
  await expect(at('LooseRadius')).toHaveText('14.21 pm');
  await expect(at('LooseBind')).toHaveText('+212.4 eV');
  await expect(at('PulseSay')).toContainText('99.75%');
  await at('LooseFirm').fill('11');
  await expect(at('LooseRadius')).toHaveText('11.17 pm');
  await expect(at('LooseBind')).toContainText('−13.4 eV');
  await expect(at('LooseSay')).toContainText('turns negative');
  // And so has the file that one can save.
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const [saved] = await Promise.all([page.waitForEvent('download'), page.locator('#blCSV').click()]);
  const rows = (await readFile(await saved.path(), 'utf8')).split(/\r?\n/), starts = (text: string) => rows.filter(line => line.startsWith(text)).length;
  expect(starts('polarises_the_aether,half,')).toBe(films.half.rows.length);
  expect(starts('wave_in_its_own_hole,')).toBe(lines.length + strong.length + 1);
  expect(starts('wave_after_a_push,')).toBeGreaterThan(pushes.length);
  expect(starts('weak_branch,')).toBe(13);
  expect(starts('weak_branch_pulse,')).toBe(122);
  // A link can open one of the films or the weakly bound branch.
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/polarise/loose');
  await expect(at('Loose')).toBeInViewport();
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/polarise/even');
  await expect(at('EvenShow')).toHaveAttribute('aria-pressed', 'true');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('pairs that turn right round once hold exactly one charge in a full aether, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { sharp, pushes, hard, gaps, others, ball } = JSON.parse(await readFile(new URL('whole.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blWhole${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/whole/one');
  await expect(page.locator('#blTitle')).toHaveText('Why is every charge the same?');
  await expect(at('Left')).toHaveText('1.00');
  await expect(at('Right')).toHaveText('−1.00');
  await expect(at('Say')).toContainText('an electron’s charge');
  // As much of a turn as we choose holds as much of a charge, and one the other way is a positron.
  for (const [pick, charge, words] of [['Quarter', '−0.25', '25% of the way round'], ['Half', '−0.50', 'must go back or go on'], ['Two', '−2.00', 'exactly two charges'], ['Back', '+1.00', 'a positron’s charge']] as const) {
    await at(pick + 'Pick').click();
    await expect(at(pick + 'Pick')).toHaveAttribute('aria-pressed', 'true');
    await expect(at('Right')).toHaveText(charge);
    await expect(at('Say')).toContainText(words);
  }
  // A turn that is too sharp holds nothing, and what is missing is always a whole one.
  await at('OnePick').click();
  const wide = await looks('Ladder');
  for (const [width] of sharp.filter((q: number[]) => q[0] === .4 || q[0] === .8)) {
    await at('Wide').fill(String(width));
    await expect(at('Right')).toHaveText('0');
    await expect(at('Say')).toContainText('No charge gathers');
  }
  expect(await looks('Ladder')).not.toBe(wide);
  await at('Wide').fill('1');
  await expect(at('Right')).toHaveText('−1.00');
  await at('Far').fill('1.5');
  await expect(at('Right')).toHaveText('−0.50');
  await expect(at('Say')).toContainText('always a whole one that is missing');
  // With reduced motion each film stands at its end. The turn is whole, and the wave in a hole has lost what the long run says.
  for (const [way, button] of [['half', 'HalfGo'], ['apart', 'ApartGo']]) {
    await at(button).click();
    await expect(at('FilmSay')).toContainText('still has its whole charge', slow);
    expect(Math.abs(parseFloat((await at('LeftBig').innerText()).replace('−', '-')) + 1)).toBeLessThan(.05);
    const lost = pushes.find((q: { kind: string; way: string; push: number }) => q.kind === 'hole' && q.way === way && q.push === .2).left;
    expect(Math.abs(parseFloat(await at('RightBig').innerText()) / 100 - lost)).toBeLessThan(.04);
  }
  const pushed = await looks('Film');
  await at('AlikeGo').click();
  await expect(at('FilmSay')).toContainText('on the far side', slow);
  await expect(at('Hard')).toBeDisabled();
  for (const side of ['LeftBig', 'RightBig']) expect(Math.abs(parseFloat((await at(side).innerText()).replace('−', '-')) + 1)).toBeLessThan(.1);
  expect(await looks('Film')).not.toBe(pushed);
  await at('OtherGo').click();
  await expect(at('FilmSay')).toContainText('has undone the other', slow);
  // With the keyboard, or a finger, one can put a plus charge there. With reduced motion we see at once what it does.
  const alone = await looks('Film');
  await at('Film').focus();
  await page.keyboard.press('Enter');
  await expect(at('FilmSay')).toContainText('a plus charge at your finger');
  const placed = await looks('Film');
  expect(placed).not.toBe(alone);
  await page.keyboard.press('ArrowLeft');
  const moved = await looks('Film');
  expect(moved).not.toBe(placed);
  await page.keyboard.press('Enter');
  await expect(at('FilmSay')).not.toContainText('at your finger');
  expect(await looks('Film')).not.toBe(moved);
  await at('Film').hover();
  await page.mouse.down();
  await expect(at('FilmSay')).toContainText('a plus charge at your finger');
  await page.mouse.up();
  await expect(at('FilmSay')).not.toContainText('at your finger');
  // The ball holds itself only if the pairs don't feel waves that are too fast.
  await at('Best').click();
  await expect(at('BallSay')).toContainText('it holds itself');
  await expect(at('SizeOut')).toHaveText('1.2 ħ/mc');
  const small = await looks('Ball');
  await at('Swell').click();
  await expect(at('BallSay')).toContainText('has sunk below zero');
  expect(await looks('Ball')).not.toBe(small);
  await at('Reach').fill(String(ball.reach.length - 1));
  await expect(at('BallSay')).toContainText('Then nothing holds it');
  const front = await looks('Ball');
  await at('Ball').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Ball')).not.toBe(front);
  // The texts have their numbers, and the charts something on them.
  for (const id of ['Harm', 'GapSay', 'Rules', 'Fine']) await expect(at(id)).toContainText(/\d/);
  await expect(at('Rows').locator('tr')).toHaveCount(7);
  for (const id of ['Track', 'Harms', 'Gaps', 'Sinks']) expect(await at(id).evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(true);
  // And so has the file that one can save.
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const [saved] = await Promise.all([page.waitForEvent('download'), page.locator('#blCSV').click()]);
  const rows = (await readFile(await saved.path(), 'utf8')).split(/\r?\n/), starts = (text: string) => rows.filter(line => line.startsWith(text)).length;
  expect(starts('charge_of_a_whole_turn,')).toBe(sharp.length + 1);
  expect(starts('whole_turn_or_hole_after_a_push,')).toBe(pushes.length + hard.length + 1);
  expect(starts('two_whole_turns,')).toBe(gaps.length + 1);
  expect(starts('whole_turn_other_rules,')).toBe(others.length + 1);
  expect(starts('ball_that_turns_over,')).toBe(ball.rows.length + 1);
  // Press on a film, and there is a plus charge at your finger that pulls the electron.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/whole/push');
  await expect(at('HalfGo')).toHaveAttribute('aria-pressed', 'true');
  await at('Film').scrollIntoViewIfNeeded();
  const box = (await at('Film').boundingBox())!;
  await page.mouse.move(box.x + .8 * box.width, box.y + .3 * box.height);
  await page.mouse.down();
  const held = await looks('Film');
  await expect.poll(() => looks('Film'), slow).not.toBe(held);
  await expect(at('FilmSay')).toContainText('a plus charge at your finger');
  await page.mouse.up();
  await expect(at('FilmSay')).not.toContainText('at your finger', slow);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a wave stays on a line in the pairs, and fits on a loop only after two rounds, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { set, flat, rounds, hold, shapes, plain, films } = JSON.parse(await readFile(new URL('loop.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blRail${id}`);
  const pick = (box: string, k: string) => at(box).locator(`[data-k="${k}"]`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const share = async (id: string) => parseFloat(await at(id).innerText()) / 100;
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/loop/ring');
  await expect(page.locator('#blTitle')).toHaveText('What could hold Williamson’s loop?');
  // With reduced motion each run stands at its end. The wave stays on the loop one way only, and as the long run says.
  await expect(at('Say')).toContainText('It follows the loop round every bend', slow);
  expect(Math.abs(await share('Left') - flat.runs.along.at(-1)[2])).toBeLessThan(.02);
  await expect(at('Right')).toHaveText('2.5');
  const ring = await looks('Stage');
  await pick('Ways', 'against').click();
  await expect(at('Say')).toContainText('It can’t stay', slow);
  expect(await share('Left')).toBeLessThan(.06);
  await expect(at('Right')).toHaveText('–');
  await pick('Ways', 'step').click();
  await expect(at('Say')).toContainText('With nothing to hold it', slow);
  expect(await share('Left')).toBeLessThan(.08);
  for (const shape of ['heart', 'clover']) {
    await pick('Shapes', shape).click();
    await expect(pick('Shapes', shape)).toHaveAttribute('aria-pressed', 'true');
    await expect(at('Say')).toContainText('It follows the loop round every bend', slow);
    expect(await share('Left')).toBeGreaterThan(.8);
  }
  // Draw a loop of your own. A mere dot isn't one.
  await pick('Shapes', 'own').click();
  await expect(at('Say')).toContainText('Draw any loop you like');
  await at('Stage').scrollIntoViewIfNeeded();
  const box = (await at('Stage').boundingBox())!, go = (x: number, y: number) => page.mouse.move(box.x + x * box.width, box.y + y * box.height, { steps: 8 });
  await page.mouse.move(box.x + .5 * box.width, box.y + .5 * box.height);
  await page.mouse.down();
  await page.mouse.up();
  await expect(at('Say')).toContainText('Draw any loop you like');
  await page.mouse.move(box.x + .3 * box.width, box.y + .3 * box.height);
  await page.mouse.down();
  for (const [x, y] of [[.5, .2], [.75, .35], [.7, .7], [.5, .6], [.3, .75], [.22, .5], [.3, .3]] as const) await go(x, y);
  await page.mouse.up();
  await expect(at('Say')).toContainText('of it is still there', slow);
  await expect(pick('Shapes', 'own')).toHaveAttribute('aria-pressed', 'true');
  expect(await share('Left')).toBeGreaterThan(.6);
  expect(await looks('Stage')).not.toBe(ring);
  // It fits after two rounds, and not after one.
  const half = await looks('Rounds');
  for (const [waves, words] of [['0.5', 'one whole wave in two rounds'], ['1', 'the second round wipes out the first'], ['1.5', 'three waves in two rounds'], ['2', 'the second round wipes out the first']] as const) {
    await at('Halves').locator(`[data-e="${waves}"]`).click();
    await expect(at('RoundsSay')).toContainText(words);
  }
  expect(await looks('Rounds')).not.toBe(half);
  await at('Energy').fill('1.8');
  await expect(at('RoundsSay')).toContainText('It doesn’t fit');
  await expect(at('Rounded')).toContainText((rounds.at(-1)[1][0][1] * rounds.at(-1)[0]).toFixed(2));
  // Full space: the films agree with their numbers.
  for (const [way, words] of [['along', 'It has been round 4.0 times'], ['against', 'The line has no place'], ['step', 'With nothing to hold it']] as const) {
    await pick('Films', way).click();
    await expect(at('SpaceSay')).toContainText(words);
    await expect(at('SpaceLeft')).toHaveText((100 * films[way].rows[films[way].film.length - 1][2]).toFixed(0) + '%');
  }
  await pick('Films', 'along').click();
  await at('Time').fill('12');
  await expect(at('SpaceRight')).toHaveText('0.5');
  const front = await looks('Space');
  await at('Space').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Space')).not.toBe(front);
  // How big an electron would be depends on what the line costs.
  for (const [cost, radius, magnet, words] of [['long', '0.386 pm', '1.00', 'what Dirac says an electron’s is'], ['wide', '0.290 pm', '0.75', 'a quarter too weak'], ['none', '0.194 pm', '0.50', 'nothing holds it there']] as const) {
    await pick('Costs', cost).click();
    await expect(at('WideOut')).toHaveText(radius);
    await expect(at('Magnet')).toHaveText(magnet);
    await expect(at('SizeSay')).toContainText(words);
    expect(Math.abs(parseFloat(await at('Mass').innerText()) - 511)).toBeLessThan(4);
  }
  await pick('Costs', 'long').click();
  await at('Wide').fill('0.2');
  await expect(at('SizeSay')).toContainText('so the loop grows');
  await at('Wide').fill('0.8');
  await expect(at('SizeSay')).toContainText('so the loop shrinks');
  // With the whole sea, it depends on how we count. If fast waves count for less, the loop can hold itself.
  const least = Math.min(...hold.map((q: { wave: number; sea: number[] }) => q.wave + q.sea[0]!));
  await expect(at('HoldSay')).toContainText(`${(100 * least).toFixed(0)}% of what a free wave does, so it holds itself`);
  await at('Reach').fill(String(set.reach.length - 1));
  await expect(at('HoldSay')).toContainText('Then nothing holds it');
  const soft = await looks('Weigh');
  // If every wave counts in full, it can't.
  await pick('Counts', 'plain').click();
  await expect(pick('Counts', 'plain')).toHaveAttribute('aria-pressed', 'true');
  for (const [i, q] of (plain.loop as { limit: number; least: number; rows: number[][] }[]).entries()) {
    await at('Reach').fill(String(i));
    await expect(at('ReachOut')).toHaveText(`${q.limit.toFixed(1)} mc`);
    await expect(at('HoldSay')).toContainText(`it weighs ${q.rows[0]![1]!.toFixed(2)} mc², more than the ${q.least.toFixed(2)} of a free wave`);
  }
  expect(await looks('Weigh')).not.toBe(soft);
  await pick('Counts', 'soft').click();
  await expect(at('HoldSay')).toContainText('so it holds itself');
  // The texts have their numbers, and the charts something on them.
  for (const id of ['Mind', 'Fine']) await expect(at(id)).toContainText(/\d/);
  await expect(at('Rows').locator('tr')).toHaveCount(8);
  for (const id of ['Track', 'Fit', 'SpaceTrack', 'Size', 'Curve', 'Weigh']) expect(await at(id).evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(true);
  // And so has the file that one can save.
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const [saved] = await Promise.all([page.waitForEvent('download'), page.locator('#blCSV').click()]);
  const rows = (await readFile(await saved.path(), 'utf8')).split(/\r?\n/), starts = (text: string) => rows.filter(line => line.startsWith(text)).length;
  expect(starts('flat_loop,')).toBe(3 * flat.runs.along.length + 1);
  expect(starts('line_in_space,')).toBe(3 * films.along.rows.length + 1);
  expect(starts('waves_on_a_ring,')).toBe(rounds.reduce((n: number, q: [number, unknown[]]) => n + q[1].length, 0) + 1);
  expect(starts('loop_in_the_sea,')).toBe(hold.length + shapes.length + 1);
  expect(starts('plain_sums,')).toBe([...plain.loop, ...plain.ball].reduce((n: number, q: { rows: unknown[] }) => n + q.rows.length, 0) + 1);
  // A link can go right to the second way of counting. The finer run has no film, so a link to it changes nothing.
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/loop/plain');
  await expect(at('HoldSay')).toContainText('Now the loop has no best size');
  await expect(at('Weigh')).toBeInViewport();
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/loop/fine');
  await expect(pick('Films', 'along')).toHaveAttribute('aria-pressed', 'true');
  // With motion the wave runs by itself, and one can stop it.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/loop/heart');
  await at('Stage').scrollIntoViewIfNeeded();
  await expect(at('Play')).toContainText('Pause');
  const early = await looks('Stage');
  await expect.poll(() => looks('Stage'), slow).not.toBe(early);
  await at('Play').click();
  await expect(at('Play')).toHaveText('▶ Play');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('The aether rings at twice the weight that its pairs give, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const { set, real } = JSON.parse(await readFile(new URL('chime.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blChime${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/chime');
  await expect(page.locator('#blTitle')).toHaveText('Can the aether ring?');
  // Wherever we let go, they ring at twice the weight that they give, in the aether and in a metal.
  for (const kind of ['metal', 'aether']) {
    await at('Kind').locator(`[data-k="${kind}"]`).click();
    for (const start of ['0.6', '0.9', '1.2']) {
      await at('Start').fill(start);
      await expect.poll(() => at('StartOut').innerText()).toBe(`${Math.round(100 * +start)}%`);
      expect(Math.abs(parseFloat(await at('Rate').innerText()) - 2)).toBeLessThan(0.02);
    }
    await expect(at('BallSay')).toContainText(kind === 'metal' ? 'dies away' : 'hardly gets any smaller');
  }
  await at('Start').fill('1');
  await expect.poll(() => at('Rate').innerText()).toBe('no rate');
  let picture = await looks('Ball');
  await at('Ball').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Ball')).not.toBe(picture);
  // The heaviest thing decides at which energy.
  await expect(at('Ring')).toHaveText(`${real[0][0].toFixed(1)} GeV`);
  await expect(at('Read')).toHaveText(`${set.read.ring[0].toFixed(1)} GeV`);
  picture = await looks('Line');
  await at('Need').click();
  await expect(at('Ring')).toHaveText('125.1 GeV');
  await expect(at('LineSay')).toContainText('This is what it would take');
  expect(await looks('Line')).not.toBe(picture);
  await at('Top').fill('100');
  await expect.poll(() => at('Ring').innerText()).toBe('200.0 GeV');
  await at('Real').click();
  await expect(at('LineSay')).toContainText('2.76 times too high');
  await expect(at('Holds').locator('tr')).toHaveCount(4);
  // Longer-range pull: running electricity lowers the ring only to 319.6 GeV, and even the critical edge stops at 204.0 GeV.
  await expect(at('ReachRing')).toHaveText('319.6 GeV');
  await expect(at('Pull')).toHaveValue('2');
  await expect(at('ReachSay')).toContainText('322.9 GeV');
  await at('ReachPicks').locator('[data-k="critical"]').click();
  await expect(at('ReachRing')).toHaveText('204.0 GeV');
  await expect(at('Pull')).toHaveValue('31');
  await expect(at('ReachTune')).toHaveText('3.91%');
  await at('ReachPicks').locator('[data-k="local"]').click();
  await expect(at('ReachRing')).toHaveText('345.0 GeV');
  await expect(at('Pull')).toHaveValue('0');
  await at('ReachPicks').locator('[data-k="electric"]').click();
  await expect(at('ReachRing')).toHaveText('319.6 GeV');
  await expect(at('Pull')).toHaveValue('2');
  await at('ReachPicks').locator('[data-k="critical"]').click();
  await expect(at('Pull')).toHaveValue('31');
  await expect(page.locator('#blView_chime')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/chime/metal');
  await expect(at('Ball')).toBeInViewport();
  picture = await looks('Ball');
  await expect.poll(() => looks('Ball'), { timeout: 60_000 }).not.toBe(picture);
  for (const [part, id] of [['energy', 'Line'], ['hold', 'Hold'], ['partner', 'Circle'], ['ways', 'Ways'], ['reach', 'Reach']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/chime/' + part);
    await expect(at(id)).toBeInViewport();
    if (part === 'reach') await expect(at('Pull')).toHaveValue('2');
  }
  const axes = at('Ranges').locator('.axis');
  await expect(axes).toHaveCount(8);
  const intervals = await axes.evaluateAll(nodes => nodes.map(node => {
    const bar = getComputedStyle(node, '::before');
    const dot = getComputedStyle(node, '::after');
    const ratio = (offset: string) => 0.6 + 0.8 * parseFloat(offset) / node.getBoundingClientRect().width;
    return [ratio(bar.left), ratio(dot.left), 2 - ratio(bar.right)];
  }));
  const readings = set.read.hold.flatMap((row: unknown[]) => row.slice(2)) as number[][];
  readings.forEach(([v, down, up], i) => {
    [v - down, v, v + up].forEach((value, j) => expect(intervals[i][j]).toBeCloseTo(value, 3));
  });
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Two electrons that change places turn their wave upside down, and helium fits with nothing adjusted, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { set, levels } = JSON.parse(await readFile(new URL('swap.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blSwap${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/swap');
  await expect(page.locator('#blTitle')).toHaveText('Why do two electrons keep apart?');
  // To change places leaves the same behind as to turn once. After two of either, the row comes free.
  const now = async (bound: string, wave: string) => {
    await expect(at('Bound')).toHaveText(bound);
    await expect(at('Wave')).toHaveText(wave);
  };
  await now('free', 'as before');
  const rest = await looks('Row');
  await at('Go').click();
  await now('wound up', 'upside down');
  expect(await looks('Row')).not.toBe(rest);
  await at('Go').click();
  await now('free', 'as before');
  await at('Fresh').click();
  await at('Turn').click();
  await now('wound up', 'upside down');
  await at('Go').click();
  await now('free', 'as before');
  await expect(at('WaveNote')).toHaveText('places changed once, left one turned once');
  await expect(at('Moves').locator('strong')).toHaveCount(2);
  await at('Row').focus();
  let picture = await looks('Row');
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Row')).not.toBe(picture);
  // Helium: what we work out next to what was read.
  for (const [i, state] of ['alike', 'opposite'].entries()) {
    await at('State').locator(`[data-k="${state}"]`).click();
    await expect(at('Ours')).toHaveText(`${levels['2'][i].toFixed(2)} eV`);
    await expect(at('Found')).toHaveText(`${set.read.levels['2'][i].toFixed(2)} eV`);
    expect(Math.abs(levels['2'][i] / set.read.levels['2'][i] - 1)).toBeLessThan(1 / 9000);
  }
  await expect(at('Near')).toContainText('2.0%');
  picture = await looks('Map');
  await at('State').locator('[data-k="alike"]').click();
  await expect(at('Near')).toContainText('0.23%');
  await expect(at('AtomSay')).toContainText('never just as far out');
  expect(await looks('Map')).not.toBe(picture);
  // The first electron can be moved with the slider, by keys and by hand.
  await at('First').fill('3');
  await expect.poll(() => at('FirstOut').innerText()).toBe('0.159 nm');
  await at('Atom').focus();
  await page.keyboard.press('ArrowUp');
  await expect.poll(() => at('FirstOut').innerText()).toBe('0.164 nm');
  const box = (await at('Atom').boundingBox())!;
  await page.mouse.click(box.x + box.width / 2 + 40, box.y + box.height / 2);
  await expect.poll(() => at('FirstOut').innerText()).not.toBe('0.164 nm');
  await at('State').locator('[data-k="bottom"]').click();
  await expect(at('OursNote')).toContainText(`${levels['2'][2].toFixed(2)} eV`);
  await expect(at('Levels').locator('tr')).toHaveCount(3);
  await expect(page.locator('#blView_swap')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  for (const part of ['places', 'turn']) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/swap/' + part);
    await expect(at('Row')).toBeInViewport();
    await expect(at('Wave')).toHaveText('upside down', slow);
  }
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/swap/opposite');
  await expect(at('Atom')).toBeInViewport();
  await expect(at('State').locator('[data-k="opposite"]')).toHaveAttribute('aria-pressed', 'true');
  picture = await looks('Atom');
  await expect.poll(() => looks('Atom'), slow).not.toBe(picture);
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/swap/out');
  await expect(at('Out')).toBeInViewport();
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('A whole turn in full space twists light, holds one electron on each line of a magnet, and is no electron, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { set } = JSON.parse(await readFile(new URL('wall.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blWall${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat((await at(id).innerText()).replace(/,/g, ''));
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/wall');
  await expect(page.locator('#blTitle')).toHaveText('Can the pairs turn right round in full space?');
  // Each whole turn twists the light by 1/137, however thick the wall is.
  const degrees = (turns: number) => `${(turns * set.alpha * 180 / Math.PI).toFixed(2)}°`;
  await expect(at('Twist')).toHaveText(degrees(1));
  let picture = await looks('See');
  for (const turns of ['0.5', '2', '1']) {
    await at('Turns').locator(`[data-k="${turns}"]`).click();
    await expect(at('Twist')).toHaveText(degrees(+turns));
    expect(await looks('See')).not.toBe(picture);
    picture = await looks('See');
  }
  await at('Thick').fill('0.3');
  await expect.poll(() => looks('See')).not.toBe(picture);
  await expect(at('Twist')).toHaveText(degrees(1));
  await at('See').focus();
  picture = await looks('See');
  await page.keyboard.press('ArrowLeft');
  expect(await looks('See')).not.toBe(picture);
  // One electron on each line, unless the turn is too sharp. The other way round they are positrons.
  await expect(at('Held')).toHaveText('7 electrons');
  await at('Lines').fill('12');
  await expect(at('Held')).toHaveText('12 electrons');
  await at('Back').click();
  await expect(at('Held')).toHaveText('12 positrons');
  await at('Back').click();
  const rungs = await looks('Rungs');
  await at('Wide').fill('0.3');
  await expect(at('Held')).toHaveText('nothing');
  await expect(at('MagnetSay')).toContainText('turn so sharply that no wave can follow');
  await expect.poll(() => looks('Rungs')).not.toBe(rungs);
  await at('Wide').fill('2');
  await at('Lines').fill('0');
  await expect(at('Held')).toHaveText('nothing');
  await at('Lines').fill('7');
  // Two flashes turn the dials only if they don't swing along the same line.
  await expect(at('MeetSay')).toContainText('The two flashes swing crosswise');
  const meet = await looks('Meet');
  await at('Cross').fill('0');
  await expect(at('MeetSay')).not.toContainText('crosswise');
  await expect.poll(() => looks('Meet')).not.toBe(meet);
  // On a ring the electron's own magnet has a small part of a line only, and a whole one weighs too much.
  expect(await number('Pay')).toBeGreaterThan(100);
  const ring = await number('Pay');
  await at('Size').fill('1');
  await expect.poll(() => number('Pay')).toBeLessThan(ring / 10);
  await at('Thin').fill('-6');
  await expect(at('Own')).toContainText('1/');
  // A magnet tips the pairs, but only Fleming's proton family would make an electron heavy enough.
  await expect(at('TipSay')).toContainText('too light, even where the lines are as close as Planck’s length');
  const tip = await looks('Tip');
  await at('Hide').click();
  await expect(at('TipSay')).toContainText('too much');
  expect(await looks('Tip')).not.toBe(tip);
  await at('Hide').click();
  await at('Set').locator('[data-k="both"]').click();
  await expect(at('TipSay')).toContainText('too heavy');
  await at('Apart').fill('1');
  await expect(at('TipSay')).toContainText('This would be right');
  await expect(page.locator('#blView_wall')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  for (const [part, id] of [['turn', 'See'], ['magnet', 'Magnet'], ['meet', 'Meet'], ['ring', 'Ring']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/wall/' + part);
    await expect(at(id!)).toBeInViewport();
    const now = await looks(id!);
    await expect.poll(() => looks(id!), slow).not.toBe(now);
  }
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/wall/read');
  await expect(at('Read')).toBeInViewport();
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/wall/protons');
  await expect(at('Tip')).toBeInViewport();
  await expect(at('TipSay')).toContainText('This would be right');
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Pairs in real light go round as it turns, fit what was read, and weigh what they weigh outside, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { off, fit } = JSON.parse(await readFile(new URL('flash.json', lab), 'utf8'));
  const { ends } = JSON.parse(await readFile(new URL('strength.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blFlash${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat((await at(id).innerText()).replace(/,/g, ''));
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/flash');
  await expect(page.locator('#blTitle')).toHaveText('What is inside a flash of light?');
  // The pairs go round as the light turns, and in light that swings straight they don't.
  await expect(at('FlySay')).toContainText('go round each other to the right');
  let picture = await looks('Fly');
  for (const [way, says] of [['-1', 'go round each other to the left'], ['0', 'open along a line and close again']]) {
    await at('Way').locator(`[data-k="${way}"]`).click();
    await expect(at('FlySay')).toContainText(says!);
    expect(await looks('Fly')).not.toBe(picture);
    picture = await looks('Fly');
  }
  await at('Fly').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Fly')).not.toBe(picture);
  // The finer one looks, the more of the flash is pairs.
  const share = await number('Part');
  const wide = await looks('Wide');
  await at('Fine').fill('2.5');
  await expect.poll(() => number('Part')).toBeGreaterThan(2 * share);
  expect(await looks('Wide')).not.toBe(wide);
  // The readings fit pairs that weigh what a muon weighs.
  await expect(at('Off')).toHaveText(off.toFixed(0));
  await expect(at('Best')).toHaveText(`${(1000 * fit[0]).toFixed(0)} MeV`);
  await expect(at('HeldSay')).toContainText('This is what a real muon weighs');
  const held = await looks('Held');
  await at('Weigh').fill('0');
  await expect(at('HeldSay')).toContainText('That doesn’t fit');
  expect(await number('Off')).toBeGreaterThan(off + 40);
  await expect(at('None')).toHaveText(await at('Off').innerText());
  expect(await looks('Held')).not.toBe(held);
  await at('Weigh').fill('106');
  for (const k of ['1', '2']) {
    const before = await looks('Held');
    await at('Sharp').locator(`[data-k="${k}"]`).click();
    expect(await looks('Held')).not.toBe(before);
  }
  // Down to the finest, all pairs that were counted make up about half.
  await expect(at('DeepOut')).toHaveText('Planck’s length');
  await expect(at('Counted')).toHaveText(`${(100 * ends.all / 137.036).toFixed(0)}%`);
  await expect(at('Both')).toHaveText(`${(100 * ends.both / 137.036).toFixed(0)}%`);
  await at('Deep').fill('20');
  await expect(at('AllSay')).toContainText('about as far as instruments go');
  expect(await number('Counted')).toBeLessThan(10);
  await expect(page.locator('#blView_flash')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  for (const part of ['right', 'left', 'straight']) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/flash/' + part);
    await expect(at('Fly')).toBeInViewport();
    await expect(at('Play')).toContainText('Pause');
    const now = await looks('Fly');
    await expect.poll(() => looks('Fly'), slow).not.toBe(now);
  }
  for (const [part, id] of [['seen', 'Held'], ['weigh', 'Held'], ['all', 'All']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/flash/' + part);
    await expect(at(id!)).toBeInViewport();
  }
  await expect(at('WeighOut')).toHaveText('0 MeV');
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('A flash of light swings the pairs out and back, an electron turns them right round, and two keep apart, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { alone, trains, chip, pair } = JSON.parse(await readFile(new URL('same.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blSame${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat((await at(id).innerText()).replace(/,/g, ''));
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/same');
  await expect(page.locator('#blTitle')).toHaveText('Are light and an electron the same stuff?');
  // A flash holds as many electrons as positrons, and the further the sticks swing, the more.
  const swing = await number('Electrons');
  expect(swing).toBeGreaterThan(0.4);
  expect(await number('Holes')).toBe(swing);
  const flash = await looks('Row');
  await at('Swing').fill('0.8');
  await expect.poll(() => number('Electrons')).toBeGreaterThan(1.5);
  expect(await number('Holes')).toBe(await number('Electrons'));
  expect(await looks('Row')).not.toBe(flash);
  await at('Swing').fill('0');
  await expect(at('RowSay')).toContainText('the empty aether');
  // A whole turn is one electron and nothing else.
  await at('What').locator('[data-k=electron]').click();
  await expect(at('Electrons')).toHaveText('1');
  await expect(at('Holes')).toHaveText('none');
  await expect(at('Swing')).toBeDisabled();
  expect(alone.soft[0][0]).toBeCloseTo(1, 6);
  // An electron beside a positron turns into a flash as the two come together.
  await at('What').locator('[data-k=pair]').click();
  await expect(at('RowSay')).toContainText('Two whole turns, one each way');
  expect(await number('Electrons')).toBeGreaterThan(0.95);
  await at('Swing').fill('1');
  await expect(at('RowSay')).toContainText('a flash of light');
  await expect(at('Electrons')).toHaveText('0.20');
  await at('Swing').fill('0');
  await expect(at('Electrons')).toHaveText('none');
  const still = await looks('Row');
  await at('Row').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Row')).not.toBe(still);
  // Only soft whole turns leave nothing else behind.
  await expect(at('Leaves')).toHaveText('none');
  await at('Turns').fill('0.5');
  await expect(at('Leaves')).toHaveText(trains.soft[10][2].toFixed(3));
  await at('Turns').fill('1');
  await at('Shape').locator('[data-k=hard]').click();
  await expect(at('Leaves')).toHaveText(trains.hard[20][2].toFixed(3));
  await expect(at('TrainSay')).toContainText('some pairs come along');
  await expect(at('Second')).toHaveText(chip[1][1].toFixed(2));
  // Two in one place cost twice as much as two far apart.
  for (const [apart, cost] of pair.filter((q: number[]) => [0, 2, 12].includes(q[0]!))) {
    await at('Apart').fill(String(apart));
    await expect(at('Times')).toHaveText(`${cost.toFixed(2)} ×`);
  }
  const apart = await looks('Map');
  await at('Apart').fill('0');
  await expect(at('TwoSay')).toContainText('go round twice there');
  expect(await looks('Map')).not.toBe(apart);
  // The smallest flash has as many ways to share its energy as it has steps.
  for (const steps of [1, 8]) {
    await at('Steps').fill(String(steps));
    await expect(at('Share')).toHaveText(String(steps));
  }
  await at('Tight').fill('2');
  await expect(at('Light')).toHaveText('97%');
  await at('Tight').fill('0.3');
  await expect(at('Bare')).toHaveText('92%');
  await expect(page.locator('#blView_same')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  for (const [part, id] of [['flash', 'Row'], ['electron', 'Row'], ['pair', 'Row'], ['smallest', 'Ways']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/same/' + part);
    await expect(at(id!)).toBeInViewport();
    await expect(at('Play')).toContainText('Pause');
    const now = await looks(id!);
    await expect.poll(() => looks(id!), slow).not.toBe(now);
  }
  for (const [part, id] of [['one', 'Extra'], ['read', 'Read'], ['two', 'Map'], ['light', 'Held']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/same/' + part);
    await expect(at(id!)).toBeInViewport();
  }
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Pairs that hold each other tipped give a wave weight, and an electron costs what a missing pair used to give, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { set, need, metal } = JSON.parse(await readFile(new URL('weight.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blHeavy${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat((await at(id).innerText()).replace(/,/g, ''));
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/weight');
  await expect(page.locator('#blTitle')).toHaveText('Why does an electron have weight?');
  // Each part runs at the speed of light, and together they make the speed.
  for (const speed of [0, 0.24, 0.9]) {
    await at('Speed').fill(String(speed));
    await expect(at('Right')).toHaveText(`${Math.round(50 * (1 + speed))}%`);
    expect(await number('Right') + await number('Left')).toBe(100);
  }
  const heavy = await looks('Zig');
  await at('What').locator('[data-k=none]').click();
  await expect(at('Right')).toHaveText('100%');
  await expect(at('Speed')).toBeDisabled();
  await expect(at('ZigSay')).toContainText('it can never rest');
  expect(await looks('Zig')).not.toBe(heavy);
  await at('What').locator('[data-k=flash]').click();
  expect(await number('Right')).toBeLessThan(90);
  await expect(at('Pion')).toHaveText('8,095');
  await expect(at('PionRead')).toHaveText(Math.round(1 / set.read.pion[0]).toLocaleString('en-GB'));
  // The sticks tip above the edge only, and an electron costs their weight at rest and more if it runs.
  await at('Pull').fill('0.8');
  await expect(at('Gives')).toHaveText('none');
  await expect(at('BallSay')).toContainText('nothing has any weight');
  const upright = await looks('Ball');
  await at('Pull').fill('1.5');
  await expect(at('Gives')).toHaveText('68%');
  await expect(at('Cost')).toHaveText('68%');
  const tipped = await looks('Ball');
  expect(tipped).not.toBe(upright);
  await at('Shake').click();
  await expect.poll(() => looks('Ball')).not.toBe(tipped);
  await expect(at('Gives')).toHaveText('68%');
  await at('Put').click();
  await expect(at('Put')).toHaveText('Take the electron out');
  await expect(at('BallSay')).toContainText('taken a pair’s place');
  const rest = await number('Cost');
  expect(rest).toBeGreaterThan(65);
  await at('Push').fill('0.8');
  await expect.poll(() => number('Cost')).toBeGreaterThan(rest + 20);
  const still = await looks('Ball');
  await at('Ball').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Ball')).not.toBe(still);
  // Just above the edge lies the weight of an electron, if the pull reaches far.
  await at('Above').fill(String(Number(Math.log10(need.electron - 1).toFixed(3))));
  await expect(at('Like')).toHaveText('about as much as an electron');
  await expect(at('FarSay')).toContainText('about as much as a real electron');
  await expect(at('Energy')).toContainText('keV');
  for (const [above, says] of [['0.0038', 'not yet as much as a muon'], ['0.0044', 'as much as a muon or a proton'], ['0.0054', 'more than a proton'], ['0.02', 'far more than anything that has been seen']]) {
    await at('Above').fill(String(Number(Math.log10(Number(above)).toFixed(3))));
    await expect(at('FarSay')).toContainText(says!);
  }
  await at('Above').fill('0');
  await expect(at('Like')).toHaveText('far more than anything known');
  await expect(at('Times')).toHaveText(String(Math.round(need.electron * set.edge / set.alpha)));
  await expect(at('Shell').locator('tr')).toHaveCount(3);
  expect(metal).toBeCloseTo(3.528, 2);
  await expect(page.locator('#blView_weight')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  for (const [part, id] of [['flash', 'Zig'], ['zig', 'Zig'], ['weak', 'Ball'], ['tip', 'Ball'], ['put', 'Ball']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/weight/' + part);
    await expect(at(id)).toBeInViewport();
    await expect(at('Play')).toContainText('Pause');
    const now = await looks(id);
    await expect.poll(() => looks(id), slow).not.toBe(now);
  }
  await expect(at('Gives')).toHaveText(/6[78]%/, slow);
  await at('Shake').click();
  await expect(at('BallSay')).toContainText('taken a pair’s place', slow);
  for (const [part, id] of [['far', 'Far'], ['higgs', 'Higgs']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/weight/' + part);
    await expect(at(id)).toBeInViewport();
  }
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Close to many charges the pairs lean more than their share, muons bear that out, and too strong a field tears pairs out, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { set, clouds, heavy, meets, shares, lines } = JSON.parse(await readFile(new URL('lean.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blLean${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat((await at(id).innerText()).replace(/,/g, ''));
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/lean/lead');
  await expect(page.locator('#blTitle')).toHaveText('Do 82 charges do 82 times as much?');
  // The more protons, the more the pairs bring in beyond their share, and about with the cube.
  await expect(at('ManyOut')).toHaveText('82, lead');
  await expect(at('More')).toHaveText(`${(-100 * Math.min(...clouds['82'][1])).toFixed(2)}%`);
  await expect(at('Cube')).toContainText('551,368');
  await expect(at('CoreSay')).toContainText('from far away nobody can tell');
  const lead = await looks('Core'), curve = await looks('Cloud'), depth = await looks('Sink');
  await at('Many').fill('20');
  await expect(at('CoreSay')).toContainText('just as Fleming says');
  expect(await looks('Core')).not.toBe(lead);
  expect(await looks('Cloud')).not.toBe(curve);
  expect(await looks('Sink')).not.toBe(depth);
  await at('Many').fill('140');
  await expect(at('CoreSay')).toContainText('Nobody has made a nucleus like this');
  await at('Many').fill(String(Math.floor(meets)));
  await expect(at('CoreSay')).toContainText('Nobody has made a nucleus like this');
  await at('Many').fill(String(Math.ceil(meets) + 2));
  await expect(at('CoreSay')).toContainText(`as if it had ${Math.ceil(meets)} protons`);
  const still = await looks('Core');
  await at('Core').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Core')).not.toBe(still);
  // What a detector should read, next to what it did read. In the heavy metals the plain share gives too much.
  const full = (k: number, how: string) => { const [, , point, wide, even, more] = lines[k]; return (point + wide + set.read[k][2] + (how === 'none' ? 0 : even) + (how === 'full' ? more : 0)) / set.volt; };
  await expect(at('Line').locator('option')).toHaveCount(lines.length);
  for (const k of [0, 5, 9]) for (const how of ['none', 'even', 'full']) {
    await at('Line').selectOption(String(k));
    await at('How').locator(`[data-k=${how}]`).click();
    await expect(at('How').locator(`[data-k=${how}]`)).toHaveAttribute('aria-pressed', 'true');
    expect(await number('Should')).toBe(Math.round(full(k, how)));
    await expect(at('MuonSay')).toContainText(how === 'none' ? 'the pairs are there' : how === 'even' ? 'just its share' : 'lean more than their share');
  }
  const [read, off, ours] = heavy;
  expect(shares.length).toBe(14);
  expect((1 - read) / off).toBeGreaterThan(5);
  await expect(at('Read')).toHaveText(`${(100 * read).toFixed(1)} ± ${(100 * off).toFixed(1)}%`);
  await expect(at('Ours')).toHaveText(`${(100 * ours).toFixed(1)}%`);
  // A field tears pairs out, and the stronger it is, the more of them.
  await at('Field').fill('0');
  await expect(at('Count')).toHaveText('0');
  await expect(at('PlatesSay')).toContainText('nothing comes out');
  await at('Field').fill('0.1');
  await expect(at('Chance')).toHaveText('almost none');
  await expect(at('PlatesSay')).toContainText('seconds');
  let count = 0;
  for (const field of [1, 2, 3]) {
    await at('Field').fill(String(field));
    await expect(at('Chance')).toHaveText(`${(100 * Math.exp(-Math.PI / field)).toFixed(1)}%`);
    await expect.poll(() => number('Count')).toBeGreaterThan(count);
    count = await number('Count');
  }
  // Drawing the page again leaves what has come out alone.
  const torn = await looks('Plates');
  await page.setViewportSize({ width: 1000, height: 700 });
  await expect.poll(() => looks('Plates')).not.toBe(torn);
  expect(await number('Count')).toBe(count);
  await page.setViewportSize({ width: 1280, height: 720 });
  await expect(page.locator('#blView_lean')).not.toContainText('NaN');
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/lean/torn');
  await expect(at('Play')).toContainText('Pause');
  await expect(at('CoreSay')).toContainText('A pair has come apart', slow);
  await expect(at('CoreSay')).toContainText('Two pairs have come apart', slow);
  await at('Play').click();
  await at('Shares').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  await at('Core').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  await expect(at('Play')).toContainText('Play');
  for (const [part, id] of [['none', 'Muon'], ['full', 'Muon'], ['plates', 'Plates'], ['one', 'Core']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/lean/' + part);
    await expect(at(id)).toBeInViewport();
    await expect(at('Play')).toContainText('Pause');
    const now = await looks(id);
    await expect.poll(() => looks(id), slow).not.toBe(now);
  }
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('A charge is as strong as the pairs let it be, and only all that were counted fit the readings, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const { set, rates, ends, near, falls, looks: seen } = JSON.parse(await readFile(new URL('strength.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blUnit${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat(await at(id).innerText());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/strength/gently');
  await expect(page.locator('#blTitle')).toHaveText('How strong is a charge?');
  // A pair can stray as far as Williamson's loop is wide. A field that comes on slowly moves it over, and a jerk makes it go round.
  await expect(at('OneSay')).toContainText('just moved over and stays there');
  await expect(at('Reach')).toHaveText(`${(set.pm / 2).toFixed(3)} pm`);
  const half = await number('Stray');
  expect(half).toBeGreaterThan(.04);
  await at('Field').fill('0.1');
  await expect.poll(() => number('Stray')).toBeLessThan(half);
  await at('Energy').fill('2');
  await expect(at('Reach')).toHaveText(`${(set.pm / 4).toFixed(3)} pm`);
  const still = await looks('One');
  await at('Ways').locator('[data-k=jerk]').click();
  await expect(at('OneSay')).toContainText('goes round and round');
  expect(await looks('One')).not.toBe(still);
  await at('Ways').locator('[data-k=off]').click();
  await expect(at('Stray')).toHaveText('0.000 pm');
  // The more kinds of pairs and the finer they are, the weaker the charge.
  for (const [kind, words] of [['electrons', 'only'], ['light', 'muons'], ['all', 'counted'], ['both', 'heavy family']] as const) {
    await at('Kinds').locator(`[data-k=${kind}]`).click();
    await expect(at('Strong')).toHaveText(`1/${ends[kind].toFixed(0)}`);
    await expect(at('Who')).toContainText(words);
  }
  await expect(at('AllSay')).toContainText('Nobody has seen it');
  await at('Kinds').locator('[data-k=all]').click();
  const full = await looks('All'), line = await looks('Sums');
  await at('Finest').fill('30');
  await expect(at('AllSay')).toContainText('they share the work');
  await expect.poll(async () => +(await at('Strong').innerText()).slice(2)).toBeLessThan(ends.all / 2);
  expect(await looks('All')).not.toBe(full);
  expect(await looks('Sums')).not.toBe(line);
  await at('Finest').fill('0');
  await expect(at('AllSay')).toContainText('hardly any pairs yet');
  const crowd = await looks('All');
  await at('All').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('All')).not.toBe(crowd);
  // What comes out of the aether, reading by reading
  expect(rates.length).toBe(1400);
  const meet = async (energy: number) => { await at('Meet').fill(String(Math.round(300 * Math.log(energy / .25) / Math.log(800)))); };
  let gave = -1;
  for (const [energy, words] of [[.26, 'Nothing heavy comes out yet'], [.4, 'Two pions'], [.725, 'called ρ'], [1.02, 'called φ'], [3.1, 'J/ψ'], [9.46, 'Υ'], [20, 'Nearly level']] as const) {
    await meet(energy);
    await expect(at('CountSay')).toContainText(words);
    const gives = await number('Gives');
    expect(gives).toBeGreaterThan(gave);
    gave = gives;
  }
  await meet(91);
  await expect(at('CountSay')).toContainText('the great peak of the Z', { ignoreCase: true });
  expect(await number('Gives')).toBeGreaterThan(gave);
  await expect(page.locator('#blView_strength')).not.toContainText('NaN');
  // Only the sums with all pairs that were counted fit all five readings.
  const rows = at('Readings').locator('tbody tr');
  await expect(rows).toHaveCount(5);
  for (let i = 0; i < 5; i++) {
    const cells = rows.nth(i).locator('td');
    await expect(cells).toHaveCount(5);
    await expect(cells.nth(1)).toHaveClass('fits');
    await expect(cells.nth(1)).toContainText(i < 3 ? falls[i][2].toFixed(2) : `1/${seen[i - 3][2].toFixed(1)}`);
    for (const k of [3, 4]) await expect(cells.nth(k)).not.toHaveClass('fits');
  }
  await expect(at('Readings').locator('td.fits')).toHaveCount(6);
  await at('Kick').fill('0');
  await expect(at('NearSay')).toContainText('the usual 1/137');
  await at('Kick').fill('50');
  await expect(at('NearSay')).toContainText(`1/${near[50][3].toFixed(1)}`);
  // It moves by itself unless one asks for less motion, and each link opens its part.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/story');
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/strength/jerk');
  await expect(at('Play')).toContainText('Pause');
  const now = await looks('One');
  await expect.poll(() => looks('One')).not.toBe(now);
  // A new field starts it afresh, so no trembling is left over that the words don't tell of.
  await at('Field').fill('0');
  await expect(at('OneSay')).toContainText('stays at home');
  await expect(at('Stray')).toHaveText('0.000 pm');
  await at('Field').fill('0.5');
  // Whoever pauses it finds it still paused after looking elsewhere.
  await at('Play').click();
  await at('Own').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  await at('One').scrollIntoViewIfNeeded();
  await page.waitForTimeout(300);
  await expect(at('Play')).toContainText('Play');
  await at('Play').click();
  await expect(at('Play')).toContainText('Pause');
  for (const [part, id] of [['both', 'All'], ['count', 'Count'], ['near', 'Near'], ['own', 'Own']]) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/strength/' + part);
    await expect(at(id)).toBeInViewport();
  }
  await page.setViewportSize({ width: 360, height: 780 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  await page.addStyleTag({ content: '#blMode button{letter-spacing:.12em!important}' });   // some systems' fonts are wider, and then the names of the labs wrap
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
  expect(errors).toEqual([]);
});

test('Dirac’s wave goes round a loop of Williamson’s size by itself, and its charge is a cloud that looks like a point, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 60_000 };
  const { set, free, still, sea, lumps, hydrogen } = JSON.parse(await readFile(new URL('beat.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blTrem${id}`);
  const looks = (id: string) => at(id).evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const number = async (id: string) => parseFloat(await at(id).innerText());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/beat/both');
  await expect(page.locator('#blTitle')).toHaveText('Where is Williamson’s loop in a real electron?');
  // With reduced motion it stands after one round. The wave is upside down there, and after two it fits.
  await expect(at('Right')).toHaveText('1.0');
  await expect(at('Say')).toContainText('After one round it is back where it was, but the wave is upside down');
  const once = await looks('Stage'), fit = await looks('Fits');
  await at('Time').fill('2');
  await expect(at('Say')).toContainText('After two rounds the wave is as it was');
  await at('Time').fill('0.5');
  await expect(at('Say')).toContainText('After two it fits');
  expect(await looks('Stage')).not.toBe(once);
  expect(await looks('Fits')).not.toBe(fit);
  // The wider the cloud, the nearer its circle comes to theirs.
  const barFraction = (key: string) => at(key + 'Bar').evaluate(node =>
    node.getBoundingClientRect().width / node.parentElement!.getBoundingClientRect().width);
  const sizes: number[] = [];
  for (const wide of ['1', '2', '3', '4']) {
    await at('Wide').fill(wide);
    await expect(at('WideOut')).toHaveText(`${(+wide * set.pm).toFixed(2)} pm`);
    expect(await barFraction('Width')).toBeCloseTo(+wide / 4.1, 2);
    expect(await barFraction('Ref')).toBeCloseTo(0.5 / 4.1, 3);
    expect(await barFraction('Orbit')).toBeCloseTo(await number('Left') / (4.1 * set.pm), 2);
    sizes.push(await number('Left'));
  }
  expect(sizes).toEqual([...sizes].sort());
  expect(sizes[0]!).toBeLessThan(.15);
  expect(sizes[3]!).toBe(.19);
  // With waves above zero only, the middle stays where it is and projection broadens the starting packet.
  await at('Waves').locator('[data-k=above]').click();
  await expect(at('Say')).toContainText('Now it doesn’t tremble');
  await expect(at('Say')).toContainText(`${still.at(-1).magnet.toFixed(2)} times as strong`);
  await expect(at('Left')).toHaveText('0.00 pm');
  await expect(at('OrbitValue')).toHaveText('0.000 pm');
  expect(await barFraction('Orbit')).toBe(0);
  expect(await number('WidthValue')).toBeGreaterThan(4 * set.pm);
  expect(await barFraction('Width')).toBeLessThanOrEqual(1);
  await at('Wide').fill('1');
  expect(await number('WidthValue')).toBeGreaterThan(0.41);
  await at('Wide').fill('4');
  await expect(at('Right')).toHaveText('–');
  // An empty aether leaves the charge in a point. A full one spreads it out.
  await expect(at('SeaSay')).toContainText(`more than ${(sea.half * set.pm).toFixed(2)} pm away`);
  await expect(at('FullOut')).toHaveText('full');
  const near = await number('Near');
  expect(Math.abs(near / 100 - sea.rows[4][1])).toBeLessThan(.02);
  const cloud = await looks('Sea');
  await at('Sea').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks('Sea')).not.toBe(cloud);
  await at('Fills').locator('[data-v="0"]').click();
  await expect(at('SeaSay')).toContainText('It is a point, and nothing goes round it');
  await expect(at('Near')).toHaveText('100%');
  await expect(at('Runs')).toHaveText('0%');
  let hole = 0;
  for (const v of ['20', '58', '85']) {
    await at('Full').fill(v);
    await expect(at('FullOut')).toContainText('up to');
    await expect(at('SeaSay')).toContainText('Only the slower waves of the sea are there');
    await expect.poll(() => number('Runs')).toBeGreaterThan(hole);
    hole = await number('Runs');
  }
  await at('Fills').locator('[data-v="100"]').click();
  await expect(at('Runs')).toHaveText('100%');
  // However hard they hit each other, the loop is finer than what the hit can show.
  const metres = (text: string) => { const [, v, unit] = /([\d.]+) (pm|fm|am)/.exec(text)!; return +v! * { pm: 1e-12, fm: 1e-15, am: 1e-18 }[unit as 'pm' | 'fm' | 'am']; };
  let last = 1;
  for (const v of ['0', '10', '40', '100']) {
    const before = await at('HitSay').innerText();
    await at('Energy').fill(v);
    await expect(at('HitSay')).not.toHaveText(before);
    const [loop, fine] = (await at('HitSay').innerText()).match(/[\d.]+ (pm|fm|am)/g)!.map(metres);
    expect(loop!).toBeLessThanOrEqual(fine!);
    expect(loop!).toBeLessThan(last);
    last = loop!;
  }
  await expect(at('EnergyOut')).toHaveText('100 GeV');
  // The texts have their numbers, and the charts something on them.
  await expect(at('Two')).toHaveText(hydrogen.two.toFixed(1));
  await expect(at('Fast')).toHaveText('2.8');
  await expect(at('Space')).toContainText(`${(free.at(-1).radius * set.pm).toFixed(3)} pm`);
  await expect(at('Fine')).toContainText('thirteen digits');
  await expect(at('Rows').locator('tr')).toHaveCount(8);
  await expect(at('MomentRows').locator('tr')).toHaveCount(8);
  await expect(at('MomentHeavy')).toHaveText('1.859 × 10⁻¹²');
  await expect(at('MomentTotal')).toHaveText('1159.637 × 10⁻⁶');
  await expect(at('MomentSay')).toContainText('Keshavarzi');
  for (const id of ['Fits', 'Within', 'Lumps', 'Hit', 'Moment']) expect(await at(id).evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(true);
  // And so has the file that one can save.
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const [saved] = await Promise.all([page.waitForEvent('download'), page.locator('#blCSV').click()]);
  const rows = (await readFile(await saved.path(), 'utf8')).split(/\r?\n/), starts = (text: string) => rows.filter(line => line.startsWith(text)).length;
  expect(starts('trembling,')).toBe([...free, ...still].reduce((n: number, q: { rows: unknown[] }) => n + q.rows.length, 0) + 1);
  expect(starts('charge_round_a_spot,')).toBe(sea.rows.length + 1);
  expect(starts('charge_in_a_partly_full_sea,')).toBe(sea.filled.reduce((n: number, q: [number, unknown[]]) => n + q[1].length, 0) + 1);
  expect(starts('a_lump_in_a_collision,')).toBe(lumps.rows.length + 1);
  expect(starts('magnetic_moment_anomaly,')).toBe(7);
  expect(starts('longer_range_ring,')).toBe(33 * 6 + 1);
  // Links go right to each part.
  for (const [part, id] of [['full', 'Sea'], ['empty', 'Sea'], ['hit', 'Hit'], ['moment', 'Moment'], ['above', 'Stage']] as const) {
    await page.goto(new URL('trapped_light.html', lab).href + '#ball/beat/' + part);
    await expect(at(id)).toBeInViewport();
    if (id === 'Sea') await expect(at('FullOut')).toHaveText(part);
  }
  // With motion the cloud goes round by itself, and one can stop it.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/beat/both');
  await expect(at('Play')).toContainText('Pause');
  const early = await looks('Stage');
  await expect.poll(() => looks('Stage'), slow).not.toBe(early);
  await at('Play').click();
  await expect(at('Play')).toHaveText('▶ Play');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('electrons that begin with a little or a lot of the wave end alike, if the aether gives and takes, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { set, films, rules, coast, waves } = JSON.parse(await readFile(new URL('alike.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blAlike${id}`);
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const many = (name: string, i: number) => (100 * films[name].rows.at(i)[set.rows.indexOf('count')]).toFixed(0) + '%';
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/alike/both');
  await expect(page.locator('#blTitle')).toHaveText('Why are all electrons alike?');
  // With reduced motion the films stand at their end. One began with a fifth, the other with twice as much, and now they are the same.
  await expect(at('Say')).toContainText('you can’t tell them apart');
  await expect(at('Left')).toHaveText(many('0.2', -1));
  await expect(at('Right')).toHaveText(many('2', -1));
  const over = await looks();
  await at('Film').fill('0');
  await expect(at('Left')).toHaveText('20%');
  await expect(at('Right')).toHaveText('200%');
  await expect(at('Say')).toContainText('a fifth of an electron’s wave');
  await expect.poll(looks, slow).not.toBe(over);
  // With too little of it, the wave goes.
  await at('TinyShow').click();
  await expect(at('One')).toHaveValue('0.02');
  await expect(at('Left')).toHaveText('0%');
  await expect(at('Say')).toContainText('a bare charge without any spin');
  // Any two of them can be set side by side.
  await at('One').selectOption('1.5');
  await at('Two').selectOption('0.5');
  await expect(at('Say')).toContainText('you can’t tell them apart');
  await expect(at('BothShow')).toHaveAttribute('aria-pressed', 'false');
  // The picture turns under the arrow keys, and moves when we press Play.
  const front = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks()).not.toBe(front);
  await at('Film').fill('0');
  const time = async () => parseFloat(await at('FilmOut').innerText());
  expect(await time()).toBe(0);
  await at('Play').click();
  await expect.poll(time, slow).toBeGreaterThan(200);
  await at('Play').click();
  // The texts have their numbers, and the charts something on them.
  for (const id of ['RulesSay', 'Quantum', 'Knock', 'Jostle', 'Coast', 'Waves', 'Fine']) await expect(at(id)).toContainText(/\d/);
  for (const id of ['Line', 'Rule', 'Rules', 'Spin', 'Random', 'Speed']) expect(await at(id).evaluate((c: HTMLCanvasElement) => c.getContext('2d')!.getImageData(0, 0, c.width, c.height).data.some(v => v > 0))).toBe(true);
  // And so has the file that one can save.
  await page.locator('details', { has: page.locator('#blCSV') }).evaluate((details: HTMLDetailsElement) => { details.open = true; });
  const [saved] = await Promise.all([page.waitForEvent('download'), page.locator('#blCSV').click()]);
  const lines = (await readFile(await saved.path(), 'utf8')).split(/\r?\n/), starts = (text: string) => lines.filter(line => line.startsWith(text)).length;
  expect(starts('all_alike,2,')).toBe(films['2'].rows.length);
  expect(starts('all_alike_rules,rule,')).toBe(rules.length);
  expect(starts('all_alike_speed,fed,')).toBe(coast.fed.rows.length);
  expect(starts('all_alike_over_time,comes_in_as_waves,')).toBe(waves.rows.length);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a second charge that is strong enough pushes two electrons apart again, and one as strong as Fleming says does not, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 120_000 };
  const { set, films, map } = JSON.parse(await readFile(new URL('apart.json', lab), 'utf8'));
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blApart${id}`);
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  const [time, x0, x1] = ['time', 'x0', 'x1'].map(k => set.rows.indexOf(k));
  const gap = (name: string, i: number) => (films[name].rows.at(i)[x1] - films[name].rows.at(i)[x0]) * set.compton * films[name].start.energy / 2 / set.spin;
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/apart/part');
  await expect(page.locator('#blTitle')).toHaveText('What could keep two electrons apart?');
  // With reduced motion each film stands at its end. These two have turned round.
  await expect(at('Say')).toContainText('part again');
  await expect(at('Right')).toHaveText('200');
  expect(Math.abs(parseFloat(await at('Left').innerText()) - gap('electron/1400/0.2', -1))).toBeLessThan(.2);
  // Each film has a button that says how it ends, and opens it.
  const buttons = at('Table').locator('button');
  await expect(buttons).toHaveCount(set.strengths.length * set.pushes.length);
  const strong = await looks();
  await at('Table').locator('[data-strong="1"][data-push="0.1"]').click();
  await expect(at('Table').locator('[data-strong="1"][data-push="0.1"]')).toHaveText('melt');
  await expect(at('Say')).toContainText('They have melted into one');
  await expect.poll(looks, slow).not.toBe(strong);
  // Two that come fast melt even so. The second charge draws them out into a tube, and that isn't two electrons again.
  const tube = at('Table').locator('[data-strong="1400"][data-push="0.3"]');
  await tube.click();
  await expect(tube).toHaveText('melt, long');
  await expect(at('Say')).toContainText('don’t come apart again');
  await expect(at('Left')).toHaveText('as one');
  await expect(at('Key')).toContainText('its two halves');
  await at('Table').locator('[data-strong="1"][data-push="0.1"]').click();
  await at('Film').fill('0');
  await expect(at('Left')).toHaveText(gap('electron/1/0.1', 0).toFixed(1));
  await expect(at('Say')).toContainText('far too weak to see');
  // Matter and antimatter pull each other in, whatever the strength.
  await at('AntiShow').click();
  await expect(at('TableBox')).toBeHidden();
  await expect(at('StrongBox')).toBeVisible();
  await at('Strong').selectOption('1400');
  await expect(at('Say')).toContainText('wipe each other out');
  const still = await looks();
  await at('Play').click();
  await expect.poll(looks, slow).not.toBe(still);
  await at('Play').click();
  // The charts say how strong it has to be, and what that does to an electron.
  await expect(at('Needs')).toContainText('keV');
  const usual = map.filter((q: { reach: number; melted: { weighs: number; shares: number[] } | null }) => q.reach === set.reach && q.melted && q.melted.shares[0] > .9);
  const enough = usual.find((q: { melted: { weighs: number } }) => q.melted.weighs > 1);
  await expect(at('One')).toContainText(`At ${usual[usual.indexOf(enough) - 1].strong} times the electric charge they still weigh a little less as one, and at ${enough.strong} times a little more.`);
  await expect(at('Cost')).toContainText('pm');
  expect(map.some((q: { bears: number | null }) => q.bears === null)).toBe(true);
  // Whoever picks one film after another while they play still gets one picture a frame, not one for each film.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await at('TwoShow').click();
  const calls = await page.evaluate(async () => {
    for (const b of [...document.querySelectorAll<HTMLButtonElement>('#blApartTable button')].slice(0, 8)) b.click();
    const ask = window.requestAnimationFrame.bind(window);
    let asked = 0, frames = 0;
    window.requestAnimationFrame = f => { asked++; return ask(f); };
    await new Promise<void>(done => { const next = () => { if (++frames < 10) ask(next); else done(); }; ask(next); });
    window.requestAnimationFrame = ask;
    return asked / frames;
  });
  expect(calls).toBeGreaterThan(0);
  expect(calls).toBeLessThan(1.5);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  // Each part has a link of its own
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/apart/melts');
  await expect(at('Table').locator('[aria-pressed=true]')).toHaveText('melt');
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(time).toBe(0);
  expect(errors).toEqual([]);
});

test('knots of pairs join like the nuclei of atoms, come out sideways, and one meets its mirror image, offline', async ({ page, context }) => {
  test.setTimeout(300_000);
  const slow = { timeout: 90_000 };
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blNuc${id}`);
  const read = async (id: string) => parseFloat(await at(id).innerText());
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/nuclei');
  await expect(page.locator('#blTitle')).toHaveText('Could protons be knots in the pairs?');
  await expect(at('Rows').locator('tr')).toHaveCount(8);
  await expect(at('Rows').locator('tr').nth(3)).toContainText('A cube');
  // With reduced motion four knots are worked out until they have come to rest as a cube.
  await expect(at('Say')).toContainText('Four make a cube.', slow);
  await expect(at('ManyOut')).toHaveText('4 knots');
  await expect.poll(() => read('Right'), slow).toBeLessThan(93);
  await expect(at('Play')).toHaveText(/Play/);
  // The arrow keys turn the picture.
  const before = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  expect(await looks()).not.toBe(before);
  // Shaken, it comes back.
  await at('Shake').click();
  await expect(at('Say')).toContainText('It is back as it was.', slow);
  await at('Many').fill('2');
  await expect(at('Say')).toContainText('Two make a ring', slow);
  // Two knots come out at right angles if one is turned half round, and else they go back.
  await at('HitShow').click();
  await expect(at('Say')).toContainText('They have come out sideways', slow);
  expect(await read('Left')).toBe(2);
  await at('Turned').selectOption('0');
  await expect(at('Say')).toContainText('They have bounced off each other', slow);
  await at('MirrorShow').click();
  await expect(at('Say')).toContainText('Both are gone.', slow);
  await at('SpinShow').click();
  await expect(at('RateOut')).toHaveText('once in 21 units of time');
  await expect(at('Say')).toContainText('It keeps its spin.', slow);
  expect(await read('Right')).toBeGreaterThan(93);
  await at('ShrinkShow').click();
  await expect(at('Say')).toContainText('It has slipped through between two pairs', slow);
  // It moves when we press Play.
  await at('FourShow').click();
  await expect(at('Say')).not.toContainText('First one knot', slow);
  const still = await looks();
  await at('Play').click();
  await expect.poll(looks, slow).not.toBe(still);
  await at('Play').click();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('a ring of pairs keeps its spin only if the pairs are held and it turns slowly, offline', async ({ page, context }) => {
  test.setTimeout(240_000);
  const slow = { timeout: 60_000 };
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blKeep${id}`);
  const read = async (id: string) => parseFloat(await at(id).innerText());
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/keep');
  await expect(page.locator('#blTitle')).toHaveText('Can a ring of pairs go on turning, as light does in Williamson’s electron?');
  await expect(at('RunRows').locator('tr')).toHaveCount(6);
  await expect(at('RestRows').locator('tr')).toHaveCount(2);
  // With reduced motion the ring is worked out until it has turned for a while.
  await expect(at('Say')).toContainText('so the ring keeps nearly all of its spin', slow);
  await expect(at('HoldOut')).toHaveText('a pair by itself swings once in 13');
  expect(await read('Left')).toBeGreaterThan(80);
  await expect(at('Play')).toHaveText(/Play/);
  // The arrow keys turn the picture, and we can look at the ring alone.
  const before = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  const turned = await looks();
  expect(turned).not.toBe(before);
  await at('Show').selectOption('4.2');
  expect(await looks()).not.toBe(turned);
  // Without a hold it loses most of its spin in waves.
  await at('FreeShow').click();
  await expect(at('HoldOut')).toHaveText('not at all');
  await expect(at('Say')).toContainText('Most of it is gone.', slow);
  expect(await read('Left')).toBeLessThan(45);
  // If it turns too fast, it gives off waves until it is slow enough.
  await at('FastShow').click();
  await expect(at('Say')).toContainText('slower than that, and it keeps the rest', slow);
  expect(await read('Left')).toBeLessThan(75);
  // The sliders set it going again, and it moves when we press Play.
  await at('Rate').fill('0.2');
  await expect(at('RateOut')).toHaveText('once in 31 units of time');
  await expect(at('Say')).toContainText('so the ring keeps nearly all of its spin', slow);
  const still = await looks();
  await at('Play').click();
  await expect.poll(looks, slow).not.toBe(still);
  await at('Play').click();
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('rings of pairs last, the double loop falls over, and two rings join, offline', async ({ page, context }) => {
  test.setTimeout(240_000);
  const slow = { timeout: 60_000 };
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await context.setOffline(true);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  const at = (id: string) => page.locator(`#blKnot${id}`);
  const read = async (id: string) => parseFloat(await at(id).innerText());
  const looks = () => at('Stage').evaluate((c: HTMLCanvasElement) => c.toDataURL());
  await page.goto(new URL('trapped_light.html', lab).href + '#ball/knots');
  await expect(page.locator('#blTitle')).toHaveText('Can Williamson’s double loop hold itself together as a knot?');
  await expect(at('KindRows').locator('tr')).toHaveCount(5);
  await expect(at('ShakeRows').locator('tr')).toHaveCount(3);
  await expect(at('ToppleRows').locator('tr')).toHaveCount(5);
  await expect(at('SpunFell')).toHaveText('21');
  await expect(at('Size')).toHaveText('150');
  // With reduced motion the double loop is worked out until it is at rest.
  await expect(at('Say')).toContainText('Each loop goes round twice before it closes.', slow);
  await expect(at('Left')).toHaveText('2');
  expect(await read('Right')).toBeCloseTo(1.84, 1);
  await expect(at('Play')).toHaveText(/Play/);
  // Pairs that point nearly straight down lie on two loops.
  await at('Lean').fill('165');
  await expect(at('LeanOut')).toHaveText('165°');
  await expect(at('Say')).toContainText('lie on two loops, one above the other');
  await at('Lean').fill('95');
  // The arrow keys turn the picture, and there is more than one way to draw it.
  const before = await looks();
  await at('Stage').focus();
  await page.keyboard.press('ArrowLeft');
  const turned = await looks();
  expect(turned).not.toBe(before);
  for (const show of ['only', 'slice', 'all']) {
    await at('Show').selectOption(show);
    expect(await looks()).not.toBe(turned);
  }
  // It comes back when it is shaken, and it is gone if a field costs nothing.
  await at('Shake').click();
  await expect(at('Say')).toContainText('It is back as it was.', slow);
  await expect(at('Left')).toHaveText('2');
  await at('Hard').click();
  await expect(at('LeftSay')).toHaveText('there are charges', slow);
  // The charges stay in the picture when we change what a field costs.
  await at('Costs').uncheck();
  await at('Costs').check();
  await expect(at('LeftSay')).toHaveText('there are charges', slow);
  await at('ShrinkShow').click();
  await expect(at('Costs')).not.toBeChecked();
  await expect(at('Say')).toContainText('it shrinks and shrinks', slow);
  await at('Play').click();
  await expect(at('Say')).toContainText('The ring has gone.', slow);
  // The double loop falls over if its halves slide apart.
  await at('NudgeShow').click();
  await expect(at('Say')).toContainText('The double loop has fallen over into a ring', slow);
  expect(await read('Right')).toBeLessThan(1.68);
  // Two rings become one double loop, and a trefoil is linked seven times.
  await at('JoinShow').click();
  await expect(at('Costs')).toBeChecked();
  await expect(at('Say')).toContainText('The two rings have become one double loop', slow);
  await at('SevenShow').click();
  await expect(at('Say')).toContainText('linked seven times', slow);
  await expect(at('Left')).toHaveText('7');
  await at('Lean').fill('25');
  await expect(at('Say')).toContainText('lie on two loops, and neither is knotted');
  // Without reduced motion it plays by itself. A shake while it is paused sets it going again.
  await page.emulateMedia({ reducedMotion: 'no-preference' });
  await at('OneShow').click();
  await expect(at('Play')).toHaveText(/Pause/);
  await at('Play').click();
  await expect(at('Play')).toHaveText(/Play/);
  await at('Shake').click();
  await expect(at('Play')).toHaveText(/Pause/);
  await expect(at('Say')).toContainText('It is back as it was.', slow);
  await page.setViewportSize({ width: 390, height: 844 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  expect(errors).toEqual([]);
});

test('Electron comparison keeps all three models aligned offline', async ({ page }) => {
  await page.goto(new URL('../site/review.html#electrons', lab).href);
  const section = page.locator('#electrons');
  await expect(section.locator('.models a')).toHaveCount(3);
  await expect.poll(() => section.locator('img').evaluateAll(images =>
    images.every(image => (image as HTMLImageElement).naturalWidth > 0))).toBe(true);
  for (const summary of await section.locator('summary').all()) {
    if (await summary.evaluate(node => node.parentElement?.hasAttribute('open'))) continue;
    await summary.focus();
    await page.keyboard.press('Enter');
  }
  await expect(section.locator('details[open]')).toHaveCount(6);
  const errors = section.locator('.errors');
  await expect(errors.locator('.axis')).toHaveCount(3);
  await expect(errors.locator('.reading')).toHaveText([
    'Charge added ≈ 200% high', 'Charge from the wave ≈ 15% high', 'Free Dirac wave ≈ 0.116% low',
  ]);
  for (const width of [320, 390, 1024]) {
    await page.setViewportSize({ width, height: 800 });
    expect(await errors.evaluate(panel => panel.scrollWidth <= panel.clientWidth)).toBe(true);
    const ticks = await errors.locator('.scale span').evaluateAll(labels => labels.map(label => {
      const range = document.createRange();
      range.selectNodeContents(label);
      return range.getClientRects().length;
    }));
    expect(ticks).toEqual([1, 1, 1, 1, 1, 1]);
    const positions = await errors.locator('.axis').evaluateAll(axes => axes.map(axis =>
      parseFloat(getComputedStyle(axis, '::after').left) / axis.clientWidth));
    [200, 15, 0.116].forEach((error, i) =>
      expect(positions[i]).toBeCloseTo((2 + Math.log10(error)) / 5, 2));
    expect(await section.locator('.trio').evaluateAll(rows => rows.every(row =>
      row.scrollWidth <= row.clientWidth && row.children.length === 3 &&
      [...row.children].every(cell => cell.getBoundingClientRect().top === row.children[0].getBoundingClientRect().top)))).toBe(true);
  }
});

test('Lab index finds folded experiments and restores the search on return', async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 740 });
  await page.goto(new URL('../site/index.html', lab).href);
  const search = page.getByRole('searchbox');
  const catalogue = page.locator('#catalogue');
  const total = await catalogue.locator('.card').count();
  const folded = catalogue.locator('details .card').first();
  const title = await folded.locator('h3').evaluate(node => node.textContent!.trim());
  const href = await folded.getAttribute('href');
  await search.fill(title.toUpperCase());
  await expect(catalogue).toBeHidden();
  await expect(page.locator('#matches .card').first()).toHaveAttribute('href', href!);
  await page.getByRole('link', { name: /Compare the three electron models/ }).click();
  await expect(page.locator('#electrons')).toBeVisible();
  await page.goBack();
  await expect(search).toHaveValue(title.toUpperCase());
  await expect(page.locator('#matches .card').first()).toBeVisible();
  await search.fill('nonexistent-experiment');
  await expect(page.getByRole('status')).toContainText('No matches');
  await page.getByRole('button', { name: 'Clear', exact: true }).click();
  await expect(search).toBeFocused();
  await expect(catalogue).toBeVisible();
  await expect(page.getByRole('status')).toHaveText(total + ' experiments');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});
