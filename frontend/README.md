# Αλικάντζαρος — frontend

React 19 + TypeScript + Vite, styled with Tailwind CSS v4. Tested with Vitest + Testing Library.

```bash
npm install
cp .env.example .env.local   # optional; defaults work for local dev
npm run dev                  # http://localhost:5173
```

In development, the Vite dev server proxies `/api` and `/health` to the FastAPI backend (`API_PROXY_TARGET`, default `http://localhost:8000`), so the browser talks to a single origin. For a deployed build, set `VITE_API_BASE_URL` to the API origin and add the site origin to the backend's `ALIK_CORS_ORIGINS`.

| Script | Purpose |
| --- | --- |
| `npm run dev` | Dev server with HMR |
| `npm test` | Run unit/component tests once |
| `npm run test:watch` | Tests in watch mode |
| `npm run typecheck` | `tsc -b` |
| `npm run lint` | oxlint |
| `npm run build` | Type-check and production build to `dist/` |
| `npm run e2e` | End-to-end tests (Playwright + axe) against the real backend |

## End-to-end tests (WP10)

`e2e/` drives the real app (Vite dev server, port 5174) against the real FastAPI backend (port 8765) in headless Chromium.

- Inputs are synthetic only: the default form values, PNGs generated in memory, and made-up D5 parameters in `e2e/fixtures/synthetic-d5-params.json`. These are not fitted to any data and are not a model, so no weights are needed.
- Covered: page load and disclaimer, diabetes scoring through the API, input validation, the model-unavailable message, image upload (valid, fake, too small, too large, not stored), keyboard use (skip link, tabs, charts), and axe WCAG 2.2 AA + best-practice scans in light and dark mode, before and after results and errors appear.
- Automated scans find only part of all accessibility problems; a manual check with a screen reader is still needed.

```bash
npx playwright install --only-shell chromium            # once
E2E_PYTHON=../backend/.venv/bin/python npm run e2e      # a Python with backend/requirements.txt
```

Layout: `src/lib/` (API client and types), `src/hooks/` (data hooks), `src/components/` (UI).

Keep API contracts defined in `docs/ARCHITECTURE.md`. Avoid inventing medical form fields before a training dataset is confirmed.
