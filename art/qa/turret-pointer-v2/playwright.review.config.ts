import { defineConfig } from '@playwright/test';
import { resolve } from 'node:path';
import original from '../../../playwright.config';
export default defineConfig({ ...original, testDir: resolve('e2e'), globalSetup: resolve('e2e/check-assets.ts'),
  outputDir: resolve('test-results/turret-pointer-v2'), webServer: undefined,
  use: { ...original.use, baseURL: 'http://127.0.0.1:5194/' } });
