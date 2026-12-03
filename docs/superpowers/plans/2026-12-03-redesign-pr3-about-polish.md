# Redesign PR 3 — About & Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restyle About & method in the redesign's language (same facts), fix the minor issues deferred from PR 1 and PR 2, and do the final motion, spacing and size pass on every page.

**Architecture:**
- The About page reuses the PR 1/2 pieces: coloured `PageHeading`, `TabBox`, `Reveal`.
- The six method steps are grouped under the home page's three words (split → compare → check).
- The datasets table becomes cards below 640 px.
- Polish is local fixes to `DropZone`, `Disclosure`, the pill buttons, `ProductCard` and `Highlight`, plus route-level code splitting in `App.tsx`.

**Tech Stack:** React 19 + TypeScript, Tailwind v4, Motion, Vitest + Testing Library, Playwright + axe.

**Spec:** `docs/superpowers/specs/2026-12-03-frontend-redesign-design.md` (approved; this plan is its "Delivery 3. About & polish").

## Global Constraints

- **Same facts.** The About text, dataset sizes, the method steps, the Pima note, the limits, the reproducibility link and the credits stay word for word. The "How it was built" section was removed at Alice's request (2026-12-03). Only the layout changes.
- Author, supervisor and institution names stay off the public page; that is Alice's decision.
- No new features, data, models or results. No API change.
- Required caveats stay visible. The Pima / Experiment 0 note is not moved into a disclosure.
- English and Greek everywhere. New strings go in `en.ts`/`el.ts` and `docs/TRANSLATION_REVIEW.md` under "Redesign (About & polish)".
- Text on topic colours uses `text-on-topic`. Reduced motion means instant appearance. WCAG 2.2 AA, axe green on every page, EN and EL, light and dark, 1280 and 360 px.
- Do not push. Alice asks for the push and the PR herself.

## Review Focus

1. A phone visitor on About sees each dataset exactly once: cards at < 640 px, table at ≥ 640 px. Screen readers never meet both, because the hidden one is `display: none`.
2. Dragging a file across the drop zone's icon or text keeps the highlight on. Only leaving the zone clears it.
3. A closed disclosure's `aria-controls` points at an element that exists (`hidden`), and opening it still animates.
4. A page opened directly by URL (lazy route) shows its content, and the focus/title behaviour after a page change is unchanged.
5. The method grouping keeps all six steps in their original order and numbering (1–6).

---

### Task 1: About & method page

**Files:**
- Modify: `frontend/src/pages/AboutPage.tsx`, `frontend/src/pages/Pages.tsx` (nothing if About keeps its own heading), `en.ts`/`el.ts`
- Test: `frontend/src/App.test.tsx`, `frontend/e2e/app.e2e.ts`

**Interfaces:**
- Consumes:
  - `PageHeading({ title, lead, color })`;
  - `TabBox({ tab, children })` (`components/TabBox.tsx`);
  - `Reveal`;
  - `TOPIC_ICONS` is not needed here.

