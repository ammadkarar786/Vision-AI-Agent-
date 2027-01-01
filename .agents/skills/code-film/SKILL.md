---
name: code-film
description: Direct and build a 10–30 second short film entirely in code (HTML/CSS/JS, SVG or canvas scenes rendered frame by frame), with no video-generation model and no stock footage. Use when the user asks for a short animated film, promo, teaser, title sequence, explainer clip or "make a video about X" and is fine with a motion-graphics look; it plans a treatment and shot list for approval, builds the scenes, then renders an MP4 with Playwright and ffmpeg, or hands over a playable HTML film when those tools are missing.
---

# Code Film

Make a short film the way a motion designer would, except every frame is drawn by code the agent writes. The film is a folder of plain web files that can be played in a browser, and, when the tools are present, rendered to an MP4.

The work has five phases. Phase 2 ends with a hard stop for approval. Do not skip it.

1. Brief — understand the film.
2. Treatment and shot list — write it, then **stop and wait for approval**.
3. Build — one scene file per shot, a shared clock, one player page.
4. Preview and check — play it, fix it.
5. Render and deliver — frames to MP4, or the HTML fallback.

Reference files, read when the phase needs them:

- `references/styles.md` — six original style recipes (palette, type, motion rules). Read in Phase 2.
- `references/render.md` — deterministic clock, frame capture and ffmpeg commands. Read in Phases 3 and 5.

## Phase 0: Check prerequisites (quietly, once)

Check what is installed before promising an MP4. Do not install anything system-wide.

| Tool | Needed for | Check | If missing |
|---|---|---|---|
| A web browser | previewing | always assumed | — |
| Node.js 18+ | running the frame-capture script | `node --version` | HTML-only delivery |
| Playwright (with a Chromium browser) | headless frame capture | local, global npm or Python install; probe commands in `references/render.md` §4 | HTML-only delivery, or ask the user to install it |
| ffmpeg | joining frames into MP4 | `ffmpeg -version` | HTML-only delivery, or deliver a PNG sequence |

Rules:

- Probe every place Playwright may already be installed (project, global npm, Python) and use whichever exists; `capture.mjs` can import it from a path in `PLAYWRIGHT_MODULE`. Use `--no-install` (or the equivalent) when probing, so a check never downloads anything.
- If Playwright or ffmpeg is missing, say so in the Phase 2 message and offer the choice: the user installs it themselves (give the one command for their platform, for them to run), or accept a playable HTML film. Never run the install yourself unless the user explicitly asks.
- Record the result in `film/NOTES.md` so later phases do not re-check.

## Phase 1: Brief

Collect, in one short round of questions (skip anything already given):

1. **Subject and message.** What is the film about, and the single thing a viewer should remember?
2. **Length.** 10–30 seconds. Default 20 s. Refuse lengths above 30 s for this skill; suggest splitting into parts.
3. **Format.** Landscape 1920×1080 (default), vertical 1080×1920, or square 1080×1080. Frame rate 30 fps by default (24 for a filmic feel).
4. **Style.** Offer the recipes in `references/styles.md` by name with a one-line description each, recommend one with a reason, or accept the user's own look.
5. **Must-haves.** Exact on-screen words, brand colours, logo file, names, numbers, a closing line or URL.
6. **Sound.** This skill produces a silent picture by default. If the user has a music or voice file they own, it can be laid under the picture in Phase 5. Do not generate or fetch audio.

If the user says "you decide", choose sensible defaults and state them in the treatment.

## Phase 2: Treatment and shot list — then STOP

Write `film/TREATMENT.md` with:

**Treatment** — one paragraph, 60–120 words: the idea, the arc (open, turn, close), the feeling, and the style recipe name.

**Spec line** — `Duration 20 s · 1920×1080 · 30 fps · Style: Blueprint · Output: MP4 (or HTML only)`.

**Shot list** — a table, one row per shot:

| # | Start–end (s) | What we see | Motion | On-screen text | Transition out |
|---|---|---|---|---|---|
| 1 | 0.0–3.0 | Grid lines draw in from centre | lines extend, ease-out | — | hard cut |
| 2 | 3.0–8.5 | … | … | "Built in a weekend" | wipe left |

Shot-list rules:

- 3–8 shots. Shots of 1.5–6 s; nothing under 1 s unless it is a deliberate flash.
- Times must add up exactly to the duration, with no gaps or overlaps.
- Every word of on-screen text is written out verbatim. Keep each card readable: at most 3 words per second of screen time, at least 1.2 s per card.
- The last 1–2 s hold still on the final frame or title, so the film does not end mid-motion.
- Name the style recipe and anything the build will deviate from in it.

Then post a short message to the user containing the treatment paragraph, the shot table, the spec line, and any prerequisite gaps from Phase 0, and ask: approve, or what to change.

**STOP here.** Do not create scene files until the user approves. If they ask for changes, revise `TREATMENT.md` and ask again. Small wording fixes after approval do not need another stop; anything that changes the shot count, duration, format or style does.

## Phase 3: Build

Read `references/render.md` before writing code. Build everything inside one folder, `film/`, in the user's project (or a folder they name):

```
film/
  TREATMENT.md
  NOTES.md            prerequisites, decisions, known issues
  index.html          the player: stage, scrubber, play/pause, shot markers
  clock.js            the shared timeline: shot table + seek(t)
  helpers.js          easing, seeded random, small maths
  style.css           palette and type tokens from the recipe
  shots/
    s01.js            one file per shot: register('s01', { draw })
    s02.js
  assets/             only files the user supplied (logo, fonts they own)
  capture.mjs         written in Phase 5, only if Playwright is available
  frames/             written in Phase 5
  out/                final MP4 or exported HTML
```

