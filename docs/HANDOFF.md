# Handoff

_2026-12-06: end of the first coding-agent session (Claude Code)_

## State
Public repo: https://github.com/noamvb/spotify-likes-to-ytmusic. Squash-merged to `main`:
- #1 CI: pytest on Ubuntu + Windows, Python 3.10–3.13; `.gitattributes` (CRLF for `.bat`).
- #2 Module split: `spotify_export.py`, `matching.py`, `ytm.py`, `cli.py` (no behaviour change; `cli` re-exports the matching helpers).
- #3 `login` command (`login.py`): paste diagnostics, live `get_account_info` check before writing, owner-only `browser.json`. Windows launchers use it and install from the GitHub zip until PyPI.
- #4 Release workflow (`.github/workflows/release.yml`): publishes to PyPI on `v*` tags via Trusted Publishing.

30 offline tests, all green in CI. **Not published to PyPI and not tagged yet.**

## Next
1. **Release 0.1.0** (owner action first): on pypi.org add a *pending trusted publisher*: project `spotify-likes-to-ytmusic`, owner `noamvb`, repo `spotify-likes-to-ytmusic`, workflow `release.yml`, environment `pypi`. Then tag `v0.1.0` on `main` and push the tag. After it's live, switch the `.bat` install line and README back to `pip install spotify-likes-to-ytmusic`.
2. **Review UI** (PROJECT_STATE gap #6): local HTML page to review `matches.csv`. Use the `impeccable` design guidelines for it (owner request).
3. Ordering helper `--history` (gap #4), then saved albums / followed artists (gap #5).

## Watch out for
- The `login` command has only been tested with invented headers. A real paste in a Windows console (very long cookie line) is still unverified; try it once before the release.
- `check_login` treats `requests` exceptions as "couldn't check" (saves anyway) and everything else as "headers rejected". If ytmusicapi changes its exception types, revisit this.
- Searching from cloud/CI IPs returns degraded YT Music results, so tests must stay offline (`FakeYT` pattern).
- Never add real user exports or headers as fixtures.
