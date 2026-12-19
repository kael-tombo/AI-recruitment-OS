import { expect, test } from '@playwright/test';
import { addFirstCandidate, createJob, deleteJob, signInAsRecruiter } from '../utils/recruiter';

test.beforeEach(({ page }) => signInAsRecruiter(page));

test('a rejection needs a person, a reason, and keeps the evidence as it stood', async ({ page }) => {
  test.setTimeout(90_000);
  await createJob(page, `Browser test ${Date.now()}`, ['Writes clear tickets', 'Has trained someone']);
  const jobUrl = page.url();
  const name = await addFirstCandidate(page);

  const stage = page.getByLabel(`Stage for ${name}`);
  await stage.selectOption('interview');
  await expect(stage).toHaveValue('interview');

  await stage.selectOption('rejected');
  await page.waitForURL('**/dashboard/reviews/**');
  await expect(page.getByLabel('Rejected')).toBeChecked();

  await page.getByRole('button', { name: /Add evidence.*Writes clear tickets/ }).click();
  await page.getByLabel(/What was shown/).fill('Three tickets read together, each with steps and a result.');
  await page.getByRole('button', { name: 'Save evidence' }).click();
  await expect(page.getByRole('blockquote')).toContainText('Three tickets');

  const record = page.getByRole('heading', { name: 'Decisions on record' });
  await page.getByLabel(/Your reason/).fill('too short');
  await page.getByRole('button', { name: /Record decision/ }).click();
  await expect(record).toBeHidden();

  await page.getByLabel(/Your reason/).fill('Clear writing, but nothing showed the training part of this role.');
  await page.getByRole('button', { name: /Record decision/ }).click();
  await expect(record).toBeVisible();
  await page.getByText('Evidence at the time').click();
  await expect(page.locator('details')).toContainText('No evidence');

  await page.goto(jobUrl);
  await deleteJob(page);
});
