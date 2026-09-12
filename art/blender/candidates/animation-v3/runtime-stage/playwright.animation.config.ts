import { defineConfig, devices } from '@playwright/test';
import { existsSync } from 'node:fs';
import { resolve } from 'node:path';
const stage = "G:\\Repositories\\AgeOfMax\\art\\blender\\candidates\\animation-v3\\runtime-stage";
process.chdir(stage);
const installedChrome = 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const executablePath = process.env.QA_BROWSER_PATH || (existsSync(installedChrome) ? installedChrome : undefined);
export default defineConfig({
  testDir: resolve(stage, 'e2e'), outputDir: resolve(stage, 'test-results'),
  fullyParallel: false, forbidOnly: !!process.env.CI, retries: process.env.CI ? 2 : 0, workers: 1, timeout:45000, expect:{ timeout:8000 },
  globalSetup: resolve(stage, 'e2e/check-assets.ts'), reporter:'list',
  use:{ baseURL:'http://127.0.0.1:5193', viewport:{width:1280,height:720}, trace:'on-first-retry', screenshot:'only-on-failure', launchOptions:{...(executablePath ? {executablePath} : {})} },
  projects:[{name:'chromium',use:{...devices['Desktop Chrome']}}],
  webServer:{command:"\"C:/Program Files/nodejs/node.exe\" \"G:/Repositories/AgeOfMax/node_modules/vite/bin/vite.js\" --config \"G:/Repositories/AgeOfMax/art/blender/candidates/animation-v3/runtime-stage/vite.animation-qa.config.ts\" --host 127.0.0.1 --port 5193 --strictPort",cwd:stage,url:'http://127.0.0.1:5193',reuseExistingServer:false},
});
