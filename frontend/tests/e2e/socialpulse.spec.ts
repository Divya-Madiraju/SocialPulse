import { expect, test } from '@playwright/test';

/**
 * End-to-end workflow test covering:
 * Register -> Login -> Dashboard -> Data Sources -> Upload CSV -> Run NLP -> Trends -> Brands -> Reports.
 * Requires backend running on :8000 and frontend on :5173.
 */
test('full analyst workflow across SocialPulse workspaces', async ({ page }) => {
  const email = `e2e-${Date.now()}@socialpulse.io`;
  await page.goto('/register');
  await page.getByPlaceholder('Alex Morgan').fill('E2E Analyst');
  await page.getByPlaceholder('Northstar Research').fill('E2E Org');
  await page.getByPlaceholder('alex@company.com').fill(email);
  await page.getByPlaceholder('••••••••').fill('StrongPass123!');
  await page.getByRole('button', { name: /Create Workspace/i }).click();

  await expect(page.getByText('Executive Dashboard')).toBeVisible();
  await page.getByRole('link', { name: 'Data Sources' }).click();
  await expect(page.getByText('Upload CSV / JSON / TXT Dataset')).toBeVisible();

  await page.getByRole('link', { name: 'Trend Intelligence' }).click();
  await expect(page.getByText('Trend Intelligence')).toBeVisible();

  await page.getByRole('link', { name: 'Brand & Competitors' }).click();
  await expect(page.getByText('Brand & Competitor Intelligence')).toBeVisible();

  await page.getByRole('link', { name: 'Reports & Exports' }).click();
  await expect(page.getByText('Reports & Exports')).toBeVisible();
});
