"""Reading Spotify's data export (YourLibrary.json) or a CSV with title/artist columns."""

import csv
import json
import re
import sys
from pathlib import Path


def load_spotify_tracks(path: Path):
    """Return a list of dicts: {title, artist, album, uri} in file order."""
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        items = data.get("tracks", data) if isinstance(data, dict) else data
        tracks = []
        for t in items:
            tracks.append({
                "title": t.get("track") or t.get("trackName") or t.get("title") or "",
                "artist": t.get("artist") or t.get("artistName") or "",
                "album": t.get("album") or t.get("albumName") or "",
                "uri": t.get("uri") or "",
            })
        return [t for t in tracks if t["title"]]

    # CSV fallback: find sensible column names
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows:
        return []
    cols = {c.lower(): c for c in rows[0].keys()}

    def pick(*names):
        for n in names:
            if n in cols:
                return cols[n]
        return None

    c_title = pick("track name", "track", "title", "name", "song")
    c_artist = pick("artist name(s)", "artist name", "artist", "artists")
    c_album = pick("album name", "album")
    c_uri = pick("track uri", "uri", "spotify uri")
    if not c_title or not c_artist:
        sys.exit(f"Couldn't find title/artist columns in {path}. Columns: {list(rows[0].keys())}")
    out = []
    for r in rows:
        artist = r.get(c_artist, "")
        artist = re.split(r"[;,]", artist)[0].strip()  # primary artist only
        out.append({
            "title": r.get(c_title, ""),
            "artist": artist,
            "album": r.get(c_album, "") if c_album else "",
            "uri": r.get(c_uri, "") if c_uri else "",
        })
    return [t for t in out if t["title"]]
