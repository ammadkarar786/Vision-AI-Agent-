# Install Code Film: Short Films Made Entirely in Code (Cross-Agent Guide)

Copy the `code-film/` folder into your coding agent's skills directory.

## 1. Google Antigravity

- **Project-scoped (recommended)**: place `code-film/` at `.agents/skills/code-film/` in your repository root (verified against Antigravity CLI 1.5.21 and built-in `agy-customizations/SKILL.md`).
- **Global (machine-wide)**: place `code-film/` at `~/.gemini/config/skills/code-film/` (documented in built-in `agy-customizations/SKILL.md`; machine-global reload not live-tested in this build).

## 2. Claude Code

- **Project-scoped**: place `code-film/` at `.claude/skills/code-film/` (docs: https://code.claude.com/docs/en/skills).
- **Global**: place `code-film/` at `~/.claude/skills/code-film/` (docs: https://code.claude.com/docs/en/skills).

## 3. OpenAI Codex / Cursor (Not Locally Live-Tested)

- **OpenAI Codex**: place `code-film/` at `.agents/skills/code-film/` (docs: https://developers.openai.com/codex/skills; not locally live-tested by this package).
- **Cursor**: reference `code-film/SKILL.md` from `.cursor/rules/` or `AGENTS.md` (not locally live-tested; confirm discovery path in Cursor docs: https://docs.cursor.com/context/rules).

## 4. Verify Installation (Read-Only)

Run `scripts/verify.sh` using the directory where you installed `code-film`:

```bash
# Antigravity / Codex project install:
bash .agents/skills/code-film/scripts/verify.sh

# Antigravity global install:
bash ~/.gemini/config/skills/code-film/scripts/verify.sh

# Claude Code project install:
bash .claude/skills/code-film/scripts/verify.sh

# Claude Code global install:
bash ~/.claude/skills/code-film/scripts/verify.sh
```
