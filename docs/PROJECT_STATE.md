# Project state

_Last updated: 2026-12-06_

## What exists
- `src/spotify_likes_to_ytmusic/cli.py`: single-module CLI with `match`, `rematch`, `like` subcommands (originally a standalone script, `transfer_likes.py`).
- `scripts/windows/*.bat`: double-click launchers for non-technical Windows users.
- `tests/`: 14 offline tests (matching rules + end-to-end flow with a fake client).

## Proven
- Real run, 941 Spotify likes → 774 newly liked + 98 already present = **885 (94%)**; 56 left for manual review (mostly songs only available as fan uploads, or not on YouTube Music).
- Resume works for `match`, `rematch` and `like`.

## Known gaps / ideas (not started)
1. **Packaging & release**: publish to PyPI, GitHub Actions CI (pytest on 3.10–3.13, Windows + Linux).
2. **Module split**: `cli.py` (~560 lines) → `spotify_export.py`, `matching.py`, `ytm.py`, `cli.py`.
3. **Login UX**: a guided `login` subcommand wrapping ytmusicapi browser setup (header paste in Chrome's newer "alternating lines" format already works).
4. **Ordering helper**: optional `--history <Extended Streaming History dir>` to sort likes by first play (prototype logic lives in DECISIONS.md D5).
5. **Saved albums / followed artists**: `YourLibrary.json` also contains these; YT Music can save albums (`rate_playlist`) and subscribe to artists.
6. **Review UI**: a small local HTML page to review `matches.csv` with play links, instead of a spreadsheet.
7. **Other sources**: Apple Music / Deezer exports → same matching core.
8. **Non-English catalogues**: matching has been tested mostly on English/French titles.
