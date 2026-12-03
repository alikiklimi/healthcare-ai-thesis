# Redesign PR 1 (foundation + home) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the whole site the approved Teak-inspired look (fonts, light and dark palettes, grid paper, cursor and focus styles). Add the Motion animation layer, a new header and footer, and a new home page. Inner pages keep their content and simply inherit the new tokens.

**Architecture:**
- Existing colour token names (`canvas`, `surface`, `sunken`, `ink`, `muted`, `line`, `accent`, `warn-*`, `series-1`, `danger`) are kept and remapped, so inner pages need no edits. New tokens are added for the topic colours.
- The theme is resolved in JavaScript and written to `<html data-theme>`. A tiny inline script sets it before the first paint.
- Motion is loaded through `LazyMotion` + `m`.
- Shared primitives live in `src/motion/` (`Reveal`, `CountUp`, `Highlight`). They become plain markup when the user prefers reduced motion.

**Tech Stack:** React 19, TypeScript, Vite, Tailwind CSS v4, `motion` 14.14.0 (MIT), `@fontsource-variable/{geologica,commissioner,fira-code}` 5.3.0 (OFL-1.1), Vitest + Testing Library, Playwright + axe.

**Spec:** `docs/superpowers/specs/2026-12-03-frontend-redesign-design.md`

All paths below are relative to `frontend/` unless they start with `docs/`.

## Global Constraints

- All visible text lives in `src/i18n/en.ts` and `src/i18n/el.ts`. New Greek is a draft, listed in `docs/TRANSLATION_REVIEW.md`.
- Fonts are self-hosted. The e2e test "makes no request to another site" must stay green.
- Light tokens:

  | Token | Value |
  |---|---|
  | paper | `#f6f7f2` |
  | grid lines | `rgba(43,20,26,.045)`, 28 px |
  | surface | `#ffffff` |
  | ink | `#2b141a` |
  | ink-2 | `#6b5a5d` |
  | line | `#e4e0da` |
  | yellow | `#f8de5a` |
  | green | `#3ccf7f` |
  | salmon | `#ffb39a` |
  | blue | `#a8d8f0` |
  | pink | `#ff8ccf` |

- Dark tokens:

  | Token | Value |
  |---|---|
  | paper | `#16110f` |
  | grid lines | `rgba(245,238,232,.05)` |
  | surface | `#211a18` |
  | ink | `#f5eee8` |
  | ink-2 | `#b8aaa4` |
  | line | `#3a302d` |
  | topic colours | same as light |
  | text on topic colours | always `#2b141a` |

- ink-2 is never used on topic-colour backgrounds.
- Reduced motion: nothing slides, scales or counts, and content appears at once.
- Motion: durations 150–700 ms, ease-out. Nothing loops near text.
- The non-diagnostic notice is visible on every page, with the accessible name "Disclaimer" / "Αποποίηση ευθύνης" (unchanged).
- Hash routing, focus on the new `h1` after a page change, and the skip link are unchanged.
- No invented numbers. The home "product card" shows an *illustration* bar with no score value. The key numbers are 3 diabetes datasets, 7 models, 10,015 skin images and 1 final test.
- Do not copy Teak assets or wording.

## Review Focus

1. **Saved theme vs system setting at load.** A visitor who chose dark on a light-mode system must not see a light flash. The inline script sets `data-theme` before React. Test in Task 2.
2. **Content stuck invisible.** If an entrance animation never fires (reduced motion, no IntersectionObserver, printing, a very tall window), sections must still be visible. Tests in Tasks 3 and 5.
3. **Counting numbers read wrongly.** A screen reader or a Greek locale must get the final, localised value (`10.015`), never a half-counted one. Test in Task 3.
4. **The compact language switch must still pass WCAG 2.5.3.** The visible "ΕΛ"/"EN" must be part of the accessible name. Test in Task 4.
5. **Highlighted words in dark mode.** Text on yellow, green, salmon, blue or pink stays dark ink in both themes, or contrast fails. The dark axe scans cover it (Task 6).

---

### Task 1: Fonts, tokens, grid paper, cursor and focus

