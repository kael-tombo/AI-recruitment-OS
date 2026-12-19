import { expect, test } from '@playwright/test';

const stage = '[data-stage]';

test('scrolling links a sentence to a need, and leaves the missing one open', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  const scrollTo = (share: number) =>
    page.evaluate(([selector, at]) => {
      const track = document.querySelector(selector as string)!.parentElement!;
      window.scrollTo(0, (track.offsetHeight - innerHeight) * (at as number));
    }, [stage, share]);

  await scrollTo(0.28);
  await expect(page.getByRole('heading', { name: 'Runs PostgreSQL in production' })).toBeVisible();
  await expect(page.locator('[data-hit]').first()).toHaveAttribute('style', /--hit: 1/);
  await scrollTo(0.72);
  await expect(page.getByRole('heading', { name: 'Has led an incident' })).toBeVisible();
  await expect(page.locator('[data-hit]').first()).toHaveAttribute('style', /--hit: 0/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBe(0);
});

test('with reduced motion the whole story is on the page at once', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  for (const name of ['Runs PostgreSQL in production', 'Explains technical work clearly', 'Has led an incident', 'Then a person decides.']) {
    await expect(page.getByRole('heading', { name })).toBeVisible();
  }
});
