import { readFile } from 'node:fs/promises';
import { test, expect, type Page } from '@playwright/test';
import { tid } from './ids';

/** Open the light laboratory directly and wait for worker readiness. */
async function openLight(page: Page, hash = '/#/light') {
  await page.goto(hash);
  await expect(tid(page, 'transport-run')).toBeEnabled();
}

test('light handoffs, fixed-centre inspection, config, layers, files, switching and exports', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await openLight(page);
  await tid(page, 'transport-next').click();
  await expect(page.getByTestId('light-tick')).toContainText('Tick 120');
  await expect(page.getByTestId('light-rotation')).toHaveText('0.0° / -180°');

  // Pin pair, focus, step, verify fixed centre, toggle split glyph pane, and clear selection.
  await page.getByRole('tab', { name: 'Selection', exact: true }).filter({ visible: true }).click();
  await page.getByRole('button', { name: 'Pin pair', exact: true }).click();
  await page.getByRole('radio', { name: 'Pair close-up', exact: true }).click();
  await expect(page.getByRole('radio', { name: 'Pair close-up', exact: true })).toHaveAttribute('aria-checked', 'true');
  const centre = await page.getByTestId('light-pair-centre').innerText();
  await tid(page, 'transport-step').click();
  await expect(page.getByTestId('light-pair-centre')).toHaveText(centre);
  await expect(page.getByTestId('light-rotation')).toHaveText('-1.5° / -180°');
  await page.keyboard.press('f');
  const root = page.locator('.light-workbench-root');
  await root.getByTestId('split-toggle').click();
  await expect(root.locator('.light-pair-pane .light-pair-glyph')).toBeVisible();
  await expect(root.locator('.light-selection .light-pair-glyph')).toHaveCount(0);
  await root.getByTestId('split-toggle').click();
  await expect(root.locator('.light-selection .light-pair-glyph')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button', { name: 'Pin pair', exact: true })).toBeVisible();

  // Checkpoint, save, reset, restore, load valid/invalid files, switch labs, and pause playback.
  await tid(page, 'capture').click();
  const downloadPromise = page.waitForEvent('download'); await tid(page, 'file-save').click();
  const path = await (await downloadPromise).path();
  await tid(page, 'transport-reset').click(); await expect(page.getByTestId('light-tick')).toContainText('Tick 0 ');
  await page.getByRole('button', { name: 'Restore tick 121' }).click(); await expect(page.getByTestId('light-tick')).toContainText('Tick 121');
  await tid(page, 'file-input').setInputFiles(path!); await expect(tid(page, 'notice')).toContainText('Loaded tick 121');
  await tid(page, 'file-input').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{}') });
  await expect(tid(page, 'notice')).toContainText('Could not load'); await expect(page.getByTestId('light-tick')).toContainText('Tick 121');
  await tid(page, 'lab-medium').click();
  await tid(page, 'transport-step').click(); await expect(page.getByTestId('tick')).toHaveText('Tick 1');
  await tid(page, 'lab-light').click();
  await expect(page.getByTestId('light-tick')).toContainText('Tick 121');

  await tid(page, 'transport-run').click();
  await expect.poll(async () => parseInt((await page.getByTestId('light-tick').innerText()).split(' ')[1])).toBeGreaterThan(121);
  await tid(page, 'transport-run').click();
  await expect(tid(page, 'transport-run')).toContainText('Run');
  const tick = () => page.getByTestId('light-tick').innerText();
  await expect.poll(async () => { const before = await tick(); await page.waitForTimeout(150); return (await tick()) === before; }).toBe(true);

  // End of timeline disables Run and balances the ledger; PNG/CSV exports, config and layers work.
  await tid(page, 'timeline').press('End');
  await expect(page.getByTestId('light-tick')).toContainText('Tick 1440'); await expect(tid(page, 'transport-run')).toBeDisabled();
  await tid(page, 'dock-ledger').click(); await expect(page.getByTestId('light-energy-residual')).toHaveText('0.0e+0 eV');
  await tid(page, 'export-menu').click(); const imagePromise = page.waitForEvent('download'); await tid(page, 'export-png').click();
  expect((await imagePromise).suggestedFilename()).toBe('zeropoint-light.png');
  await tid(page, 'export-menu').click(); const csvPromise = page.waitForEvent('download'); await tid(page, 'export-csv').click();
  expect((await csvPromise).suggestedFilename()).toContain('illustrative-sequence.csv');

  await page.getByRole('tab', { name: 'Setup', exact: true }).filter({ visible: true }).click();
  await page.getByRole('slider', { name: 'Wavelength', exact: true }).press('End');
  const polarization = page.getByRole('textbox', { name: /^Polarization angle/ }); await polarization.fill('90'); await polarization.press('Enter');
  await page.getByRole('radio', { name: '−X', exact: true }).click();
  await tid(page, 'params-apply').click();
  await page.getByRole('tab', { name: 'View', exact: true }).filter({ visible: true }).click();
  await tid(page, 'layer-background').click(); await expect(tid(page, 'layer-background')).toHaveAttribute('aria-pressed', 'false');
  await tid(page, 'transport-next').click();
  await expect(page.getByTestId('light-tick')).toContainText('Tick 240');
  await page.getByRole('tab', { name: 'Selection', exact: true }).filter({ visible: true }).click();
  await expect(page.getByTestId('light-pair-centre')).toHaveText('3.000 L');
  const doc = await page.request.get('/docs/light-model.md'); expect(doc.ok()).toBe(true); expect(await doc.text()).toContain('light-induction/3');
  expect(errors).toEqual([]);
});

