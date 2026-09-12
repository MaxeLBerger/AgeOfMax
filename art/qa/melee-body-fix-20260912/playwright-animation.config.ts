import { defineConfig } from '@playwright/test';
import base from './playwright.config';
export default defineConfig({ ...base, testMatch: 'unit-animation.spec.ts',
  outputDir: './animation-test-results', reporter: [['list'], ['json', { outputFile: './animation-browser-results.json' }]],
});