**Files:**
- Modify: `package.json`, `package-lock.json` (remove `@fontsource-variable/inter` and `@fontsource-variable/source-serif-4`; add `motion@14.14.0`, `@fontsource-variable/geologica@5.3.0`, `@fontsource-variable/commissioner@5.3.0` and `@fontsource-variable/fira-code@5.3.0`, all `--save-exact`)
- Modify: `src/main.tsx` (font imports)
- Modify: `src/index.css` (tokens, themes, grid, cursor, focus, reduced-motion guard)
- Modify: `index.html` (`theme-color` values `#f6f7f2` / `#16110f`)
- Test: `e2e/app.e2e.ts` (font test, new cursor test)

**Interfaces:**
- Produces:
  - Tailwind utilities `font-display` (Geologica), `font-sans` (Commissioner) and `font-mono` (Fira Code);
  - colour utilities for the new tokens `topic-yellow`, `topic-green`, `topic-salmon`, `topic-blue`, `topic-pink` and `on-topic`;
  - a utility class `.chunky`: Geologica weight 900. Add `font-variation-settings: 'CRSV' 1, 'SHRP' 100` only if the installed package's CSS declares those axes. Check with `grep -l "CRSV" node_modules/@fontsource-variable/geologica/*.css`; if it does, import that file instead of the default.
  - Themes: CSS variables are defined under `:root` (light) and `:root[data-theme='dark']`. The existing token names stay, mapped as follows:

    | Token | Maps to |
    |---|---|
    | canvas | paper |
    | sunken | `#efeee8` light / `#2a2220` dark |
    | muted | ink-2 |
    | accent | `#0b6b3a` light / `#3ccf7f` dark |
    | warn-bg | salmon |
    | warn-line | salmon |
    | warn-ink | on-topic |
    | series-1, danger | keep their current values |

- [ ] **Step 1: Update the e2e font test and add the cursor test (failing).** In `e2e/app.e2e.ts`, `'uses the self-hosted fonts, Greek included'` now expects `'Geologica Variable'`, `'Commissioner Variable'` and `'Fira Code Variable'` in `loaded`. Add the test `'everything clickable shows the hand cursor'`: on each page in `PAGES`, every `a[href], button:not([disabled]), [role=tab], summary, input[type=file], label[for]` must have computed `cursor === 'pointer'`. Collect the offenders' outerHTML (first 80 chars) and expect `[]`.
- [ ] **Step 2: Run** `E2E_PYTHON=/home/alex/Documents/Projects/healthcare-ai-thesis-wp8/backend/.venv/bin/python npx playwright test -g "fonts|hand cursor"`. Expected: both FAIL.
- [ ] **Step 3: Install the packages and swap the font imports** in `src/main.tsx`. Run `npm audit --omit=dev` and expect 0 vulnerabilities.
- [ ] **Step 4: Rewrite `src/index.css`** with the tokens above, `body` using the grid background (two linear gradients, 28 px), and global `cursor: pointer` for the selectors in Step 1. Add a `:focus-visible` outline: 2 px, `--color-ink`, offset 2 px. `color-scheme` is `light` under `:root` and `dark` under `[data-theme='dark']`. Wrap every CSS keyframe animation in `@media (prefers-reduced-motion: no-preference)`.
- [ ] **Step 5: Validate the chart colour** against the new surfaces:
  - `node /tmp/claude-1000/bundled-skills/2.1.334/9427545ea0ca453881a96f32f059d778/dataviz/scripts/validate_palette.js "#257de0" --mode light`;
  - the same for `"#338ced" --mode dark`, giving the dark surface `#211a18` if the script takes a surface flag.

  Expect no FAIL. If one fails, pick the nearest passing step and update `--color-series-1`.
- [ ] **Step 6: Run** `npm run typecheck && npm run lint && npx vitest run`, then the Step 2 command. Expected: all PASS.
- [ ] **Step 7: Commit:** `feat(frontend): new fonts, light/dark tokens, grid paper, cursor and focus`.

### Task 2: Theme preference (system + toggle, remembered, no flash)

**Files:**
- Create: `src/theme/core.ts`, `src/theme/ThemeProvider.tsx`, `src/components/ThemeToggle.tsx`
- Modify: `index.html` (inline pre-paint script in `<head>`), `src/App.tsx` (wrap in `ThemeProvider`), `src/i18n/en.ts`, `src/i18n/el.ts`, `src/test/setup.ts` (`matchMedia` stub; clear `data-theme`)
- Test: `src/theme/theme.test.ts`, `e2e/app.e2e.ts`

