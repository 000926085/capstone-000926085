import { test, expect } from '@playwright/test';

test('Verify that the frontend fills the username input if a username is found in localStorage.', async ({ page }) => {
    await page.addInitScript(() => {
        window.localStorage.setItem('last_given_username', 'Andyroid17'); 
    });

    await page.goto('http://localhost:5173/');
    const usernameInput = page.getByRole('textbox', { name: 'AniList Username' });
    await expect(usernameInput).toHaveValue('Andyroid17');
});