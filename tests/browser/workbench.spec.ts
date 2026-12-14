import { test, expect, type Page } from '@playwright/test';
import { tid } from './ids';

const scenario = (page: Page) => page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true });
const inspector = (page: Page, name: 'Setup' | 'View' | 'Selection') => page.getByRole('tab', { name, exact: true }).filter({ visible: true }).click();

test('medium controls, selection, split pane, checkpoints, files, parameters and telemetry', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', error => errors.push(error.message));
  await page.goto('/'); await expect(tid(page, 'transport-run')).toBeEnabled();
  await expect(page.getByTestId('tick')).toHaveText('Tick 0');

  // Deterministic fixed-centre check from Tick 0 -> Tick 1, and Setup tab stays active while stepping with a selection.
  await inspector(page, 'Selection'); await page.getByRole('button', { name: 'Select first active dipole' }).click();
  await expect(page.locator('.dipole-inspector h2')).toContainText('Dipole ');
  const centre = page.getByTestId('dipole-readouts').locator('.readout').filter({ has: page.locator('dt', { hasText: 'Fixed centre' }) }).locator('.readout-value');
  const position = await centre.innerText();
  await inspector(page, 'Setup');
  await tid(page, 'transport-step').click(); await expect(page.getByTestId('tick')).toHaveText('Tick 1');
  await expect(page.getByRole('tab', { name: 'Setup', exact: true })).toHaveAttribute('aria-selected', 'true');
  await inspector(page, 'Selection'); await expect(centre).toHaveText(position);

  // Run/pause, split close-up pane, F focus, Esc clear, and canvas click pick.
  await tid(page, 'transport-run').click(); await expect(tid(page, 'transport-run')).toContainText('Pause');
  await expect.poll(async () => +(await page.getByTestId('tick').innerText()).replace('Tick ', '')).toBeGreaterThan(3);
  await tid(page, 'transport-run').click(); await expect(tid(page, 'transport-run')).toContainText('Run');
  await expect.poll(async () => { const before = await page.getByTestId('tick').innerText(); await page.waitForTimeout(150); return before === await page.getByTestId('tick').innerText(); }).toBe(true);
  const paused = await page.getByTestId('tick').innerText();

  await page.getByRole('button', { name: 'Select first active dipole' }).click();
  await expect(page.locator('.dipole-inspector h2')).toContainText('Dipole ');
  await page.keyboard.press('Backslash');
  const pane = page.getByRole('region', { name: 'Dipole close-up' });
  await expect(pane.locator('figcaption strong')).toContainText('Dipole ');
  await page.keyboard.press('f');
  await page.keyboard.press('Escape');
  await expect(page.getByText('No active selection')).toBeVisible();
  await expect(pane).toContainText('Select a dipole');
  await page.locator('.medium-workbench').getByTestId('split-toggle').click(); await expect(pane).toHaveCount(0);
  await page.getByRole('radio', { name: 'Top', exact: true }).click(); await page.getByRole('radio', { name: 'Perspective', exact: true }).click();
  const canvas = page.locator('canvas'), box = (await canvas.boundingBox())!;
  for (const y of [0.5, 0.45, 0.55]) for (let x = 0.3; x <= 0.7 && await page.getByText('No active selection').isVisible(); x += 0.04) await canvas.click({ position: { x: box.width * x, y: box.height * y } });
  await expect(page.locator('.dipole-inspector h2')).toContainText('Dipole ');
  await page.locator('canvas').click({ position: { x: 5, y: 5 } });
  await expect(page.getByText('No active selection')).toBeVisible();

  // Checkpoints, save/load, bad file rejection, seed/scenario/layers, telemetry and About sources.
  await tid(page, 'capture').click(); await expect(page.locator('.timeline-marker')).toHaveCount(1);
  const captured = await page.getByTestId('tick').innerText();
  await tid(page, 'transport-step').click(); await page.locator('.timeline-marker').click(); await expect(page.getByTestId('tick')).toHaveText(captured);
  const downloadPromise = page.waitForEvent('download'); await tid(page, 'file-save').click(); const path = await (await downloadPromise).path();
  await tid(page, 'transport-reset').click(); await expect(page.getByTestId('tick')).toHaveText('Tick 0');
  await tid(page, 'file-input').setInputFiles(path!); await expect(page.getByTestId('tick')).toHaveText(captured);
  await tid(page, 'file-input').setInputFiles({ name: 'bad.json', mimeType: 'application/json', buffer: Buffer.from('{"format":"bad"}') });
  await expect(tid(page, 'notice')).toContainText('Could not load file'); await expect(page.getByTestId('tick')).toHaveText(captured);
  expect(paused).not.toBe('Tick 0');

  await inspector(page, 'Setup');
  const seed = page.getByRole('textbox', { name: /^Random seed/ }); await seed.fill('42'); await seed.press('Enter');
  await tid(page, 'params-apply').click(); await expect(page.getByTestId('tick')).toHaveText('Tick 0');
  await expect(page.locator('.workbench-status')).toContainText('Seed 42');
  await tid(page, 'scenario-sparse').click(); await expect(scenario(page)).toHaveText('Sparse fluctuations');
  await page.getByRole('slider', { name: /Peak pair separation/ }).press('End');
  await expect(scenario(page)).toContainText('modified');
  await page.getByRole('slider', { name: /Frequency centre/ }).press('End');
  await expect(tid(page, 'status-telemetry')).toHaveCount(0);
  await tid(page, 'settings').filter({ visible: true }).click(); await tid(page, 'setting-telemetry').check(); await page.keyboard.press('Escape');
  await expect(page.locator('.medium-workbench .workbench-status')).toContainText('Parameter revision');
  await expect(page.locator('.medium-workbench .workbench-status')).toContainText(/\d+ fps/);
  await expect(page.locator('.medium-workbench .workbench-status')).toContainText('WebGL 2');
  await expect(page.locator('.medium-workbench .workbench-status')).toContainText(/A \d+\.\d{3} ms\/step/);
  await tid(page, 'dock-events').click(); await expect(page.locator('.event-list')).toContainText('frequency 3 f₀');

  await inspector(page, 'View');
  await page.getByRole('radio', { name: 'Points', exact: true }).click();
  await tid(page, 'layer-slice').click(); await expect(page.getByRole('slider', { name: 'Slice Z' })).toBeVisible();
  await page.getByRole('button', { name: 'Illustrative model' }).filter({ visible: true }).click();
  await tid(page, 'about-sources').click();
  const casimirLink = page.getByRole('link', { name: 'Read experiment plan' });
  const response = await page.request.get((await casimirLink.getAttribute('href'))!);
  expect(response.ok()).toBe(true); expect(await response.text()).toContain('Status: analytic comparison implemented');
  await page.keyboard.press('Escape');
  await tid(page, 'export-menu').click(); const image = page.waitForEvent('download'); await tid(page, 'export-png').click();
  expect((await image).suggestedFilename()).toBe('zeropoint-field.png');
  expect(errors).toEqual([]);
});

