# Render reference: clock, capture, encode

Patterns for making a code film deterministic and turning it into an MP4. Adapt the snippets to the project; they are starting points, not a library.

## 1. The shared clock

All state comes from one function of time. The player animates by calling it on each animation frame; the renderer calls it once per output frame.

Use classic `<script>` files (not ES modules) so the film also plays when opened straight from disk: Chromium refuses to load module scripts over `file://`. Everything hangs off a few globals.

```js
// clock.js  (loaded first, with a plain <script src="clock.js">)
const FILM = {
  fps: 30, width: 1920, height: 1080,
  shots: [
    // id, start (s), end (s), transition into the NEXT shot
    { id: 's01', start: 0.0, end: 3.0,  out: { type: 'cut' } },
    { id: 's02', start: 3.0, end: 8.5,  out: { type: 'wipe', dur: 0.4 } },
    { id: 's03', start: 8.5, end: 14.0, out: { type: 'dissolve', dur: 0.6 } },
    { id: 's04', start: 14.0, end: 20.0, out: null },
  ],
};
const DURATION = FILM.shots[FILM.shots.length - 1].end;

const SHOTS = {};                       // each shots/sNN.js calls register(...)
function register(id, mod) { SHOTS[id] = mod; }

function drawShot(s, t, el) {
  const secs = Math.max(0, t - s.start);            // before its start -> its first frame
  const p = Math.min(1, secs / (s.end - s.start));
  SHOTS[s.id].draw(p, el, secs);
}

function seek(t) {
  t = Math.min(Math.max(t, 0), DURATION - 1e-6);
  const shots = FILM.shots;
  // reset every layer
  for (const s of shots) {
    const el = document.getElementById(s.id);
    el.style.visibility = 'hidden'; el.style.opacity = 1;
    el.style.clipPath = 'none'; el.style.zIndex = 0;
  }
  const i = shots.findIndex(s => t >= s.start && t < s.end);
  const cur = shots[i], next = shots[i + 1];
  const curEl = document.getElementById(cur.id);
  curEl.style.visibility = 'visible'; curEl.style.zIndex = 1;
  drawShot(cur, t, curEl);

  // transition: overlaps the LAST `dur` seconds of the outgoing shot;
  // the incoming shot is drawn early, held on its first frame, on top.
  const tr = cur.out;
  if (next && tr && tr.type !== 'cut' && t >= cur.end - tr.dur) {
    const k = easeInOutCubic(clamp((t - (cur.end - tr.dur)) / tr.dur));
    const nextEl = document.getElementById(next.id);
    nextEl.style.visibility = 'visible'; nextEl.style.zIndex = 2;
    drawShot(next, t, nextEl);
    if (tr.type === 'wipe') {            // reveal next shot left -> right
      nextEl.style.clipPath = `inset(0 ${((1 - k) * 100).toFixed(3)}% 0 0)`;
    } else if (tr.type === 'dissolve') { // cross-fade
      nextEl.style.opacity = k;
    }
  }
  document.documentElement.dataset.t = t.toFixed(4);
  window.onSeek?.(t, cur.id);            // player hook: time/shot readout, scrubber
}
window.seek = seek;
window.DURATION = DURATION;
window.FILM = FILM;
```

A shot file:

```js
// shots/s02.js  (plain <script src="shots/s02.js"> after clock.js and helpers.js)
register('s02', {
  draw(p, el, secs) {
    const title = el.querySelector('.title');
    const k = easeOutCubic(span(p, 0.0, 0.3));
    title.style.opacity = k;
    title.style.transform = `translateY(${lerp(40, 0, k)}px)`;
  },
});
```

Transition notes:

- Shot times stay back to back (no gaps); a transition borrows the last `dur` seconds of the outgoing shot, so the incoming shot is visible early, frozen on its first frame (`p = 0`), and starts moving at its own `start`. Plan the incoming shot's first frame to look finished enough to be seen during the wipe or dissolve.
- `clamp` and `easeInOutCubic` come from `helpers.js`; they are only called at seek time, so load order between `clock.js` and `helpers.js` does not matter as long as both load before the first `seek`.
- Each shot layer must be `position: absolute; inset: 0` inside the stage and have its own opaque background, or a dissolve will show both shots' backgrounds summed.
- Text in a dissolve: if both shots put text in the same place, the half-faded words overlap and become unreadable. Either offset the incoming text (different position or line) or use a wipe for that cut.
- The player updates its readout by defining `window.onSeek = (t, shotId) => { ... }`; do not wrap or replace `seek` itself.
- For a direction other than left-to-right, change the inset side; for a push, translate both layers by `k * width` instead of clipping.

Rules that keep it deterministic:

