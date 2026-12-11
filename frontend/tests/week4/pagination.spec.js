import { test, expect } from '@playwright/test';

test('Verify the amount of recommendations shown reflects the pagination selection.', async ({ page }) => {
    await page.goto('http://localhost:5173/recommendations/mightbespooks');
    
    const cardLocators = page.getByTestId('anime-card');
    await expect(cardLocators).toHaveCount(10, { timeout: 30_000 });

    await page.getByRole('radio', { name: '25' }).check();
    await expect(cardLocators).toHaveCount(25, { timeout: 30_000 });
});