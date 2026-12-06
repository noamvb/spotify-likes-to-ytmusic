# Architecture

```
YourLibrary.json ──match──▶ matches.csv ──(rematch)──▶ matches.csv ──(you review)──▶ like ──▶ YouTube Music "Liked music"
                     ▲                        ▲                                       ▲
               ytmusicapi.search        best_match_thorough                      ytmusicapi.rate_song(LIKE)
```

## Pipeline (all in `cli.py` for now)
| Piece | Functions | Notes |
|---|---|---|
| Spotify input | `load_spotify_tracks` | `YourLibrary.json` (`tracks[]` with `track`/`artist`/`album`/`uri`) or any CSV with title/artist columns |
| Normalisation | `norm`, `strip_accents`, `clean_title`, `sim` | strips feat./remaster suffixes and official-upload suffixes; symbol-only names (e.g. "¥$") fall back to raw text |
| Scoring | `score_result` | 0.6·title + 0.4·artist (+album bonus) minus penalties: `version_penalty` (live/remix/…), `cover_penalty` (karaoke/"made famous by"), `fan_penalty` (lyrics/translation/slowed/…) |
| Trust | `is_official_video` | a *video* is auto-accepted only if the uploader **is** the artist (strict name match, so "Artist Chile" fan channels fail) and no penalties apply |
| Search | `best_match` (fast: songs then videos, 5 results), `best_match_thorough` (3 query phrasings × songs/videos, 10 results) |
| Classify | `make_row` | status thresholds (`ok` ≥ 0.85, `review` ≥ 0.6) + duplicate check |
| Duplicates | `fetch_existing_likes`, `find_existing_like` | exact videoId → `already_liked`; same title+artist (any version) → `already_liked_other_version` |
| Liking | `cmd_like` | skips existing likes, likes oldest-first, appends to `liked_progress.txt` for resume, stops after 5 consecutive failures (rate limiting) |
| Safety stop | `SONG_SEARCHES` counters | aborts `match` if the first 8 song searches all return nothing (expired/degraded auth would otherwise produce junk video matches) |

## Files produced next to the user's data
`matches.csv`, `liked_progress.txt`, `rematch_done.txt`: all git-ignored.
