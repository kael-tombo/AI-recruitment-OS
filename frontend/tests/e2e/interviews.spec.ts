import type { Page } from '@playwright/test';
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

const row = (page: Page, name: string) => page.locator('[data-tour="interviews-table"]').getByRole('row').filter({ hasText: name });

test('an interview is scheduled, then edited, and stays one interview', async ({ page, signedIn }) => {
  await page.locator('[data-tour="interviews-schedule"]').click();
  const form = page.getByRole('dialog');
  await form.getByLabel(/^Job/).selectOption(signedIn.jobId);
  const bao = await form.getByLabel(/^Candidate/).locator('option', { hasText: 'Bao Sample' }).getAttribute('value');
  await form.getByLabel(/^Candidate/).selectOption(bao!);
  await form.getByLabel(/^Date and time/).fill('2031-03-04T10:30');
  await form.getByLabel(/^Duration/).selectOption('45');
  await form.getByLabel(/^Type/).selectOption('technical');
  await form.getByLabel('Location').fill('Room 4');
  await form.getByLabel('Notes').fill('Bring the sample ticket');
  await form.getByRole('button', { name: 'Schedule interview' }).click();
  await expect(form).toBeHidden();
  await expect(row(page, 'Bao Sample')).toContainText('45 min · Room 4');
  await expect(row(page, 'Bao Sample')).toContainText('10:30');

  await row(page, 'Bao Sample').getByRole('button', { name: /^Edit/ }).click();
  await expect(form.getByLabel(/^Candidate/)).toBeDisabled();
  await expect(form.getByLabel(/^Date and time/)).toHaveValue('2031-03-04T10:30');
  await expect(form.getByLabel('Notes')).toHaveValue('Bring the sample ticket');
  await form.getByLabel(/^Date and time/).fill('2031-03-05T15:15');
  await form.getByLabel('Location').fill('');
  await form.getByRole('button', { name: 'Save' }).click();
  await expect(form).toBeHidden();
  await page.reload();
  await expect(row(page, 'Bao Sample')).toHaveCount(1);
  await expect(row(page, 'Bao Sample')).toContainText(/0?3:15/);
  await expect(row(page, 'Bao Sample')).not.toContainText('Room 4');
});

test('what was typed stays when the server refuses', async ({ page }) => {
  await page.route(/\/interviews\/[^/?]+$/, (route) =>
    route.request().method() === 'PUT' ? route.fulfill({ status: 409, json: { detail: 'Refused for the test' } }) : route.fallback()
  );
  await row(page, 'Aina Test').getByRole('button', { name: /^Edit/ }).click();
  const form = page.getByRole('dialog');
  await form.getByLabel('Notes').fill('Keep me');
  await form.getByRole('button', { name: 'Save' }).click();
  await expect(page.getByText('Refused for the test')).toBeVisible();
  await expect(form.getByLabel('Notes')).toHaveValue('Keep me');
});

test('an interview can be scheduled from the candidate and rescheduled from its own page', async ({ page, signedIn }) => {
  await page.goto(`/dashboard/candidates/${signedIn.candidateId}`);
  await page.getByRole('button', { name: /Schedule/ }).first().click();
  const form = page.getByRole('dialog');
  await expect(form.getByLabel(/^Candidate/)).toBeDisabled();
  await expect(form.getByLabel(/^Job/)).toHaveValue(signedIn.jobId);
  await form.getByLabel(/^Date and time/).fill('2031-06-07T09:00');
  const created = page.waitForResponse((r) => r.request().method() === 'POST' && r.url().includes('/interviews/'));
  await form.getByRole('button', { name: 'Schedule interview' }).click();
  const { id } = await (await created).json();
  await expect(page.getByText('Interview scheduled with Aina Test')).toBeVisible();

  await page.goto(`/dashboard/interviews/${id}`);
  await page.getByRole('button', { name: 'Reschedule' }).click();
  await expect(form.getByLabel(/^Date and time/)).toHaveValue('2031-06-07T09:00');
});

test('cancelling needs a reason, is kept, and a refusal is not shown as done', async ({ page, signedIn }) => {
  const { data } = await (await page.request.get('http://localhost:8000/api/v1/interviews/', {
    headers: { Authorization: `Bearer ${signedIn.token}` },
  })).json();
  await page.goto(`/dashboard/interviews/${data[0].id}`);
  await page.getByRole('button', { name: 'Cancel', exact: false }).click();
  const dialog = page.getByRole('dialog');
  const confirm = dialog.getByRole('button', { name: 'Cancel interview' });
  await expect(confirm).toBeDisabled();
  await dialog.getByLabel(/^Reason/).fill('The role was closed');

  await page.route('**/cancel', (route) => route.fulfill({ status: 500, json: { detail: 'Refused for the test' } }), { times: 1 });
  await confirm.click();
  await expect(page.getByText('Refused for the test')).toBeVisible();
  await expect(page.getByText('Interview cancelled')).toHaveCount(0);

  await confirm.click();
  await expect(page.getByText('Interview cancelled')).toBeVisible();
  await page.reload();
  await expect(page.getByText('Cancelled: The role was closed')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Reschedule' })).toBeDisabled();
  await expect(page.getByRole('button', { name: 'Cancel', exact: false })).toHaveCount(0);
});
