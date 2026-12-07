# WP10 accessibility pass (2026-12-07)

Scope: the whole app after WP8, with the **real** dermatology model connected (local backend + dev server, Chromium via Playwright). Target: WCAG 2.2 AA. Automated checks are evidence for the listed criteria only; they do not replace a test with a real screen reader (see the end).

## Method and results

| Check | How | Result |
|---|---|---|
| Automated rules (WCAG 2.0–2.2 A/AA + best practice) | axe-core on the dermatology **result** view with real model scores, EN/EL × light/dark | 0 violations (all 4) |
| Same, every page | existing e2e axe scans (EN light/dark, EL) | 0 violations |
| Reflow, 1.4.10 | every page at 320 px CSS width, EN and EL, incl. the score table | no horizontal scrolling |
| Text spacing, 1.4.12 | WCAG spacing values injected on every page at 320 px, EN and EL | **failed on 4 pages → fixed**, now 320 px everywhere |
| Keyboard, 2.1.1 / 2.4.3 / 2.4.7 | Tab order on the dermatology page; Enter/Space on the upload control; submit with Enter | order logical (skip link → menu → language → theme → upload); Enter and Space open the file chooser; 2 px focus ring on every stop. **Focus was lost after submitting (both demos) → fixed** |
| Screen-reader structure | accessibility tree of the result | heading, then text; score table has a caption, column headers and a row header per class; disclaimer last |

## Fixes

1. **Focus lost after submit (dermatology and diabetes demos).** The button was disabled while the request ran, so focus fell back to the top of the page. Now the button stays focusable with `aria-disabled` (a second press sends nothing), and the result heading receives focus when the result appears, so screen readers announce it. The result's `aria-live` was removed so it is not announced twice; errors keep `role="alert"`.
2. **Text spacing overflow.** Long words and the WHO citation's URL widened the page (`/dermatology` page title, `/analytics`, `/about`), and the home page's module-card badges could not wrap in Greek. Fixes: `overflow-wrap: break-word` on the body, hyphenation on page headings, wrapping badge rows.

## Lasting checks (e2e)

`frontend/e2e/app.e2e.ts`, describe "WP10 accessibility pass": reflow with text spacing on every page in EN and EL (checked to fail without the badge fix: 331 px), keyboard-only dermatology flow ending on the result heading, and diabetes focus after submit.

## Manual steps left for Alice (about 20 minutes)

Use a real screen reader once, because only a person can judge how it sounds:

- **Windows NVDA or macOS VoiceOver (or Orca on Linux):** on `/dermatology`, Tab to the upload area, choose an image, Tab to "Check image", press Enter. Expected: it says "Checking…", then reads "Research pipeline output, heading level 3". Then read the table with the table commands (NVDA: Ctrl+Alt+arrows). Each row should say the class name and the score.
- **Browser zoom 200% and 400%** (Ctrl +) on every page: nothing cut off, no sideways scrolling.
- **A real phone:** one image upload on `/dermatology`, in Greek.

Note anything odd in the WORK_LOG or tell Claude; fixes are small.
