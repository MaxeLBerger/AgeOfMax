import { defineConfig } from '@playwright/test';
import base from '../../../playwright.config';
export default defineConfig({ ...base, testDir: '../../../e2e', testMatch: 'melee-body.spec.ts',
  globalSetup: '../../../e2e/check-assets.ts', webServer: undefined, timeout: 150000,
  outputDir: './test-results', reporter: [['list'], ['json', { outputFile: './browser-results.json' }]],
  use: { ...base.use, baseURL: 'http://127.0.0.1:5194/', headless: true },
});
