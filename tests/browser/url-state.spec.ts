import { expect, test } from '@playwright/test';
import { tid } from './ids';

test('links open labs with scenario, tick, camera, layers and selection, and address bar tracks changes', async ({ page }) => {
  const errors: string[] = []; page.on('pageerror', e => errors.push(e.message));
  await page.goto('/#/electron/spin?axis=x&cam=orbit&t=120&L=%2Bradius');
  await expect(page.locator('.workbench-breadcrumb [aria-current=page]').filter({ visible: true })).toHaveText('Spin in the field');
  await expect(page.getByTestId('electron-tick')).toContainText('Tick 120');
  await expect(page.getByRole('radio', { name: 'Orbit', exact: true })).toHaveAttribute('aria-checked', 'true');
  await expect(page.getByRole('radio', { name: 'X', exact: true })).toHaveAttribute('aria-checked', 'true');
  await page.getByRole('tab', { name: 'View', exact: true }).filter({ visible: true }).click();
  await expect(tid(page, 'layer-radius')).toHaveAttribute('aria-pressed', 'true');
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/electron/spin?axis=x&cam=orbit&t=120&L=+radius');

  // Switch via hash to Light with a pinned selection, then to Medium and verify Copy link writes live changes.
  await page.evaluate(() => { location.hash = '#/light?sel=3'; });
  await expect(page.getByTestId('light-tick')).toBeVisible();
  await page.getByRole('tab', { name: 'Selection', exact: true }).filter({ visible: true }).click();
  await expect(page.locator('.light-workbench-root .light-selection-head h3')).toHaveText('Pair 4');
  await expect(page.getByRole('button', { name: 'Follow active', exact: true })).toBeVisible();
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/light?sel=3');

  await tid(page, 'lab-medium').click(); await expect(tid(page, 'transport-run')).toBeEnabled();
  await page.getByRole('tab', { name: 'Setup', exact: true }).filter({ visible: true }).click();
  await page.getByRole('slider', { name: /Peak pair separation/ }).press('End');
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/medium/balanced?separation=0.8');
  await page.getByRole('radio', { name: 'Top', exact: true }).click();
  await page.keyboard.press('Control+Shift+c');
  await expect(tid(page, 'notice').filter({ visible: true })).toContainText(/Link copied|Copy this link/);
  expect(await page.evaluate(() => location.hash)).toBe('#/medium/balanced?separation=0.8&cam=top');
  expect(errors).toEqual([]);
});

test('invalid or hidden link settings are ignored with a notice and dropped from the address bar', async ({ page }) => {
  await page.goto('/#/electron/spin?sel=2300'); // a pair on shell 2, visible with the default two shells
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/electron/spin?sel=2300');
  await page.getByRole('tab', { name: 'Setup', exact: true }).filter({ visible: true }).click();
  await page.getByRole('radio', { name: '1', exact: true }).filter({ visible: true }).click(); // one visible shell hides it
  await expect.poll(() => page.evaluate(() => location.hash)).toBe('#/electron/spin?spinDisplay.count=1');

  await page.evaluate(() => { location.hash = '#/electron/spin?spinDisplay.count=1&sel=2300'; });
  await expect(tid(page, 'notice').filter({ visible: true })).toContainText('Ignored link settings that don’t apply: selection 2300');
  await page.evaluate(() => { location.hash = '#/electron/charge-flux?sel=5'; });
  await expect(tid(page, 'notice').filter({ visible: true })).toContainText('selection 5');
  await page.evaluate(() => { location.hash = '#/light?wavelength=9&bogus=1'; });
  await expect(page.getByTestId('light-tick')).toBeVisible();
  await expect(tid(page, 'notice').filter({ visible: true })).toContainText('Ignored link settings that don’t apply: wavelength, bogus');
});
