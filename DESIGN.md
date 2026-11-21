# BatIQ design rules

Rules learned from the project owner's feedback. Read before building or changing UI. Tokens and
utilities named here live in `apps/web/src/app/globals.css`. `make design-check` catches the parts a
script can (pill shapes, mono eyebrows); it runs in `make test` and `make lint` and fails them on any
violation.

## Surfaces

- **BatIQ is a lab notebook crossed with a sports magazine, not a broadcast desk: it must never look like BowlIQ.**
  The identity is the coil itself, hips and shoulders seen from above with the wedge between them
  (`CoilDial`, `CoilMark`, the angle glyph on measured X-factor tiles). Never bring back BowlIQ's
  signatures: the WebGL particle-shape journey, broadcast lower-thirds and score-bugs, mown-pitch
  stripes, the pitch-strip motif, the cricket-ball logo, or a full-width tab bar with a raised centre button.
  Why: the owner found the first BatIQ "exactly like Bowl IQ which is boring".
  <!-- 2026-11-21: "this is exactly like bowl iq which is boring - change it up a fair bit, still make it nice and modern but new touch, ui changes" -->

- **Never ship template-default UI: no pill-shaped buttons, chips, tabs, filters or inputs, and no grids of icon-in-a-card features.**
  Corners are print-square: the theme maps every `rounded-*` step to 0, and explicit radii are
  `rounded-none`. `rounded-full` is only for dots, progress tracks, switch thumbs and the round play
  button. The drawn phone frame in "Inside BatIQ" keeps its hardware corners because it depicts a
  real object. Panels are `border border-line bg-elev` with no drop shadow; sections open with a
  ruled line (`.rule-top`) like a journal page. Only floating things (the phone dock, the hero's inset
  dial) cast `shadow-float`. Feature lists are ruled text rows, never icon cards.
  Why: soft, curved corners and shadowed cards read as generic and AI-generated.
  <!-- 2026-11-17: "The website is looks a bit too AI generated" -->
  <!-- 2026-11-17: "still has some AI generated looks - things like the font, colours, the size and curved buttons etc." -->
  <!-- 2026-11-21: "this is exactly like bowl iq which is boring - change it up a fair bit, still make it nice and modern but new touch, ui changes" -->

## Color

