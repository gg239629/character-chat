import { defineConfig } from '@playwright/test';

const windows = process.platform === 'win32';
const python = windows ? '../.venv/Scripts/python.exe' : '../.venv/bin/python';
const baseURL = 'http://127.0.0.1:8799';

export default defineConfig({
  testDir: './e2e',
  workers: 1,
  fullyParallel: false,
  timeout: 30_000,
  reporter: 'list',
  outputDir: '../.test-tmp/browser-results',
  use: {
    baseURL,
    channel: process.env.COMPANION_TEST_BROWSER || (windows ? 'msedge' : 'chromium'),
    headless: true,
  },
  webServer: {
    command: `"${python}" ../tests/e2e_server.py`,
    url: baseURL + '/api/auth/status',
    reuseExistingServer: false,
    timeout: 60_000,
  },
});
