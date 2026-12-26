import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import path from 'node:path';
import { test as base, type Page } from '@playwright/test';

export { expect } from '@playwright/test';

/** Made by backend/scripts/seed_browser_tests.py: three candidates, one job, one application, interview and offer. */
type Workspace = { email: string; password: string; token: string; adminToken: string; operatorToken: string; candidateToken: string; tenantId: string; candidateId: string; jobId: string; interviewId: string };

const FILE = process.env.E2E_WORKSPACES ?? path.join(__dirname, '..', '.workspaces.json');
/** Takes a workspace that no test has used, whatever worker or run asks. */
function claim(): Workspace {
  let all: Workspace[];
  try {
    all = JSON.parse(readFileSync(FILE, 'utf8')) as Workspace[];
  } catch {
    throw new Error(`No test workspaces at ${FILE}. See "Browser tests" in README.md.`);
  }
  mkdirSync(`${FILE}.used`, { recursive: true });
  for (const workspace of all) {
    try {
      writeFileSync(path.join(`${FILE}.used`, workspace.jobId), '', { flag: 'wx' });
      return workspace;
    } catch (error) {
      if ((error as NodeJS.ErrnoException).code !== 'EEXIST') throw error;
    }
  }
  throw new Error('Every test workspace has been used. Run the seed script again.');
}

/** Every test gets a workspace of its own. `signedIn` also opens a session in the page. */
export const test = base.extend<{ workspace: Workspace; signedIn: Workspace }>({
  workspace: async ({}, use) => use(claim()),
  signedIn: async ({ page, workspace }, use) => {
    await page.addInitScript((value) => localStorage.setItem('airos_token', value), workspace.token);
    await use(workspace);
  },
});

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

export async function deleteJob(page: Page) {
  await page.getByRole('button', { name: 'Delete', exact: true }).click();
  await page.getByRole('button', { name: 'Delete job' }).click();
  await page.waitForURL('**/dashboard/jobs');
}
