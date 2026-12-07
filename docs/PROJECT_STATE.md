# Project state

_Last updated: 2026-12-06 (after PRs #1–#4)_

## What exists
- `src/spotify_likes_to_ytmusic/`: CLI with `login`, `match`, `rematch`, `review`, `like` subcommands, split into `spotify_export.py`, `matching.py`, `ytm.py`, `cli.py` (originally a standalone script, `transfer_likes.py`).
- `scripts/windows/*.bat`: double-click launchers for non-technical Windows users.
- `tests/`: 27 offline tests (matching rules, end-to-end flow with a fake client, login parsing).

## Proven
- Real run, 941 Spotify likes → 774 newly liked + 98 already present = **885 (94%)**; 56 left for manual review (mostly songs only available as fan uploads, or not on YouTube Music).
- Resume works for `match`, `rematch` and `like`.

## Known gaps / ideas (not started)
1. ~~**Packaging & release**~~: done. `v0.1.0` is on PyPI (Trusted Publishing from `release.yml`); later releases: bump `version` in `pyproject.toml`, merge, tag `vX.Y.Z` on `main`.
2. ~~**Module split**~~: done (no behaviour change).
3. ~~**Login UX**~~: done. `login` subcommand (`login.py`) with paste diagnostics and a live account check.
4. **Ordering helper**: optional `--history <Extended Streaming History dir>` to sort likes by first play (prototype logic lives in DECISIONS.md D5).
5. **Saved albums / followed artists**: `YourLibrary.json` also contains these; YT Music can save albums (`rate_playlist`) and subscribe to artists.
6. ~~**Review UI**~~: done. `review` command serves a local page (`review.py`, `review/`) with an embedded player and Add / Skip / link / Undo.
7. **Other sources**: Apple Music / Deezer exports → same matching core.
8. **Non-English catalogues**: matching has been tested mostly on English/French titles.