- Shot code reads only `localT` (0→1) or seconds since shot start. Nothing else drives motion.
- No CSS `transition` or `animation` properties on anything that moves. Set styles directly from `draw()`.
- No `Date.now()`, `performance.now()` or `setTimeout` inside shot code.
- Random values come from a seeded generator, created once per shot:

```js
function rng(seed) { // mulberry32
  return () => {
    seed |= 0; seed = (seed + 0x6D2B79F5) | 0;
    let r = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    r = (r + Math.imul(r ^ (r >>> 7), 61 | r)) ^ r;
    return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
  };
}
```

- Canvas shots clear and redraw the whole canvas on every `draw()`; do not accumulate pixels between frames (that breaks seeking). For trails, recompute the last N positions from time.

## 2. Easing and helpers (write inline; no library needed)

Put these in `helpers.js`, loaded right after `clock.js`.

```js
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, p) => a + (b - a) * p;
// progress of a sub-range inside a shot: span(localT, 0.2, 0.6) -> 0..1
const span = (t, a, b) => clamp((t - a) / (b - a));
const easeOutCubic = p => 1 - Math.pow(1 - p, 3);
const easeInOutCubic = p => p < 0.5 ? 4 * p * p * p : 1 - Math.pow(-2 * p + 2, 3) / 2;
const easeOutBack = (p, s = 1.70158) => 1 + (s + 1) * Math.pow(p - 1, 3) + s * Math.pow(p - 1, 2);
const stepped = (p, steps) => Math.floor(p * steps) / steps; // for "on twos" / stop-motion feel
```

Stagger: give item `i` of `n` the range `span(localT, i * gap, i * gap + len)`.

## 3. The player page

`index.html` holds:

- a stage `div#stage` exactly `FILM.width × FILM.height`, `position: relative; overflow: hidden`, with one child element per shot (`div`, `svg` or `canvas`, id = shot id);
- a controls bar outside the stage (play/pause, range input 0..DURATION step 1/fps, time readout, shot markers), updated from `window.onSeek(t, shotId)`;
- preview scaling: `stage.style.transform = scale(min(innerWidth/W, (innerHeight-controls)/H))`, with `transform-origin: top left`;
- a play loop: on each `requestAnimationFrame`, compute `t` from elapsed wall time and call `seek(t)`. Only the player uses wall time;
- a render mode switch: when the URL has `?render=1`, hide controls, remove the scale transform, and set `window.READY = true` after fonts load (`await document.fonts.ready`) and every shot has called `register`.

If the user prefers ES modules, serve the folder with a local static server they already have (for example `python3 -m http.server` run in `film/`) and point the capture script at that URL. The classic-script layout above avoids the need.

## 4. Frame capture with Playwright

Prerequisite: Playwright for Node plus a Chromium browser binary. Probe every place it may already live, without downloading anything:

```sh
npx --no-install playwright --version        # local to the project (node_modules)
npm ls -g playwright --depth=0               # global npm install; note the printed prefix
npm root -g                                  # global module folder: <root>/playwright
ls -d ~/.npm/_npx/*/node_modules/playwright  # copies left in the npx cache by earlier npx runs
python3 -c "import playwright, sys; print(playwright.__file__)"   # Python package
```

- Local install: `capture.mjs` imports `playwright` directly.
- Global npm install: run with `PLAYWRIGHT_MODULE="$(npm root -g)/playwright/index.mjs" node capture.mjs` (use `index.js` if `index.mjs` does not exist).
- npx cache: if the `ls` above finds a folder, run with `PLAYWRIGHT_MODULE="<that folder>/index.mjs" node capture.mjs` (newest folder first if there are several). Only use a copy that is already there; do not trigger npx to fetch one.
- Python only: port `capture.mjs` to Python with `playwright.sync_api` (same steps: `goto`, wait for `window.READY`, `evaluate('seek(t)')`, `locator('#stage').screenshot`), including the determinism check.
- None found: Path B. Never install it yourself. If the package exists but the browser binary is missing, Playwright reports it on launch; tell the user the command to install the browser and let them run it.

