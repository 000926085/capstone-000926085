import path from 'node:path';
import bcrypt from 'bcryptjs';
import { fileURLToPath } from 'node:url';
import dotenv from 'dotenv';
import { test, expect } from '@playwright/test';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

dotenv.config({ path: path.resolve(__dirname, '../../.env') });

const SUPABASE_URL = process.env.SUPABASE_URL;
const SUPABASE_KEY = process.env.SUPABASE_KEY;
const INITIAL_PASSWORD = 'password';
const NEW_PASSWORD = 'newStrongPassword123!';

async function setMalkuthPasswordSet(passwordSet) {
    const hashedPassword = await bcrypt.hash(INITIAL_PASSWORD, 10);

    const res = await fetch(`${SUPABASE_URL}/rest/v1/accounts?username=eq.malkuth`, {
        method: 'PATCH',
        headers: {
            apikey: SUPABASE_KEY,
            Authorization: `Bearer ${SUPABASE_KEY}`,
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ password_set: passwordSet, password: hashedPassword, failed_attempts: 0, locked_until: null }),
    });

    if (!res.ok) {
        throw new Error(`Failed to set malkuth password_set=${passwordSet}: ${res.status}`);
    }
}

test('Verify that an interface to update a password upon an admin’s first login is shown.', async ({ page }) => {
    await setMalkuthPasswordSet(false);

    await page.goto('http://localhost:5173/login');
    await page.getByTestId('username-input').fill('malkuth');
    await page.getByTestId('password-input').fill(INITIAL_PASSWORD);
    await page.getByTestId('sign-in-button').click();

    const setPasswordInput = page.getByTestId('set-password');
    await expect(setPasswordInput).toBeVisible({ timeout: 15_000 });
    await setPasswordInput.fill(NEW_PASSWORD);
    await page.getByTestId('confirm-password').fill(NEW_PASSWORD);
    await page.getByTestId('set-password-btn').click();

    await expect(page).toHaveURL(/\/admin-dashboard/, { timeout: 15_000 });
    await page.getByTestId('logout-span').click();
    await expect(page).toHaveURL(/\/login/, { timeout: 15_000 });

    await page.getByTestId('username-input').fill('malkuth');
    await page.getByTestId('password-input').fill(INITIAL_PASSWORD);
    await page.getByTestId('sign-in-button').click();
    const errorMsg = page.getByTestId('error-msg');
    await expect(errorMsg).toBeVisible({ timeout: 15_000 });

    await page.getByTestId('password-input').fill(NEW_PASSWORD);
    await page.getByTestId('sign-in-button').click();

    await expect(page).toHaveURL(/\/admin-dashboard/, { timeout: 15_000 });
});