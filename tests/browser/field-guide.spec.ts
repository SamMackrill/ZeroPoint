import { expect, test } from '@playwright/test';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import deployment from '../../here-now.json' with { type: 'json' };
import { FIELD_GUIDE, GUIDE_TOPICS } from '../../src/app/fieldGuide';
import { LABS } from '../../src/book/labs';
import { CHAPTERS } from '../../src/book/toc';
import type { LabId } from '../../src/book/types';

test('guide anchors resolve and each chapter and scenario links back from its own notes', async ({ page }) => {
  await page.goto('/' + FIELD_GUIDE);
  const { broken, duplicates, chapters, topics } = await page.evaluate(() => {
    const ids = Array.from(document.querySelectorAll('[id]'), node => node.id);
    const seen = new Set(ids);
    return {
      broken: Array.from(document.querySelectorAll<HTMLAnchorElement>('a[href^="#"]'), a => a.hash).filter(hash => !seen.has(hash.slice(1))),
      duplicates: ids.length - seen.size,
      chapters: Array.from(document.querySelectorAll<HTMLAnchorElement>('article[id^="chapter-"] a[href^="../book/"]'), a => [a.closest('article')!.id, a.hash]),
      topics: Array.from(document.querySelectorAll<HTMLAnchorElement>('.try a[href^="../#/"]'), a => [a.hash, a.parentElement!.previousElementSibling!.id]),
    };
  });
  expect(broken).toEqual([]);
  expect(duplicates).toBe(0);
  expect(chapters).toEqual(CHAPTERS.map(c => [`chapter-${c.n}`, `#/ch/${c.n}`]));
  const scenarios = (Object.keys(LABS) as LabId[]).flatMap(lab =>
    Object.keys(LABS[lab].scenarios).map(id => [`#/${lab}/${id}`, GUIDE_TOPICS[lab][id]]));
  expect(topics.sort()).toEqual(scenarios.sort());
});

test('read a chapter, inspect its guide notes and return to a working figure', async ({ page }) => {
  await page.goto('/book/#/ch/5');
  await expect(page.getByRole('link', { name: 'Field guide', exact: true })).toBeVisible();
  await page.getByRole('link', { name: 'Chapter notes in the field guide' }).click();
  await expect(page.locator('#chapter-5')).toBeInViewport();
  await page.locator('#chapter-5 a[href="#photon"]').click();
  await page.getByRole('link', { name: 'Fig. 5-1 · The photon sequence' }).click();
  await expect(page.getByTestId('item-5-1')).toBeInViewport();
});

test('on a phone, follow Sources from the lab to the guide and use both contents menus', async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto('/#/double-slit/light-speed');
  await page.getByRole('button', { name: 'Help', exact: true }).click();
  await page.getByRole('tab', { name: 'Sources' }).click();
  await page.getByRole('link', { name: 'Read about this scenario in the field guide' }).click();
  await expect(page.locator('#reach')).toBeInViewport();
  await page.getByRole('button', { name: 'Contents' }).click();
  await page.getByRole('link', { name: 'Book companion', exact: true }).click();
  await page.getByRole('button', { name: 'Menu' }).click();
  await page.getByRole('link', { name: 'Field guide', exact: true }).click();
  await expect(page.locator('#introduction')).toBeInViewport();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test('the web edition has working references without private files, and the offline copy restores them', async ({ page }) => {
  const comparison = page.locator('#Q001 td a').first();
  await page.goto('/' + FIELD_GUIDE);
  await expect(comparison).toHaveAttribute('href', '#gq-29');
  const notes = page.locator('article[id^="gq-"]');
  await expect(notes).toHaveCount(38);
  expect(await notes.evaluateAll(rows => rows.filter(row => {
    const links = row.querySelectorAll<HTMLAnchorElement>('a[data-copy^="GQ."]');
    return !links.length || [...links].some(link => link.hash !== '#' + row.id);
  }).map(row => row.id))).toEqual([]);
  await expect(page.locator('#B16 .source-link')).toHaveAttribute('href', /^https:\/\/fondationlouisdebroglie\.org\//);
  await expect(page.locator('a[data-copy][href^="papers/"]:not([data-copy^="B06a"]), a[href^="Goodbye"]')).toHaveCount(0);

  await page.goto(pathToFileURL(resolve(FIELD_GUIDE)).href);
  await expect(comparison).toHaveAttribute('href', /^Goodbye%20Quarks_.*#page=\d+$/);
  await expect(page.locator('#gq-2').getByRole('link', { name: 'GQ · pp. 15–33' })).toHaveAttribute('href', /#page=15$/);
  await expect(page.locator('#B16 .source-link')).toHaveAttribute('href', /^papers\/background\//);
  await expect(page.locator('.project-links a').first()).toHaveAttribute('href', deployment.siteUrl + 'book/');
  await expect(page.locator('#photon + .try a').last()).toHaveAttribute('href', deployment.siteUrl + '#/light/induction');
});

test('the lower-state kaon filter distinguishes a subscript from separate particles', async ({ page }) => {
  await page.goto('/' + FIELD_GUIDE + '#catalogue');
  const query = page.locator('[data-filter="mass-list"] .query');
  const rows = page.locator('#mass-list tr');
  const ids = (nodes: Element[]) => nodes.map(node => node.id);
  const lowerState = await rows.filter({ has: page.locator('sub', { hasText: /^D$/ }) }).evaluateAll(ids);
  expect(lowerState).toContain('R013');
  expect(lowerState).not.toContain('R043');
  for (const term of ['K_D', 'K_{D}', 'Kᴅ']) {
    await query.fill(term);
    expect(await page.locator('#mass-list tr:not([hidden])').evaluateAll(ids)).toEqual(lowerState);
  }
  await query.fill('KπD');
  await expect(page.locator('#R043')).toBeVisible();
});

test('changing the sphere radius preserves force selections until Reset', async ({ page }) => {
  await page.goto('/' + FIELD_GUIDE + '#gap-check');
  const radius = page.locator('#gap-model'), treatment = page.locator('#gap-factor'), electric = page.locator('#gap-q');
  await treatment.selectOption('fixed');
  await electric.selectOption('1');
  await radius.selectOption('large');
  await expect(treatment).toHaveValue('fixed');
  await expect(electric).toHaveValue('1');
  await expect(page.locator('#gap')).toHaveAttribute('max', '8');
  await expect(page.locator('#gap-read')).toContainText('pm');
  await electric.selectOption('1.1');
  await radius.selectOption('small');
  await expect(treatment).toHaveValue('fixed');
  await expect(electric).toHaveValue('1.1');
  await expect(page.locator('#gap')).toHaveAttribute('max', '4');
  await expect(page.locator('#gap-read')).toContainText('fm');
  await page.locator('#gap-check .restore').click();
  await expect(radius).toHaveValue('late');
  await expect(treatment).toHaveValue('2');
  await expect(electric).toHaveValue('1');
});