test('light pauses when hidden and recovers graphics without losing its timeline', async ({ page }) => {
  await openLight(page);
  await tid(page, 'transport-run').click();
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, value: true }); document.dispatchEvent(new Event('visibilitychange')); });
  await expect(tid(page, 'transport-run')).toContainText('Run');
  await page.evaluate(() => { delete (document as unknown as Record<string, unknown>).hidden; });
  await tid(page, 'transport-reset').click(); await expect(page.getByTestId('light-tick')).toContainText('Tick 0 ');
  await tid(page, 'transport-next').click();
  await expect(page.getByTestId('light-tick')).toContainText('Tick 120');
  const before = await page.getByTestId('light-tick').innerText();
  await page.locator('.light-viewport canvas').evaluate((canvas: HTMLCanvasElement) => canvas.getContext('webgl2')!.getExtension('WEBGL_lose_context')!.loseContext());
  await expect(page.getByRole('heading', { name: 'Light viewport needs attention' })).toBeVisible();
  await page.getByRole('button', { name: 'Recover light viewport' }).click();
  await expect(page.getByRole('heading', { name: 'Light viewport needs attention' })).not.toBeVisible();
  await expect(page.getByTestId('light-tick')).toHaveText(before);
  await tid(page, 'timeline').fill('780');
  await expect(page.getByTestId('light-tick')).toContainText('Tick 780');
});

test('absorption scenario and wall files end at the wall, balance energy, export CSV, and clear B across scenarios', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await openLight(page, '/#/light/absorption?wavelength=1.7');
  const tick = page.getByTestId('light-tick'), top = page.locator('.light-view-top');
  await expect(tick).toContainText('Tick 0 ');
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Absorption at a wall');
  await expect(page.getByTestId('light-wall-legend')).toBeVisible();
  await tid(page, 'event-absorb').click();
  await expect(tick).toContainText('Tick 1428');
  await expect(top).toContainText('ABSORBED AT THE WALL');
  await tid(page, 'dock-ledger').click();
  await expect(page.getByTestId('light-energy-residual')).toHaveText('0.0e+0 eV');
  await tid(page, 'transport-step').click();
  await expect(tick).toContainText('Tick 1429');
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/light/absorption?wavelength=1.7&t=1429');
  await page.getByRole('tab', { name: 'View', exact: true }).filter({ visible: true }).click();
  await expect(tid(page, 'layer-cone')).toHaveAttribute('aria-pressed', 'true');

  // Rail switches back keeping wavelength; rapid switching settles on last choice; scenario switch clears pinned B.
  await tid(page, 'scenario-induction').click();
  await expect(tick).toContainText('Tick 0 ');
  await expect(page.getByTestId('light-wall-legend')).toHaveCount(0);
  await expect(tid(page, 'layer-cone')).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/light?wavelength=1.7');
  await tid(page, 'scenario-absorption').click(); await tid(page, 'scenario-induction').click();
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Induction sequence');
  await page.waitForTimeout(200); await expect(page.getByTestId('light-wall-legend')).toHaveCount(0);
  const root = page.locator('.light-workbench-root');
  await root.getByTestId('dock-compare').click(); await root.getByTestId('compare-pin').click();
  await expect(root.getByTestId('dock-compare')).toContainText('B');
  await tid(page, 'scenario-absorption').click();
  await expect(page.getByTestId('light-wall-legend')).toBeVisible();
  await expect(root.getByTestId('compare-pin')).toBeVisible();

  // Loading wall files restores absorbed energy in ledger/events/CSV and stops Travelled at the wall.
  const parameters = { wavelength: 2, polarization: 0, phase: 0, direction: 1, offset: 0, probe: 0, absorber: true };
  const view = { background: true, pairs: true, response: true, fields: true, envelope: true, centres: true, reducedMotion: false };
  await tid(page, 'file-input').setInputFiles({ name: 'wall.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify({ format: 'zeropoint-light', version: 1, state: { model: 'light-induction/3', tick: 1440, parameters }, view })) });
  await expect(tid(page, 'notice')).toContainText('Loaded tick 1440');
  await tid(page, 'dock-ledger').click();
  await expect(page.getByTestId('light-absorbed')).toContainText('2.4797');
  await expect(page.getByTestId('light-energy-residual')).toHaveText('0.0e+0 eV');
  await tid(page, 'dock-events').click();
  await expect(page.locator('.light-event-list')).toContainText('absorbed all at once');
  await tid(page, 'export-menu').click(); const csv = page.waitForEvent('download'); await tid(page, 'export-csv').click();
  const rows = (await readFile((await (await csv).path())!, 'utf8')).trim().split('\n');
  expect(rows[0].split(',').at(-1)).toBe('absorbed_energy_eV');
  expect(Number(rows.at(-1)!.split(',').at(-1))).toBeCloseTo(2.4797, 4);
  await tid(page, 'file-input').setInputFiles({ name: 'wall-775.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify({ format: 'zeropoint-light', version: 1, state: { model: 'light-induction/3', tick: 1440, parameters: { ...parameters, wavelength: 3.1 } }, view })) });
  await expect(page.locator('.dock-strip').filter({ visible: true }).first()).toContainText('10.850');
  await expect(page.locator('.dock-strip').filter({ visible: true }).first()).toContainText('2713 nm');
  expect(errors).toEqual([]);
});