**Behaviour:**
- **Header:** `PageHeading color="yellow"` (About's colour in the menu).
- **Sections:** each section is a `Reveal as="section"`, with the same ids and headings.
  - The prose sections (what, other, limits, reproducibility, built, credits) sit in plain columns (`max-w-3xl`).
  - "What it is" and "Limits" are white cards (`rounded-[18px] border bg-surface`).
- **Method:** a `TabBox tab="01 — 06"` with three columns (stacked under 768 px). Each column has a chunky word on a coloured block:
  - `split` (salmon) holds step 1;
  - `compare` (pink) holds steps 2–4;
  - `check` (green) holds steps 5–6.
  - The words reuse `t.home.steps[i][0]`.
  - Each step keeps its own number (1–6) in a dark square, its title and its body.
  - The Pima note stays directly under the box, as today.
  - Step grouping constant: `const GROUPS = [[0], [1, 2, 3], [4, 5]] as const`.
- **Datasets:**
  - ≥ 640 px: the table, wrapped in `hidden sm:block`;
  - < 640 px: a `<ul className="sm:hidden">` of cards, one per dataset. Each card has the name as `h3`, then a `dl` with size, use and source, using the existing `a.dataHead` labels;
  - `a.dataNote` stays below both.

- [ ] **Step 1: Write failing tests** (`App.test.tsx`, `#/about`):
  - the `h1` 'About & method' sits inside `.bg-topic-yellow`;
  - the method list items read, in order, the six step titles from `en.about.method`, each preceded by its number 1–6;
  - the words 'split', 'compare', 'check' are present in the method section;
  - the dataset card list has 5 `listitem`s, and the first contains 'Pima Indians Diabetes' and '768' (adjust the name to `en.about.datasets.pima.name`);
  - the existing About test (limits and data in both languages, no "How it was built" section) stays green.
- [ ] **Step 2: Run** `npx vitest run src/App.test.tsx`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Add e2e** `'about: datasets are cards on phones and a table on wide screens'`:
  - at 360 px, the list of cards is visible and `table` is hidden;
  - at 1280 px, the reverse.
- [ ] **Step 5: Run** `npx vitest run && npm run typecheck && npm run lint && E2E_PYTHON=… npx playwright test`. Expected: PASS.
- [ ] **Step 6: Commit:** `feat(frontend): About & method in the new design`.

### Task 2: Deferred polish fixes

**Files:**
- Modify:
  - `frontend/src/components/DropZone.tsx`, `frontend/src/components/Disclosure.tsx`;
  - `frontend/src/components/DiabetesDemo.tsx`, `frontend/src/components/DermatologyDemo.tsx`, `frontend/src/pages/home/Hero.tsx` (shared pill class);
  - `frontend/src/pages/home/ProductCard.tsx`, `frontend/src/motion/Highlight.tsx`.
- Create: `frontend/src/components/buttons.ts` (exports `primaryPill: string`, the yellow pill class used in all three places)
- Test: `DermatologyDemo.test.tsx`, `Disclosure.test.tsx`, `motion/motion.test.tsx`, `App.test.tsx`

**Behaviour:**
1. **DropZone:** `dragleave` clears the highlight only when `event.relatedTarget` is outside the zone (`!zone.contains(relatedTarget)`).
2. **Disclosure:**
   - the region wrapper (`id`, `role="region"`, `aria-label`) is always in the DOM, with `hidden` while closed;
   - its inner content mounts and animates as today;
   - `aria-controls` therefore always resolves.
3. **Disabled primary pill:**
   - instead of `opacity-50`, it uses `disabled:border-line disabled:bg-sunken disabled:text-muted disabled:shadow-none disabled:cursor-not-allowed`;
   - contrast of muted on sunken: check with axe; axe exempts disabled controls, but aim for ≥ 4.5:1 anyway. Measured values go in the ledger.
4. **ProductCard bar:**
   - the fill is a hatched stripe pattern in the ink colour at low opacity (`repeating-linear-gradient`), instead of the solid green used by the real ScoreBar;
   - the label stays "model score, not a probability";
   - the illustration is then visually distinct from a real result.
5. **Highlight:** the wipe starts the first time the word is in view (`useInView`, `once`), not on mount. Reduced motion is unchanged.

- [ ] **Step 1: Write failing tests:**
  - DropZone: `fireEvent.dragOver(zone)`, then `fireEvent.dragLeave(zone, { relatedTarget: zoneTitle })` keeps `data-dragging`; `fireEvent.dragLeave(zone, { relatedTarget: document.body })` clears it.
  - Disclosure: when closed, `document.getElementById('test-details')` exists and has the `hidden` attribute; when open, it has no `hidden` and contains 'Inside text'.
  - Disabled button: on `#/dermatology` (no file), the 'Check image' button has class `disabled:bg-sunken` and no `disabled:opacity-50`.
  - Highlight: with an `IntersectionObserver` stub that never intersects, the block has `transform` `scaleX(0)` (not yet wiped); with the default stub, it ends at `scaleX(1)`. Assert through `data-highlight-block`'s inline style.
- [ ] **Step 2: Run** the four test files. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the full checks (as Task 1). Expected: PASS.
- [ ] **Step 5: Commit:** `fix(frontend): drop-zone flicker, disclosure target, disabled buttons, card bar, highlight on view`.

### Task 3: Smaller first load — code-split the heavier pages

**Files:**
- Modify: `frontend/src/App.tsx`
- Test: `frontend/e2e/app.e2e.ts`, build output

**Behaviour:**
- `AnalyticsRoute`, `DiabetesPage` and `AboutPage` are loaded with `React.lazy` + `Suspense`. These are the pages that import the committed result/analytics records.
- The fallback is an empty `div` of the page's min height, with no spinner text, so there are no layout jumps.
- The h1 focus after a page change must still happen. If the effect runs before the lazy page mounts, the focus is retried when `#page-title` appears (a `MutationObserver` limited to `main`, disconnected once focused or on the next route).
- Home and Dermatology stay in the main chunk.

- [ ] **Step 1: Write the failing check:**
  - record the current main JS gzip from `npm run build`: 151.0 kB;
  - add e2e `'pages loaded on demand still receive focus after a page change'`: from home, keyboard-activate the menu link 'Analytics'; then the `h1` 'Analytics' is focused, and the title ends with '· Αλικάντζαρος'.

  The e2e test passes today. The real RED is the size target: write it into the ledger as the expected outcome, a main chunk gzip **below 120 kB**, and verify it after Step 3.
- [ ] **Step 2: Implement** lazy routes and the focus retry.
- [ ] **Step 3: Run** `npm run build`. Expected: main JS gzip < 120 kB and separate chunks for the three pages. If the target is missed, record the actual numbers and the largest remaining modules (with `npx vite-bundle-visualizer` or `--mode` stats), and ledger a ruling.
- [ ] **Step 4: Run** the full checks. Expected: PASS.
- [ ] **Step 5: Commit:** `perf(frontend): load the data-heavy pages on demand`.

### Task 4: Final motion and spacing pass, docs, verification

**Files:**
- Modify: any page or component with a visual defect found here; `frontend/README.md`; `docs/claude/WORK_LOG.md`; `docs/TRANSLATION_REVIEW.md`

- [ ] **Step 1:** Screenshot every page (home, diabetes, dermatology, analytics, about, not-found) at 360 and 1280 px, light and dark, EN and EL, after the entrance animations finish. Check:
  - vertical rhythm: section gaps consistent per page (home `gap-14 sm:gap-20`; inner pages `mt-10` between cards);
  - card radius 18 px everywhere;
  - no text on topic colours in muted grey;
  - no horizontal overflow;
  - the Greek headings wrap cleanly.
- [ ] **Step 2:** Fix what is found. Each fix gets a test if it is behavioural; a pure spacing fix needs only a screenshot re-check.
- [ ] **Step 3:** Run `npx vitest run`, `npm run typecheck`, `npm run lint`, `npm run build`, `E2E_PYTHON=… npx playwright test` and `npm audit --omit=dev`. Expected: all PASS, 0 vulnerabilities.
- [ ] **Step 4:** Update the README (About layout, lazy routes) and the WORK_LOG (exact test counts, gzip before and after), and add the TRANSLATION_REVIEW section.
- [ ] **Step 5: Commit:** `docs: redesign PR 3 notes`. Do not push.
