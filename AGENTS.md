# AGENTS.md

Canonical instructions for any coding agent working in this repo (Claude Code, Codex, Gemini, Jules). Vendor files (CLAUDE.md, GEMINI.md) are thin pointers to this file.

## Read first
1. `docs/PROJECT_STATE.md`: what exists, what works, what's next
2. `docs/ARCHITECTURE.md`: how the code is laid out
3. `docs/DECISIONS.md`: why things are the way they are (don't undo these without a new decision entry)
4. `docs/HANDOFF.md`: the latest session handoff

## Rules
- Workflow: feature branch → draft PR → tests/review → squash-merge → delete branch. **No direct pushes to `main`.** Release work (version bumps, PyPI publish, tags) is kept separate from feature work.
- Repository docs are the source of truth: update `docs/` in the same PR as behaviour changes.
- `pytest` must pass. Every matching bug fixed gets a regression case in `tests/test_matching.py` (use the real title/artist strings that failed).
- **Never commit personal data or credentials**: `browser.json`, `oauth.json`, any `YourLibrary*.json`, `matches.csv`, Spotify export zips. `.gitignore` covers these; keep it that way. Test fixtures must be invented, not copied from a real export.
- No network in tests: use the `FakeYT` pattern in `tests/test_flow.py`.
- Write a handoff to `docs/HANDOFF.md` after meaningful work, before switching agents/accounts, or when stopping mid-task (not after trivial changes).