**Interfaces:**
- Produces:
  - in `src/theme/core.ts`:
    - `type Theme = 'light' | 'dark'`;
    - `THEME_KEY = 'theme'`;
    - `detectTheme(saved: string | null, prefersDark: boolean): Theme`;
    - `ThemeContext`;
    - `useTheme(): { theme: Theme; setTheme(t: Theme): void; toggle(): void }`.
  - `<ThemeProvider>`: listens to `matchMedia('(prefers-color-scheme: dark)')` changes only while nothing is saved, and writes `document.documentElement.dataset.theme`.
  - `<ThemeToggle/>`: one button with `aria-pressed={theme === 'dark'}` and accessible name `t.theme.dark` ("Dark mode" / "Σκούρο θέμα"). Its sun/moon icon cross-fades and rotates with `m.span` and `AnimatePresence`.
  - i18n: `theme: { dark: string }`.
- Inline script (exact copy, the first `<script>` in `<head>`):
  ```html
  <script>try{var t=localStorage.getItem('theme');document.documentElement.dataset.theme=t==='dark'||t==='light'?t:(matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light')}catch(e){document.documentElement.dataset.theme='light'}</script>
  ```

- [ ] **Step 1: Write failing unit tests** in `src/theme/theme.test.ts`:
  - `detectTheme('dark', false) === 'dark'`;
  - `detectTheme(null, true) === 'dark'`;
  - `detectTheme('weird', false) === 'light'`;
  - rendering `<App/>` and clicking the button named "Dark mode": `document.documentElement.dataset.theme === 'dark'`, `localStorage.getItem('theme') === 'dark'`, the button has `aria-pressed='true'`;
  - after switching to Greek, the button is named "Σκούρο θέμα".
- [ ] **Step 2: Run** `npx vitest run src/theme`. Expected: FAIL (module not found).
- [ ] **Step 3: Implement** core, provider, toggle and the inline script. Add `theme.dark` to both dictionaries. Put the toggle in the header next to the language switch (Task 4 restyles the header).
- [ ] **Step 4: Add the e2e test** `'a saved dark theme applies before the page draws'`: `page.addInitScript(() => localStorage.setItem('theme','dark'))` with `colorScheme: 'light'`. At `domcontentloaded`, `html[data-theme]` is `'dark'`.
- [ ] **Step 5: Change the existing dark axe loops** (`for (const colorScheme of ['light','dark'])`) to also run once with the toggle clicked on a light system, on `/`. Expect `[]` violations.
- [ ] **Step 6: Run** the unit tests, typecheck, lint, and `npx playwright test -g "theme|WCAG"`. Expected: PASS.
- [ ] **Step 7: Commit:** `feat(frontend): light/dark theme with remembered toggle and no flash`.

### Task 3: Motion primitives

**Files:**
- Create: `src/motion/MotionRoot.tsx`, `src/motion/Reveal.tsx`, `src/motion/CountUp.tsx`, `src/motion/Highlight.tsx`
- Modify: `src/App.tsx` (wrap in `MotionRoot`), `src/test/setup.ts` (stub `IntersectionObserver` that immediately reports intersecting)
- Test: `src/motion/motion.test.tsx`

**Interfaces:**
- Produces:
  - `MotionRoot({children})`: `<LazyMotion features={domAnimation} strict><MotionConfig reducedMotion="user">`.
  - `Reveal({children, delay?: number, as?: 'div'|'section'|'li', className?, ...rest})`: fades in and rises 12 px once in view (`whileInView`, `viewport={{ once: true, amount: 0.2 }}`, 0.5 s).
    - Under `useReducedMotion()` it renders the plain element (no `m.`).
    - A 1500 ms safety timer forces the visible state if the element is still hidden, which covers no-IntersectionObserver and print cases.
  - `CountUp({value: number, format: (n: number) => string, className?})`:
    - renders `<span aria-hidden>{animated}</span><span className="sr-only">{format(value)}</span>`;
    - animates 0 → value over 1.2 s with `animate()` when it comes into view;
    - every frame is formatted with `format` and rounded;
    - under reduced motion it shows `format(value)` immediately.
  - `Highlight({children, color: 'yellow'|'green'|'salmon'|'blue'|'pink', className?})`:
    - an inline-block word in `.chunky`, text in `on-topic`;
    - a background block that wipes in (`scaleX` 0→1, origin left, 0.7 s, delay 0.4 s) on mount;
    - static under reduced motion.

