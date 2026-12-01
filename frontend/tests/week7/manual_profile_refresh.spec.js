import { test, expect } from '@playwright/test';

test('Verify that profile data is resfreshed upon admin request.', async ({ page }) => {
    await page.goto('http://localhost:5173/login');
    await page.getByTestId('username-input').fill('malkuth');
    await page.getByTestId('password-input').fill('password');
    await page.getByTestId('sign-in-button').click();
    
    await expect(page).toHaveURL('http://localhost:5173/admin-dashboard');
    await page.goto('http://localhost:5173/admin-user-directory');
    await expect(page).toHaveURL('http://localhost:5173/admin-user-directory');

    const userRow = page.locator('tbody tr', { hasText: 'Andyroid17' });
    const lastUpdatedTime = userRow.getByTestId('last-updated-time');
    const initialLastUpdated = (await lastUpdatedTime.innerText()).trim();
    const importModal = page.getByText('Importing AniList Data');

    const refreshButton = userRow.locator('td[data-label="Actions"] span', { hasText: /^Refresh$/ }).first();
    await refreshButton.click();

    await expect(importModal).toBeVisible();
    await expect(importModal).toBeHidden({ timeout: 120_000 });

    await expect(lastUpdatedTime).not.toHaveText(initialLastUpdated, { timeout: 120_000 });
});