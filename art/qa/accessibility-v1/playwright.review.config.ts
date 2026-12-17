import { defineConfig } from '@playwright/test';
import { resolve } from 'node:path';
import original from '../../../playwright.config';
// Existing root-owned QA development server; this run starts or stops no server.
export default defineConfig({ ...original, testDir: resolve('e2e'), globalSetup: resolve('e2e/check-assets.ts'),
  outputDir: resolve('test-results/accessibility-review'), webServer: undefined,
  use: { ...original.use, baseURL: 'http://127.0.0.1:5194/' },
});
