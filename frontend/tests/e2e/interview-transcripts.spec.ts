import { expect, test } from '../utils/workspace';

const TEXT = 'Interviewer: How do you write a ticket?\nAina: I write the steps, the result and what I expected.';
const QUOTE = 'I write the steps, the result and what I expected.';
const NOTE = 'Names the three parts of a clear ticket.';

test('a candidate agrees to a transcript, a person quotes it, and withdrawing deletes both', async ({ page, signedIn, browser }) => {
  test.setTimeout(90_000);
  await page.goto(`/dashboard/interviews/${signedIn.interviewId}`);
  await expect(page.getByText('The candidate has not been asked.')).toBeVisible();
  await expect(page.getByRole('textbox', { name: /Transcript/ })).toHaveCount(0); // no text before a yes
  await page.getByRole('button', { name: 'Ask the candidate' }).click();
  const link = await page.getByLabel('Link for the candidate').inputValue();
  expect(link).toContain('/interview-transcript#');

  const visitor = await (await browser.newContext({ viewport: page.viewportSize() ?? undefined })).newPage();
  const addresses: string[] = [];
  visitor.on('request', (request) => addresses.push(request.url()));
  const wide = () => visitor.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  await visitor.goto(link);
  await expect(visitor.getByRole('heading', { level: 1 })).toContainText('asks to keep a transcript of your interview');
  await expect(visitor.getByText(/You are free to say no/)).toBeVisible();
  expect(await wide()).toBeLessThanOrEqual(0);
  await visitor.getByRole('button', { name: 'I agree', exact: true }).click();
  await expect(visitor.getByText('Nobody has added a text yet.')).toBeVisible();
  const code = link.split('#')[1];
  expect(addresses.filter((address) => address.split('#')[0].includes(code))).toEqual([]);

  await page.reload();
  await expect(page.getByText(/The candidate agreed on \w+ \d+, \d{4}/)).toBeVisible();
  await page.getByLabel(/Text file/).setInputFiles({ name: 'interview.txt', mimeType: 'text/plain', buffer: Buffer.from(TEXT) });
  await expect(page.getByRole('textbox', { name: /Transcript/ })).toHaveValue(TEXT);
  await page.getByRole('button', { name: 'Save transcript' }).click();

  await page.getByLabel(/^Quote/).fill('I always write perfect tickets.');
  await page.getByLabel('Criterion').selectOption('Writes clear tickets');
  await page.getByLabel(/What does it show/).fill(NOTE);
  await page.getByRole('button', { name: 'Save evidence' }).click();
  await expect(page.getByText(/These words are not in the transcript/)).toBeVisible();
  await page.getByLabel(/^Quote/).fill(QUOTE);
  await page.getByRole('button', { name: 'Save evidence' }).click();
  await expect(page.getByRole('blockquote')).toHaveText(QUOTE);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(0);

  await page.getByRole('link', { name: 'Open the application review' }).click();
  await expect(page.getByRole('blockquote')).toHaveText(QUOTE);
  await expect(page.getByText(NOTE)).toBeVisible();

  await visitor.reload();
  await expect(visitor.getByText('Aina: I write the steps', { exact: false })).toBeVisible();
  await visitor.getByRole('button', { name: 'Withdraw', exact: true }).click();
  await visitor.getByRole('button', { name: 'Withdraw and delete it now' }).click();
  await expect(visitor.getByRole('heading', { level: 1, name: 'You withdrew. The transcript is deleted.' })).toBeVisible();

  await page.reload();
  await expect(page.getByRole('blockquote')).toHaveText(NOTE); // the note stays, the candidate's words are gone
  await expect(page.getByText(QUOTE)).toHaveCount(0);
  await page.goto(`/dashboard/interviews/${signedIn.interviewId}`);
  await expect(page.getByText(/The candidate withdrew on/)).toBeVisible();
});

test('a selection in the transcript becomes the quote', async ({ page, signedIn, request }) => {
  const api = process.env.E2E_API_URL ?? 'http://localhost:8000';
  const headers = { Authorization: `Bearer ${signedIn.token}` };
  const asked = await (await request.post(`${api}/api/v1/interview-transcripts`, { headers, data: { interview_id: signedIn.interviewId } })).json();
  await request.post(`${api}/api/v1/interview-transcripts/answer`, { data: { code: asked.code, agree: true } });
  await request.put(`${api}/api/v1/interview-transcripts/${asked.id}/text`, { headers, data: { text: TEXT } });
  await page.goto(`/dashboard/interviews/${signedIn.interviewId}`);
  const words = page.getByRole('region', { name: 'Transcript', exact: true });
  await words.evaluate((element) => {
    window.getSelection()?.selectAllChildren(element);
    element.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
  });
  await expect(page.getByLabel(/^Quote/)).toHaveValue(TEXT);
});

test('the transcript page explains itself when the link is incomplete', async ({ page }) => {
  await page.goto('/interview-transcript');
  await expect(page.getByText(/needs the full link/)).toBeVisible();
});
