import { defineConfig } from '@playwright/test';

export default defineConfig({
    testDir: './frontend/tests',
    workers: 1,
    timeout: 60_000,
    expect: {
        timeout: 15_000,
    },
});