Build rules:

1. **One clock, no free-running animation.** Every visual is a pure function of time. The player and the renderer both call `window.seek(t)`; scenes never read `Date.now()`, never rely on CSS transitions or `requestAnimationFrame` timing to advance state, and never use unseeded `Math.random()`. Use a seeded random helper so frame 214 always looks the same. See `references/render.md`.
2. **One file per shot, classic scripts.** Each shot file calls `register(id, { draw(localT, el) })`, where `localT` runs 0→1 over the shot. Use plain `<script>` tags, not ES modules, so the film opens straight from disk. `clock.js` maps global time to the active shot, plus the outgoing shot during a transition.
3. **Pick one medium per shot.** DOM+CSS for type and flat shapes, inline SVG for line work and paths, canvas 2D for particles and textures. Mixing within one shot is fine if the clock drives all of it.
4. **No network at runtime.** No CDN scripts, no web fonts fetched from the internet, no remote images. Use system font stacks, or font files the user supplied in `assets/`. No animation libraries need to be downloaded; write easing functions inline (see `references/render.md`).
5. **Fixed stage.** Draw at the target resolution in a fixed-size stage element; scale the stage to fit the window with a CSS transform for preview only. Never let layout depend on the window size.
6. **Style tokens first.** Put the recipe's palette and type scale into `style.css` as CSS custom properties before building shots, and use only those tokens.
7. **Text is real text.** Keep on-screen copy in the shot list and the shot files identical. Check spelling against `TREATMENT.md`.
8. **Build in order, preview as you go.** Finish shot 1, seek through it at 0, 25, 50, 75, 100 %, then move on.

## Phase 4: Preview and check

Open `film/index.html` in a browser (directly from disk, or via any local static server the user already has). The player must offer: play/pause, a scrubber, the current time and shot number, and keyboard steps (left/right = one frame).

Check, and fix before rendering:

- [ ] Seeking to the same time twice gives the identical picture.
- [ ] Every shot starts and ends where the shot list says.
- [ ] Each text card is on screen long enough to read aloud at a calm pace.
- [ ] Nothing important sits within 5 % of the frame edge (10 % top and bottom for vertical).
- [ ] Text contrast is 4.5:1 or better for every text/background colour pair in `style.css` (3:1 is acceptable only for text taller than about 3 % of frame height). Compute it, do not eyeball it: method in `references/render.md` §7.
- [ ] Motion follows the recipe's rules: easing, speed, how many things move at once.
- [ ] No console errors; no requests leave the machine (check the browser's network panel if available).
- [ ] The last frame holds.

If the agent can take screenshots of the page, capture one still per shot at its midpoint and look at them before showing the user. Offer the user the preview path and the stills, and ask whether to render. This is a soft check: proceed if they already said "just render it".

## Phase 5: Render and deliver

Follow `references/render.md`.

**Path A — MP4 (Playwright and ffmpeg available):**

1. Write `film/capture.mjs` (it must run the determinism check first: the same time rendered twice gives identical PNG bytes): open `index.html` headless at the exact stage size, hide the player controls, then for each frame `n` call `seek(n / fps)`, wait for fonts and one paint, and save `frames/00001.png` etc.
2. Total frames = duration × fps. Confirm the count of PNGs matches before encoding.
3. Encode with ffmpeg to H.264, `yuv420p`, at the chosen fps, into `film/out/<name>.mp4`.
4. If the user supplied an audio file, mux it and trim to the picture length; otherwise produce a silent file.
5. Spot-check: extract 3 frames from the MP4 (start, middle, end) and compare with the preview.
6. Delete `frames/` only if the user agrees; it can be large.

**Path B — HTML film (Playwright or ffmpeg missing, or user prefers):**

1. Make `index.html` autoplay from 0 with controls visible, loop optional.
2. Inline or co-locate every file so the folder opens offline from disk.
3. Put the install commands and the render steps in `NOTES.md`, so the user can produce the MP4 later.
4. If only ffmpeg is missing but Playwright works, render the PNG sequence and say the encode command to run once ffmpeg is installed.

**Delivery message** — tell the user:

- where the film is (`film/out/<name>.mp4` or `film/index.html`),
- duration, resolution, fps, file size,
- the shot list as built, with any change from the approved plan and why,
- how to edit: "change text in `shots/s0N.js`, colours in `style.css`, timing in `clock.js`, then re-run Phase 5".

## Do not

- Do not start building before the treatment and shot list are approved.
- Do not use AI video, image or voice generation, stock footage, or media scraped from the web.
- Do not copy styles, assets or demo films from other projects or galleries; the recipes in `references/styles.md` are the starting point, or the user's own look.
- Do not download libraries, fonts or browsers, run `curl | sh`, or install system software. Ask the user to install prerequisites themselves.
- Do not load anything from the network at runtime; the film must play offline.
- Do not exceed 30 seconds or change the agreed format without asking.
- Do not write outside the film folder, except where the user asks.
- Do not use people's likenesses, real brand logos or trademarks the user has not supplied and confirmed they may use.

## Final checklist

- [ ] `TREATMENT.md` approved by the user before any scene code was written.
- [ ] Shot times add up exactly to the duration; 10–30 s.
- [ ] One style recipe (or the user's look) applied through tokens in `style.css`.
- [ ] Every visual is driven by `seek(t)`; same time, same frame.
- [ ] No runtime network requests; the folder plays offline.
- [ ] Preview checked: timing, readability, safe margins, contrast, final hold.
- [ ] MP4 rendered at the agreed size and fps with the expected frame count, or HTML fallback delivered with `NOTES.md` explaining how to render later.
- [ ] Delivery message gives location, specs, as-built shot list and how to edit.
