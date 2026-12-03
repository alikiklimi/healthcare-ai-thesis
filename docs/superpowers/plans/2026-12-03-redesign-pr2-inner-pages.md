# Redesign PR 2 — Inner Pages Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restyle the Diabetes, Dermatology and Analytics pages in the PR 1 design language. Each page opens with a coloured header and something to try. Rigour moves one click deeper into "Show details" sections, and the tabs, charts and upload get motion.

**Architecture:** Three new shared pieces:
- `PageHeading` gains a topic colour;
- a `Disclosure` component (button + animated region);
- a `SlidingTabs` indicator.

Each page task then recomposes its existing components, without changing the data, `lib/` or the API. The dermatology upload gets a `DropZone` that feeds the existing `validateImageFile` path.

**Tech Stack:** React 19 + TypeScript, Tailwind v4 tokens from `src/index.css`, Motion (`m.*`, `AnimatePresence`, `layoutId`), Vitest + Testing Library, Playwright + axe.

**Spec:** `docs/superpowers/specs/2026-12-03-frontend-redesign-design.md` (approved; this plan is its "Delivery 2. Inner pages").

## Global Constraints

- No new features, datasets, models or results. No API change. Experiment 0 stays as it is.
- Numbers, intervals and caveats come from the same committed records. Nothing is recomputed.
- Required caveats stay **visible** in short form and never move into a disclosure:
  - "not for medical use";
  - "score, not a probability";
  - the Pima / Experiment 0 caveat;
  - "do not compare datasets";
  - the WHO data citation.
- "Show details" sections start **closed**. The button's name says what is inside. The method and the intervals stay reachable in one click.
- English and Greek everywhere; all text in `en.ts` / `el.ts`; new Greek listed in `docs/TRANSLATION_REVIEW.md` under "Redesign (inner pages)".
- Text on topic colours uses `text-on-topic` only; `text-muted` is never used on a topic colour.
- Motion: 150–700 ms, ease-out. Under reduced motion nothing slides, draws or counts, and content appears at once. Nothing loops except the drop zone's breathing border, and only while a file is dragged over it.
- WCAG 2.2 AA. axe stays green on every page in EN and EL, light and dark, at 1280 px and 360 px.
- Hand cursor on everything clickable (the existing e2e test covers new buttons automatically).
- Do not push. Alice asks for the push and the PR herself.

## Review Focus

1. A file dropped on the drop zone that is not an image, or several files at once: only the first file is used, and it goes through the same validation and error message as the file picker.
2. A drop while the page is the static demo (upload disabled) is ignored: no preview and no request.
3. A diabetes score of exactly 0 or 1, or out of range: the bar stays inside its track (clamped to 0–100%).
4. Switching language while a disclosure is open keeps it open and translates its content.
5. A disclosure's content is not in the page while it is closed, so its button name must say what it holds (for example "Show details: test results table"). Tests check the names.

---

### Task 1: Shared pieces — coloured page header, Disclosure, SlidingTabs

**Files:**
- Modify: `frontend/src/pages/PageHeading.tsx`, `frontend/src/i18n/en.ts`, `frontend/src/i18n/el.ts`
- Create: `frontend/src/components/Disclosure.tsx`, `frontend/src/components/SlidingTabs.tsx`
- Test: `frontend/src/components/Disclosure.test.tsx`, `frontend/src/App.test.tsx`

**Interfaces:**
- Produces:
  - `PageHeading({ title, lead, color }: { title: string; lead?: string; color?: TopicColor })`:
    - with `color`, it renders a rounded (18 px) block in `bg-topic-<color>`, with the `h1` (still `id="page-title"`, `tabIndex={-1}`) and the lead in `text-on-topic`;
    - without `color`, it renders as today (NotFound keeps that).
  - `Disclosure({ label, children, id }: { label: string; children: ReactNode; id: string })`:
    - a `<button aria-expanded aria-controls={id}>` whose accessible name is `${t.details.show}: ${label}` when closed and `${t.details.hide}: ${label}` when open;
    - the content sits in `<div id={id} role="region" aria-label={label}>`, rendered only when open, with an `AnimatePresence` height/opacity animation (instant under reduced motion);
    - the chevron rotates;
    - the state is local and survives a language switch.
  - `SlidingIndicator({ id }: { id: string })`: an absolutely positioned `m.span` with `layoutId={id}` and `data-tab-indicator`, placed inside the selected tab or pressed button. Under reduced motion it is a plain span.
  - Dictionary: `details: { show: 'Show details', hide: 'Hide details' }` / `{ show: 'Περισσότερα', hide: 'Λιγότερα' }`.