- [ ] **Step 1: Write failing tests** in `src/motion/motion.test.tsx`:
  - `CountUp` with `value={10015}` and `format={formatters('el').int}`: the sr-only text is `'10.015'`;
  - with `matchMedia('(prefers-reduced-motion: reduce)')` stubbed to match, the visible text is also `'10.015'` immediately;
  - `Reveal` under reduced motion renders its child without inline `opacity: 0`;
  - `Reveal` without reduced motion: after `vi.advanceTimersByTime(1600)` the child is not `opacity: 0`;
  - `Highlight` renders its text inside an element with class `chunky`.
- [ ] **Step 2: Run** `npx vitest run src/motion`. Expected: FAIL.
- [ ] **Step 3: Implement** the four files. Import only from `motion/react`.
- [ ] **Step 4: Run** `npx vitest run && npm run typecheck && npm run lint`. Expected: PASS.
- [ ] **Step 5: Commit:** `feat(frontend): motion primitives with reduced-motion fallbacks`.

### Task 4: Header, menu indicator, language switch, notice, footer, page transition

**Files:**
- Create: `src/components/Logo.tsx`, `src/components/Notice.tsx`
- Modify:
  - `src/App.tsx` (layout; `Notice` on every page except home, which places it itself; footer holds `StatusPill` and the footer text; the page body in `m.div key={route}` with entry only: `initial {opacity:0,y:8}`, `animate {opacity:1,y:0}`, 0.25 s, no exit);
  - `src/components/MainNav.tsx` (colour square per item, mono font, active indicator `m.span layoutId="nav-active"`);
  - `src/components/LanguageSwitch.tsx`, `src/components/StatusPill.tsx` (restyle only);
  - `src/App.test.tsx`, `e2e/app.e2e.ts` (locators).
- Test: `src/App.test.tsx`, `e2e/app.e2e.ts`

**Interfaces:**
- Consumes: `ThemeToggle` (Task 2), `MotionRoot` (Task 3).
- Produces:
  - `Logo()`: inline SVG, 30 px, `aria-hidden`. A round `ink` face, a yellow "Μ" stroke and two yellow eyes, as in the approved mockup. Next to it is the word "αλικάντζαρος" in `.chunky`; the brand link's accessible name stays "Αλικάντζαρος".
  - `Notice({className?})`: `<aside aria-label={t.disclaimerLabel}>`. A salmon mono tag "⚠ {t.disclaimerLead}" followed by `t.disclaimer` in ink-2.
  - Menu topic colours: home = ink, diabetes = green, dermatology = salmon, analytics = blue, about = yellow.
  - `LanguageSwitch`:
    - visible "ΕΛ" / "EN" in mono, with the full name in an `sr-only` span after it, so the accessible names are "ΕΛ Ελληνικά" and "EN English";
    - `aria-pressed`, the `lang` attribute and the group label stay.
    - Add `langShort: 'EN'` / `'ΕΛ'` to both dictionaries.

- [ ] **Step 1: Update the tests first.**
  - Every `getByRole('button', { name: 'Ελληνικά' })` becomes `{ name: /Ελληνικά/ }`, and the same for English, in `src/App.test.tsx` and `e2e/app.e2e.ts`.
  - Add a unit test: the Greek button's accessible name contains its visible text `'ΕΛ'`.
  - Add a unit test: the menu link for the current page has `aria-current="page"` and contains the indicator element `[data-nav-indicator]`.
- [ ] **Step 2: Run** `npx vitest run src/App.test.tsx`. Expected: the new tests FAIL.
- [ ] **Step 3: Implement** Logo, Notice, the MainNav indicator and colours, the LanguageSwitch, the header/footer layout and the page entry transition. Existing behaviour is kept: skip link, focus on `#page-title` after a route change, title per page.
- [ ] **Step 4: Run** the full unit suite, typecheck and lint, then the whole e2e suite. Expected: PASS, including the axe scans in both themes and both languages, and 360 px with the whole menu visible.
- [ ] **Step 5: Commit:** `feat(frontend): new header, sliding menu indicator, compact language switch, footer`.

