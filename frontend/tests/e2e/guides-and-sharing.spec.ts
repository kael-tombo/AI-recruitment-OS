import { addFirstCandidate, createJob, deleteJob, expect, test } from '../utils/workspace';

test('a person writes a guide, is warned, approves it, and the reviewer sees the questions', async ({ page, signedIn }) => {
  void signedIn;
  test.setTimeout(90_000);
  await createJob(page, `Guide test ${Date.now()}`, ['Writes clear tickets', 'Has trained someone']);
  const jobUrl = page.url();
  await page.getByRole('button', { name: 'Write it yourself' }).click();
  await page.getByRole('button', { name: /Add a question.*Writes clear tickets/ }).click();
  await page.getByRole('textbox', { name: 'Question', exact: true }).fill('Are you married, and who looks after the tickets?');
  await page.getByRole('textbox', { name: 'What to listen for' }).fill('A ticket with steps and a result');

  const approve = page.getByRole('button', { name: 'Approve this guide' });
  await approve.click();
  await expect(page.getByText('Nothing is asked about “Has trained someone”.')).toBeVisible();
  await expect(page.getByText(/seems to ask about family/)).toBeVisible();

  await page.getByRole('textbox', { name: 'Question', exact: true }).fill('Show me a ticket you wrote and tell me who used it.');
  await approve.click();
  await expect(page.getByText(/seems to ask about family/)).toBeHidden();
  await page.getByLabel(/I read these points/).check();
  await approve.click();
  await expect(page.getByText(/Version 1, approved by Test Recruiter on \w+ \d+, \d{4}/)).toBeVisible();

  const name = await addFirstCandidate(page);
  await page.getByLabel(`Stage for ${name}`).selectOption('rejected');
  await page.waitForURL('**/dashboard/reviews/**');
  await page.getByText(/What to ask/).first().click();
  await expect(page.getByText('Show me a ticket you wrote and tell me who used it.')).toBeVisible();

  await page.goto(jobUrl);
  await deleteJob(page);
});

test('a person shares two claims, sees who opened them, and stops', async ({ browser, workspace }) => {
  const as = async (token: string) => {
    const page = await (await browser.newContext()).newPage();
    await page.addInitScript((value) => localStorage.setItem('airos_token', value), token);
    return page;
  };
  const person = await as(workspace.candidateToken);
  await person.goto('/dashboard/sharing');
  await expect(person.getByLabel(/Kubernetes/)).toHaveCount(0); // not confirmed, so not offered
  await person.getByLabel(/PostgreSQL/).check();
  await person.getByLabel(/Backend Engineer/).check();
  await person.getByLabel('Who is it for?').fill('Example employer');
  await person.getByLabel(/Also show the sentence/).check();
  await person.getByRole('button', { name: 'Create a link for 2 claims' }).click();
  const link = await person.getByLabel('Link', { exact: true }).inputValue();
  await expect(person.getByText('Nobody has opened it.')).toBeVisible();

  await expect(person.getByText(/2 claims, open until \w+ \d+, \d{4}/)).toBeVisible();

  const employer = await as(workspace.token);
  await employer.goto(link);
  await employer.getByRole('button', { name: 'Open', exact: true }).click();
  await expect(employer.getByRole('heading', { level: 1, name: 'Lanto Test' })).toBeVisible();
  await expect(employer.getByText(/^Open until \w+ \d+, \d{4}/)).toBeVisible();
  await expect(employer.getByText('Moved reporting jobs to PostgreSQL')).toBeVisible();
  await expect(employer.getByText(/AIROS has not verified them/)).toBeVisible();

  await person.reload();
  await expect(person.getByText(/Opened by Test Recruiter/)).toBeVisible();
  await person.getByRole('button', { name: /Stop sharing/ }).click();
  await expect(person.getByText(/you stopped it on/)).toBeVisible();

  await employer.goto('/dashboard/shared');
  await employer.getByLabel('Link or code').fill(link);
  await employer.getByRole('button', { name: 'Open', exact: true }).click();
  await expect(employer.getByRole('alert').filter({ hasText: 'does not open anything' })).toBeVisible();
  await expect(employer.getByText('PostgreSQL')).toHaveCount(0);
});

test('my resume shows a real upload date', async ({ page, workspace }) => {
  await page.addInitScript((value) => localStorage.setItem('airos_token', value), workspace.candidateToken);
  await page.goto('/dashboard/my-resume');
  await expect(page.getByRole('button', { name: /test-resume\.txt/ })).toContainText(/\d{4}/);
});
