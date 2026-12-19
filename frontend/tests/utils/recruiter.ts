import { test, type Page } from '@playwright/test';

const API = process.env.E2E_API_URL ?? 'http://localhost:8000';
const EMAIL = process.env.E2E_RECRUITER_EMAIL;
const PASSWORD = process.env.E2E_RECRUITER_PASSWORD;

/** Needs a running API and a recruiter with at least one candidate. Skips when neither is set up. */
export async function signInAsRecruiter(page: Page) {
  test.skip(!EMAIL || !PASSWORD, 'Set E2E_RECRUITER_EMAIL and E2E_RECRUITER_PASSWORD');
  const response = await page.request.post(`${API}/api/v1/auth/login`, { data: { email: EMAIL, password: PASSWORD } });
  const { access_token: token } = await response.json();
  await page.addInitScript((value) => localStorage.setItem('airos_token', value), token);
}

export async function createJob(page: Page, title: string, criteria: string[]) {
  await page.goto('/dashboard/jobs/new');
  await page.getByLabel('Job title').fill(title);
  for (let i = 0; i < criteria.length; i += 1) {
    await page.getByLabel(`Criterion ${i + 1}`, { exact: true }).fill(criteria[i]);
  }
  await page.getByLabel('Description').fill('Synthetic job created by a browser test.');
  await page.getByRole('button', { name: 'Create draft' }).click();
  await page.getByRole('heading', { name: 'Applicants' }).waitFor();
}

/** Adds the first candidate in the workspace and returns their name. */
export async function addFirstCandidate(page: Page) {
  await page.getByRole('button', { name: 'Add an applicant' }).click();
  const first = page.getByRole('listitem').getByRole('button').filter({ hasText: '@' }).first();
  const name = (await first.locator('span').first().innerText()).trim();
  await first.click();
  await page.getByLabel(`Stage for ${name}`).waitFor();
  return name;
}

/** Also removes the application, evidence and decisions of the test. */
export async function deleteJob(page: Page) {
  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  await page.getByRole('button', { name: 'Delete job' }).click();
  await page.waitForURL('**/dashboard/jobs');
}
