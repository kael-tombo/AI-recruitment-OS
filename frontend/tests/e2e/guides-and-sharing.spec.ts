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

// The test API has no AI service, so the answer about the run is written here. The buttons use the real API.
test('a postponed AI draft says when it goes on, and can be written by hand instead', async ({ page, signedIn }) => {
  void signedIn;
  await createJob(page, `Waiting test ${Date.now()}`, ['Writes clear tickets']);
  await page.getByRole('button', { name: 'Write it yourself' }).click();
  await expect(page.getByRole('button', { name: 'Approve this guide' })).toBeVisible();

  let postponed = true;
  await page.route(/\/interview-guides\?/, async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    if (postponed && body.draft) Object.assign(body.draft, { origin: 'ai', status: 'running', waiting_until: '2027-03-04T09:30:00' });
    await route.fulfill({ response, json: body });
  });
  await page.reload();
  const status = page.getByRole('status').filter({ hasText: 'The AI service is busy' });
  await expect(status).toContainText(/It will try again on Mar \d, 2027/);
  const box = await status.locator('p').boundingBox();
  expect(box?.width).toBeGreaterThan(240); // beside the buttons on a phone it was one word wide

  await page.route(/\/interview-guides$/, (route) => {
    postponed = false; // the new draft is a real one
    return route.continue();
  });
  await status.getByRole('button', { name: 'Write it yourself instead' }).click();
  await expect(page.getByRole('button', { name: 'Approve this guide' })).toBeVisible();
  await expect(page.getByText(/An AI model wrote this draft/)).toBeHidden();
  await deleteJob(page);
});

test('my resume says when a postponed run goes on', async ({ page, workspace }) => {
  await page.addInitScript((value) => localStorage.setItem('airos_token', value), workspace.candidateToken);
  await page.route(/\/resumes\/[^/?]+$/, async (route) => {
    const response = await route.fetch();
    const body = await response.json();
    if (body.extraction) Object.assign(body.extraction, { status: 'running', waiting_until: '2027-03-04T09:30:00' });
    await route.fulfill({ response, json: body });
  });
  await page.goto('/dashboard/my-resume');
  await expect(page.getByText('The AI service is busy')).toBeVisible();
  await expect(page.getByText(/It will try again on Mar \d, 2027/)).toBeVisible();
});

test('a skill shows its standard name and the rule, and a correction finds it again', async ({ page, workspace }) => {
  await page.addInitScript((value) => localStorage.setItem('airos_token', value), workspace.candidateToken);
  await page.goto('/dashboard/my-resume');
  const skills = page.getByRole('region', { name: 'Skills' }).getByRole('listitem');
  const postgres = skills.filter({ hasText: 'Moved reporting jobs' });
  await expect(postgres).toContainText('Standard name: PostgreSQL (ESCO 1.2.1, the same name)');
  await expect(skills.filter({ hasNotText: 'Moved reporting jobs' })).toContainText('O*NET® database 31.1');
  await expect(page.getByText('This service uses the ESCO classification of the European Commission.', { exact: false })).toBeVisible();
  await expect(page.getByText('USDOL/ETA has not approved', { exact: false })).toBeVisible();

  await postgres.getByRole('button', { name: 'Correct PostgreSQL' }).click();
  await page.getByLabel('Correct wording').fill('Our own report tool');
  await page.getByRole('button', { name: 'Save' }).click();
  await expect(postgres).toContainText('No standard name found.');
  expect(await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth)).toBe(false);
});
