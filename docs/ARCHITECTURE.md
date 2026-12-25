# Architecture

```
YourLibrary.json ──match──▶ matches.csv ──(rematch)──▶ matches.csv ──(review page)──▶ like ──▶ YouTube Music "Liked music"
                     ▲                        ▲                                       ▲
               ytmusicapi.search        best_match_thorough                      ytmusicapi.rate_song(LIKE)
```

## Modules
| Module | Holds |
|---|---|
| `spotify_export.py` | reading `YourLibrary.json` / CSV |
| `matching.py` | normalisation, scoring, search strategies, row classification (`make_row`, `MATCH_FIELDS`) |
| `ytm.py` | ytmusicapi client, retries, reading existing likes |
| `matches_file.py` | reading / writing `matches.csv` (atomic write) |
| `review.py` + `review/` | `review` command: stdlib HTTP server on 127.0.0.1 with a per-run token and Host check; serves `review/index.html`, `app.css`, `app.js` and bundled OFL fonts; `POST /api/decide` writes each decision straight to `matches.csv` |
| `login.py` | `login` command: reads pasted request headers, diagnoses common copy mistakes, writes `browser.json` (owner-only permissions), checks it with `get_account_info` |
| `cli.py` | argparse, the `match` / `rematch` / `like` commands, CSV writing; re-exports the matching helpers |

## Pipeline
| Piece | Functions | Notes |
|---|---|---|
| Spotify input | `load_spotify_tracks` | `YourLibrary.json` (`tracks[]` with `track`/`artist`/`album`/`uri`) or any CSV with title/artist columns |
| Normalisation | `norm`, `strip_accents`, `clean_title`, `sim` | strips feat., same-recording (remaster, radio edit) and official-upload suffixes; symbol-only names (e.g. "¥$") fall back to raw text |
| Versions | `version_kinds`, `base_title`, `needs_a_look` | another kind of version, another remix, or a partial title is never auto-`ok` (D10) |
| Scoring | `score_result` | 0.6·title + 0.4·artist (+album bonus) minus penalties: `version_penalty` (live/remix/…), `cover_penalty` (karaoke/"made famous by"), `fan_penalty` (lyrics/translation/slowed/…) |
| Trust | `is_official_video` | a *video* is auto-accepted only if the uploader **is** the artist (strict name match, so "Artist Chile" fan channels fail) and no penalties apply |
| Search | `best_match` (fast: songs then videos, 5 results), `best_match_thorough` (3 query phrasings × songs/videos, 10 results) |
| Classify | `make_row` | status thresholds (`ok` ≥ 0.85, `review` ≥ 0.6) + duplicate check |
| Duplicates | `fetch_existing_likes`, `find_existing_like` | exact videoId → `already_liked`; same title+artist (any version) → `already_liked_other_version` |
| Liking | `cmd_like` | skips existing likes, likes oldest-first, appends to `liked_progress.txt` for resume, stops after 5 consecutive failures (rate limiting) |
| Safety stop | `SONG_SEARCHES` counters | aborts `match` if the first 8 song searches all return nothing (expired/degraded auth would otherwise produce junk video matches) |

## Files produced next to the user's data
`matches.csv` (UTF-8 with BOM, for Excel), `liked_progress.txt`, `rematch_done.txt` (songs re-checked and saved; emptied when `match` starts afresh), `matches-unsaved-results.csv` (only when `matches.csv` could not be saved): all git-ignored.
