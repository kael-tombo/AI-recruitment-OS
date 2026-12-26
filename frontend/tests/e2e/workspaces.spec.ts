import { expect, test } from '../utils/workspace';

test('the operator sets a plan, suspends a workspace and gives access back', async ({ page, workspace }) => {
  await page.addInitScript((token) => localStorage.setItem('airos_token', token), workspace.operatorToken);
  const api = `${process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'}/api/v1/jobs/`;
  const jobs = async () => (await page.request.get(api, { headers: { Authorization: `Bearer ${workspace.token}` } })).status();
  await page.goto('/dashboard/admin/workspaces');
  await page.getByLabel('Find a workspace').fill(workspace.tenantId);
  const row = page.getByRole('main').getByRole('listitem').filter({ hasText: `admin.${workspace.email}` });
  await expect(row).toHaveCount(1);
  await expect(row).toContainText('Members: 2 of 3');

  await row.getByRole('combobox').selectOption('pro');
  await expect(row).toContainText('Members: 2 of 50');

  expect(await jobs()).toBe(200);
  await row.getByRole('button', { name: 'Suspend' }).click();
  await page.getByRole('dialog').getByRole('button', { name: 'Suspend' }).click();
  await expect(row.getByText('Suspended')).toBeVisible();
  expect(await jobs()).toBe(403);

  await page.reload();
  await page.getByLabel('Find a workspace').fill(workspace.tenantId);
  await expect(row.getByRole('combobox')).toHaveValue('pro');
  await row.getByRole('button', { name: 'Give access back' }).click();
  await expect(row.getByRole('button', { name: 'Suspend' })).toBeVisible();
  expect(await jobs()).toBe(200);

  await page.goto('/dashboard/admin');
  await expect(page.getByText('Suspended a workspace')).toBeVisible();
});

test('a workspace admin cannot open the list of workspaces', async ({ page, workspace }) => {
  await page.addInitScript((token) => localStorage.setItem('airos_token', token), workspace.adminToken);
  await page.goto('/dashboard/admin/workspaces');
  await expect(page.getByText('Only the AIROS operator can open this page.')).toBeVisible();
});
