import { expect, test } from '../utils/workspace';

test.beforeEach(async ({ page, signedIn }) => {
  void signedIn;
  await page.goto('/dashboard/offers');
  await expect(page.getByRole('heading', { name: 'Offers', level: 1 })).toBeVisible();
});

test('the list can be searched and filtered', async ({ page }) => {
  const offer = page.getByRole('main').getByText('Aina Test').last();
  await expect(offer).toBeVisible();
  await page.getByPlaceholder(/Search by candidate or job/).fill('zzz-nobody');
  await expect(page.getByText('No offers found')).toBeVisible();
  await page.getByPlaceholder(/Search by candidate or job/).fill('support');
  await expect(offer).toBeVisible();
  await page.locator('#filter-status').selectOption('sent');
  await expect(page.getByText('No offers found')).toBeVisible();
});

test('an offer opens from the list, and the form to write one opens', async ({ page }) => {
  await page.locator('a[href^="/dashboard/offers/"]:not([href$="/new"])').first().click();
  await expect(page.getByRole('main')).toContainText('Aina Test');
  await page.goto('/dashboard/offers');
  await page.getByRole('link', { name: 'Create offer' }).first().click();
  await expect(page).toHaveURL(/\/offers\/new$/);
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
});
