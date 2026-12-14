import { readFile } from 'node:fs/promises';
import { test, expect, type Page } from '@playwright/test';
import { tid } from './ids';

test.describe.configure({ timeout: 60_000 });

async function openElectron(page: Page, hash = '/#/electron') {
  await page.goto(hash);
  await expect(tid(page, 'transport-run')).toBeEnabled();
}
async function inspector(page: Page, name: 'Setup' | 'View' | 'Selection') {
  await page.getByRole('tab', { name, exact: true }).filter({ visible: true }).click();
}
async function choose(page: Page, name: string) { await page.getByRole('radio', { name, exact: true }).filter({ visible: true }).click(); }
async function type(page: Page, label: RegExp, value: string) {
  const field = page.getByRole('textbox', { name: label }).filter({ visible: true });
  await field.fill(value); await field.press('Enter');
}

test('stationary, moving and proton polarizers: fields, charge-motion pane, files, checkpoints and exports', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await openElectron(page);
  await inspector(page, 'View');
  await expect(tid(page, 'layer-cutaway')).toHaveAttribute('aria-pressed', 'false');
  await expect(tid(page, 'layer-faraday')).toHaveAttribute('aria-pressed', 'true');
  await expect(page.getByText('Unpolarized ZPF · electron not yet introduced', { exact: false })).toBeVisible();
  await tid(page, 'timeline').fill('80'); await expect(page.getByTestId('electron-tick')).toContainText('Tick 80');
  await tid(page, 'event-aligned').click(); await expect(page.getByTestId('electron-tick')).toContainText('Tick 360');

  // Selection, split charge-motion pane (1-up by default), and clear/reset.
  await inspector(page, 'Selection');
  await page.getByRole('button', { name: 'Nearest to probe', exact: true }).click();
  const centre = await page.getByTestId('electron-pair-centre').innerText();
  await page.getByRole('button', { name: /^Clear/ }).click();
  await expect(page.getByTestId('electron-pair-centre')).toHaveCount(0);
  await page.getByTestId('split-toggle').filter({ visible: true }).click();
  await expect(page.getByText('Select a zepton (click the field) to see its charge motion.')).toBeVisible();
  await page.getByTestId('split-toggle').filter({ visible: true }).click();
  await tid(page, 'transport-reset').click();
  await expect(page.getByText('Unpolarized ZPF · electron not yet introduced', { exact: false })).toBeVisible();

  // Moving scenario: velocity reversal, charge-motion pane via link, checkpoints, files, lab switch, exports and masked probe.
  await page.evaluate(() => { location.hash = '#/electron/moving?split=motion&sel=100&t=600'; });
  const pane = page.locator('.electron-charge-motion').filter({ visible: true });
  await expect(pane.getByRole('heading', { name: 'Two charges, turning as the electron passes' })).toBeVisible();
  await pane.getByRole('button', { name: 'Conventional current qv' }).click();
  await expect(pane.getByTestId('charge-motion-explanation')).toContainText('local current');
  await page.getByTestId('split-toggle').filter({ visible: true }).click();
  await tid(page, 'event-path-centre').click();
  await expect(page.getByTestId('electron-B-motion')).toContainText('-0.0468');
  await inspector(page, 'Setup'); await type(page, /^Velocity/, '-0.15'); await tid(page, 'params-apply').click();
  await tid(page, 'event-path-centre').click();
  await expect(page.getByTestId('electron-B-motion')).toHaveText('0, 0, 0.0468');
  await inspector(page, 'View'); await tid(page, 'layer-faraday').click();
  await tid(page, 'capture').click();
  const download = page.waitForEvent('download'); await tid(page, 'file-save').click(); const file = await (await download).path();
  await tid(page, 'transport-reset').click();
  await page.getByRole('button', { name: 'Restore electron tick 2880' }).click();
  await expect(page.getByTestId('electron-tick')).toContainText('Tick 2880');
  await tid(page, 'file-input').setInputFiles(file!);
  await expect(tid(page, 'notice')).toContainText('Loaded electron tick 2880');
  await expect(tid(page, 'layer-faraday')).toHaveAttribute('aria-pressed', 'false');
  await tid(page, 'file-input').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{}') });
  await expect(tid(page, 'notice')).toContainText('Could not load');
  await tid(page, 'lab-medium').click(); await tid(page, 'lab-electron').click();
  await expect(page.getByTestId('electron-tick')).toContainText('Tick 2880');

  // Exports and Polarization-Notes doc.
  await tid(page, 'export-menu').click(); const image = page.waitForEvent('download'); await tid(page, 'export-png').click();
  expect((await image).suggestedFilename()).toBe('zeropoint-electron.png');
  await tid(page, 'export-menu').click(); const csv = page.waitForEvent('download'); await tid(page, 'export-csv').click();
  expect((await csv).suggestedFilename()).toContain('reference-sequence.csv');
  expect((await page.request.get('/docs/Polarization-Notes.md')).ok()).toBe(true);

  // Proton polarizer: outward polarization, rate, save/reload, moving-proton refusal, checkpoint scenario switch, and masked probe.
  await tid(page, 'scenario-proton').click();
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Proton polarizer');
  const top = page.locator('.electron-stage .light-view-top, .electron-stage').first();
  await expect(top).toContainText('proton not yet introduced');
  await tid(page, 'event-aligned').click();
  await expect(top).toContainText('+ ends turn away from the proton');
  await expect(page.getByTestId('electron-rate')).toHaveText('5.452e+22');
  await expect(page.locator('.dock-strip').filter({ visible: true }).first()).toContainText('1.0000');
  await expect(page.locator('.light-scale').filter({ visible: true })).toContainText('proton charge radius');
  const saving = page.waitForEvent('download'); await tid(page, 'file-save').click();
  const saved = JSON.parse(await readFile((await (await saving).path())!, 'utf8'));
  expect(saved).toMatchObject({ version: 5, state: { parameters: { particle: 'proton', mode: 'electric' } } });
  await tid(page, 'scenario-stationary').click(); await tid(page, 'event-aligned').click();
  await expect(top).toContainText('+ ends turn toward the electron');
  await inspector(page, 'Selection'); await page.getByRole('button', { name: 'Nearest to probe', exact: true }).click();
  await expect(page.getByTestId('electron-pair-centre')).toHaveText(centre);
  await tid(page, 'file-input').setInputFiles({ name: 'proton.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(saved)) });
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Proton polarizer');
  const moving = { ...saved, state: { ...saved.state, parameters: { ...saved.state.parameters, mode: 'moving' } } };
  await tid(page, 'file-input').setInputFiles({ name: 'moving-proton.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(moving)) });
  await expect(tid(page, 'notice')).toContainText('runs the proton only in its stationary scenario');
  await tid(page, 'scenario-stationary').click(); await tid(page, 'capture').click();
  await tid(page, 'scenario-proton').click(); await page.locator('.timeline-marker').last().click();
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Stationary electron');
  await inspector(page, 'Setup'); await type(page, /^Probe Y/, '0'); await tid(page, 'params-apply').click();
  await tid(page, 'event-aligned').click();
  await tid(page, 'dock-probe').filter({ visible: true }).click();
  await expect(page.getByText('Probe lies inside the 0.3 R numerical mask. Field values are excluded.')).toBeVisible();
  expect(errors).toEqual([]);
});

test('static studies (flux, rate limit, mass shell) and linked 2D/3D spin shells', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('/#/electron/charge-flux');
  await expect(tid(page, 'transport-run')).toHaveCount(0);
  await page.getByLabel('Gauss sphere radius', { exact: true }).fill('2');
  await expect(page.getByTestId('property-field')).toHaveText('0.2500');
  await expect(page.getByTestId('property-area')).toHaveText('4.0000');
  await expect(page.getByTestId('property-flux')).toHaveText('-1.0000');

  await tid(page, 'scenario-radius-limit').click();
  await expect(page.getByTestId('property-limit-status')).toContainText('At the proposed limit');
  await page.getByLabel('Trial shell radius', { exact: true }).fill('1.5');
  await expect(page.getByTestId('property-speed')).toHaveText('1.500');
  await expect(page.getByTestId('property-limit-status')).toContainText('Above the proposed limit');
  await page.getByLabel('Effective pattern rate', { exact: true }).fill('0.5');
  await expect(page.getByTestId('property-limit')).toHaveText('2.000');
  await expect(page.getByTestId('property-limit-status')).toContainText('Below the proposed limit');

  await tid(page, 'scenario-mass-shell').click();
  await expect(page.getByTestId('mass-ratio')).toHaveText('1.000');
  await expect(page.getByTestId('mass-density')).toHaveText('6.833 × 10²⁵ GeV/cm³');
  await expect(page.getByTestId('mass-status')).toContainText('Balanced');
  await page.getByLabel('Shell thickness', { exact: true }).fill('1.5');
  await expect(page.getByTestId('mass-status')).toContainText('more energy');
  await page.getByRole('button', { name: 'Proton', exact: true }).click();
  await expect(page.getByTestId('mass-diameters')).toHaveText('1.586 / 1.924 fm');
  await expect(page.getByTestId('mass-density')).toHaveText('3.315 × 10³⁸ GeV/cm³');
  await expect(page.getByTestId('mass-balance')).toHaveText('0.169 fm');

  // Spin scenario: saved view, charge-motion close-up, linked 2D equatorial section, shell controls and legacy migration.
  await tid(page, 'scenario-spin').click();
  await expect(page.getByLabel('Linked 2D spin section')).toBeVisible();
  await expect(page.locator('[data-testid="spin-section"] [data-sample]')).toHaveCount(32);
  await page.getByRole('button', { name: 'Help', exact: true }).filter({ visible: true }).click();
  await tid(page, 'about-views').click();
  await page.getByRole('link', { name: 'The video’s shared rotation (4:44)' }).click();
  await expect(page.getByTestId('about-sheet')).toHaveCount(0);
  const closeup = page.getByLabel('Local charge motion close-up', { exact: true });
  await expect(closeup).toContainText('Sample 2231');
  await page.getByRole('button', { name: 'Conventional current qv', exact: true }).click();
  await expect(page.getByTestId('charge-motion-explanation')).toContainText('point together');
  await tid(page, 'transport-next').click();
  await expect(closeup).toContainText('tick 120');

  await choose(page, 'Equatorial section');
  await page.getByRole('button', { name: 'Inspect section pair 2229', exact: true }).click();
  await expect(page.getByTestId('electron-pair-centre')).toHaveText('0.6000, 0, 0');
  await choose(page, 'Charge motion');
  await expect(closeup).toContainText('Sample 2229');
  await page.keyboard.press('Escape');
  await expect(closeup).toHaveCount(0);
  await expect(page.getByText('Select a pair on a shell', { exact: false })).toBeVisible();
  await choose(page, 'Equatorial section');

  await inspector(page, 'Setup'); await choose(page, '1×'); await choose(page, '4');
  await expect(page.locator('[data-testid="spin-section"] [data-sample]')).toHaveCount(64);
  await tid(page, 'dock-shells').click();
  await page.getByRole('button', { name: 'Inspect spin band at 0.6 R', exact: true }).click();
  await expect(page.getByTestId('electron-spin-rate')).toHaveText('19.10° / τ');
  await page.getByRole('button', { name: 'Inspect spin band at 2.8 R', exact: true }).click();
  await expect(page.getByTestId('electron-spin-rate')).toHaveText('0.88° / τ');
  await inspector(page, 'Setup'); await choose(page, 'Alternate');
  await inspector(page, 'Selection'); await expect(page.getByTestId('electron-spin-rate')).toHaveText('-0.88° / τ');
  await inspector(page, 'Setup'); await choose(page, 'spin down'); await tid(page, 'params-apply').click();
  await inspector(page, 'Selection'); await expect(page.getByTestId('electron-spin-rate')).toHaveText('0.88° / τ');
  await inspector(page, 'Setup'); await choose(page, 'Shared'); await choose(page, 'X'); await tid(page, 'params-apply').click();
  await expect(page.locator('.electron-section header')).toContainText('Looking from +X');

  await inspector(page, 'View'); await page.getByLabel('Linked 2D section', { exact: true }).uncheck();
  await expect(page.getByLabel('Linked 2D spin section')).toHaveCount(0);
  await page.locator('.electron-workbench-root').getByTestId('split-toggle').click();
  await expect(page.getByLabel('Linked 2D section', { exact: true })).toBeChecked();
  await page.keyboard.press('Backslash'); await expect(page.getByLabel('Linked 2D spin section')).toHaveCount(0);
  await page.getByLabel('Linked 2D section', { exact: true }).check();

  const download = page.waitForEvent('download'); await tid(page, 'file-save').click();
  const saved = JSON.parse(await readFile((await (await download).path())!, 'utf8'));
  expect(saved.view.spinDisplay).toEqual({ count: 4, gain: 1, alternating: false, section: true, guides: true });
  saved.version = 1; saved.state.model = 'electron-polarization/1'; delete saved.view.shells;
  await tid(page, 'file-input').setInputFiles({ name: 'legacy.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(saved)) });
  await expect(tid(page, 'notice')).toContainText('Updated an older experiment');
  expect(errors).toEqual([]);
});

test('electron pauses when hidden and recovers actual WebGL loss', async ({ page }) => {
  await openElectron(page); await tid(page, 'transport-run').click();
  await expect.poll(async () => parseInt((await page.getByTestId('electron-tick').innerText()).split(' ')[1])).toBeGreaterThan(0);
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, value: true }); document.dispatchEvent(new Event('visibilitychange')); });
  await expect(tid(page, 'transport-run')).toContainText('Run');
  await page.evaluate(() => { delete (document as unknown as Record<string, unknown>).hidden; });
  await tid(page, 'event-aligned').click();
  await expect(page.getByTestId('electron-tick')).toContainText('Tick 360');
  await page.locator('.electron-viewport canvas').evaluate((canvas: HTMLCanvasElement) => canvas.getContext('webgl2')!.getExtension('WEBGL_lose_context')!.loseContext());
  await expect(page.getByRole('heading', { name: 'Electron viewport needs attention' })).toBeVisible();
  await expect(tid(page, 'transport-run')).toBeDisabled();
  await page.getByRole('button', { name: 'Recover electron viewport' }).click();
  await expect(page.getByRole('heading', { name: 'Electron viewport needs attention' })).not.toBeVisible();
  await expect(page.getByTestId('electron-tick')).toContainText('Tick 360');
  await tid(page, 'timeline').press('End');
  await expect(tid(page, 'transport-run')).toBeDisabled();
});
