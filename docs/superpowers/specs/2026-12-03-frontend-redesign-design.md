# Frontend redesign — design

Date: 2026-12-03. Status: **approved by Alice on 2026-12-03** (with light and dark mode). Follows frontend milestones 1–4 (PRs #39–#42).

## Intent

Alice finds the site too plain: mostly text, nothing moves, small things feel unfinished (no hand cursor on buttons), and it looks "AI-made". Above all, **a first-time visitor must understand quickly what the site is**, instead of leaving more confused.

The audience is mainly **the examiners**, then **friends Alice sends the link to**. Within about ten seconds a visitor should know three things:

1. This is a student research project that tests AI models on public health data.
2. I can try it here: diabetes, skin images, COVID charts.
3. It does not diagnose anyone.

## Goals

- A distinctive look based on the site Alice chose as reference ([Teak](https://teak.io/), via godly.design), adapted to this project's content and to Greek.
- **Animation is important (Alice).** Motion should make the site feel alive and help explain it, not decorate it.
- Less text on first sight. Every page opens with a short plain sentence and something to try. Details are one click deeper.
- Polished interaction details: hand cursor, hover and press states, focus states, smooth page changes.

## Non-goals

- No new features, datasets, models or results. No API change. Experiment 0 stays as it is.
- No change to what the results say. Numbers, intervals and caveats come from the same committed records.
- No About content rewrite beyond restyling and shortening for readability.

## Anti-goals (failure even if it works)

- Looks like a template or "AI-made": generic gradients, emoji icons, the default teal, Inter.
- Copies Teak: no Teak logo, wording, illustrations or exact layout. We take its *language* (grid paper, dark plum ink, highlighter words, monospace labels, colour-coded sections, tabbed boxes), not the site.
- Motion that gets in the way: slows reading, loops forever near text, ignores "reduce motion", or hides content until an animation finishes.
- Simplification that drops a required caveat: "not for medical use", "score, not a probability", the Pima / Experiment 0 caveat, "do not compare datasets".
- Examiners can no longer find the rigour. The method and the intervals must stay reachable in one click.

## Constraints

- English and Greek everywhere. All text lives in `en.ts` / `el.ts`. Greek drafts are listed in `docs/TRANSLATION_REVIEW.md`.
- Fonts are self-hosted (no third-party requests; the existing e2e test stays). OFL licences. Full Greek coverage.
- Static GitHub Pages with hash URLs. Router unchanged.
- WCAG 2.2 AA. The axe scan on every page, in EN and EL, at 360 px, stays green.
  - Text on coloured blocks uses the main ink only. Measured contrast of ink `#2b141a` on the topic colours is 8.1–12.8:1. The lighter grey `#6b5a5d` fails there (3.1–4.8:1), so it is used only on the page background and white (6.0–6.5:1).
- Respect `prefers-reduced-motion`. With it on, nothing slides or counts. Content appears at once, and colour or opacity changes are kept short.
- The non-diagnostic notice is visible on every page.
- Chart colours are re-validated against the new background with the dataviz validator.

## Approaches considered

1. **Restyle everything in stages, CSS-only motion.** Smallest and fastest. Animations limited to what CSS does easily.
2. **The same, plus the Motion animation library.** Scroll-triggered entrances, numbers counting up, a sliding menu indicator, smooth page transitions, staged "product card" scenes. Costs a dependency and more care.
3. **Home page only first.** Quick, but home and inner pages would look like two different sites, and the inner pages are where visitors get lost.

**Alice chose 2**, because animations are really important to her.

## Decided by Alice

- Layout direction **B "Live showcase"**:
  - a headline;
  - two clear buttons ("Try the model", "How it works");
  - a small animated preview of what's inside;
  - key numbers.
- Identity **A "Bright, close to Teak"**: warm off-white grid paper, dark plum ink, yellow highlighter, colour-coded topics. Not the calmer sage palette.
- Earlier: the current fonts (Inter, Source Serif 4) are out, and the look must be unique, not AI-looking.
- Animation library: Motion (approach 2).
- **Both light and dark mode.**

## Design

### Visual system

| Token | Value | Use |
|---|---|---|
| paper | `#f6f7f2` with a 28 px grid of `rgba(43,20,26,.045)` lines | page background |
| surface | `#ffffff` | cards, boxes, menu |
| ink | `#2b141a` | main text, dark buttons |
| ink-2 | `#6b5a5d` | secondary text, on paper and white only |
| line | `#e4e0da` | borders |
| yellow | `#f8de5a` | primary button, headline highlight, "Method" topic |
| green | `#3ccf7f` | Diabetes topic |
| salmon | `#ffb39a` | Skin (dermatology) topic, the non-diagnostic notice |
| blue | `#a8d8f0` | COVID-19 / Analytics topic |
| pink | `#ff8ccf` | secondary accent (e.g. step 2) |

**Fonts** (`@fontsource-variable`, OFL):

| Font | Use |
|---|---|
| Geologica | headings. The chunky "highlighter" words use weight 900, plus its playful axes `CRSV` / `SHRP` if the package serves them. |
| Commissioner | body text |
| Fira Code | small labels, menu, numbers in labels |

**Shapes:**
- pill buttons;
- 18 px radius on cards;
- thin-bordered "tab boxes": a small monospace tab label sitting on top of a bordered box;
- square colour markers in the menu.

**Logo:** a small mark of my own (a round dark face with a yellow "Μ" and two eyes), a nod to the folklore Αλικάντζαρος. Alice reviews it.

**Icons:** simple hand-drawn line icons, one per topic: drop, lesion, chart line. No emoji.

**Colour coding:** each topic keeps its colour everywhere: the menu square, page header block, cards and charts where sensible. A visitor learns the map once.

### Motion catalogue

Motion is used through `LazyMotion` + `m` to keep the bundle small. `MotionConfig reducedMotion="user"` sits at the root.

| Where | What |
|---|---|
| Headline | the highlighted word's yellow block wipes in from the left after the page loads (about 0.7 s) |
| Home "product card" | a short scene, played once: the diabetes values pop in one by one → the score bar fills → a "Not a diagnosis" note appears. "Replay" on hover or focus |
| Key numbers | count up from 0 the first time they scroll into view |
| Sections and cards | fade and rise (about 12 px) as they enter the viewport, staggered a little. Never re-animate on scroll back |
| Menu | the active-page indicator slides between items (shared layout animation) |
| Dataset and country tabs | the selected underline slides; panel content cross-fades |
| Page changes | a quick cross-fade with a slight rise. Focus still moves to the new `h1` |
| Charts | lines draw in and bars grow the first time they are visible |
| Hover / press | buttons lift and the arrow nudges; cards lift and tilt slightly; menu squares rotate; press pushes down. Hand cursor on everything clickable |
| Upload area | drag-over highlight and a gentle "breathing" border while a file is held over it |

Rules:
- Durations of 150–700 ms, ease-out.
- Nothing loops near text, apart from the "breathing" upload border, which only runs while dragging.
- Reduced motion turns every entrance into an instant appearance.

### Pages

- **Home:** menu → hero (headline with highlighted word, one-sentence lead, "Try the model" + "How it works", animated product card) → key numbers → notice strip → "How it works in three steps" tab box (**split → compare → check**, one sentence each) → three topic cards → short footer.
- **Diabetes, Dermatology, Analytics:** a coloured header block with the page name and one sentence, then the thing to try first.
  - **Diabetes:** form in a friendlier card; the score shown as an animated bar with "score, not a probability".
  - **Dermatology:** a large drag-and-drop area.
  - **Analytics:** charts first.

  Everything else (results tables, intervals, method notes, dataset caveats) moves into **"Show details"** disclosures (`<details>`-like, animated open/close), except the required caveats, which stay visible in short form.
- **About & method:** restyled to the same language (the steps become the split → compare → check boxes; datasets as cards on phones). Same facts.

### Light and dark mode

**Alice: both.** Light is the reference design. Dark is its own palette, not an automatic inversion.

| Token | Light | Dark |
|---|---|---|
| paper | `#f6f7f2` | `#16110f` (warm near-black), grid lines `rgba(245,238,232,.05)` |
| surface | `#ffffff` | `#211a18` |
| ink | `#2b141a` | `#f5eee8` |
| ink-2 | `#6b5a5d` | `#b8aaa4` |
| line | `#e4e0da` | `#3a302d` |
| topic colours | as above | the same colours |
| text on topic colours | `#2b141a` | `#2b141a` (always dark: a fixed "on-highlight" token) |

Measured contrast:
- dark ink on dark paper and surface: 14.9–16.3:1;
- ink-2: 7.6–8.3:1;
- dark text on the topic colours: 8.1–12.8:1;
- the topic colours against dark paper: 8.8–13.9:1.

The mode follows the system setting. My call: a small sun/moon toggle in the header overrides it, remembered like the language, with an animated icon swap. Charts get validated dark-mode colours. The axe scans run in both modes.

### Delivery (one PR each, in order)

1. **Foundation + home.**
   - fonts, tokens, grid background, global cursor and focus styles;
   - Motion setup with reduced-motion support;
   - light and dark palettes, with the theme toggle;
   - header, menu with sliding indicator, footer, page transitions;
   - the new home page with the product-card scene and counting numbers.
2. **Inner pages.**
   - Diabetes, Dermatology and Analytics restyled, with less text up front and "Show details" disclosures;
   - tab and chart animations; drag-and-drop upload;
   - chart palette re-validated.
3. **About & polish.**
   - About & method restyled;
   - final motion and spacing pass on all pages at 360 px and 1280 px;
   - TRANSLATION_REVIEW updated.

### Testing

- All existing unit and e2e tests stay green. Locators are adjusted where text moves into disclosures, without weakening what is checked.
- New e2e tests:
  - with `reducedMotion: 'reduce'`, content is visible immediately and nothing is transformed;
  - every clickable element has `cursor: pointer`;
  - disclosures open with the keyboard;
  - still no third-party requests.
- axe on every page, EN and EL, light and dark, 1280 px and 360 px.
- Screenshots of every page checked at both widths after each PR.

### Small calls I made (check while reading)

- "Try the model" opens `#/diabetes` and focuses the demo. "How it works" scrolls to the three-step box on the home page.
- "Show details" sections start **closed**. The page heading and the one-line summary always say what is inside.
- The language switch becomes a compact monospace `ΕΛ / EN` toggle in the header. It still has full language names for screen readers.
- The backend status pill moves to the footer. It is useful to the developer, not to a visitor.

## Left to the builder

Exact spacing, easing curves and stagger timings; the final drawings of the icons and logo; component structure; which secondary texts go into disclosures, as long as the rules above hold; whether Geologica's `CRSV` / `SHRP` axes are available from the package, otherwise plain weight 900.
