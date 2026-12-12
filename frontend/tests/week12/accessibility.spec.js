import { test, expect } from '@playwright/test';

async function getStyle(locator, prop) {
    return locator.evaluate((el, p) => getComputedStyle(el)[p], prop);
}

test('Verify desktop hover styles and absence of mobile horizontal scrollbar.', async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('http://localhost:5173');

    const recs_btn = await page.getByRole('button', { name: 'Find Recommendations' });
    const rb_before_bg = await getStyle(recs_btn, 'backgroundColor');
    await recs_btn.hover();
    await expect.poll(() => getStyle(recs_btn, 'backgroundColor')).not.toBe(rb_before_bg);

    await page.goto('http://localhost:5173/recommendations/mightbespooks');
    const add_btn = await page.getByRole('button', { name: '+ Add' });
    const ab_before_bg = await getStyle(add_btn, 'backgroundColor');
    await add_btn.hover();
    await expect.poll(() => getStyle(add_btn, 'backgroundColor')).not.toBe(ab_before_bg);

    const details_btn = await page.getByTestId('details-btn').nth(0);
    const db_before_bg = await getStyle(details_btn, 'border-color');
    await details_btn.hover();
    await expect.poll(() => getStyle(details_btn, 'border-color')).not.toBe(db_before_bg);

    await page.setViewportSize({ width: 390, height: 844 });
    const hasHorizontalOverflow = await page.evaluate(() => {
        return document.documentElement.scrollWidth > document.documentElement.clientWidth;
    });
    expect(hasHorizontalOverflow).toBe(false);
});