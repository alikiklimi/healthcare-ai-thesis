/**
 * WP10 end-to-end tests: the real React app (Vite dev server) against the real FastAPI backend.
 *
 * The backend loads made-up D5 parameters from e2e/fixtures (not fitted to any data) and a tiny
 * synthetic dermatology ONNX model built at start-up (random weights, never trained), so no model
 * weights are needed. Set E2E_PYTHON to a Python that has backend/requirements.txt installed.
 *   npx playwright install --only-shell chromium   # once
 *   E2E_PYTHON=../backend/.venv/bin/python npm run e2e
 */
import { execFileSync } from 'node:child_process'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
import { defineConfig, devices } from '@playwright/test'

const API_PORT = 8765
const WEB_PORT = 5174
const params = fileURLToPath(new URL('./e2e/fixtures/synthetic-d5-params.json', import.meta.url))
const python = process.env.E2E_PYTHON ?? 'python'
// Synthetic dermatology model (backend/tests/synthetic_onnx.py); its SHA-256 is pinned for this run only.
const dermModel = join(tmpdir(), 'alik-e2e-synthetic-derm.onnx')
const dermModelSha = execFileSync(python, ['-m', 'tests.synthetic_onnx', dermModel], {
  cwd: fileURLToPath(new URL('../backend', import.meta.url)),
  encoding: 'utf8',
}).trim()

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.e2e.ts',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 2,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: {
    baseURL: `http://127.0.0.1:${WEB_PORT}`,
    trace: 'retain-on-failure',
  },
  projects: [{ name: 'chromium', use: { ...devices['Desktop Chrome'] } }],
  webServer: [
    {
      command: `${python} -m uvicorn app.main:app --host 127.0.0.1 --port ${API_PORT}`,
      cwd: '../backend',
      url: `http://127.0.0.1:${API_PORT}/health`,
      reuseExistingServer: false,
      timeout: 60_000,
      env: {
        ALIK_ENVIRONMENT: 'test',
        ALIK_DIABETES_D5_PARAMS_PATH: params,
        ALIK_DERMATOLOGY_MODEL_PATH: dermModel,
        ALIK_DERMATOLOGY_MODEL_SHA256: dermModelSha,
        ALIK_CORS_ORIGINS: `http://127.0.0.1:${WEB_PORT}`,
      },
    },
    {
      command: `npx vite --host 127.0.0.1 --port ${WEB_PORT} --strictPort`,
      url: `http://127.0.0.1:${WEB_PORT}`,
      reuseExistingServer: false,
      timeout: 60_000,
      env: { API_PROXY_TARGET: `http://127.0.0.1:${API_PORT}` },
    },
  ],
})
