# Code Film Notes — Dairy Cattle Vision AI Flow

## Phase 0: Prerequisites Check (Read-Only)

Checked on Windows host before building:

| Tool | Status | Details |
|---|---|---|
| Web browser | **Present** | Google Chrome (`C:\Program Files\Google\Chrome\Application\chrome.exe`) and Microsoft Edge found |
| Node.js 18+ | **Present** | `v22.13.0` (`C:\Program Files\nodejs\node.exe`) |
| Playwright + Chromium | **MISSING** | Checked project `node_modules`, global npm root (`C:\Users\AmmadSohailKarar\AppData\Roaming\npm\node_modules`), `%LOCALAPPDATA%\npm-cache\_npx`, and Python 3.14 (`importlib.util.find_spec('playwright')` is `False`) |
| ffmpeg / ffprobe | **MISSING** | Not found on `PATH` |

### Consequence & Options
- **Path B (Playable Offline HTML Film):** Ready immediately. Opens straight from disk at `film/index.html` with play/pause, scrubber, shot markers, keyboard frame stepping, and offline deterministic playback.
- **Path A (MP4 Export):** Requires installing Playwright + Chromium and ffmpeg first. Do **not** auto-install system software; the user can run these commands if MP4 export is wanted:
  ```powershell
  # Inside film/ (or project root):
  npm install --save-dev playwright
  npx playwright install chromium

  # Install ffmpeg via winget, then restart terminal:
  winget install Gyan.FFmpeg
  ```

---

## Custom Visual Recipe: "Farm-to-Governance Architectural"

Adapted from *Soft Gradient Product* + *Drafting Table* in `.agents/skills/code-film/references/styles.md`.

Because `code-film` builds every frame purely in offline HTML/CSS/SVG/Canvas 2D (no AI video, image generation, or stock footage), realism is achieved through layered 2.5D perspective architecture, directional barn lighting, volumetric scan beams, articulated cattle anatomy, ground contact shadows, subtle mist/dust motes (seeded RNG), and crisp translucent diagnostic/governance HUD panels.

### Palette Tokens (CSS Custom Properties)
- `--bg-a: #0B1520` (deep barn-night navy)
- `--bg-b: #132A2E` (deep dairy-emerald slate)
- `--surface: #132232` (card base)
- `--card-edge: rgba(207, 227, 245, 0.22)` (subtle translucent border)
- `--fg: #F4F7FA` (crisp off-white primary text)
- `--muted: #A7BACB` (secondary technical text)
- `--emerald: #18D68F` (scan beam / safe pass / healthy path)
- `--amber: #F3C969` (warm barn lighting / D1 warning / caution / diversion)
- `--coral: #F05252` (disease flag / red CRIM alert / reject)
- `--cyan: #5CD2F7` (data flow / model telemetry)

All foreground/background text pairings will be checked programmatically against WCAG 2.0 contrast (>= 4.5:1 for body/labels, >= 3.0:1 only for large display text >= 3% of frame height) during Phase 4.

### Typography (Offline System Stacks Only)
- Sans: `system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif`
  - Headline: weight 600–700, 5.5–7.5% of frame height
  - Body / subtitle: weight 400–500, 2.4–3.0% of frame height
- Mono: `ui-monospace, "SF Mono", Menlo, Consolas, monospace`
  - Telemetry / labels: uppercase, 1.8–2.2% of frame height, `font-variant-numeric: tabular-nums`

### Shape Language
- 2.5D perspective architectural dairy shed, fenced steel walk-through scanning lane, overhead/side/low-angle mounted cameras, RFID beacon, and exit Y-junction sorting gate drawn on 1920×1080 Canvas 2D with soft gradients, shadows, and articulated walking cattle (Holstein & Sahiwal coats).
- Crisp SVG leader callouts and translucent rounded UI cards (`border-radius: 2.2%` of frame height).
- Seeded mist/dust motes using mulberry32 RNG so every frame renders identically across seeks.

