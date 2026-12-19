import { expect, test } from '@playwright/test';
import { createJob, deleteJob, signInAsRecruiter } from '../utils/recruiter';

test.beforeEach(({ page }) => signInAsRecruiter(page));

test('a job keeps its criteria and its status', async ({ page }) => {
  const title = `Browser test ${Date.now()}`;
  await createJob(page, title, ['Writes clear tickets', 'Has trained someone']);
  await expect(page.getByRole('listitem').filter({ hasText: 'Has trained someone' })).toBeVisible();

  const status = page.locator('label', { hasText: 'Status' }).locator('select');
  await expect(status).toHaveValue('draft');
  const saved = page.waitForResponse((r) => r.request().method() === 'PUT' && r.ok());
  await status.selectOption('open');
  await saved;
  await page.reload();
  await expect(status).toHaveValue('open');

  await page.goto('/dashboard/jobs');
  await page.getByLabel('Find a job').fill(title);
  await expect(page.getByRole('link', { name: title })).toBeVisible();
  await expect(page.getByRole('listitem').filter({ hasText: title })).toContainText('2 criteria');
  await page.getByRole('link', { name: title }).click();
  await deleteJob(page);
});

test('a search without a match says so', async ({ page }) => {
  await page.goto('/dashboard/jobs');
  await page.getByLabel('Find a job').fill('zzz-no-such-job');
  await expect(page.getByText('No job matches.')).toBeVisible();
});