test('medium hidden-tab pause, plot keys, WebGL recovery and layout switch', async ({ page }) => {
  await page.goto('/'); await expect(tid(page, 'transport-run')).toBeEnabled(); await expect(page.locator('canvas')).toHaveCount(1);
  for (let i = 0; i < 3; i++) await tid(page, 'transport-step').click();
  await expect(page.getByTestId('tick')).toHaveText('Tick 3');
  const plot = page.getByTestId('medium-plot-population').getByRole('img');
  await plot.focus(); await page.keyboard.press('ArrowRight'); await page.keyboard.press('ArrowRight');
  await page.waitForTimeout(150); await expect(page.getByTestId('tick')).toHaveText('Tick 3');

  // Visibility handler pauses playback cleanly.
  await tid(page, 'transport-run').click(); await expect(tid(page, 'transport-run')).toContainText('Pause');
  await page.evaluate(() => { Object.defineProperty(document, 'hidden', { configurable: true, value: true }); document.dispatchEvent(new Event('visibilitychange')); });
  await expect(tid(page, 'transport-run')).toContainText('Run');
  await page.evaluate(() => { delete (document as unknown as Record<string, unknown>).hidden; });
  const before = await page.getByTestId('tick').innerText();
  await page.waitForTimeout(150); await expect(page.getByTestId('tick')).toHaveText(before);

  // WebGL context loss holds Run, recovers cleanly, and survives viewport layout switches.
  await page.evaluate(() => { const gl = document.querySelector('canvas')!.getContext('webgl2')!; gl.getExtension('WEBGL_lose_context')!.loseContext(); });
  await expect(page.getByRole('heading', { name: 'Viewport needs attention' })).toBeVisible();
  await expect(tid(page, 'transport-run')).toBeDisabled();
  await page.getByRole('button', { name: 'Recover viewport' }).click();
  await expect(page.getByRole('heading', { name: 'Viewport needs attention' })).not.toBeVisible();
  await expect(tid(page, 'transport-run')).toBeEnabled();
  await expect(page.getByTestId('tick')).toHaveText(before);
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator('.workbench-viewport canvas').filter({ visible: true })).toHaveCount(1);
  await page.getByRole('button', { name: 'Open inspector' }).click(); await expect(page.getByRole('dialog', { name: 'Inspector' })).toBeVisible();
  await page.keyboard.press('Escape'); await expect(page.getByRole('dialog', { name: 'Inspector' })).not.toBeVisible();
  await expect(page.getByRole('button', { name: 'Open inspector' })).toBeFocused();
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(page.locator('.workbench-viewport canvas').filter({ visible: true })).toHaveCount(1);
});