### Task 5: Home page

**Files:**
- Create: `src/pages/home/Hero.tsx`, `src/pages/home/ProductCard.tsx`, `src/pages/home/KeyNumbers.tsx`, `src/pages/home/HowItWorks.tsx`, `src/pages/home/TopicCards.tsx`
- Modify:
  - `src/pages/HomePage.tsx` (composition; the module grid stays at the bottom in a tab box titled `t.modules.heading`, with the same loading/offline/static messages);
  - `src/i18n/en.ts`, `src/i18n/el.ts` (add `home`; remove `brandTagline` and `intro` if nothing else uses them);
  - `docs/TRANSLATION_REVIEW.md`
- Test: `src/App.test.tsx`, `e2e/app.e2e.ts`

**Interfaces:**
- Consumes: `Reveal`, `CountUp`, `Highlight` (Task 3); `Notice` (Task 4); `href()` from `lib/router`.
- Produces: the `home` dictionary block. The English and Greek copy is fixed:

  | Key | EN | EL |
  |---|---|---|
  | `headlineBefore` | `Can AI` | `Μπορεί η τεχνητή νοημοσύνη να` |
  | `headlineWord` | `read` | `διαβάσει` |
  | `headlineAfter` | `health data?` | `δεδομένα υγείας;` |
  | `lead` | `A BSc dissertation that tests machine-learning models on public medical data, and shows honestly what they manage and where they stop.` | `Μια πτυχιακή εργασία που δοκιμάζει μοντέλα μηχανικής μάθησης σε δημόσια ιατρικά δεδομένα και δείχνει με ειλικρίνεια τι καταφέρνουν και πού σταματούν.` |
  | `tryModel` | `Try the model` | `Δοκιμάστε το μοντέλο` |
  | `howItWorks` | `How it works` | `Πώς δουλεύει` |
  | `stats.datasets` | `diabetes datasets` | `σύνολα διαβήτη` |
  | `stats.models` | `models` | `μοντέλα` |
  | `stats.images` | `skin images` | `εικόνες δέρματος` |
  | `stats.finalTest` | `final test` | `τελικός έλεγχος` |
  | `card.title` | `Diabetes model · Pima` | `Μοντέλο διαβήτη · Pima` |
  | `card.illustration` | `Illustration. Try it for a real score.` | `Εικονογράφηση. Δοκιμάστε το για πραγματική βαθμολογία.` |
  | `card.scoreLabel` | `model score, not a probability` | `βαθμολογία μοντέλου, όχι πιθανότητα` |
  | `card.notDiagnosis` | `Not a diagnosis` | `Δεν είναι διάγνωση` |
  | `card.research` | `Research prototype` | `Ερευνητικό πρωτότυπο` |
  | `stepsTitle` | `How it works, in three steps` | `Πώς δουλεύει, σε τρία βήματα` |
  | `steps[0]` | `split`: `20% of the data is locked away before any model is seen.` | `χωρίζουμε`: `Το 20% των δεδομένων κλειδώνεται στην άκρη, πριν δούμε οποιοδήποτε μοντέλο.` |
  | `steps[1]` | `compare`: `Seven models, from the simplest to a neural network, are tested on the other 80%.` | `συγκρίνουμε`: `Επτά μοντέλα, από το πιο απλό ως ένα νευρωνικό δίκτυο, δοκιμάζονται στο υπόλοιπο 80%.` |
  | `steps[2]` | `check`: `The locked data are opened once, for the final, honest test.` | `ελέγχουμε`: `Τα κλειδωμένα δεδομένα ανοίγουν μία φορά, για τον τελικό, τίμιο έλεγχο.` |
  | `topicGo.diabetes` | `Try it` | `Δοκιμάστε` |
  | `topicGo.dermatology` | `Upload` | `Ανεβάστε` |
  | `topicGo.analytics` | `See` | `Δείτε` |

  The topic card texts reuse `pages.cards.*`.