- **"Paper" by day and "ink" by night: warm newsprint (`bg` #f2eee4) with near-white panels, and blue-black (`bg` #0b0d14) with lifted panels. Two colours carry meaning, and they are the coil: ultramarine (`accent`, `shoulders`) for the main action, links, what the system measured and the shoulders line; vermilion (`coil`, `hips`) for the hips line, the X-factor wedge, the decisive moment (impact) and rejected clips.**
  Never use either for decoration. `danger` (not `coil`) marks errors and destructive actions;
  `info` is teal and `note` amber. Never use lime, neon green or BowlIQ's pitch green anywhere,
  including video overlays. Header and dock use the `glass` token with a backdrop blur. Colour tokens
  are defined once per theme in `globals.css`; components never hard-code hex values except on
  video and the drawn phone. Chart series (`series-1` ultramarine, `series-2` vermilion) are checked
  with the dataviz palette validator in both themes.
  Why: one meaning per colour keeps the reading clear, and the coil's two colours make the product
  recognisable at a glance.
  <!-- 2026-11-21: "this is exactly like bowl iq which is boring - change it up a fair bit, still make it nice and modern but new touch, ui changes" -->

- **Video overlays use lab colours only: chalk-white lines for the skeleton, ice-blue `--trace` (#a9b8ff) for joints, paths and markers, and `--coil-bright` (#ff7a45) for the hips line and the impact ring.**
  The shoulders line on footage is periwinkle (#8b9bff). Left/right skeleton tints on the results
  stage stay blue and amber because the legend explains them.
  Why: overlays sit on uncontrolled footage, and vermilion and ice blue both read on grass, nets and sports halls.
  <!-- 2026-11-21: "this is exactly like bowl iq which is boring - change it up a fair bit, still make it nice and modern but new touch, ui changes" -->

## Layout

- **Design for a 390 px phone first; desktop is the wider layout of the same app, and the app is headed for iOS.**
  Phones get a floating dock inset from the screen edges (Home, Clips, History, Settings, then
  Analyse as its own ultramarine block on the right); desktop gets a masthead (section links left,
  the wordmark centred, tools and an "Analyse a shot" button right). Dialogs open as bottom sheets under 640 px. Fixed bars
  pad by `env(safe-area-inset-*)`; full-height layouts use `dvh`/`svh`, never `vh`. Inputs are 16 px
  on coarse pointers; tappable targets are at least 44 px; controls are not text-selectable; hover
  styles only through Tailwind `hover:`. Featured video runs full-bleed on phones. Tables and rows of
  chips must fit 390 px without page-level horizontal scroll (scroll inside the row instead).
  Why: the owner wants the product to be a phone app first and a website second.
  <!-- 2026-11-17: "this is meant to be a mobile app primarily and a desktop app/webiste. I want to shift to mobile oriented too. Ultimately into an ios/mobile app" -->

- **BatIQ measures the X-factor and at most three other readings. Today there are two, both following the X-factor through the swing: its peak in the downswing and how much is released by impact.**
  The X-factor at the top of the backlift is the headline. Nothing outside that set (swing timing,
  hand speed, the front arm, the base, the head) is computed, shown, charted, drawn on the replay
  or coached on.
  Why: the owner found the app too confusing with nine measurements and said the X-factor is the
  only thing it is for.
  <!-- 2026-11-21: "I think you need to simplify it a bit, its a bit too confusing rn. Remove a lot of the excessive stats, we just need the x factor, and at most 1-3 more." -->

- **A result opens on a Summary; everything else sits behind a clearly visible "Advanced stats" tab.**
  Summary holds the X-factor panel (the reading as one large number beside the coil dial drawn at
  that angle, a plain sentence of what it means, the research context, then its peak and how much is
  released by impact as two rows), the replay, and the coach's summary and cues, then a button into
  Advanced stats. On a phone the X-factor panel comes before the replay; on a wide screen it sits
  beside it. When the X-factor can't be read, the panel says "Not measured in this clip" with the
  reason and a "Next time:" fix in the same place. Advanced stats holds the cards with confidence
  and method, key-moment markers, the X-factor and hips-and-shoulders charts, drills and the capture
  check. The tabs are a full-width segmented control pinned under the header, the active tab
  inverted; switching is instant (no animation) and starts the new tab from its top. Tapping a
  value on Summary opens its card in Advanced stats, and a link to a section or a card
  (`#measurements`, `#metric-…`) opens Advanced stats. New detail goes in Advanced stats, not
  Summary.
  Why: the owner found the analysis too complicated at first sight and wants a quick summary with
  the detail one tap away, and the X-factor is the one thing the summary is for.
  <!-- 2026-11-17: "for a given video, display the main statisitcs/figures that can be calculated with that - add a tab with advanced stats (make this clearly visble). This way someone can get a quick summary and then can get the detailed info if he wants it." -->
  <!-- 2026-11-21: "we just need the x factor, and at most 1-3 more." -->

- **A library clip opens the normal results page (`/clips/<id>`: the same Summary / Advanced stats view as an upload, read-only), never a dialog or a cut-down detail view.**
  Read-only means no delete, marker editing or coaching regeneration; the date line becomes the
  clip's setting, credit and licence.
  Why: the owner found the clip dialog messy and wants one familiar way to read a shot.
  <!-- 2026-11-17: "when you click on a player - this screen is very messy. I dont like how it looks - it should open the normal stats shower." -->

## Typography

- **Newsreader (`--font-newsreader`, the display serif) for headlines, card titles and the one number a tile exists to show; IBM Plex Sans (`--font-plex-sans`) for UI and body; IBM Plex Mono (`--font-plex-mono`) only for timecodes, frame counts, measured values in tables and error codes.**
  The hero uses `.h-hero` (weight 400, with an italic phrase allowed), page titles `.h-page`, section
  titles `.h-section`, small labels `.label-caps`; big numbers use `.font-display` with lining
  figures. Headlines are sentence case, never uppercase display type and never condensed. Never put a
  monospace, widely tracked uppercase label (`font-mono … uppercase tracking-[0.1…em]`) above
  headings, and never write a headline as two tones (a grey second line); italic for one phrase is
  fine. Body copy is 15px; UI text 13–14px; nothing larger than `.h-hero`.
  Why: the earlier condensed uppercase display font, mono eyebrows, two-tone headlines and oversized
  type were a big part of the "AI generated" look; a serif display separates BatIQ from BowlIQ's grotesk.
  <!-- 2026-11-17: "still has some AI generated looks - things like the font, colours, the size and curved buttons etc." -->
  <!-- 2026-11-21: "this is exactly like bowl iq which is boring - change it up a fair bit, still make it nice and modern but new touch, ui changes" -->

## Motion

- **Every page has purposeful motion: entrance reveals that run once, press feedback on everything pressable, and live video or overlays wherever they explain the product.**
  Reveals use `Reveal` / `[data-reveal]` (600–900 ms, `--ease-out`). Pressables get `.press`
  (scale 0.97, 160 ms). Hover effects use Tailwind `hover:` (gated to hover-capable devices). Never
  animate repeated actions (tab or filter switches, layer toggles, keyboard frame-stepping). Under
  `prefers-reduced-motion` nothing moves: no autoplay, no reveals, no pinning, no scroll-linked motion.
  Why: static pages felt lifeless; motion that has a job makes the app feel alive without slowing
  down the things people do often.
  <!-- 2026-11-17: "add movement and life to the app" -->

- **The home page is a scroll story about the coil, and scroll does real work: the hero copy lifts away as it leaves, "The coil, in three positions" pins the coil diagram while three statements light up word by word and the dial turns between stance, the top of the backlift and impact, and the closing protractor turns as its band crosses the screen.**
  Scroll-linked motion only touches `transform`, `opacity`, `clip-path` and the diagram's own
  geometry. At most one pinned section per page (the coil story); "Inside BatIQ" pins too on wide
  screens, so it stays the only other one and runs below. Each pose holds still while its statement
  is read and turns to the next between statements. The app screens in "Inside BatIQ" are captured at
  390 px by `scripts/capture_tour.mjs` in both themes and sit inside a drawn phone with margin notes
  beside it (never over its screen). Never add scroll cues ("scroll to explore"), step counters
  ("01 / 06") or marquee tickers.
  Why: the owner asked for movement and life, and BatIQ's story is the coil.
  <!-- 2026-11-17: "you could add a scrolling screen that show different parts of the app, and have a scrolling thing next to each category" -->
  <!-- 2026-11-21: "this is exactly like bowl iq which is boring - change it up a fair bit, still make it nice and modern but new touch, ui changes" -->

- **The home page borrows lumefounders.com's techniques where they fit BatIQ: statements that light up word by word (`ScrollWords`), a light that follows the pointer across the main buttons (`.specular`), eased wheel scrolling (Lenis), a faint pointer tracer, and a ring around the closing call to action (here a turning protractor, `CoilDial` on the stage).**
  It does not use a particle field: that is BowlIQ's. The coil diagrams are diagrams: they say so
  ("Diagram, seen from above. Not a measurement.") and never show a value. Wheel smoothing, the
  tracer and the button light are home-page only and mouse/trackpad only; touch keeps native
  scrolling. Under reduced motion the coil story shows three still dials beside their statements,
  every word is lit, and nothing turns.
  Why: the owner called Lume's animations "incredible" and asked for them wherever possible.
  <!-- 2026-11-18: "look at this website: https://lumefounders.com the animations are incredible. Replicate this and try and encorporate where possible." -->

## Copy

- **Anything that sells or explains the product leads with real footage that went through the real pipeline, not synthetic skeletons or stock illustration. This applies across the whole app.**
  Showcase media comes from `make showcase` (`apps/web/public/showcase/`); every licensed clip
  shows its credit, licence and changes, and rejected or withheld outcomes are shown as they are.
  Never show synthetic or animated skeletons as examples (the home page's coil dials are labelled
  diagrams of an idea, not skeletons; only the hero's dial shows a value, its clip's measured
  X-factor, labelled "measured on this clip"); sample clips on the Analyze page are real
  showcase clips uploaded through the same pipeline (their full-resolution copy, so a sample measures
  what the library says it does). Only clips the pipeline can measure are shown. Every clip lives in
  the clip library (`/clips`), filterable by camera angle and setting and linked from the hero and
  the tab bar; other pages show a few and link to it.
  Why: real clips are more convincing than generated ones, and showing honest outcomes is part of
  the product.
  <!-- 2026-11-17: "I have added these 3 [clips] you should use to show the demo on the first page. Also, display any videos you found online too." -->
  <!-- 2026-11-17: "remove all the demos/sessions that have the animated picture, ie not real" / "remove the videos that cant be detected for now. The ones that work, have them as the demo ones on the app" -->
  <!-- 2026-11-17: "make it clearer to see the bank of videos that are available on the website" -->

- **Library and showcase footage is high-standard cricket only: international, franchise, county, university or premier-league 1st XI, with the level checked on the source page. Club, seniors, lower-XI and stock net footage is never shown, however well it measures.**
  Two exceptions: the owner's own clips, and nets practice filmed near the line of the pitch whose
  X-factor the pipeline shows (no high-standard match clip is filmed that way). Those are listed as
  `venue: "nets"` with "junior practice" (or the level) in the setting line, never passed off as
  match cricket. Clips that read the X-factor sort first and carry the value on their card. Rejected
  footage can stay in the evaluation set (`data/README.md`, `docs/validation.md`); the setting line
  names the competition.
  Why: the owner judged club cricketers "not very good" as examples of the product, and also said
  the app has no point if it can't show the X-factor.
  <!-- 2026-11-17: "the majority of the players you added are club crickters and hence not very good. Delete most of these, I need very high standard cricket matches - country cricket, 1XI, uni cricket, international leagues, international games etc." -->
  <!-- 2026-11-21: "source and add videos that can calculate x factor - if i can get the x factor, there is no point of the app, as its the only/main thing we are looking for" -->
  <!-- 2026-11-21: asked whether to keep the two junior nets clips in the library: "Yes, keep them" -->

- **Withheld values say so plainly: a headline naming what's missing ("Needs a camera behind the bowler", "Impact wasn't found"), the reason, the camera angles that can measure it, and a "Next time:" fix.**
  Never leave a blank, a bare dash or only a confidence number. Measured cards sort before withheld
  ones, and a summary groups withheld values by fix.
  Why: the owner found it unclear when a metric wasn't available and why.
  <!-- 2026-11-17: "when a metric isnt available, be more clearer that it isnt, e.g. Only availbe with side on footage or smth." -->

- **The X-factor is a reading, never a score: no "more is better", no optimal value, no target, no power rating, and no claim that changing it adds bat speed or distance.**
  Research values (Peploe et al. 2019; McErlain-Naylor et al. 2021) appear only as "Research
  context, not a target", with who was studied; one sex's values are never applied to another. A
  value the picture cross-check disagrees with, or a view that can't see the turn, is withheld with
  the reason. The coaching validator rejects power, optimal and causal claims outright.
  Why: the research shows an association between batters in a lab, not a dial to turn; the app's
  credibility with coaches (and with Dr Awais, who suggested it) depends on saying only that.
  <!-- 2026-11-21: from the X-factor research brief (Peploe 2019, McErlain-Naylor 2021), not an owner quote -->
