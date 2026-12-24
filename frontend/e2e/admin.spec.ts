import { test, expect } from '@playwright/test';

test.describe('TravelSphere Enterprise Admin E2E', () => {
  test('logs in as seeded demo admin and navigates BI, AI/ML, Bookings, Finance', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/Work or Personal Email/i).fill('admin@travelsphere.demo');
    await page.getByLabel(/Password/i).fill('DemoAdmin123!');
    await page.getByRole('button', { name: /Sign In/i }).click();

    await expect(page.getByText('Executive BI Dashboard')).toBeVisible();
    await page.getByRole('link', { name: 'AI / ML Intelligence' }).click();
    await expect(page.getByText('AI & Machine Learning Intelligence Hub')).toBeVisible();

    await page.getByRole('link', { name: 'Bookings' }).click();
    await expect(page.getByText('Booking Operations')).toBeVisible();

    await page.getByRole('link', { name: 'Finance & P&L' }).click();
    await expect(page.getByText('Payment & Financial Management')).toBeVisible();
  });
});
