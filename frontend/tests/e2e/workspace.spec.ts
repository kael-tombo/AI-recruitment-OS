import { createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import type { Page } from '@playwright/test';
import { expect, test } from '../utils/workspace';

const asAdmin = (page: Page, token: string) => page.addInitScript((value) => localStorage.setItem('airos_token', value), token);

const signIn = async (page: Page, email: string, password: string) => {
  await page.goto('/login');
  await page.getByLabel('Email').fill(email);
  await page.getByLabel('Password').fill(password);
  await page.getByRole('main').getByRole('button', { name: 'Sign in' }).click();
};

/** RFC 6238, as an authenticator app does it. */
function totp(secret: string) {
  const bits = Array.from(secret.replace(/=+$/, '')).map((c) => 'ABCDEFGHIJKLMNOPQRSTUVWXYZ234567'.indexOf(c).toString(2).padStart(5, '0')).join('');
  const key = Buffer.from((bits.match(/.{8}/g) ?? []).map((byte) => parseInt(byte, 2)));
  const counter = Buffer.alloc(8);
  counter.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30_000)));
  const hash = createHmac('sha1', key).update(counter).digest();
  return String((hash.readUInt32BE(hash[19] & 15) & 0x7fffffff) % 1_000_000).padStart(6, '0');
}

test('an admin adds a person, who signs in until their access is removed', async ({ page, workspace, browser }) => {
  const email = `new.${workspace.email}`;
  await asAdmin(page, workspace.adminToken);
  await page.goto('/dashboard/team');
  await expect(page.getByText('Test Recruiter')).toBeVisible();

  await page.getByRole('button', { name: 'Add a person' }).click();
  await page.getByLabel('Full name').fill('Noor Member');
  await page.getByLabel('Email').fill(email);
  await page.getByRole('radio', { name: /Interviewer/ }).check();
  await page.getByRole('button', { name: 'Create the account' }).click();
  const password = await page.getByTestId('temporary-password').innerText();
  await expect(page.getByLabel('Role of Noor Member')).toHaveValue('interviewer');

  const other = await browser.newPage();
  await signIn(other, email, password);
  await other.waitForURL('**/dashboard');
  await other.close();

  const row = page.getByRole('listitem').filter({ hasText: 'Noor Member' });
  await row.getByRole('button', { name: 'Remove access' }).click();
  await page.getByRole('button', { name: 'Remove', exact: true }).click();
  await expect(row.getByText('Access removed')).toBeVisible();

  const refused = await browser.newPage();
  await signIn(refused, email, password);
  await expect(refused.getByText('This account is switched off.', { exact: false })).toBeVisible();
  await refused.close();

  await page.goto('/dashboard/admin');
  await expect(page.getByText('Removed a person’s access')).toBeVisible();
  await expect(page.getByText('Added a person to the team')).toBeVisible();
});

