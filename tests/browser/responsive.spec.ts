import { expect, test } from '@playwright/test';
import { tid } from './ids';

test('laptop, tablet and narrow camera breakpoints adapt rail, inspector drawer, dock and camera select', async ({ page }) => {
  // 1280–1439 px: rail starts collapsed to icons on first visit.
  await page.setViewportSize({ width: 1366, height: 860 });
  await page.goto('/'); await expect(tid(page, 'transport-run')).toBeEnabled();
  await expect.poll(async () => (await page.locator('.medium-workbench .workbench-rail').boundingBox())?.width ?? 0).toBeLessThan(80);

  // Tablet (1024×768): overlay rail & inspector, collapsed dock, split toggle kept, no header search, L & Ctrl+K open drawer.
  await page.setViewportSize({ width: 1024, height: 768 });
  await expect(tid(page, 'nav-open').filter({ visible: true })).toBeVisible();
  await expect(tid(page, 'header-search').filter({ visible: true })).toHaveCount(0);
  await expect(page.locator('.medium-workbench .dock-strip')).toBeVisible();
  expect((await page.locator('.medium-workbench .workbench-viewport').boundingBox())!.height).toBeGreaterThan(450);
  await expect(page.locator('.medium-workbench').getByTestId('split-toggle')).toBeVisible();
  const drawer = page.getByRole('dialog', { name: 'Inspector' });
  await page.locator('body').press('l');
  await expect(drawer).toBeVisible();
  await expect(drawer.getByRole('tab', { name: 'View', exact: true })).toHaveAttribute('aria-selected', 'true');
  await page.keyboard.press('Escape'); await expect(drawer).toHaveCount(0);
  await page.keyboard.press('Control+k');
  await page.getByRole('combobox', { name: 'Command palette' }).fill('frequency centre');
  await page.keyboard.press('Enter');
  await expect(drawer.locator('[data-testid="param-frequency"] input')).toBeFocused();

  // Below 851 px: camera presets collapse into a compact select that switches cameras and syncs back at 1280 px.
  await page.keyboard.press('Escape');
  await page.setViewportSize({ width: 800, height: 900 });
  const medium = page.locator('.medium-workbench');
  await expect(medium.getByTestId('camera')).toBeHidden();
  const select = medium.getByRole('combobox', { name: 'Camera' });
  await expect(select).toHaveValue('perspective');
  await select.click({ trial: true }); await select.selectOption('top');
  await expect.poll(() => page.evaluate(() => location.hash)).toContain('cam=top');
  await page.setViewportSize({ width: 1280, height: 900 });
  await expect(medium.getByRole('radio', { name: 'Top', exact: true })).toHaveAttribute('aria-checked', 'true');
  await expect(select).toBeHidden();

  // Following a link to Light closes any open drawer, and Light's narrow camera select also works.
  await page.setViewportSize({ width: 800, height: 900 });
  await expect(select).toBeVisible(); // the narrow layout is in place before we press a key
  await page.locator('body').press('l'); await expect(drawer).toBeVisible();
  await page.evaluate(() => { location.hash = '#/light'; });
  await expect(page.getByTestId('light-tick').filter({ visible: true })).toBeVisible();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  const light = page.locator('.light-workbench-root').getByRole('combobox', { name: 'Camera' });
  await light.click({ trial: true }); await light.selectOption({ index: 1 });
  await expect.poll(() => page.evaluate(() => location.hash)).toContain('cam=');
});

test('phone layout uses bottom-sheet inspector, scenario picker, no split/compare/palette, and fits every lab without overflow', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/'); await expect(tid(page, 'transport-run').filter({ visible: true })).toBeEnabled();
  const root = page.locator('.medium-workbench');
  await expect(root.getByTestId('split-toggle')).toHaveCount(0);
  await expect(root.getByTestId('dock-compare')).toHaveCount(0);
  await page.keyboard.press('Control+k'); await expect(page.getByRole('combobox', { name: 'Command palette' })).toHaveCount(0);

  // Header scenario picker opens library sheet; wide layout hides the picker button.
  const picker = tid(page, 'scenario-picker').filter({ visible: true });
  await expect(picker).toHaveAccessibleName('Scenario: Balanced medium. Choose another');
  await picker.click();
  const library = page.getByRole('dialog', { name: 'Experiment library' });
  await expect(library).toBeVisible();
  await library.getByTestId('scenario-sparse').click();
  await expect(library).toBeHidden();
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Sparse fluctuations');

  // Inspector opens as a bottom sheet anchored to 844 px.
  await page.getByRole('button', { name: 'Open inspector' }).click();
  const sheet = (await page.getByRole('dialog', { name: 'Inspector' }).boundingBox())!;
  expect(Math.round(sheet.y + sheet.height)).toBe(844);
  expect(sheet.width).toBe(390);
  await page.getByRole('button', { name: 'Close inspector' }).click();

  // Check horizontal overflow across all six labs on a 390 px phone, plus Casimir's loupe staying in Selection.
  const checkFits = async (name: string) => expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), `${name} phone overflow`).toBe(true);
  await checkFits('medium');
  for (const [lab, hash] of [['light', '#/light'], ['double-slit', '#/double-slit'], ['electron', '#/electron/charge-flux'], ['vdw', '#/vdw/pressure'], ['casimir', '#/casimir']] as const) {
    await page.evaluate(h => { location.hash = h; }, hash);
    if (lab === 'double-slit') await expect(page.getByTestId('slit-diagram').filter({ visible: true })).toBeVisible();
    else if (lab === 'vdw') await expect(page.locator('.vdw-diagram').filter({ visible: true })).toBeVisible();
    else if (lab === 'casimir') await expect(page.getByTestId('casimir-time').filter({ visible: true })).toBeVisible();
    else if (lab === 'light') await expect(page.getByTestId('light-tick').filter({ visible: true })).toBeVisible();
    else await expect(page.getByLabel('Electron property investigations', { exact: true })).toBeVisible();
    await checkFits(lab);
  }
  await page.getByRole('button', { name: 'Open inspector' }).filter({ visible: true }).click();
  await page.getByRole('tab', { name: 'Selection', exact: true }).filter({ visible: true }).click();
  await expect(page.locator('.casimir-selection .casimir-loupe').filter({ visible: true })).toBeVisible();
  await page.getByRole('button', { name: 'Close inspector' }).filter({ visible: true }).click();
  await page.setViewportSize({ width: 1440, height: 900 });
  await expect(tid(page, 'scenario-picker').filter({ visible: true })).toHaveCount(0);
});
