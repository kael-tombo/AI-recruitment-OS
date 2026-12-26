import { addFirstCandidate, createJob, deleteJob, expect, test } from '../utils/workspace';

const REASON = 'We needed someone who has led an incident response.';
const ANSWER = 'I led two incident reviews in 2024. Please look at that again.';
const REPLY = 'We read it again with the team, and the decision stands.';

test('a candidate without an account reads a decision, answers, and reads the reply', async ({ page, signedIn, browser }) => {
  void signedIn;
  test.setTimeout(90_000);
  await createJob(page, `Letter test ${Date.now()}`, ['Leads an incident']);
  const jobUrl = page.url();
  const name = await addFirstCandidate(page);
  await page.getByLabel(`Stage for ${name}`).selectOption('rejected');
  await page.waitForURL('**/dashboard/reviews/**');
  await page.getByLabel(/Your reason/).fill(REASON);
  await page.getByRole('button', { name: 'Record decision under my name' }).click();

  await page.getByRole('button', { name: 'Let the candidate read this' }).click();
  await expect(page.getByText('the reason above, word for word')).toBeVisible();
  await page.getByRole('button', { name: 'Create the link' }).click();
  const link = await page.getByLabel('Link for the candidate').inputValue();
  expect(link).toContain('/decision#');

  const visitor = await (await browser.newContext({ viewport: page.viewportSize() ?? undefined })).newPage();
  const addresses: string[] = [];
  visitor.on('request', (request) => addresses.push(request.url()));
  await visitor.goto(link);
  await expect(visitor.getByRole('heading', { level: 1, name: 'You were not selected.' })).toBeVisible();
  await expect(visitor.getByText(REASON)).toBeVisible();
  await expect(visitor.getByText('Nobody wrote anything about this.')).toBeVisible();
  await expect(visitor.getByText(/Test Recruiter made this decision on \w+ \d+, \d{4}/)).toBeVisible();
  await visitor.getByLabel(/What is wrong or missing/).fill(ANSWER);
  await visitor.getByRole('button', { name: 'Send my answer' }).click();
  await expect(visitor.getByText(/If someone replies, you can read it here until/)).toBeVisible();
  const code = link.split('#')[1];
  expect(addresses.filter((address) => address.split('#')[0].includes(code))).toEqual([]);
  const overflow = await visitor.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(0);

  await page.goto('/dashboard');
  await expect(page.getByRole('heading', { name: 'Candidates who answered a decision' })).toBeVisible();
  // The same person can also wait for an answer about another job, further down.
  await page.getByRole('region', { name: 'Candidates who answered a decision' }).getByRole('link', { name }).click();
  await expect(page.getByText(ANSWER)).toBeVisible();
  await page.getByLabel(/Your reply/).fill(REPLY);
  await page.getByRole('button', { name: 'Reply under my name' }).click();
  await expect(page.getByText(/Test Recruiter replied on/)).toBeVisible();
  await visitor.reload();
  await expect(visitor.getByText(REPLY)).toBeVisible();

  await page.getByRole('button', { name: 'Close the link' }).click();
  await expect(page.getByText(/The candidate’s link is closed/)).toBeVisible();
  await visitor.reload();
  await expect(visitor.getByRole('alert').filter({ hasText: 'does not open anything' })).toBeVisible();

  await page.goto(jobUrl);
  await deleteJob(page);
});

test('the page explains itself when the link is incomplete', async ({ page }) => {
  await page.goto('/decision');
  await expect(page.getByText(/needs the full link/)).toBeVisible();
});
