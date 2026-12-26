import { expect, test } from '../utils/workspace';

test('a question can be written and sent', async ({ page, signedIn }) => {
  void signedIn;
  await page.goto('/dashboard/ai-copilot');
  const input = page.getByLabel('Ask the copilot');
  const send = page.getByRole('button', { name: 'Send message' });
  await expect(page.locator('[data-tour="copilot-prompts"]').getByRole('button').first()).toBeVisible();
  await expect(send).toBeDisabled();
  await input.fill('Who is waiting for an answer?');
  await send.click();
  await expect(page.getByRole('log', { name: 'Conversation' })).toContainText('Who is waiting for an answer?');
});

test('a question sent before the conversation list arrives stays on the screen', async ({ page, signedIn }) => {
  void signedIn;
  let release = () => {};
  const held = new Promise<void>((resolve) => (release = resolve));
  await page.route(/\/ai\/conversations(\?.*)?$/, async (route) => {
    if (route.request().method() !== 'GET') return route.fallback();
    const response = await route.fetch(); // answered before the question exists, delivered after it
    await held;
    await route.fulfill({ response });
  });
  await page.goto('/dashboard/ai-copilot');
  await page.getByLabel('Ask the copilot').fill('Is anyone waiting?');
  await page.getByRole('button', { name: 'Send message' }).click();
  const log = page.getByRole('log', { name: 'Conversation' });
  await expect(log).toContainText('Is anyone waiting?');
  const list = page.waitForResponse((r) => /\/ai\/conversations(\?.*)?$/.test(r.url()) && r.request().method() === 'GET');
  release();
  await list;
  await page.waitForTimeout(500); // time for a late list to replace the screen, if it would
  await expect(log).toContainText('Is anyone waiting?');
});
