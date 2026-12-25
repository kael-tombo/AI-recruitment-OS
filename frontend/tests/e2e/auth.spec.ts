import type { Page } from '@playwright/test';
import { expect, test } from '../utils/workspace';

const signIn = async (page: Page, email: string, password: string) => {
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('main').getByRole('button', { name: 'Sign in' }).click();
};

test('signing in, reloading and signing out', async ({ page, workspace }) => {
  await page.goto('/login');
  await signIn(page, workspace.email, workspace.password);
  await page.waitForURL('**/dashboard');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('waiting for an answer');

  await page.reload();
  await expect(page.getByRole('heading', { level: 1 })).toContainText('waiting for an answer');

  await page.getByRole('button', { name: 'Your account' }).click();
  await page.getByRole('button', { name: 'Sign out' }).click();
  await page.waitForURL('**/login**');
  // The redirect may interrupt the navigation, which is the point.
  await page.goto('/dashboard').catch(() => undefined);
  await page.waitForURL('**/login?next=*');
});

test('a page asked for before signing in opens afterwards', async ({ page, workspace }) => {
  await page.goto('/dashboard/jobs');
  await page.waitForURL('**/login**');
  await signIn(page, workspace.email, workspace.password);
  await page.waitForURL('**/dashboard/jobs');
});

test('a wrong password says so, every time', async ({ page, workspace }) => {
  await page.goto('/login');
  for (let i = 0; i < 2; i += 1) {
    await signIn(page, workspace.email, 'not-the-password');
    await expect(page.getByText('That email and password do not match.')).toBeVisible();
  }
  await expect(page).toHaveURL(/\/login/);
});

test('an empty or malformed form is not sent', async ({ page }) => {
  let sent = 0;
  page.on('request', (request) => {
    if (request.url().endsWith('/auth/login')) sent += 1;
  });
  await page.goto('/login');
  await page.getByRole('main').getByRole('button', { name: 'Sign in' }).click();
  await expect(page.getByLabel('Email')).toBeFocused();
  await signIn(page, 'not-an-email', 'whatever');
  expect(await page.getByLabel('Email').evaluate((input: HTMLInputElement) => input.validity.typeMismatch)).toBe(true);
  expect(sent).toBe(0);
});

test('a suspended workspace ends the session, and signing in says why', async ({ page, workspace, signedIn }) => {
  void signedIn;
  // The answer of the API, pinned in backend/tests/test_suspended_workspace.py.
  const refusal = { status: 403, json: { detail: { code: 'workspace_suspended', message: 'This workspace is suspended. Contact AIROS support.' } } };
  await page.goto('/dashboard/jobs');
  await expect(page.getByRole('heading', { level: 1 })).toBeVisible();
  await page.route(/\/api\/v1\/(jobs|auth\/login)/, (route) =>
    route.request().method() === 'OPTIONS' ? route.fallback() : route.fulfill({ ...refusal, headers: { 'access-control-allow-origin': '*' } }),
  );
  await page.goto('/dashboard/candidates');
  await page.getByRole('navigation').getByRole('link', { name: 'Jobs' }).first().click();
  await expect(page).toHaveURL(/\/login/);
  await signIn(page, workspace.email, workspace.password);
  await expect(page.getByText('Your workspace is suspended.')).toBeVisible();
});
