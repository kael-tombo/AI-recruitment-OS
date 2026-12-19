import { expect, test } from '../utils/workspace';

for (const timezoneId of ['Indian/Antananarivo', 'America/Los_Angeles']) {
  test.describe(timezoneId, () => {
    test.use({ timezoneId });

    test('a change made now is shown as made now', async ({ page, signedIn }) => {
      await page.goto(`/dashboard/candidates/${signedIn.candidateId}`);
      await page.getByRole('button', { name: 'Shortlist', exact: true }).click();
      await expect(page.getByText('Added to shortlist')).toBeVisible();
      await page.reload();
      await expect(page.getByText(/Last updated/)).toHaveText(/Last updated (now|this minute|1 minute ago)/);
    });
  });
}
