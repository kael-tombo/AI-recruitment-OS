import { createJob, expect, test } from '../utils/workspace';

test.beforeEach(({ signedIn }) => void signedIn);

test('the list can be searched and filtered', async ({ page }) => {
  await page.goto('/dashboard/candidates');
  const list = page.locator('[data-tour="candidates-table"]');
  const search = page.getByRole('searchbox', { name: 'Search candidates' });
  for (const name of ['Aina Test', 'Bao Sample', 'Chidi Example']) await expect(list).toContainText(name);

  await search.fill('bao');
  await expect(list).not.toContainText('Aina Test');
  await expect(list).toContainText('Bao Sample');
  for (const query of ['zzz-nobody', '<script>alert(1)</script>', "'; DROP TABLE candidates; --"]) {
    await search.fill(query);
    await expect(page.getByText('No candidates found')).toBeVisible();
  }

  await search.fill('');
  await page.getByRole('group', { name: 'Status' }).getByRole('button', { name: 'Interviewing' }).click();
  await expect(list).toContainText('Aina Test');
  await expect(list).not.toContainText('Bao Sample');
});

test('a status set by hand is kept, and a decision is not offered there', async ({ page, signedIn }) => {
  await page.goto(`/dashboard/candidates/${signedIn.candidateId}`);
  await expect(page.getByRole('heading', { name: 'Aina Test', level: 1 })).toBeVisible();
  await page.getByRole('button', { name: 'Interviewing' }).click();
  const menu = page.getByRole('listbox');
  await expect(menu.getByRole('option')).toHaveText(['New', 'Contacted', 'Screening', 'Interviewing', 'Withdrawn']);
  await expect(menu).toContainText('recorded in the review');
  await menu.getByRole('option', { name: 'Screening' }).click();
  await expect(page.getByRole('button', { name: 'Screening' })).toBeVisible();
  await page.reload();
  await expect(page.getByRole('button', { name: 'Screening' })).toBeVisible();

  await page.getByRole('link', { name: 'Back to candidates' }).click();
  await expect(page).toHaveURL(/\/dashboard\/candidates$/);
});

test('the status follows a decision signed in the review', async ({ page, signedIn }) => {
  await page.goto(`/dashboard/candidates/${signedIn.candidateId}`);
  await page.getByRole('tab', { name: /Applications/ }).click();
  await page.getByRole('link', { name: 'Support Engineer' }).click();
  await page.getByLabel('Offer', { exact: true }).check();
  await page.getByLabel(/Your reason/).fill('Read three tickets together, all of them clear.');
  await page.getByRole('button', { name: /Record decision/ }).click();
  await expect(page.getByRole('heading', { name: 'Decisions on record' })).toBeVisible();

  await page.goto(`/dashboard/candidates/${signedIn.candidateId}`);
  await page.getByRole('button', { name: 'Offer', exact: true }).click();
  await page.getByRole('option', { name: 'New' }).click();
  await expect(page.getByText('A person must record this decision')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Offer', exact: true })).toBeVisible();
});

test('adding someone to a job creates one application', async ({ page, signedIn }) => {
  await createJob(page, 'Second job', ['Reads a log']);
  await page.goto(`/dashboard/candidates/${signedIn.candidateId}`);
  const add = async () => {
    await page.getByRole('button', { name: 'Add to job' }).first().click();
    await page.getByRole('dialog').getByRole('button', { name: 'Second job' }).click();
    await page.getByRole('dialog').getByRole('button', { name: 'Add to job' }).click();
  };
  await add();
  await page.getByRole('tab', { name: /Applications/ }).click();
  await expect(page.getByRole('link', { name: 'Second job' })).toBeVisible();
  await add();
  await expect(page.getByText('already applied to this job')).toBeVisible();
});

test('the shortlist is kept, shown in the list, and can be undone', async ({ page, signedIn }) => {
  const person = `/dashboard/candidates/${signedIn.candidateId}`;
  await page.goto(person);
  await page.getByRole('button', { name: 'Shortlist', exact: true }).click();
  await expect(page.getByText('Added to shortlist')).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Aina Test', level: 1 })).toBeVisible();

  await page.goto('/dashboard/candidates');
  const list = page.locator('[data-tour="candidates-table"]');
  await expect(list).toContainText('Bao Sample');
  await page.getByRole('group', { name: 'Shortlist' }).getByRole('button', { name: 'Shortlisted' }).click();
  await expect(list).not.toContainText('Bao Sample');
  await expect(list).toContainText('Aina Test');

  await page.goto(person);
  const saved = page.waitForResponse((r) => r.request().method() === 'PUT' && r.ok());
  await page.getByRole('button', { name: 'Remove from shortlist' }).click();
  await saved;
  await page.reload();
  await expect(page.getByRole('button', { name: 'Shortlist', exact: true })).toBeVisible();
});

test('an unknown candidate is reported as missing', async ({ page }) => {
  await page.goto('/dashboard/candidates/does-not-exist');
  await expect(page.getByText(/not found/i).first()).toBeVisible();
});

