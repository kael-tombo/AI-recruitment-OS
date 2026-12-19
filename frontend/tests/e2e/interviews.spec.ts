import { expect, test } from '../utils/workspace';

test.beforeEach(async ({ page, signedIn }) => {
  void signedIn;
  await page.goto('/dashboard/interviews');
  await expect(page.getByRole('heading', { name: 'Interviews', level: 1 })).toBeVisible();
});

test('the list can be searched and filtered', async ({ page }) => {
  const list = page.locator('[data-tour="interviews-table"]');
  await expect(list).toContainText('Aina Test');

  await page.getByLabel('Search interviews').fill('zzz-nobody');
  await expect(page.getByText('No interviews found')).toBeVisible();
  await page.getByLabel('Search interviews').fill('aina');
  await expect(list).toContainText('Aina Test');

  await page.getByRole('combobox', { name: 'Filter by type' }).selectOption('phone');
  await expect(page.getByText('No interviews found')).toBeVisible();
  await page.getByRole('combobox', { name: 'Filter by type' }).selectOption('video');
  await expect(list).toContainText('Aina Test');
  await page.getByRole('combobox', { name: 'Filter by status' }).selectOption('completed');
  await expect(page.getByText('No interviews found')).toBeVisible();
});

test('the schedule button opens a form', async ({ page }) => {
  await page.locator('[data-tour="interviews-schedule"]').click();
  await expect(page.getByRole('dialog')).toBeVisible();
});
