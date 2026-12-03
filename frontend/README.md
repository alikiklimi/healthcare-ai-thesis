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

## Pages

Hash URLs, so every page works on GitHub Pages and can be linked: `#/` (home), `#/diabetes`, `#/dermatology`, `#/analytics`, `#/about` (About & method: data, method, limits, reproducibility, credits). Unknown addresses show a not-found page. The router is `src/lib/router.ts` (no dependency); the pages are in `src/pages/`, and the layout with the menu is in `App.tsx`. To add a page, add its path to `ROUTES`, a menu item in `components/MainNav.tsx`, its `nav`/`pages` text in both dictionaries, and its case in `App.tsx`. Every page starts with an `h1` that has `id="page-title"` (focus moves there after navigation).

## Fonts and layout

- **Fonts are self-hosted.** Geologica (headings; the chunky highlighter words use weight 900 and its `CRSV`/`SHRP` axes), Commissioner (text) and Fira Code (labels, menu) come from the `@fontsource-variable` npm packages (SIL Open Font License 1.1). They are bundled into `dist/`, with Greek subsets included. No request goes to a third-party font server, so visitors' IP addresses are not sent elsewhere. An e2e test checks that every request stays on the site.
- **Look:** grid-paper background, dark plum ink and colour-coded topics (diabetes green, dermatology salmon, analytics blue). Text on coloured blocks is always the dark ink. Tokens live in `src/index.css`.
- **Motion** uses the [Motion](https://motion.dev) library (MIT) through `LazyMotion` + `m.*` (`src/motion/`): `Reveal` (fade and rise on first view, with a 1.5 s fallback), `CountUp`, `Highlight`, the sliding menu indicator, page cross-fades and the home product-card scene. With the system's *reduce motion* setting, everything appears at once (own `usePrefersReducedMotion` hook; an e2e test checks it).
- **Inner pages** open with a header block in their topic colour and something to try. Long tables, intervals and method notes sit in `components/Disclosure.tsx` ("Show details", starts closed; the button name says what is inside). Required caveats are never inside a disclosure.
- **Upload** uses `components/DropZone.tsx`: the drop area is also the file input's label, so dropping and choosing a file share the same validation. A breathing border runs only while a file is held over it.
- **Charts** draw in the first time they are visible (`charts/useChartEntrance.ts`: line, then area, then peak; dots and intervals grow). Under reduced motion they are drawn at once (`data-chart-drawn`, checked by e2e). Chart colours: `#257de0` light / `#338ced` dark, validated against the card surfaces.
- **About & method** uses the same language: the six method steps sit under the home page's three words (split, compare, check), and the datasets are cards on phones and a table on wider screens.
- **Loading:** the Diabetes, Analytics and About pages (which carry the committed records) and Motion's animation features load on demand, so the first download is smaller. Focus still moves to the new page's `h1` after a page change, even when the page arrives a moment later.
- **Phones:** every page fits 360 px without sideways scrolling, and an e2e test checks this in both languages. Wide tables scroll inside their own box (`components/TableScroll.tsx`). The box is focusable, so the arrow keys scroll it, and it shows a "scroll sideways" hint on small screens.
- **Light and dark mode.** The theme follows the system until the visitor uses the sun/moon button in the header; the choice is remembered (`localStorage`). An inline script in `index.html` sets the theme before the page draws, so there is no flash. Dark mode is its own palette, not an inversion. axe scans run in both themes.

## Languages (English / Greek)

All text on screen comes from `src/i18n/en.ts` (the source of truth) and `src/i18n/el.ts` (same keys; TypeScript fails if one is missing). Read it with `const { t, fmt, tx } = useI18n()`:
- `t` is the active dictionary.
- `fmt` holds the language-aware number, percentage, date and interval formats (Greek uses `0,732` and `3 Δεκ 2026`).
- `tx` picks a language from generated `{ "en": …, "el": … }` text.

The app opens in the saved choice, otherwise in Greek for Greek browsers, otherwise in English. The ΕΛ/EN switch sets `<html lang>`.

- **Server messages** arrive in English and are mapped in `src/i18n/server.ts`. A test reads the backend source and fails if a message has no Greek version.
- **Generated JSON** (`src/results/*.json`) carries both languages. Its Greek text lives in the generators (`export_app.EL`).
- **Review:** Greek text stays a draft until Alice reviews it in `docs/TRANSLATION_REVIEW.md`.
- **Adding text:** add it to `en.ts` and `el.ts`. `src/i18n/i18n.test.ts` fails on missing, empty or untranslated Greek text, and `App.test.tsx` fails on English sentences left on the Greek page.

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