- [ ] **Step 1: Write failing tests** in `Disclosure.test.tsx`:
  - it starts closed: the button named `'Show details: Test results'` has `aria-expanded="false"`, and the region is absent;
  - Enter on the focused button opens it: `aria-expanded="true"`, the region `'Test results'` is visible, and the button is renamed `'Hide details: Test results'`;
  - Space closes it again;
  - switching to Greek while it is open keeps it open, and the button reads `'Λιγότερα: …'`.

  In `App.test.tsx`: on `#/diabetes` the `h1` 'Diabetes' sits inside an element with class `bg-topic-green`.
- [ ] **Step 2: Run** `npx vitest run src/components/Disclosure.test.tsx src/App.test.tsx`. Expected: FAIL (module missing or class absent).
- [ ] **Step 3: Implement** `Disclosure`, `SlidingTabs.tsx` (`SlidingIndicator`), the `PageHeading` colour and the dictionary keys. Pass the colours in `pages/Pages.tsx`: Diabetes `green`, Dermatology `salmon`, Analytics `blue`.
- [ ] **Step 4: Run** `npx vitest run && npm run typecheck && npm run lint`. Expected: PASS.
- [ ] **Step 5: Commit:** `feat(frontend): coloured page headers, Disclosure and sliding tab indicator`.

### Task 2: Diabetes page

**Files:**
- Modify: `frontend/src/components/DiabetesDemo.tsx`, `frontend/src/components/DiabetesResults.tsx`, `en.ts`/`el.ts`
- Create: `frontend/src/components/ScoreBar.tsx`
- Test: `frontend/src/components/DiabetesDemo.test.tsx`, `frontend/src/components/DiabetesResults.test.tsx`, `frontend/e2e/app.e2e.ts`

**Interfaces:**
- Consumes: `Disclosure`, `SlidingIndicator` (Task 1).
- Produces: `ScoreBar({ score, label }: { score: number; label: string })`:
  - a track with a green fill whose width is `clamp(score, 0, 1) × 100%`;
  - the fill grows from 0 with `scaleX` (0.7 s), or is static under reduced motion;
  - it shows `fmt.num(score, 2)` large (chunky) and `label` under it;
  - it has `role="meter"` with `aria-valuemin=0`, `aria-valuemax=1`, `aria-valuenow={clamped}` and `aria-valuetext`.

**Behaviour:**
- **Demo card:**
  - the same form and validation, restyled: pill submit button in the yellow PR 1 style; inputs with rounded 12 px borders;
  - `d.caveat` (Pima / Experiment 0) stays visible under the title;
  - the result shows the predicted class, then the `ScoreBar` with the label `d.scoreNote`, then the model and the server disclaimer, as today;
  - everything else stays the same.
- **Results, visible part:**
  - the title and the "do not compare" intro (`t.results.intro`);
  - the dataset tabs, with a `SlidingIndicator id="results-tab"`;
  - per dataset: `tx(d.role)`, the caveat box if any, and one **summary line**:
    - new key `results.summary(model: string, prAuc: string, noSkill: string)`;
    - EN: `` `Selected model: ${model} · PR-AUC ${prAuc} (no-skill ${noSkill})` ``;
    - EL: `` `Επιλεγμένο μοντέλο: ${model} · PR-AUC ${prAuc} (χωρίς ικανότητα ${noSkill})` ``;
    - the values are `fmt.interval(selected.pr_auc)` and `fmt.num(d.dummy_pr_auc)`.
- **Results, inside `Disclosure` (label `t.results.detailsLabel`):**
  - the held-out sentence, the model table, the diff note, the decision-rules table, the features list, the coding note, and the model card / D5 record;
  - `detailsLabel`: EN 'Test results, decision rules and explanations' / EL 'Αποτελέσματα ελέγχου, κανόνες απόφασης και επεξηγήσεις'.
- The panel content cross-fades on tab change (`m.div key={d.id}` opacity 0→1, 0.2 s).

- [ ] **Step 1: Write failing tests:**
  - `ScoreBar` (in `DiabetesDemo.test.tsx`):
    - a score of 0.73 gives a meter with `aria-valuenow="0.73"` and the text '0.73';
    - a score of 1.4 is clamped: `aria-valuenow="1"` and the fill style width is '100%';
    - a score of -0.2 gives '0%'.
  - After a mocked prediction, the meter is present, and 'not a probability' is visible next to it.
  - `DiabetesResults.test.tsx`:
    - the summary line for CDC contains 'Selected model: Gradient boosting' and '0.433 [0.421, 0.445]';
    - no table is present until 'Show details: Test results, decision rules and explanations' is clicked, and then both tables are present;
    - the Pima caveat is visible without opening anything;
    - the existing arrow-key tab test still passes.
  - Update existing tests that read tables so they open the disclosure first. They keep the same assertions.