test('keyboard shortcuts, Help › Shortcuts, command palette and header search', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('/'); await expect(tid(page, 'transport-run')).toBeEnabled(); await expect(page.locator('canvas')).toBeVisible();
  await page.keyboard.press('2'); await expect(page.getByRole('radio', { name: 'Top', exact: true })).toHaveAttribute('aria-checked', 'true');
  await page.keyboard.press('ArrowRight'); await expect(page.getByTestId('tick')).toHaveText('Tick 1');
  await page.keyboard.press('Shift+ArrowRight'); await expect(page.getByTestId('tick')).toHaveText('Tick 121');
  await page.keyboard.press('>'); await expect(page.getByRole('radio', { name: '2× speed' })).toHaveAttribute('aria-checked', 'true');
  await page.keyboard.press('<'); await expect(page.getByRole('radio', { name: '1× speed' })).toHaveAttribute('aria-checked', 'true');
  await page.keyboard.press('c'); await expect(tid(page, 'notice')).toContainText('Checkpoint captured at tick 121');
  await page.keyboard.press('l'); await expect(page.getByRole('tab', { name: 'View', exact: true })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('r'); await expect(page.getByRole('radio', { name: 'Points', exact: true })).toHaveAttribute('aria-checked', 'true');
  await page.keyboard.press('Home'); await expect(page.getByTestId('tick')).toHaveText('Tick 0');

  // Help › Shortcuts lists shortcuts and blocks transport keys while open.
  await page.keyboard.press('Shift+Slash');
  const help = page.getByTestId('about-sheet'); await tid(page, 'about-shortcuts').click();
  await expect(help.getByRole('region', { name: 'Transport shortcuts' })).toContainText('Capture checkpoint');
  await expect(help.getByRole('region', { name: 'View shortcuts' })).toContainText('Focus mode');
  await page.keyboard.press('Space'); await expect(tid(page, 'transport-run')).toContainText('Run');
  await page.keyboard.press('Escape'); await expect(help).toHaveCount(0);

  // Header search opens palette and returns focus on Esc; palette jumps to params, layers, scenarios and labs.
  const search = tid(page, 'header-search').filter({ visible: true });
  await search.click();
  const input = page.getByRole('combobox', { name: 'Command palette' });
  await expect(input).toBeFocused();
  await input.fill('Top camera'); await expect(page.getByRole('option', { name: /Top camera/ })).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(input).toHaveCount(0); await expect(search).toBeFocused();

  const palette = async (query: string) => {
    await page.keyboard.press('Control+k');
    await page.getByRole('combobox', { name: 'Command palette' }).fill(query);
    await page.keyboard.press('Enter');
    await expect(page.getByRole('combobox', { name: 'Command palette' })).toHaveCount(0);
  };
  await palette('frequency centre');
  await expect(page.locator('[data-testid="param-frequency"] input').filter({ visible: true })).toBeFocused();
  await page.keyboard.press('Escape');
  await palette('hide cell boundaries');
  await page.getByRole('tab', { name: 'View', exact: true }).click();
  await expect(tid(page, 'layer-bounds')).toHaveAttribute('aria-pressed', 'false');
  await palette('sparse fluctuations');
  await expect(scenario(page)).toContainText('Sparse fluctuations');
  await palette('light through');
  await expect(page.getByTestId('light-tick')).toBeVisible();
  expect(errors).toEqual([]);
});
