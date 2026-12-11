import { test, expect } from '@playwright/test';

test('Modal opens and fetches data from the AniList API.', async ({ page }) => {
    await page.goto('http://localhost:5173/recommendations/mightbespooks');
    await expect(page.getByRole('heading', { name: /Last Updated:\s*\S+/ })).toBeVisible({ timeout: 30_000 });

    await page.getByTestId('details-btn').nth(1).click();

    const iframe = page.getByTestId('trailer-iframe');
    const noTrailerText = page.getByText('No trailer found');

    await expect(iframe.or(noTrailerText)).toBeVisible({ timeout: 15_000 });
});