- Behaviour:
  - The page `h1` (`id="page-title"`, `tabIndex={-1}`) is the headline, with `Highlight color="yellow"` around the word. Its accessible name is the whole sentence.
  - "Try the model" is `<a href="#/diabetes">`.
  - "How it works" is a button that scrolls to `#how-it-works` (smooth, or instant under reduced motion) and focuses its heading.
  - ProductCard scene, played once on mount:
    1. the field pills (`Glucose 135`, `BMI 28.5`, `Age 35`, `Insulin 110`, `+4`; values from the demo form defaults in `lib/diabetesForm.ts`, formatted with `fmt`) pop in, staggered by 0.15 s;
    2. a bar fills to 60%; it is an illustration, with no number;
    3. the dark "Not a diagnosis" note pops in.

    Reduced motion shows the final state. On hover or focus within the card the scene replays.
  - KeyNumbers: `CountUp` for 3, 7, 10015 and 1 with `fmt.int`.
  - Order: Hero (headline, lead, buttons, ProductCard on the right; stacked under 768 px) → KeyNumbers → `Notice` → HowItWorks tab box (three steps, chunky words on salmon, pink and green, numbered dark squares) → TopicCards (Diabetes green, Dermatology salmon, Analytics blue, with line icons drop/lesion/chart; hover lifts with a slight tilt and the icon rotates) → modules tab box.
  - Each section uses `Reveal`.

- [ ] **Step 1: Write failing tests** in `src/App.test.tsx`:
  - The home `h1` has the accessible name `'Can AI read health data?'`; in Greek, `'Μπορεί η τεχνητή νοημοσύνη να διαβάσει δεδομένα υγείας;'`.
  - The link "Try the model" has `href '#/diabetes'`.
  - Clicking "How it works" focuses the heading `'How it works, in three steps'` (`Element.prototype.scrollIntoView` stubbed).
  - The text `'10,015'` is present; in Greek, `'10.015'`.
  - The Disclaimer is present once.
  - The product card contains `'not a probability'` and no `/\d,\d\d/` score.
  - The modules still render when online: the existing test `'renders modules from the backend when online'` is kept.
  - Update the old `'shows the name and the non-diagnostic disclaimer'` test: the `h1` is now the headline; the brand link is named 'Αλικάντζαρος'.
- [ ] **Step 2: Run** `npx vitest run src/App.test.tsx`. Expected: FAIL.
- [ ] **Step 3: Implement** the five home components, `HomePage` and the dictionary entries. Remove unused keys. Add the new Greek to `docs/TRANSLATION_REVIEW.md` under "Redesign (home)".
- [ ] **Step 4: Add e2e tests:**
  - `'home: Try the model opens the diabetes demo'`;
  - `'home: How it works scrolls to the steps'` (heading in viewport and focused);
  - `'home with reduced motion: everything visible at once'`: `test.use({ reducedMotion: 'reduce' })`. Immediately after load, `getByText('10,015')` is visible, every `section` has computed `opacity: '1'`, and the highlight block's transform is `'none'` or the identity matrix;
  - `'home: numbers count up to their final values'`: scroll the numbers into view, then expect `10,015` within 3 s.
- [ ] **Step 5: Run** the full unit suite, typecheck, lint, build and e2e. Expected: all PASS.
- [ ] **Step 6: Commit:** `feat(frontend): new animated home page`.

### Task 6: Visual check, docs and full verification

**Files:**
- Modify: `frontend/README.md` (Fonts and layout section: new fonts, themes, Motion, reduced motion), `docs/claude/WORK_LOG.md` (entry), `docs/superpowers/specs/2026-12-03-frontend-redesign-design.md` (only if a builder call changed something)

- [ ] **Step 1:** Build, run `vite preview`, and take screenshots of every page at 360 px and 1280 px in light and dark, EN and EL. Look at each one for collisions, overflow, unreadable text on coloured blocks, and the logo.
- [ ] **Step 2:** Fix anything found, then re-run all checks:
  - `npx vitest run`;
  - `npm run typecheck`;
  - `npm run lint`;
  - `npm run build`;
  - `E2E_PYTHON=… npx playwright test`.

  Expected: all PASS, and `npm audit --omit=dev` shows 0 vulnerabilities.
- [ ] **Step 3:** Update the README and WORK_LOG with the exact test counts and the bundle size from the build output. Note the gzip size of the main JS before (99 kB) and after.
- [ ] **Step 4: Commit:** `docs: redesign PR 1 notes`. Do not push; Alice asks for push and PR herself.
