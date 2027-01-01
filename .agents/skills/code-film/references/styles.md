# Style recipes

Six original looks for code films. Each recipe gives palette, type, shape language, motion rules, a transition vocabulary, and pitfalls. Copy the palette and type tokens into `style.css` as custom properties before building.

How to pick, in one line each:

| Recipe | Best for | Medium |
|---|---|---|
| 1. Type-led Kinetic | slogans, launches, quotes, manifestos | DOM + CSS |
| 2. Cut Paper Stack | friendly explainers, kids, food, craft brands | SVG |
| 3. Drafting Table | engineering, product anatomy, "how it works" | SVG |
| 4. Neon Wire | tech, night events, music, gaming teasers | canvas 2D + SVG |
| 5. Data Ledger | one striking number or trend | SVG + DOM |
| 6. Soft Gradient Product | app and product promos, UI reveals | DOM + CSS |

Fonts: use system stacks below, or font files the user supplies. Never fetch web fonts.

- Sans: `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`
- Condensed feel without a condensed font: sans, weight 800, `letter-spacing: -0.03em`, tight line-height.
- Mono: `ui-monospace, "SF Mono", Menlo, Consolas, monospace`
- Serif: `ui-serif, Georgia, "Times New Roman", serif`

Global motion rules that every recipe inherits:

- One focal movement at a time; secondary motion is smaller and slower.
- Entrances ease out, exits ease in, travel between two rest points eases in-out.
- Hold every finished state for at least 0.5 s before the next change.
- Final 1–2 s of the film is a still hold.

---

## 1. Type-led Kinetic

Words are the actors. Big type fills the frame, moves on the beat, and the message is read, not illustrated.

**Palette**
- `--bg: #111111` (near black) · `--fg: #F4F1EA` (warm off-white) · `--accent: #FF4D2E` (signal red-orange)
- Inverse cards swap bg and fg. The accent appears on at most one word per card.

**Type**
- Sans, weight 800–900, line-height 0.9, letter-spacing −0.03em.
- Size: the key word is 18–30 % of frame height, or smaller so it fits the width within the margins (measure with `getBoundingClientRect()` and scale down; never let it overflow or wrap mid-word). Supporting words 6–8 %.
- Left-aligned on a 12-column grid with 6 % outer margins; centre only the final card.

**Shape language**
- Only rules (solid bars 1–2 % of frame height) and full-bleed colour blocks. No icons.

**Motion**
- Beat grid: pick 0.5 s (120 bpm feel) and land every change on a beat.
- Word entrances: slide 8–12 % of frame width with `easeOutCubic` over 0.25–0.35 s, or a mask reveal (clip-path inset) over 0.3 s.
- Letter stagger 0.02–0.03 s for one hero word per film, not more.
- Scale punches on the accent word: 1.0 → 1.06 → 1.0 over 0.3 s.

**Transitions**
- Hard cut on a beat (default), full-bleed colour wipe in 0.3 s, or the last word scaling up to fill the frame and becoming the next background.

**Pitfalls**
- Too many words per card. Max 5 words on screen at once, 1 idea per card.
- Moving every word. If everything moves, nothing reads.

---

## 2. Cut Paper Stack

Flat layered paper shapes with soft drop shadows, as if cut with scissors and lit from above.

**Palette**
- `--bg: #F2E6D0` (kraft) · `--paper-1: #E86A4F` (tomato) · `--paper-2: #2F6F62` (pine) · `--paper-3: #F2B84B` (mustard) · `--paper-4: #3B4A7A` (ink blue) · `--ink: #2A2420`
- Max four paper colours per shot plus background.

**Type**
- Serif or rounded sans, weight 700, sentence case. Text sits on its own paper strip with the same shadow as the shapes.

**Shape language**
- SVG shapes with slightly irregular edges: add 1–2 px jitter to path points using the seeded random, fixed per shape (do not re-jitter per frame).
- Depth by layering: 3–5 layers, each with `filter: drop-shadow(0 4px 0 rgba(0,0,0,.18))`; higher layers get larger offsets.
- Optional paper texture: a static noise pattern generated once on a canvas at low opacity (4–6 %).

**Motion**
- Stop-motion feel: quantise time with `stepped(p, n)` so motion updates on twos (15 updates per second at 30 fps).
- Pieces slide in from off-frame with a small overshoot (`easeOutBack`, s = 1.2) and settle with a 1–2° rotation wobble.
- Parallax: deeper layers move 40–60 % of the speed of the front layer.

**Transitions**
- A large paper sheet slides across and becomes the next background; or the camera "lifts" (all layers scale up 1.0 → 1.15, front layers faster) into a cut.

**Pitfalls**
- Smooth 30 fps motion kills the paper feel; keep the stepping.
- Gradients look digital here. Flat fills only.

---

## 3. Drafting Table

Technical drawing on a dark sheet: construction lines draw themselves, dimensions appear, a part is explained.

**Palette**
- `--bg: #12263F` (deep drafting blue) · `--line: #CFE3F5` (pale line) · `--faint: rgba(207,227,245,.25)` (grid and construction lines) · `--mark: #F5C451` (callout yellow)

**Type**
- Mono for labels and dimensions, uppercase, letter-spacing 0.08em, size 1.8–2.4 % of frame height.
- One title in sans, weight 600, at 5–6 %.
- Labels sit at the end of leader lines, never floating.

