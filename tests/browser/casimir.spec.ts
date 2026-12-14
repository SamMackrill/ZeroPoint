import { expect, test, type Page } from '@playwright/test';
import { tid } from './ids';

const time = (page: Page) => page.getByTestId('casimir-time').filter({ visible: true });

async function openCasimir(page: Page) {
  await page.goto('/#/casimir');
  await expect(time(page)).toBeVisible();
  return page.locator('.casimir-workbench-root');
}
async function inspector(page: Page, name: 'Setup' | 'View' | 'Selection') {
  await page.getByRole('tab', { name, exact: true }).filter({ visible: true }).click();
}
async function jumpTau(page: Page, count: number) {
  for (let i = 0; i < count; i++) await tid(page, 'transport-next').click();
}

test('charge modes, pressure, transport, layers, files and retained paused navigation', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await openCasimir(page);
  await expect(time(page)).toHaveText('0.00 τ');
  await tid(page, 'transport-step').click();
  await expect(time(page)).toHaveText('0.03 τ');
  // Jump 6 τ deterministically instead of waiting 5+ s of real-time animation frames.
  await jumpTau(page, 6);
  await expect(tid(page, 'motion-tendency')).toHaveText('Apart');
  expect(Number(await tid(page, 'pressure-difference').innerText())).toBeGreaterThan(0);

  // Save, reset, load paused at the same moment, reject malformed files, and export CSV.
  const savedTime = await time(page).innerText();
  const downloadPromise = page.waitForEvent('download'); await tid(page, 'file-save').click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toMatch(/^zeropoint-casimir-electron-electron-tick-\d+\.json$/);
  await tid(page, 'transport-reset').click(); await expect(time(page)).toHaveText('0.00 τ');
  await tid(page, 'file-input').setInputFiles((await download.path())!);
  await expect(tid(page, 'notice')).toContainText('Playback is paused'); await expect(time(page)).toHaveText(savedTime);
  await tid(page, 'file-input').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{}') });
  await expect(tid(page, 'notice')).toContainText('Could not load'); await expect(time(page)).toHaveText(savedTime);
  await tid(page, 'export-menu').click(); const csv = page.waitForEvent('download'); await tid(page, 'export-pressure-csv').click();
  expect((await csv).suggestedFilename()).toBe('zeropoint-casimir-electron-electron-pressure.csv');

  // Switch pairing to attraction, verify pressure flips, layers toggle, and playback pauses on lab switch.
  await tid(page, 'scenario-electron-proton').click();
  await expect(time(page)).toHaveText('0.00 τ');
  await jumpTau(page, 6);
  await expect(tid(page, 'motion-tendency')).toHaveText('Together');
  await inspector(page, 'View');
  for (const key of ['pressure', 'interactions', 'zeptons']) await tid(page, `layer-${key}`).click();
  await expect(tid(page, 'layer-pressure')).toHaveAttribute('aria-pressed', 'false');
  await inspector(page, 'Setup');
  await page.getByRole('radio', { name: 'Released', exact: true }).click();
  await tid(page, 'info-charges').filter({ visible: true }).click();
  await expect(page.getByText(/^Charges respond to the model’s pressure difference\./)).toBeVisible();
  await page.keyboard.press('Escape');
  await page.getByRole('radio', { name: 'Held', exact: true }).click();
  const held = await time(page).innerText();
  await tid(page, 'transport-run').click();
  await tid(page, 'lab-medium').click();
  await tid(page, 'lab-casimir').click();
  await expect(tid(page, 'transport-run')).toContainText('Run');
  const after = await time(page).innerText();
  expect(Number.parseFloat(after)).toBeGreaterThanOrEqual(Number.parseFloat(held));
  await page.waitForTimeout(150);
  await expect(time(page)).toHaveText(after);
  await tid(page, 'transport-reset').click();
  await expect(time(page)).toHaveText('0.00 τ');
  expect(errors).toEqual([]);
});

test('pinned Zepton finishes its own lifetime, split loupe toggles, and About sources load', async ({ page }) => {
  const app = await openCasimir(page);
  await inspector(page, 'Selection');
  await app.getByRole('button', { name: 'Inspect newest Zepton' }).click();
  const identity = await app.locator('.casimir-life-heading strong').innerText();
  await expect(app.getByLabel('Follow next birth after annihilation')).not.toBeChecked();
  // Jump past the maximum Zepton lifetime instead of waiting in real time.
  await jumpTau(page, 4);
  await expect(app.getByText('Lifetime complete', { exact: true })).toBeVisible();
  await expect(app.locator('.casimir-life-heading strong')).toHaveText(identity);
  await expect(app.getByRole('progressbar', { name: 'Zepton lifetime' })).toHaveAttribute('aria-valuenow', '100');
  await app.getByLabel('Follow next birth after annihilation').check();
  await expect(app.locator('.casimir-life-heading strong')).not.toHaveText(identity);

  // Transport keys do nothing while About is open, and Sources links resolve to the PDF.
  const paused = await time(page).innerText();
  await page.getByRole('button', { name: 'Illustrative model' }).filter({ visible: true }).click();
  const about = page.getByTestId('about-sheet');
  await expect(about.getByText(/Section 5 leaves the quantitative force law unresolved/)).toBeVisible();
  await about.getByRole('tabpanel').focus();
  await page.keyboard.press('Space'); await page.keyboard.press('ArrowRight');
  await expect(time(page)).toHaveText(paused); await expect(tid(page, 'transport-run')).toContainText('Run');
  await about.getByRole('tab', { name: 'Sources' }).click();
  const link = about.getByRole('link', { name: 'Read Section 4' });
  const response = await page.request.get((await link.getAttribute('href'))!.split('#')[0]);
  expect(response.ok()).toBe(true);
  expect(response.headers()['content-type']).toContain('pdf');
  await page.keyboard.press('Escape');

  // The loupe opens 2-up beside the scene; 1-up returns it to the Selection tab.
  await expect(app.getByRole('region', { name: 'Lifetime loupe' }).locator('.casimir-loupe')).toBeVisible();
  await expect(app.locator('.casimir-selection .casimir-loupe')).toHaveCount(0);
  await app.getByTestId('split-toggle').click();
  await expect(app.getByRole('region', { name: 'Lifetime loupe' })).toHaveCount(0);
  await expect(app.locator('.casimir-selection .casimir-loupe')).toBeVisible();
});
