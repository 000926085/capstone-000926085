import { test, expect } from '@playwright/test';

test('Verify that an account is locked after enough failed attempts and that it may be unlocked by the director.', async ({ page }) => {
    await page.goto('http://localhost:5173/login');

    for (let i = 0; i < 5; i++) {
        await page.getByTestId('username-input').fill('yesod');
        await page.getByTestId('password-input').fill('incorrectpassword');

        await Promise.all([
            page.waitForResponse((res) => res.url().includes('/api/login')),
            page.getByTestId('sign-in-button').click(),
        ]);
    }

    const errorMsg = page.getByTestId('error-msg');
    await expect(errorMsg).toBeVisible();
    await expect(errorMsg).toHaveText(
        'Account is locked due to too many failed login attempts. Please contact the director.'
    );

    await page.getByTestId('username-input').fill('roland');
    await page.getByTestId('password-input').click();
    await page.getByTestId('password-input').fill('password');
    await page.getByTestId('sign-in-button').click();

    await expect(page).toHaveURL('http://localhost:5173/admin-dashboard');
    await page.getByTestId('admin-setup').click();
    await expect(page).toHaveURL(`http://localhost:5173/admin-setup`);

    const yesodItem = page.locator('li', { hasText: 'yesod' });
    await yesodItem.getByRole('button', { name: 'Unlock' }).click();
    await expect(yesodItem).toBeHidden();
});