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
