# Decisions

**D1: Read Spotify's data export, not the Spotify Web API.** Since Feb 2026, Spotify Development Mode apps require the owner to have Premium, and most people switching have cancelled. The export is free and includes `YourLibrary.json`.

**D2: Two phases (match, then like) with a human-editable CSV in between.** Wrong likes pollute recommendations and are tedious to undo; a review step is cheap.

**D3: Real likes via `rate_song(LIKE)`, not a playlist.** That's the point of the tool. (Liking doesn't add to the "library" songs list; that's separate in YT Music.)

**D4: Videos are second-class.** Many catalogue tracks appear only as videos, but fan uploads are common. Accept a video automatically only from the artist's own channel with no fan/cover markers (`is_official_video`); everything else → `review`. Real failures that motivated this are regression-tested.

**D5: Like order = oldest first.** YT Music lists newest likes on top. Spotify's export order is *not* chronological (verified: rank correlation ≈ 0.03 vs first-play date), so an optional sort by first play in *Extended streaming history* is the best available proxy:
```python
first = {}  # spotify_track_uri -> earliest ts across Streaming_History_Audio_*.json
tracks.sort(key=lambda t: first.get(t["uri"], "0000"), reverse=True)  # newest first; never-played last
```

**D6: Browser-header auth (ytmusicapi), not OAuth.** ytmusicapi's OAuth now needs the user's own Google Cloud client; browser headers are simpler for end users. Documented as credential-equivalent; users are told to sign out afterwards.

**D7: Never weaken a row on re-check.** `rematch` keeps the old match if the new one scores lower.

**D8: Single runtime dependency (`ytmusicapi`).** Matching uses stdlib `difflib`, so the tool stays easy to install.

**D9: Review in a local web page, not a GUI toolkit or a hosted site.** Non-technical users struggled with the CSV. A page served by Python's own `http.server` adds no dependency (keeps D8), plays candidates in an embedded YouTube player, and works on any OS. Bound to 127.0.0.1 with a random per-run token and a Host check so other web pages can't read or change `matches.csv`. `matches.csv` stays the source of truth and stays hand-editable; Skip writes status `skipped`, and `original_status` lets Undo restore a row.

**D10: When in doubt, ask.** A result is never `ok` automatically if it names another kind of version (live, remix, acoustic, ...), another remix or mix, another part or number, or if one title is only part of the other; suffixes that name the same recording (remaster, radio edit, single version) are ignored. A link or approval made by a person is never replaced by `rematch`, and an unreadable link never falls back to the old match. `match` and `rematch` re-read the file before each save and keep rows changed since they read them; if the file is no longer the whole table (missing, locked, other separator, songs gone), it is left alone and the results go to `*-unsaved-results.csv`.