test('a recruiter sees who is on the team but changes nothing', async ({ page, signedIn }) => {
  expect(signedIn.token).toBeTruthy();
  await page.goto('/dashboard/admin');
  await expect(page.getByText('Only a workspace admin can open this page.')).toBeVisible();
  await page.goto('/dashboard/team');
  await expect(page.getByText('Test Admin')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Add a person' })).toHaveCount(0);
});

test('sign-in codes are asked for once turned on, and stop once turned off', async ({ page, workspace }) => {
  await signIn(page, workspace.email, workspace.password);
  await page.waitForURL('**/dashboard');
  await page.goto('/dashboard/settings');
  await page.getByRole('button', { name: 'Turn on sign-in codes' }).click();
  const secret = await page.getByTestId('totp-secret').innerText();

  await page.getByLabel('Six-digit code').fill('000000');
  await page.getByRole('button', { name: 'Check the code and turn on' }).click();
  await expect(page.getByText('Invalid TOTP code', { exact: false })).toBeVisible();

  await page.getByLabel('Six-digit code').fill(totp(secret));
  await page.getByRole('button', { name: 'Check the code and turn on' }).click();
  await expect(page.getByText('Sign-in codes are on.', { exact: false })).toBeVisible();

  await page.evaluate(() => localStorage.clear());
  await signIn(page, workspace.email, workspace.password);
  await expect(page.getByRole('heading', { name: 'Enter your code' })).toBeVisible();
  await page.getByLabel('Code').fill(totp(secret));
  await page.getByRole('button', { name: 'Continue' }).click();
  await page.waitForURL('**/dashboard');

  await page.goto('/dashboard/settings');
  await page.getByRole('button', { name: 'Turn off', exact: true }).click();
  await page.getByLabel('Your password, to turn codes off').fill('wrong');
  await page.getByRole('button', { name: 'Turn off sign-in codes' }).click();
  // A wrong password is an answer, not the end of the session.
  await expect(page.getByText('Current password is incorrect')).toBeVisible();
  await page.getByLabel('Your password, to turn codes off').fill(workspace.password);
  await page.getByRole('button', { name: 'Turn off sign-in codes' }).click();
  await expect(page.getByText('Off. Your password alone opens your account.')).toBeVisible();
});

test('an expired access token is renewed without signing the person out', async ({ page, workspace }) => {
  await signIn(page, workspace.email, workspace.password);
  await page.waitForURL('**/dashboard');
  let renewals = 0;
  page.on('request', (request) => {
    if (request.url().endsWith('/auth/refresh')) renewals += 1;
  });
  await page.evaluate(() => localStorage.setItem('airos_token', 'expired'));
  await page.goto('/dashboard/candidates');
  await expect(page.getByText('Aina Test').first()).toBeVisible();
  expect(renewals).toBe(1);

  await page.evaluate(() => {
    localStorage.setItem('airos_token', 'expired');
    localStorage.setItem('airos_refresh_token', 'expired');
  });
  await page.goto('/dashboard/candidates').catch(() => undefined);
  await page.waitForURL('**/login?next=*');
});

test('a new password replaces the old one', async ({ page, workspace }) => {
  await signIn(page, workspace.email, workspace.password);
  await page.waitForURL('**/dashboard');
  await page.goto('/dashboard/settings');
  await page.getByLabel('Current password').fill(workspace.password);
  await page.getByLabel('New password').fill('Another-Passw0rd');
  await page.getByRole('button', { name: 'Change password' }).click();
  await expect(page.getByText('Your password is changed.', { exact: false })).toBeVisible();
  await signIn(page, workspace.email, 'Another-Passw0rd');
  await page.waitForURL('**/dashboard');
});

test('an unfinished screen says so', async ({ page, signedIn }) => {
  expect(signedIn.token).toBeTruthy();
  for (const path of ['/dashboard/assessments', '/dashboard/ppe', '/dashboard/reports', '/dashboard/admin/billing', '/dashboard/interviews/video']) {
    await page.goto(path);
    await expect(page.getByRole('heading', { level: 1, name: 'Not available yet' }), path).toBeAttached();
  }
  await expect(page.getByRole('navigation', { name: 'Main' }).getByRole('link', { name: 'Assessments' })).toHaveCount(0);
});

test('live updates sign in without a token in the address, and stay connected', async ({ page, signedIn }) => {
  const sent: string[] = [];
  const received: string[] = [];
  let address = '';
  page.on('websocket', (socket) => {
    if (!socket.url().includes('/api/v1/ws/')) return;
    address = socket.url();
    socket.on('framesent', ({ payload }) => sent.push(String(payload)));
    socket.on('framereceived', ({ payload }) => received.push(String(payload)));
  });
  await page.clock.install();
  await page.goto('/dashboard');
  await expect(page.locator('[data-state="open"]')).toBeAttached();
  expect(address).not.toContain('token');
  expect(JSON.parse(sent[0])).toEqual({ action: 'auth', token: signedIn.token });

  // A ping goes out every 25 seconds; without its answer the page drops the connection.
  await page.clock.runFor(26_000);
  await expect.poll(() => received.some((frame) => frame.includes('"pong"'))).toBe(true);
  await page.clock.runFor(12_000);
  await expect(page.locator('[data-state="open"]')).toBeAttached();
});

test('a person takes a copy of their data, then erases their account on every device', async ({ page, workspace, browser }) => {
  const email = `person.${workspace.email}`;
  const elsewhere = await browser.newPage();
  await signIn(elsewhere, email, workspace.password);
  await elsewhere.waitForURL('**/dashboard');
  await signIn(page, email, workspace.password);
  await page.waitForURL('**/dashboard');
  await page.goto('/dashboard/settings');

  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download my data' }).click();
  const copy = JSON.parse(readFileSync(await (await download).path(), 'utf8'));
  expect(copy.user.email).toBe(email);
  expect(copy.resumes[0].file_name).toBe('test-resume.txt');

  await page.getByRole('button', { name: 'Erase my account' }).click();
  await page.getByLabel('Your password, to erase the account').fill('wrong');
  await page.getByRole('button', { name: 'Erase everything' }).click();
  await expect(page.getByText('Current password is incorrect')).toBeVisible();
  await page.getByLabel('Your password, to erase the account').fill(workspace.password);
  await page.getByRole('button', { name: 'Erase everything' }).click();
  await expect(page.getByText('Your account and its data are erased.')).toBeVisible();
  expect(await page.evaluate(() => localStorage.getItem('airos_token'))).toBeNull();

  // The other device still holds a token that is valid for 30 minutes.
  await elsewhere.goto('/dashboard/my-resume').catch(() => undefined);
  await elsewhere.waitForURL('**/login?*');
  await elsewhere.close();

  await signIn(page, email, workspace.password);
  await expect(page.getByText('That email and password do not match.')).toBeVisible();
});

test('staff are not offered to erase an account that their employer manages', async ({ page, signedIn }) => {
  expect(signedIn.token).toBeTruthy();
  await page.goto('/dashboard/settings');
  await expect(page.getByLabel('Full name')).toHaveValue('Test Recruiter');
  await expect(page.getByRole('heading', { name: 'Your data' })).toHaveCount(0);
});