- [ ] **Step 2: Run** `npx vitest run src/components/Diabetes*`. Expected: FAIL.
- [ ] **Step 3: Implement** `ScoreBar`, the demo restyle, the results split and the new keys.
- [ ] **Step 4: Update e2e:**
  - in 'scores the default example through the real API', the meter is visible and has an `aria-valuenow` between 0 and 1;
  - 'wide tables scroll inside their own box…' opens the disclosure first;
  - the Greek test opens 'Περισσότερα: Αποτελέσματα…' before reading tables;
  - new: `'diabetes: details open with the keyboard'` (focus the button, press Enter, the table is visible; press Enter again, it is hidden).
- [ ] **Step 5: Run** `npx vitest run && npm run typecheck && npm run lint && E2E_PYTHON=… npx playwright test`. Expected: PASS.
- [ ] **Step 6: Commit:** `feat(frontend): diabetes page with score bar and details on demand`.

### Task 3: Dermatology page — drag-and-drop upload

**Files:**
- Create: `frontend/src/components/DropZone.tsx`
- Modify: `frontend/src/components/DermatologyDemo.tsx`, `frontend/src/index.css` (keyframes `breathe`), `en.ts`/`el.ts`
- Test: `frontend/src/components/DermatologyDemo.test.tsx`, `frontend/e2e/app.e2e.ts`

