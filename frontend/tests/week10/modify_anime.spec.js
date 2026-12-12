import { test, expect } from '@playwright/test';

test('Modify an anime and verify that the recommendations reflect the changes.', async ({ page }) => {
    await page.goto('http://localhost:5173/login');

    await page.getByTestId('username-input').fill('roland');
    await page.getByTestId('password-input').click();
    await page.getByTestId('password-input').fill('password');
    await page.getByTestId('sign-in-button').click();

    await expect(page).toHaveURL('http://localhost:5173/admin-dashboard');
    await page.getByTestId('anime-management').click();
    await expect(page).toHaveURL('http://localhost:5173/admin-anime-management');
    await page.getByTestId('anime-input').fill('AKIRA');

    const id = (await page.getByTestId('id-td').nth(0).innerText()).trim();
    await page.getByTestId('details-td').nth(0).getByText('Details').click();
    await expect(page).toHaveURL(`http://localhost:5173/admin/anime/${id}`);

    const submitBtn = page.getByRole('button', { name: 'Submit' });
    await expect(submitBtn).toBeEnabled({ timeout: 15_000 });

    const sportsBtn = page.getByTestId('genre-btn').filter({ hasText: /^Sports$/ });
    await expect(sportsBtn).toBeVisible({ timeout: 15_000 });
    await sportsBtn.click();

    await submitBtn.click();
    await expect(page.getByTestId('status-msg')).toBeVisible({ timeout: 15_000 });

    await page.goto('http://localhost:5173/recommendations/mightbespooks');
    const searchInput = page.getByTestId('title-search-input');
    await searchInput.fill("AKIRA");
    await expect(page.getByText('Sports', { exact: true }).first()).toBeVisible();

    await page.goto('http://localhost:5173/admin-anime-management');
    await page.getByTestId('anime-input').fill('AKIRA');
    await page.getByTestId('details-td').nth(0).getByText('Details').click();
    await expect(page).toHaveURL(`http://localhost:5173/admin/anime/${id}`);

    await expect(submitBtn).toBeEnabled({ timeout: 15_000 });
    await expect(sportsBtn).toBeVisible({ timeout: 15_000 });
    await sportsBtn.click();
    await submitBtn.click();
    await expect(page.getByTestId('status-msg')).toBeVisible({ timeout: 15_000 });
});