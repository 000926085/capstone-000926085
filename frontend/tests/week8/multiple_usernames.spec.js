import { test, expect } from '@playwright/test';

test('Ensure that recommendations page can handle multiple usernames', async ({ page }) => {
    await page.goto('http://localhost:5173');

    await page.getByRole('textbox', { name: 'AniList Username' }).fill('mightbespooks');
    await page.getByRole('button', { name: 'Find Recommendations' }).click();
    await expect(page).toHaveURL('http://localhost:5173/recommendations/mightbespooks', { timeout: 120_000 });

    await page.getByTestId('username-text-input').fill('Andyroid17');
    await page.getByTestId('user-recommendation-submit').click();
    await expect(page).toHaveURL('http://localhost:5173/recommendations/mightbespooks?users=Andyroid17', { timeout: 120_000 });
});