**Interfaces:**
- Consumes: `Disclosure` (Task 1).
- Produces: `DropZone({ onFile, disabled, invalid, describedBy, accept }: { onFile: (file: File | null) => void; disabled: boolean; invalid: boolean; describedBy?: string; accept: string })`. It is a `<label>` styled as a large dashed box (min-height 14 rem, 18 px radius) containing:
  - the line-icon (lesion, the same drawing as on the home page; move it to `components/icons.tsx`);
  - the title `d.dropTitle` and the hint `d.dropHint`;
  - a visually hidden `<input type="file">` (`sr-only`; the label's `focus-within` ring shows its focus).

  It handles `dragenter`/`dragover` (with `preventDefault`) by setting `data-dragging`, `dragleave`/`drop` by clearing it, and `drop` by calling `onFile(files[0] ?? null)`. While dragging:
  - the border is the ink colour on a `bg-topic-salmon/30` wash;
  - `motion-safe:animate-[breathe_1.6s_ease-in-out_infinite]` runs.

  When `disabled`, drops are ignored and the box is dimmed.
- New keys:
  - `dropTitle`: EN 'Drop an image here, or choose a file' / EL 'Αφήστε μια εικόνα εδώ ή επιλέξτε αρχείο';
  - `dropHint`: EN 'PNG or JPEG. It is checked, then forgotten.' / EL 'PNG ή JPEG. Ελέγχεται και μετά ξεχνιέται.';
  - `detailsLabel`: EN 'What this page checks' / EL 'Τι ελέγχει αυτή η σελίδα'.

**Behaviour:**
- `chooseFile` is refactored to `useFile(file: File | null)`. The input's `onChange` and the drop both call it, so the validation, preview and errors are identical.
- Visible: the coloured header, the privacy sentence (short, strong part kept), the drop zone, the preview, the pill "Check image" button, the result.
- Inside `Disclosure` (label `d.detailsLabel`): `d.intro` and the model line of the result. The result's own disclaimer stays visible.

- [ ] **Step 1: Write failing tests** in `DermatologyDemo.test.tsx`:
  - dropping a valid PNG (`fireEvent.drop(zone, { dataTransfer: { files: [png] } })`) shows the preview image `d.preview` and enables 'Check image';
  - dropping `[txt, png]` uses only the first file and shows the same type error as the file picker;
  - `dragOver` sets `data-dragging` on the zone, and `dragLeave` clears it;
  - in static-demo mode, a drop shows no preview, and `fetch` is never called;
  - the hidden input is still reachable as the label 'Drop an image here, or choose a file', and `userEvent.upload` works through it.
- [ ] **Step 2: Run** `npx vitest run src/components/DermatologyDemo.test.tsx`. Expected: FAIL.
- [ ] **Step 3: Implement** `DropZone`, `icons.tsx` (with `TopicCards` importing from it), the `breathe` keyframes (border-color/box-shadow only, no layout shift) and the demo changes.
- [ ] **Step 4: Update and add e2e:**
  - the existing upload tests use `setInputFiles` on the label 'Drop an image here, or choose a file';
  - new: `'dermatology: a dropped image is checked like a chosen one'`: build a `DataTransfer` in the page with `syntheticPng`, dispatch `dragenter`/`drop` on the zone, then expect the preview and a successful check.
- [ ] **Step 5: Run** the full checks (same command as Task 2). Expected: PASS.
- [ ] **Step 6: Commit:** `feat(frontend): drag-and-drop image upload`.

### Task 4: Analytics page — charts first, animated

**Files:**
- Modify: `frontend/src/components/AnalyticsPage.tsx`, `frontend/src/components/charts/WeeklyLineChart.tsx`, `frontend/src/components/charts/ShareDotChart.tsx`, `en.ts`/`el.ts`
- Test: `frontend/src/components/AnalyticsPage.test.tsx`, `frontend/e2e/app.e2e.ts`

**Interfaces:**
- Consumes: `Disclosure`, `SlidingIndicator` (Task 1).

**Behaviour:**
- **COVID:**
  - visible: title, intro, the weekly charts (first, as now) and the citation (`a.dataSource`, required);
  - in `Disclosure` (`a.covidDetailsLabel`: EN 'Totals and forecast checks' / EL 'Σύνολα και έλεγχοι πρόβλεψης'): the totals table, and the forecast title, intro, country choice and table.
- **Age/BMI:**
  - visible: title, intro, the dataset choice, the rows sentence, both dot charts;
  - the existing `<details>` table becomes a `Disclosure` (label `a.showTable`, unchanged text).
- `Choice` gets a `SlidingIndicator id={label}` inside the pressed button.
- **Chart motion**, the first time the chart is in view (`useInView`, `once`):
  - `WeeklyLineChart`: the line draws in (`m.path` with `pathLength` 0→1, 0.9 s), the area fades in (0.4 s, delay 0.5 s), and the peak dot pops in (delay 0.9 s);
  - `ShareDotChart`: the dots grow from r 0 (staggered 0.06 s per band), and the interval lines grow from the dot outwards (`scaleX`);
  - under reduced motion they draw as today;
  - tooltips and keyboard behaviour are unchanged.
- Colours stay `--color-series-1` (validated in PR 1: #257de0 light, #338ced dark). Re-run `validate_palette.js` against the new surfaces in Task 5 and record the output.

- [ ] **Step 1: Write failing tests** in `AnalyticsPage.test.tsx`:
  - before opening, there is no 'Totals' table; after clicking 'Show details: Totals and forecast checks', the totals and forecast tables are present;
  - the WHO citation text is visible without opening anything;
  - the band table is reachable through 'Show details: Show table' (adjust to the actual `a.showTable` text);
  - the chart figures render with `[data-chart-drawn]` set immediately under reduced motion (matchMedia stub returns reduce for this test).
- [ ] **Step 2: Run** `npx vitest run src/components/AnalyticsPage.test.tsx`. Expected: FAIL.
- [ ] **Step 3: Implement.** `data-chart-drawn` is set on the `figure` once the entrance has finished, or at once under reduced motion. The e2e reduced-motion test uses it.
- [ ] **Step 4: Update e2e:**
  - 'weekly charts can be read with the keyboard' still passes, with no change expected;
  - the Greek scan unchanged;
  - new: `'analytics with reduced motion: charts are fully drawn at once'` (every `figure` has `data-chart-drawn`, and the line `path` has no `stroke-dasharray` other than none or the full length).
- [ ] **Step 5: Run** the full checks. Expected: PASS.
- [ ] **Step 6: Commit:** `feat(frontend): analytics charts first, drawn in on view`.

### Task 5: Visual check, docs and full verification

**Files:**
- Modify: `frontend/README.md`, `docs/claude/WORK_LOG.md`, `docs/TRANSLATION_REVIEW.md` ("Redesign (inner pages)")

- [ ] **Step 1:**
  - Build, run `vite preview` and screenshot Diabetes, Dermatology and Analytics at 360 and 1280 px, light and dark, EN and EL, with the details closed and open.
  - Look for collisions, overflow, muted text on colour, and the drop zone at 360 px.
- [ ] **Step 2:** Re-run `node <dataviz>/scripts/validate_palette.js "#257de0" --mode light` and `"#338ced" --mode dark` with the surfaces `#ffffff` and `#211a18`. Expected: PASS. Record the output in the WORK_LOG.
- [ ] **Step 3:** Fix anything found, then run `npx vitest run`, `npm run typecheck`, `npm run lint`, `npm run build`, `E2E_PYTHON=… npx playwright test` and `npm audit --omit=dev`. Expected: all PASS, 0 vulnerabilities.
- [ ] **Step 4:** Update the README (Disclosure, DropZone, chart motion) and the WORK_LOG, with exact test counts and the gzip size.
- [ ] **Step 5: Commit:** `docs: redesign PR 2 notes`. Do not push.
