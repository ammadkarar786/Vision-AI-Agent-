# Notice

## Inspiration

This skill was inspired by **Lemo-Opuscar** by LemoLab (Lemomo, https://github.com/lemomo-ai),
https://github.com/lemomo-ai/lemo-opuscar — a library of film styles in which a coding agent
directs and renders short films entirely in code, without video generation or stock footage.

Upstream licensing, as stated in its README:

- Code and docs: MIT License, Copyright (c) 2026 LemoLab.
- Demo films and their stills: CC BY 4.0 (credit LemoLab with a link to the repository).

## What we used, and what we did not

- We took the general idea only: an agent plans a short film, builds each shot as code, renders
  frames in a headless browser and joins them with ffmpeg.
- We did **not** copy or adapt any upstream text, code, style prompt (`STYLE.md`), style library
  content, demo film, still, audio or other media. No CC BY 4.0 material is included, so no
  CC BY attribution obligation arises from this package; the credit above is given as a courtesy.
- The six style recipes in `references/styles.md`, the workflow, the clock/capture patterns and
  all wording are original to this edition.

Upstream copyright line: Copyright (c) 2026 LemoLab (MIT License).

## Antigravity Skills edition

Antigravity Skills edition: rewritten and restructured; not affiliated with LemoLab or Lemomo.
This skill is named **code-film**; it is not Lemo-Opuscar and is not endorsed by its authors.

Main differences from the upstream:

- Self-contained: no setup script, no cloning or updating of a library, no automatic dependency
  installation. Prerequisites are checked without downloading and the user installs anything missing.
- Scoped to 10–30 second silent (or user-supplied audio) films with a mandatory approval stop after
  the treatment and shot list.
- Works with whatever tools are present: MP4 when Playwright and ffmpeg exist, a PNG sequence when
  only Playwright exists, and an offline playable HTML film otherwise.
- Written for any coding agent (Google Antigravity, Claude Code, Codex), not tuned to one model.
