import { readFile } from 'node:fs/promises';
import { expect, test, type Page } from '@playwright/test';
import { tid } from './ids';

/** Type a value into a Setup parameter. */
async function set(page: Page, label: string, value: string) {
  await page.getByRole('tab', { name: 'Setup', exact: true }).filter({ visible: true }).click();
  const field = page.getByRole('textbox', { name: new RegExp(`^${label}`) }).filter({ visible: true });
  await field.fill(value); await field.press('Enter');
}

test('the photon reaches B through two slits, halts at light speed, runs/pauses and scrubs', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('/#/double-slit');
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Two slits');
  const state = page.getByTestId('slit-state'), tick = page.getByTestId('slit-tick');
  await expect(tid(page, 'slit-arrival')).toHaveText('8.00 τ');
  await expect(tid(page, 'slit-edge')).toHaveText('2.50');
  await expect(page.getByTestId('slit-wall').locator('line')).toHaveCount(3);

  // Scrub directly to tick 15: first pair at midlife, field reaches B through both slits.
  await tid(page, 'timeline').fill('15');
  await expect(tick).toContainText('Tick 15');
  await expect(state).toHaveText('Pair 1 of 16 · its field reaches B through both slits');
  await expect(page.getByTestId('slit-routes').locator('polyline')).toHaveCount(2);
  await expect(tid(page, 'slit-field-b')).not.toHaveText('0.00');

  // Next goes to the hand-off at the wall, then to the arrival; event click and Home also seek.
  await tid(page, 'transport-next').click();
  await expect(tick).toContainText('Tick 240');
  await expect(state).toHaveText('Pair 9 of 16 · field zero at birth');
  await tid(page, 'transport-next').click();
  await expect(state).toHaveText('Absorbed at B at 8.00 τ, the straight-line time');
  await expect(tid(page, 'slit-photon')).toHaveText('Absorbed at B');
  await expect(tid(page, 'transport-run')).toBeDisabled();
  await tid(page, 'event-wall').click(); await expect(tick).toContainText('Tick 240');
  await page.keyboard.press('Home'); await expect(tick).toContainText('Tick 0');

  // Playback runs, Copy link captures live tick, and switching labs pauses playback.
  await tid(page, 'transport-run').click();
  const shown = async () => Number(/Tick (\d+)/.exec(await tick.innerText())![1]);
  await expect.poll(shown).toBeGreaterThan(20);
  await page.keyboard.press('Control+Shift+c');
  expect(Number(/[?&]t=(\d+)/.exec(await page.evaluate(() => location.hash))?.[1] ?? 0)).toBeGreaterThan(20);
  await tid(page, 'lab-medium').click();
  await tid(page, 'lab-double-slit').click();
  await expect(tid(page, 'transport-run')).toContainText('Run');
  const held = await tick.innerText();
  await page.waitForTimeout(150); await expect(tick).toHaveText(held);

  // Live slit geometry updates the Reach tab; light-speed halts at the wall; open path has no wall or params.
  await set(page, 'Slit distance from path', '4');
  await expect(tid(page, 'slit-edge')).toHaveText('3.50');
  await tid(page, 'dock-reach').click();
  await expect(tid(page, 'slit-speed')).toHaveText('≥ 7.0');
  await expect(tid(page, 'slit-route')).toContainText('11.31 λ');
  await tid(page, 'scenario-light-speed').click();
  await expect(tick).toContainText('Tick 0');
  await expect(tid(page, 'slit-arrival')).toHaveText('Never');
  await expect(page.getByTestId('slit-reach-text')).toContainText('the photon never arrives');
  await expect(page.getByRole('slider', { name: 'Slit distance from path' })).toHaveAttribute('aria-valuenow', '4');
  await expect(page.getByTestId('slit-reach')).toBeVisible();
  await tid(page, 'transport-next').click();
  await expect(tick).toContainText('Tick 240');
  await expect(state).toHaveText('Halted at the wall · no field reached a slit');
  await tid(page, 'dock-plots').click();
  await expect(page.getByTestId('slit-arrival-plot')).toHaveText('No field reaches B at any time in this run.');
  await tid(page, 'scenario-open').click();
  await expect(page.getByTestId('slit-wall')).toHaveCount(0);
  await expect(page.getByText('This scenario has no parameters.').filter({ visible: true })).toBeVisible();
  await expect(tid(page, 'slit-arrival')).toHaveText('8.00 τ');
  expect(errors).toEqual([]);
});

