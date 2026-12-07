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

## Follow-up: zoom and phone (2026-12-07)

Real backend with the real dermatology model and the D5 diabetes model; Chromium via Playwright. Script kept outside the repository; numbers below are its output.

| Check | How | Result |
|---|---|---|
| Browser zoom 200%, 1.4.4 / 1.4.10 | 1280×800 window at 200% = CSS viewport 640×400 at device scale 2; every page (incl. the not-found page), EN and EL, with a real result shown on `/diabetes` and `/dermatology` | no sideways scrolling, nothing clipped, no fixed or sticky bar (24/24 pass) |
| Browser zoom 400% | same at 320×200 CSS px, device scale 4 | same (24/24 pass); Greek screenshots of `/` and `/dermatology` checked by eye: all text readable, score table wraps |
| Phone (emulated) | Pixel 7 (412×839) and iPhone 13 (390×664) profiles: touch, mobile viewport, Greek; upload an image and tap "Check image"; tap "Run" on the diabetes demo | both pass: score table with 7 classes, focus on the result heading, no sideways scrolling. The upload area is a 316×240 px touch target |

The phone profiles are emulated in Chromium: they test layout, touch input and the mobile viewport, not a phone's own browser (Safari on iOS) or its file picker.

**Not done by Claude: a real screen reader.** Orca is installed, but running it here would need a nested desktop session with a full browser and simulated keys, which would not be a trustworthy test. The accessibility tree (above) is the automated evidence; a person must still listen once.

## Real screen-reader run (Alice, 2026-12-07)

**NVDA on Chrome, Windows**, on the live static site (https://alikiklimi.github.io/healthcare-ai-thesis/, `main` `8efdbcb`, the dermatology model running in the browser), keyboard only. **All tests OK:**

| Test | What was checked | Result |
|---|---|---|
| 1. Start of the page | Skip link first; heading order; module cards read as links with the module name | OK |
| 2. Dermatology | Upload area reachable and labelled; "Checking…"; focus moves to "Research pipeline output, heading level 3"; score table read with its caption, class name and score per row; disclaimer last; a non-image file gives an error read out without moving focus | OK |
| 3. Diabetes | Field labels and ranges; an out-of-range value is announced; "Running…", then "Research model output, heading level 3", predicted class and the uncalibrated-score note | OK |
| 4. Greek | Language switch changes the voice to Greek; test 2 repeated in Greek («Έλεγχος εικόνας», «Έξοδος ερευνητικής ροής», table in Greek) | OK |

Only one screen reader and browser were tested (NVDA + Chrome); VoiceOver, JAWS and Orca were not. A real-phone upload remains optional (the phone layout was checked with emulated devices, above).
