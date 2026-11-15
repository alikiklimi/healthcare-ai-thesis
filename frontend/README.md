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

Layout: `src/lib/` (API client and types), `src/hooks/` (data hooks), `src/components/` (UI).

Keep API contracts defined in `docs/ARCHITECTURE.md`. Avoid inventing medical form fields before a training dataset is confirmed.