```js
// capture.mjs — run from the film/ folder: node capture.mjs
import { pathToFileURL } from 'node:url';
import path from 'node:path';
import { mkdir } from 'node:fs/promises';
// Use the local install, or an existing install elsewhere given by path, e.g.
// PLAYWRIGHT_MODULE=/usr/local/lib/node_modules/playwright/index.mjs node capture.mjs
const pwPath = process.env.PLAYWRIGHT_MODULE;
const { chromium } = pwPath
  ? await import(pathToFileURL(path.resolve(pwPath)).href).then(m => m.default ?? m)
  : await import('playwright');

const url = pathToFileURL(path.resolve('index.html')).href + '?render=1';
// or: const url = 'http://localhost:8000/index.html?render=1';
await mkdir('frames', { recursive: true });

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
await page.goto(url);
await page.waitForFunction(() => window.READY === true);
const { fps, total } = await page.evaluate(() => ({ fps: FILM.fps, total: Math.round(DURATION * FILM.fps) }));

async function shotAt(t) {
  await page.evaluate(t => { window.seek(t); return new Promise(r => requestAnimationFrame(() => r())); }, t);
  return page.locator('#stage').screenshot();
}

// Determinism check: the same time, reached from different previous times, must give identical bytes.
const mid = Math.floor(total / 2) / fps;
const trMids = await page.evaluate(() => FILM.shots
  .filter(s => s.out && s.out.type !== 'cut')
  .map(s => s.end - s.out.dur / 2));      // midpoint of every wipe/dissolve
const snap = t => Math.round(t * fps) / fps;
const checks = [Math.min(0.5, mid), mid, (total - 1) / fps, ...trMids].map(snap);
for (const t of checks) {
  const a = await shotAt(t);
  await shotAt(0); await shotAt(t / 3);          // disturb state
  const b = await shotAt(t);
  if (!a.equals(b)) { console.error(`NOT deterministic at t=${t.toFixed(3)} s — fix before rendering`); await browser.close(); process.exit(1); }
}
console.log('determinism check passed');

for (let n = 0; n < total; n++) {
  await page.evaluate(t => { window.seek(t); return new Promise(r => requestAnimationFrame(() => r())); }, n / fps);
  const file = `frames/${String(n + 1).padStart(5, '0')}.png`;
  await page.locator('#stage').screenshot({ path: file });
  if (n % fps === 0) console.log(`frame ${n + 1}/${total}`);
}
await browser.close();
```

Notes:

- Match the viewport to the stage size so screenshots are exactly W×H. Check one PNG's dimensions before capturing the rest.
- A 20 s film at 30 fps is 600 frames; expect a few minutes. Run it in the background if the agent environment allows, and report progress.
- Disable the page's own play loop in render mode so it cannot fight `seek()`.
- The determinism check renders early, middle, last and the midpoint of every transition, each twice, and compares PNG bytes. If it fails, look for `Date.now()`, unseeded `Math.random()`, CSS transitions/animations, or canvas state carried over between frames.
- If frames come out blank, a shot probably has not registered yet; wait on `READY`, not on a timeout.

## 5. Encoding with ffmpeg

Silent MP4, widely playable:

```sh
ffmpeg -y -framerate 30 -i frames/%05d.png \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow \
  -movflags +faststart out/film.mp4
```

With a user-supplied audio file, trimmed to the picture:

```sh
ffmpeg -y -framerate 30 -i frames/%05d.png -i assets/music.m4a \
  -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow \
  -c:a aac -b:a 192k -shortest -movflags +faststart out/film.mp4
```

Optional 0.5 s audio fade-out at the end of a 20 s film: add `-af "afade=t=out:st=19.5:d=0.5"`.

Checks after encoding:

```sh
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=width,height,r_frame_rate,nb_read_frames -of csv=p=0 out/film.mp4
ffmpeg -v error -ss 10 -i out/film.mp4 -frames:v 1 out/check-mid.png
```

`nb_read_frames` must equal duration × fps. `yuv420p` needs even width and height; all three default formats qualify.

## 6. Fallbacks, in order

1. Playwright and ffmpeg present: MP4 (Path A).
2. Playwright present, ffmpeg missing: PNG sequence in `frames/` plus the encode command in `NOTES.md`.
3. Playwright missing: self-contained HTML film (Path B). Mention that a screen recording of the autoplaying page is a quick manual alternative, with lower timing accuracy.

Never fix a missing prerequisite by downloading it yourself; describe what is missing and let the user decide.

## 7. Contrast check (WCAG 2 formula)

Check each text colour against the background it sits on, using the hex tokens in `style.css`. Run it in the browser console or with Node:

```js
function lum(hex) {
  const n = parseInt(hex.replace('#', ''), 16);
  const ch = [(n >> 16) & 255, (n >> 8) & 255, n & 255].map(v => {
    v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
  });
  return 0.2126 * ch[0] + 0.7152 * ch[1] + 0.0722 * ch[2];
}
function contrast(fg, bg) {
  const [a, b] = [lum(fg), lum(bg)].sort((x, y) => y - x);
  return (a + 0.05) / (b + 0.05);
}
// contrast('#F4F1EA', '#111111') -> about 16.7
```

- Pass: 4.5 or more for all text; 3.0 is acceptable only for very large display text (taller than about 3 % of frame height).
- Translucent colours (`rgba`) or text over gradients/images: first blend to the actual pixel colour (`out = a*fg + (1-a)*bg` per channel), or sample the rendered frame behind the text and test the darkest/lightest sampled background.
- If a pair fails, adjust the token (lighten/darken), not individual shots, and note the change in `NOTES.md`.