**Shape language**
- SVG strokes only, no fills except a 10 % tint on the highlighted part.
- Three stroke weights: grid 1 px, construction 1.5 px dashed, object 3 px.
- Background grid: minor every 2 % of width, major every 10 %.
- Dimension lines with arrowheads and centred value text.

**Motion**
- Lines draw on with `stroke-dasharray`/`stroke-dashoffset` driven from time, 0.4–1.2 s per path depending on length (constant drawing speed reads as a pen).
- Order: construction lines first, then object outline, then dimensions, then labels.
- Camera moves are slow pans/zooms on a wrapper group, `easeInOutCubic`, 2–4 s, never during line drawing.

**Transitions**
- Zoom into a detail until it becomes the next drawing; or the sheet slides up like a page on a drafting table.

**Pitfalls**
- Drawing everything at once. Sequence it; the build-up is the story.
- Thin lines flicker at 1080p when scaled; keep strokes at 1 px or more at final size and use `vector-effect: non-scaling-stroke` when zooming.

---

## 4. Neon Wire

Glowing lines on black, like light tubes or oscilloscope traces. Energetic, nocturnal.

**Palette**
- `--bg: #07070C` · `--glow-a: #3BF0FF` (cyan) · `--glow-b: #FF3BD4` (magenta) · `--white-hot: #FFFFFF`
- Two glow colours per film, plus white for the hottest points.

**Type**
- Sans, weight 300–400, wide letter-spacing (0.12em), uppercase, rendered as outlined or glowing text (`text-shadow` layers in the glow colour at 4, 12 and 28 px blur).

**Shape language**
- Continuous single paths: a line becomes a word, then an object. Rounded caps and joins.
- Glow on canvas: draw each path three times: wide and faint (blur 24 px, alpha .25), medium (8 px, .5), core (1–2 px white or full colour).

**Motion**
- A travelling "head" leads every line: a bright point at the path's current end with a fading tail computed from time (sample the last 0.15 s of positions).
- Speed is high but constant along a path; ease only at start and stop.
- Allow one controlled flicker per film: brightness drops to 40 % for 2 frames, chosen with the seeded random, never random per render.

**Transitions**
- The line exits the frame and re-enters as the next shot; or all lines collapse to a point and burst outward.

**Pitfalls**
- Glow everywhere becomes mush. Keep 70 % of the frame black.
- Heavy blur on large canvases slows rendering; draw glow to a half-size offscreen canvas and scale up.

---

## 5. Data Ledger

One number, made unforgettable. Calm, editorial, precise. Use only numbers the user supplied or confirmed, and show the source on screen.

**Palette**
- `--bg: #FAFAF7` · `--ink: #1B1B1B` · `--muted: #8A8A84` · `--accent: #1F5BFF` (one data colour) · `--neg: #D6452B` (only if there is a negative)

**Type**
- Serif for the headline statement, weight 600, 6–8 % of frame height.
- Tabular sans numerals (`font-variant-numeric: tabular-nums`) for counters, weight 700, up to 25 % of frame height for the hero number.
- Source line in sans, 1.6 % height, muted, bottom-left, on screen whenever data is.

**Shape language**
- Bars, a single line chart, or a unit grid (dots). Axis lines hairline in muted ink; no chart junk, no 3D.

**Motion**
- Counters count with `easeOutCubic` over 1.2–2 s and land on the exact value; format with the user's locale.
- Bars grow from the baseline, staggered 0.06 s; lines draw left to right at constant speed.
- The comparison is the climax: reveal the second value only after the first has held for 1 s.

**Transitions**
- The hero number shrinks and moves into its place in the next chart; or a clean cut on white.

**Pitfalls**
- Inventing or rounding data the user did not provide. Ask.
- Two stories in one film. One number, one comparison.

---

## 6. Soft Gradient Product

Polished product-launch look: floating UI cards, soft light, gentle depth.

**Palette**
- `--bg-a: #0E1022` → `--bg-b: #2A1E5C` (slow diagonal gradient) · `--card: rgba(255,255,255,.08)` with `--card-edge: rgba(255,255,255,.18)` · `--fg: #F5F6FF` · `--accent: #8DF0C3`
- Swap in the user's brand colours for bg and accent when supplied; keep the translucent cards.

**Type**
- Sans, weight 600 for headlines (7–9 % height), 400 for body (2.6–3 %). Sentence case, generous line-height 1.15.

**Shape language**
- Rounded rectangles (radius 2.5 % of frame height), 1 px light edge, soft shadow `0 30px 80px rgba(0,0,0,.35)`.
- UI is mocked in HTML from the user's description or screenshots they supply; do not imitate another company's real interface.
- One blurred colour blob behind the hero card, drifting slowly.

**Motion**
- Cards rise 4–6 % with `easeOutCubic` over 0.6 s and fade in from 0; 3D tilt allowed via `perspective` up to 8°.
- Continuous slow drift (1–2 % over the whole shot) keeps holds alive without distracting.
- A cursor or tap highlight may demonstrate one interaction per shot.

**Transitions**
- Push through a card (scale 1 → 3 with blur) into the next shot; or a cross-dissolve of 0.4 s.

**Pitfalls**
- Backdrop blur is expensive in headless capture; fake it with pre-blurred background layers if rendering is slow.
- Too many cards. Two on screen at once, three at most.

---

## Making a custom look

If the user brings their own look, write a recipe for it in `film/NOTES.md` in the same shape: palette (hex values), type (family, weights, sizes as % of frame height), shape language, 3–5 motion rules, 2 transitions, 2 pitfalls. Base it on what the user describes or supplies; do not copy a named studio's or creator's style wholesale.