test('layers, the source figure, links, files and CSV', async ({ page }) => {
  await page.goto('/#/double-slit/light-speed?slitWidth=2&t=100&L=-zeptons');
  const tick = page.getByTestId('slit-tick');
  await expect(tick).toContainText('Tick 100');
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Fields at light speed');
  await expect(page.getByRole('slider', { name: 'Slit width' })).toHaveAttribute('aria-valuenow', '2');
  await expect(page.getByTestId('slit-zeptons')).toHaveCount(0);
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/double-slit/light-speed?slitWidth=2&t=100&L=-zeptons');
  await page.getByRole('tab', { name: 'View', exact: true }).click();
  await tid(page, 'layer-zeptons').click();
  await expect(page.getByTestId('slit-zeptons').locator('g')).toHaveCount(558);
  await tid(page, 'layer-reach').click();
  await expect(page.getByTestId('slit-reach')).toHaveCount(0);

  // Fleming's figure sits beside the diagram in the split view; a hash link without split closes it.
  const figure = page.locator('.slit-figure-pane img');
  await page.locator('.slit-workbench-root').getByTestId('split-toggle').click();
  await expect(figure).toHaveAttribute('src', /figure-19-3\.jpeg$/);
  await expect.poll(() => figure.evaluate((el: HTMLImageElement) => el.naturalWidth)).toBeGreaterThan(0);
  await page.keyboard.press('Backslash'); await expect(figure).toHaveCount(0);
  await page.keyboard.press('Backslash'); await expect(figure).toHaveCount(1);
  await page.evaluate(() => { location.hash = '#/double-slit/light-speed?slitWidth=2&t=100&L=-reach,-zeptons'; });
  await expect(figure).toHaveCount(0);
  await expect(tick).toContainText('Tick 100');

  // Save, change scenario, load back, reject malformed file, and export CSV.
  const saving = page.waitForEvent('download'); await tid(page, 'file-save').click(); const file = await (await saving).path();
  expect(JSON.parse(await readFile(file!, 'utf8'))).toMatchObject({ format: 'zeropoint-double-slit', model: 'double-slit/2', scenario: 'light-speed', tick: 100, params: { slitWidth: 2, fields: 'light' }, view: { reach: false } });
  await tid(page, 'scenario-slits').click(); await expect(tick).toContainText('Tick 0');
  await tid(page, 'file-input').setInputFiles(file!);
  await expect(tid(page, 'notice')).toContainText('Loaded “Fields at light speed” at tick 100');
  await expect(tick).toContainText('Tick 100');
  await expect(tid(page, 'slit-arrival')).toHaveText('Never');
  await tid(page, 'file-input').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{"format":"zeropoint-double-slit","version":1,"model":"double-slit/1","scenario":"slits","params":{"slitOffset":9}}') });
  await expect(tid(page, 'notice')).toContainText('Could not load: Slit distance from path must be a number from 2 to 5.');
  await tid(page, 'export-menu').click(); const pending = page.waitForEvent('download'); await tid(page, 'export-csv').click();
  expect((await pending).suggestedFilename()).toBe('double-slit-light-speed.csv');

  // Chapter 19's figures and what Fleming leaves open are in the About sheet.
  await page.keyboard.press('Shift+Slash');
  const about = page.getByTestId('about-sheet');
  await expect(about).toContainText('What Fleming leaves open');
  await about.getByRole('tab', { name: 'Sources' }).click();
  const figures = about.locator('.slit-source-grid img');
  await expect(figures).toHaveCount(2);
  for (const img of await figures.all()) { await img.scrollIntoViewIfNeeded(); await expect.poll(() => img.evaluate((el: HTMLImageElement) => el.naturalWidth)).toBeGreaterThan(0); }
  expect((await page.request.get('/docs/double-slit-model.md')).ok()).toBe(true);
});
