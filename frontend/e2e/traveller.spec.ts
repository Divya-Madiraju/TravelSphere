import { test, expect } from '@playwright/test';

test.describe('TravelSphere Traveller Portal E2E', () => {
  test('discovers destinations, hotels, flights, tours, and signs in', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByText('TravelSphere')).toBeVisible();
    await expect(page.getByText('Plan, book, and manage every journey in one platform')).toBeVisible();

    await page.getByRole('link', { name: 'Destinations' }).click();
    await expect(page.getByText('Destination Discovery')).toBeVisible();

    await page.getByRole('link', { name: 'Hotels' }).click();
    await expect(page.getByText('Hotels & Accommodations')).toBeVisible();

    await page.getByRole('link', { name: 'Flights' }).click();
    await expect(page.getByText('Flights & Fare Comparison')).toBeVisible();

    await page.getByRole('link', { name: 'Tours' }).click();
    await expect(page.getByText('Tours & Holiday Packages')).toBeVisible();

    await page.getByRole('link', { name: 'Sign In' }).click();
    await expect(page.getByText('Sign in to TravelSphere')).toBeVisible();
  });
});