### Motion Rules
1. One primary focal motion per shot; ambient mist and camera drift remain subtle (1–2%).
2. Entrances use `easeOutCubic`; camera travel, data pulses, and sorting gate swings use `easeInOutCubic`; lock-in status badges use `easeOutBack`.
3. Hold every finished state for at least 0.5 s before moving on.
4. Final 1.8 s of Shot 7 (`28.2–30.0 s`) is a complete still hold.
5. 100% deterministic via `window.seek(t)` — zero CSS `animation`/`transition` on moving elements, zero `Date.now()`, zero unseeded `Math.random()`.

### Transitions
- `dissolve` (0.4–0.5 s) with non-overlapping text zones so words never collide.
- `wipe` (0.4 s) for sharp pipeline stage transitions.

### Pitfalls to Avoid
- Avoid heavy CSS `backdrop-filter: blur(...)` that slows headless frame capture; simulate glass depth with layered translucent fills and crisp 1 px edge strokes.
- Keep all critical labels, cards, and cows inside a 5% safe margin at 1920×1080.
- Keep all SVG/Canvas strokes >= 1.5 px at 1080p so nothing flickers.


---

## Phase 4 Verification Results (Passed)

- **Syntax check (`node --check`):** Passed on all 9 JS files (`clock.js`, `helpers.js`, `shots/s01.js`–`s07.js`).
- **Timeline check:** 7 shots, zero gaps/overlaps, exact total `30.0 s`.
- **Offline & Determinism hygiene:** Zero external network URLs, zero timers/`Date.now()`/`performance.now()` inside shot code, zero unseeded `Math.random()`, zero CSS `transition`/`animation` properties.
- **Headless Chrome visual inspection (1920×1080):** Captured and reviewed all 7 shot midpoints; applied layout/spacing polish to Shots 1, 2, 4, 5, and 7 and re-verified updated stills.
- **Determinism check (Shot 4, `t = 15.75 s` rendered twice):** **PASS** (identical PNG SHA-256 bytes).
- **Final still hold check (Shot 7, `t = 28.5 s` vs `t = 29.8 s`):** **PASS** (identical PNG SHA-256 bytes; full `1.8 s` still hold from `28.2–30.0 s`).

### WCAG 2.0 Contrast Audit (All >= 4.5:1)
| Pair | Ratio | Status |
|---|---|---|
| `--fg (#F4F7FA)` on `--bg-a (#0B1520)` | `17.10:1` | PASS |
| `--muted (#A7BACB)` on `--bg-a (#0B1520)` | `9.22:1` | PASS |
| `--fg (#F4F7FA)` on `--surface (#132232)` | `14.99:1` | PASS |
| `--muted (#A7BACB)` on `--surface (#132232)` | `8.08:1` | PASS |
| `--emerald (#18D68F)` on `--bg-a (#0B1520)` | `9.68:1` | PASS |
| `--amber (#F3C969)` on `--bg-a (#0B1520)` | `11.70:1` | PASS |
| `--cyan (#5CD2F7)` on `--bg-a (#0B1520)` | `10.52:1` | PASS |
| Coral pill text (`#FF8A8A`) on `--bg-a (#0B1520)` | `8.10:1` | PASS |
| `--coral (#F05252)` on `--surface (#132232)` | `4.63:1` | PASS |
| Dark ink (`#061310`) on `--emerald (#18D68F)` | `9.97:1` | PASS |
| Dark ink (`#071312`) on `--amber (#F3C969)` | `12.03:1` | PASS |

---

## Phase 5: How to Render MP4 Later (Optional)

Path B (playable offline HTML film at `film/index.html`) is delivered now. If you later want a standalone `film/out/dairy-ai-flow.mp4`:

1. Install Playwright + Chromium and ffmpeg (Windows):
   ```powershell
   cd c:\Users\AmmadSohailKarar\Documents\GitHub\Vision-AI-Agent-\film
   npm install --save-dev playwright
   npx playwright install chromium
   winget install Gyan.FFmpeg
   ```
2. Restart your terminal, create `capture.mjs` following `.agents/skills/code-film/references/render.md` §4, and run:
   ```powershell
   node capture.mjs
   ffmpeg -y -framerate 30 -i frames/%05d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow -movflags +faststart out/dairy-ai-flow.mp4
   ```
3. (Optional quick alternative): Open `film/index.html` in Chrome, click **Fullscreen**, and screen-record with `Win + G` or OBS while speaking your script live.
