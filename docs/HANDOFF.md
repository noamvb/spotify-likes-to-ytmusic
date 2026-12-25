# Handoff

_2026-12-25: version 0.1.2 (Claude)_

- `pyproject.toml` and `__init__.py` both say 0.1.2 now (`__init__.py` still said 0.1.0 in the 0.1.1 package). Nothing else in the code changed.
- The built package was installed in an empty environment, and its review page was clicked through in a browser with invented songs: add, paste a link, a wrong link, undo from the list, and a `matches.csv` that changed while the page was open. All worked.
- Still not tried against real YouTube Music results.

---

_2026-12-24: wrong-like fixes (Claude)_

- Branch `fix/like-the-right-song`: version-aware and whole-title matching (D10), the review page keeps links a person chose, `rematch` remembers songs only after saving, every link shape is read or reported, `matches.csv` has a BOM. 258 tests.
- Rows already marked `ok` by an earlier version are not re-judged; check the "Matched automatically" tab for wrong versions before running `like`.
- Not tried against real YouTube Music results, and the review page changes have not been clicked through in a browser.

---

_2026-12-10: docs tidy-up (Claude)_

- Since the entry below: PR #12 (resume guard for a different export) merged, and `v0.1.1` released to PyPI.
- README: the contact line now points only to GitHub issues (no personal email); the Ordering section says plainly that sorting by first play is a manual step for now (D5 snippet), not a built-in option.
- `pyproject.toml`: author kept, email removed. This only affects the next PyPI release; 0.1.0 and 0.1.1 keep their metadata.
- `PROJECT_STATE.md` brought up to date (60 test cases, review page, resume guard, releases).
- Next steps are unchanged from the entry below.

---

_2026-12-06: end of the second coding-agent session (Claude Code)_

## State
Public repo: https://github.com/noamvb/spotify-likes-to-ytmusic. Squash-merged to `main`:
- #1 CI: pytest on Ubuntu + Windows, Python 3.10–3.13; `.gitattributes` (CRLF for `.bat`).
- #2 Module split: `spotify_export.py`, `matching.py`, `ytm.py`, `cli.py` (no behaviour change; `cli` re-exports the matching helpers).
- #3 `login` command (`login.py`): paste diagnostics, live `get_account_info` check before writing, owner-only `browser.json`. Windows launchers use it and install from the GitHub zip until PyPI.
- #4 Release workflow (`.github/workflows/release.yml`): publishes to PyPI on `v*` tags via Trusted Publishing.
- **Review page** (gap #6): `review` subcommand + `scripts/windows/1c_review_matches.bat`. `review.py` serves `review/` (HTML/CSS/JS + self-hosted OFL fonts) from 127.0.0.1 with a per-run token, Host check and a strict CSP. Decisions (add / skip / paste a link / undo) are written straight into `matches.csv`; the new `original_status` column makes undo possible and makes `rematch` leave reviewed rows alone. Design record: `PRODUCT.md`, `DESIGN.md`, `.impeccable/surfaces/…review-index-html.md`.

- #7 sdist limited to code, tests, launchers and docs.
- **v0.1.0 released to PyPI** (https://pypi.org/project/spotify-likes-to-ytmusic/); launchers and README now `pip install spotify-likes-to-ytmusic`.

49 offline tests.

## Next
1. Try the review page once on a real `matches.csv` (only invented demo data has been through it).
2. Ordering helper `--history` (gap #4), then saved albums / followed artists (gap #5).

## Watch out for
- The live login check was verified with a real existing `browser.json`, but pasting headers into a Windows console (very long cookie line) is still unverified; try it once.
- `check_login` treats `requests` exceptions as "couldn't check" (saves anyway) and everything else as "headers rejected". If ytmusicapi changes its exception types, revisit this.
- Review page: the server re-reads `matches.csv` on every request, so edits made in Excel meanwhile are kept; if the file is open in Excel on Windows the save fails with a clear message and nothing changes. Keep it stdlib-only and offline-testable (`tests/test_review.py` runs a real server on port 0).
- `review.py` (module) and `review/` (data folder, no `__init__.py`) share a name on purpose; assets load via `importlib.resources`. Don't add an `__init__.py` there.
- Edge on Windows won't render below ~500px wide headless; take phone screenshots with device emulation instead.
- Searching from cloud/CI IPs returns degraded YT Music results, so tests must stay offline (`FakeYT` pattern).
- Never add real user exports or headers as fixtures.
