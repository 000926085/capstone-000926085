import { test, expect } from '@playwright/test';

test('Verify that the recommendations reflect the search term.', async ({ page }) => {
    const searchTerm = 'mahou';

    await page.goto('http://localhost:5173/recommendations/mightbespooks');
    await expect(page.getByRole('heading', { name: /Last Updated:\s*\S+/ })).toBeVisible({ timeout: 30_000 });

    const searchInput = page.getByTestId('title-search-input');
    await searchInput.fill(searchTerm);

    const titleLocators = page.getByTestId('anime-card-title');
    await expect(titleLocators.first()).toHaveText(/\S+/, { timeout: 30_000 });

    const titles = await titleLocators.allTextContents();
    expect(titles.length).toBeGreaterThan(0);

    for (const title of titles) {
        expect(title.toLowerCase()).toContain(searchTerm.toLowerCase());
    }

    await page.screenshot({ path: 'search-results-mahou.png', fullPage: true });
});