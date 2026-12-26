import { expect, test } from '../utils/workspace';

const PAGES: [path: string, heading: RegExp][] = [
  ['/dashboard', /waiting for an answer/],
  ['/dashboard/jobs', /Jobs/],
  ['/dashboard/pipeline', /Pipeline/],
  ['/dashboard/candidates', /Candidates/],
  ['/dashboard/candidates/:candidate', /Aina Test/],
  ['/dashboard/jobs/:job', /Support Engineer/],
  ['/dashboard/interviews', /Interviews/],
  ['/dashboard/offers', /Offers/],
  ['/dashboard/shared', /Shared with us/],
  ['/dashboard/settings', /Settings/],
  ['/dashboard/help', /Help/],
  ['/dashboard/notifications', /Notifications/],
  ['/dashboard/ai-copilot', /AI Recruiting Copilot/],
];

const ADMIN_PAGES: typeof PAGES = [
  ['/dashboard/team', /Team/],
  ['/dashboard/admin', /Administration/],
  ['/dashboard/admin/compliance', /Data and compliance/],
];

for (const [path, heading] of [...PAGES, ...ADMIN_PAGES]) {
  test(`${path} fits every screen, in light and dark, without an error`, async ({ page, signedIn }) => {
    const errors: string[] = [];
    if (ADMIN_PAGES.some(([admin]) => admin === path)) {
      await page.addInitScript((token) => localStorage.setItem('airos_token', token), signedIn.adminToken);
    }
    page.on('pageerror', (error) => errors.push(error.message));
    // A screen people can open must not depend on a capability that is withheld.
    page.on('response', (response) => response.status() === 501 && errors.push(`withheld: ${response.url()}`));
    await page.goto(path.replace(':candidate', signedIn.candidateId).replace(':job', signedIn.jobId));
    await expect(page.getByRole('heading', { level: 1 }).filter({ hasText: heading })).toBeVisible();
    for (const colorScheme of ['light', 'dark'] as const) {
      await page.emulateMedia({ colorScheme });
      await expect(page.locator('html')).toHaveClass(colorScheme === 'dark' ? /\bdark\b/ : /^(?!.*\bdark\b)/);
      for (const width of [1440, 768, 390]) {
        await page.setViewportSize({ width, height: 900 });
        expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), `${width}px ${colorScheme}`).toBeLessThanOrEqual(0);
      }
    }
    expect(errors).toEqual([]);
  });
}
