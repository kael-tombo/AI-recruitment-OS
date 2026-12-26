import { createJob, deleteJob, expect, test } from '../utils/workspace';

test.beforeEach(({ signedIn }) => void signedIn);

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

test('odd characters in a search are only text', async ({ page }) => {
  await page.goto('/dashboard/jobs');
  await expect(page.getByRole('link', { name: 'Support Engineer' })).toBeVisible();
  for (const query of ["O'Brien", '<script>alert(1)</script>', "'; DROP TABLE jobs; --", '100%']) {
    await page.getByLabel('Find a job').fill(query);
    await expect(page.getByText('No job matches.')).toBeVisible();
  }
  await page.getByLabel('Find a job').fill('support');
  await expect(page.getByRole('link', { name: 'Support Engineer' })).toBeVisible();
});

test('a job page shows its applicants and leads back to the list', async ({ page, signedIn }) => {
  await page.goto(`/dashboard/jobs/${signedIn.jobId}`);
  await expect(page.getByLabel('Stage for Aina Test')).toHaveValue('interview');
  await page.getByRole('main').getByRole('link', { name: 'Jobs' }).first().click();
  await expect(page).toHaveURL(/\/dashboard\/jobs$/);
});
