#!/usr/bin/env python3
"""
Transfer Spotify "Liked Songs" to YouTube Music "Liked music" (real thumbs-up likes,
not a playlist).

Two phases, so you can review before anything is changed on your account:

  1. match  - reads your Spotify export, searches YouTube Music for each song,
              and writes matches.csv (nothing is liked yet).
  2. like   - reads matches.csv and thumbs-up every row marked "ok"
              (skipping songs already in your Liked music). Resumable.

Input: YourLibrary.json from Spotify's "Download your data" -> Account data,
       or any CSV with title/artist columns (e.g. "Track Name", "Artist Name(s)").

Auth:  ytmusicapi "browser" auth file (browser.json). See README.md.
"""

import argparse
import csv
import json
import re
import sys
import time
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

# --------------------------------------------------------------------------
# Reading the Spotify export
# --------------------------------------------------------------------------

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


# --------------------------------------------------------------------------
# Matching logic
# --------------------------------------------------------------------------

VERSION_WORDS = ["live", "remix", "acoustic", "cover", "karaoke", "instrumental",
                 "sped up", "slowed", "nightcore", "8d", "reverb", "demo", "edit"]

def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))

def norm(s: str) -> str:
    """Normalise a title/artist for comparison."""
    s = strip_accents((s or "").lower())
    s = re.sub(r"\((feat|ft|with)\.?[^)]*\)", " ", s)          # (feat. X)
    s = re.sub(r"\[(feat|ft|with)\.?[^\]]*\]", " ", s)
    s = re.sub(r"\s-\s.*(remaster|version|mono|stereo|edit|mix).*$", " ", s)  # - Remastered 2011
    s = re.sub(r"\((\d{4} )?remaster(ed)?[^)]*\)", " ", s)
    s = re.sub(r"\b(feat|ft)\.?\s.*$", " ", s)
    s = s.replace("&", " and ")
    s = re.sub(r"[^\w\s]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def sim(a: str, b: str, strict: bool = False) -> float:
    a = norm(a) or (a or "").lower().strip()
    b = norm(b) or (b or "").lower().strip()
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    r = SequenceMatcher(None, a, b).ratio()
    # one fully containing the other ("song" vs "song original mix") is a strong signal
    if not strict and (a in b or b in a):
        r = max(r, 0.9)
    return r

def version_penalty(sp_title: str, yt_title: str) -> float:
    sp, yt = sp_title.lower(), yt_title.lower()
    pen = 0.0
    for w in VERSION_WORDS:
        if re.search(rf"\b{re.escape(w)}\b", yt) and not re.search(rf"\b{re.escape(w)}\b", sp):
            pen += 0.25
    return pen

COVER_MARKERS = ["karaoke", "originally performed", "made famous", "in the style of", "tribute",
                 "sunfly", "cover version", "as made famous", "backing track", "instrumental version"]

def cover_penalty(sp: dict, yt_title: str, yt_artists: str) -> float:
    """Karaoke/cover uploads often credit the real artist ('Made famous by X'), so they
    can look like perfect matches. Penalise them unless the Spotify track says so too."""
    yt = f"{yt_title} {yt_artists}".lower()
    sp_text = f"{sp.get('title', '')} {sp.get('artist', '')}".lower()
    return 0.5 if any(m in yt and m not in sp_text for m in COVER_MARKERS) else 0.0

OFFICIAL_SUFFIX = re.compile(
    r"[\(\[]\s*(official\s+)?(music\s+video|video|audio|visuali[sz]er|lyric\s+video|lyrics?\s+video|hq\s+audio)\s*[\)\]]",
    re.I)
FAN_MARKERS = ["lyrics", "legendado", "tradução", "traducción", "traduction", "和訳", "مترجمة", "magyar",
               "türkçe", "sub esp", "subtitulado", "slowed", "reverb", "sped up", "8d audio", "432hz",
               "acapella", "amv", "nightcore", "reupload", "unreleased", "type beat", "prod.", "snippet",
               "leak", "extended", "tiktok", "dance studio", "only)", "(hq", "{", "reaction", "voice track",
               "choreography", "piano", "guitar", "chopped", "screwed", "ao vivo", "trailer", "but better"]

def clean_title(t: str) -> str:
    """Drop '(Official Video)' style suffixes, which official channels add."""
    return OFFICIAL_SUFFIX.sub(" ", t or "").strip()

def fan_penalty(sp: dict, yt_title: str) -> float:
    """Lyric/translation/edit uploads by fans: wrong even when the title matches."""
    t = clean_title(yt_title).lower()
    sp_t = sp.get("title", "").lower()
    return 0.4 if any(m in t and m not in sp_t for m in FAN_MARKERS) else 0.0

def score_result(sp: dict, res: dict) -> float:
    yt_title = clean_title(res.get("title") or "")
    # "Artist - Title" uploads: drop a leading artist name so the title compares fairly
    lead = re.match(r"^\s*([^-–—]+?)\s+[-–—]\s+(.+)$", yt_title)
    if lead and sim(sp["artist"], lead.group(1)) > 0.85:
        yt_title = lead.group(2)
    yt_artists = [a.get("name", "") for a in (res.get("artists") or []) if a]
    title_s = sim(sp["title"], yt_title)
    artist_s = max([sim(sp["artist"], a) for a in yt_artists] or [0.0])
    # artist sometimes only appears in the title for video results
    if artist_s < 0.5 and norm(sp["artist"]) and norm(sp["artist"]) in norm(yt_title):
        artist_s = 0.85
    s = 0.6 * title_s + 0.4 * artist_s
    album = (res.get("album") or {}).get("name") if isinstance(res.get("album"), dict) else None
    if album and sp.get("album") and sim(sp["album"], album) > 0.85:
        s += 0.05
    s -= version_penalty(sp["title"], yt_title)
    s -= cover_penalty(sp, yt_title, " ".join(yt_artists))
    s -= fan_penalty(sp, res.get("title") or "")
    return round(max(0.0, min(1.0, s)), 3)

def is_official_video(sp: dict, res: dict) -> bool:
    """A video is trustworthy when it comes from the artist's own channel (the artist is in
    the uploader/artist list, not just the title) and carries no fan/cover markers."""
    yt_artists = [a.get("name", "") for a in (res.get("artists") or []) if a]
    artist_ok = max([sim(sp["artist"], a, strict=True) for a in yt_artists] or [0.0]) >= 0.9
    title = res.get("title") or ""
    return (artist_ok and fan_penalty(sp, title) == 0
            and cover_penalty(sp, title, " ".join(yt_artists)) == 0
            and version_penalty(sp["title"], clean_title(title)) == 0)

def best_match_thorough(yt, sp: dict):
    """Several query phrasings, more results each; used by 'rematch'."""
    base = re.sub(r"\s*[\(\[](feat|ft|with)\.?[^\)\]]*[\)\]]", "", sp["title"], flags=re.I)
    base = re.sub(r"\s+-\s+.*$", "", base).strip() or sp["title"]
    queries = [f"{sp['title']} {sp['artist']}", f"{sp['artist']} {base}", base]
    best = (None, 0.0, "")
    seen = set()
    for flt in ("songs", "videos"):
        for q in queries:
            if (flt, q) in seen:
                continue
            seen.add((flt, q))
            results = yt.search(q, filter=flt, limit=10) or []
            for r in results[:10]:
                if not r.get("videoId"):
                    continue
                sc = score_result(sp, r) - (0.05 if flt == "videos" else 0)
                if sc > best[1]:
                    best = (r, sc, flt)
            if best[1] >= 0.95:
                return best
            time.sleep(0.3)
    return best

SONG_SEARCHES = 0
EMPTY_SONG_SEARCHES = 0

def best_match(yt, sp: dict):
    """Search songs first, then videos. Returns (result, score, source)."""
    query = f"{sp['title']} {sp['artist']}"
    best = (None, 0.0, "")
    global SONG_SEARCHES, EMPTY_SONG_SEARCHES
    for flt in ("songs", "videos"):
        try:
            results = yt.search(query, filter=flt, limit=5) or []
        except Exception as e:  # network hiccup: let caller retry
            raise RuntimeError(f"search failed: {e}") from e
        if flt == "songs":
            SONG_SEARCHES += 1
            EMPTY_SONG_SEARCHES += (len(results) == 0)
        for r in results[:5]:
            if not r.get("videoId"):
                continue
            sc = score_result(sp, r)
            if flt == "videos":
                sc -= 0.05  # prefer official "song" entries when tied
            if sc > best[1]:
                best = (r, sc, flt)
        if best[1] >= 0.9:  # good enough, skip the video search
            break
    return best


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def get_client(auth_path: Path):
    try:
        from ytmusicapi import YTMusic
    except ImportError:
        sys.exit("ytmusicapi isn't installed. Run:  pip install ytmusicapi")
    if not auth_path.exists():
        sys.exit(f"Auth file {auth_path} not found. Run:  ytmusicapi browser   (see README.md)")
    return YTMusic(str(auth_path))

def with_retries(fn, *args, tries=4, **kwargs):
    delay = 5
    for attempt in range(1, tries + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            if attempt == tries:
                raise
            print(f"   ! {e} -- retrying in {delay}s")
            time.sleep(delay)
            delay *= 2

MATCH_FIELDS = ["order", "status", "score", "spotify_title", "spotify_artist", "spotify_album",
                "spotify_uri", "yt_title", "yt_artists", "yt_type", "yt_videoId", "yt_url",
                "existing_liked_title", "existing_liked_artists", "existing_liked_url"]


def fetch_existing_likes(yt):
    """Return the list of songs already in YouTube Music 'Liked music'."""
    try:
        liked = yt.get_liked_songs(limit=10000)
        return [t for t in liked.get("tracks", []) if t.get("videoId")]
    except Exception as e:
        print(f"   (couldn't read existing likes: {e} -- duplicate check disabled)")
        return []

def find_existing_like(sp: dict, existing: list, threshold: float = 0.88):
    """Best already-liked song that looks like the same song (any version), or None."""
    best, best_sc = None, 0.0
    for t in existing:
        # ignore version penalties here: a live/remix of the same song still counts as a
        # near-duplicate worth flagging for review
        title_s = sim(sp["title"], t.get("title") or "")
        artist_s = max([sim(sp["artist"], a.get("name", "")) for a in (t.get("artists") or []) if a] or [0.0])
        sc = 0.6 * title_s + 0.4 * artist_s
        if sc > best_sc:
            best, best_sc = t, sc
    return best if best_sc >= threshold else None


def make_row(key, sp, res, sc, src, args, existing, existing_ids):
    """Turn a search result into a matches.csv row with its status."""
    if res and sc >= args.ok and src == "videos" and not getattr(args, "trust_videos", False) \
            and not is_official_video(sp, res):
        status = "review"  # fan uploads / lyric videos are never auto-approved
    elif res and sc >= args.ok:
        status = "ok"
    elif res and sc >= args.review:
        status = "review"
    else:
        status = "not_found"
    dup = None
    if res and res.get("videoId") in existing_ids:
        status = "already_liked"
        dup = next(t for t in existing if t["videoId"] == res["videoId"])
    else:
        dup = find_existing_like(sp, existing)
        if dup:
            status = "already_liked_other_version"
    return {
        "order": key, "status": status, "score": round(sc, 3),
        "spotify_title": sp["title"], "spotify_artist": sp["artist"],
        "spotify_album": sp.get("album", ""), "spotify_uri": sp.get("uri", ""),
        "yt_title": (res or {}).get("title", ""),
        "yt_artists": ", ".join(a.get("name", "") for a in ((res or {}).get("artists") or []) if a),
        "yt_type": src,
        "yt_videoId": (res or {}).get("videoId", ""),
        "yt_url": f"https://music.youtube.com/watch?v={res['videoId']}" if res else "",
        "existing_liked_title": (dup or {}).get("title", ""),
        "existing_liked_artists": ", ".join(a.get("name", "") for a in ((dup or {}).get("artists") or []) if a),
        "existing_liked_url": f"https://music.youtube.com/watch?v={dup['videoId']}" if dup else "",
    }


# --------------------------------------------------------------------------
# Phase 1: match
# --------------------------------------------------------------------------

def cmd_match(args):
    tracks = load_spotify_tracks(Path(args.input))
    if not tracks:
        sys.exit("No tracks found in the input file.")
    print(f"Loaded {len(tracks)} liked songs from {args.input}")
    print("First 3 in the file:", *[f"  - {t['title']} / {t['artist']}" for t in tracks[:3]], sep="\n")
    print("Last 3 in the file: ", *[f"  - {t['title']} / {t['artist']}" for t in tracks[-3:]], sep="\n")

    out_path = Path(args.out)
    done = {}
    if out_path.exists() and not args.restart:
        with out_path.open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                done[r["order"]] = r
        print(f"Resuming: {len(done)} already matched in {out_path}")

    yt = get_client(Path(args.auth))
    print("Reading your existing YouTube Music likes for the duplicate check...")
    existing = fetch_existing_likes(yt)
    existing_ids = {t["videoId"] for t in existing}
    print(f"   {len(existing)} songs already liked")
    rows = []
    for i, sp in enumerate(tracks):
        key = str(i)
        if key in done:
            rows.append(done[key])
            continue
        res, sc, src = with_retries(best_match, yt, sp)
        # Safety check: if "songs" search never returns anything, YouTube Music is giving
        # us a degraded/signed-out view and matches would all be random video uploads.
        if SONG_SEARCHES >= 8 and EMPTY_SONG_SEARCHES == SONG_SEARCHES:
            write_csv(out_path, rows)
            sys.exit("\nStopping: YouTube Music returned no 'song' results for the first 8 searches, "
                     "so matches would only be random video uploads.\nYour browser.json is probably "
                     "expired or for the wrong account -- redo 'ytmusicapi browser' and run again "
                     "(it will resume).")
        row = make_row(key, sp, res, sc, src, args, existing, existing_ids)
        status = row["status"]
        rows.append(row)
        mark = {"ok": "✓", "review": "?", "not_found": "✗",
                "already_liked": "=", "already_liked_other_version": "≈"}[status]
        print(f"[{i+1}/{len(tracks)}] {mark} {sc:.2f}  {sp['title']} / {sp['artist']}  ->  "
              f"{row['yt_title']} / {row['yt_artists']}")
        # save as we go so a crash loses nothing
        if (i + 1) % 10 == 0:
            write_csv(out_path, rows)
        time.sleep(args.delay)

    write_csv(out_path, rows)
    counts = {s: sum(1 for r in rows if r["status"] == s)
              for s in ("ok", "review", "not_found", "already_liked", "already_liked_other_version")}
    print("\nDone. " + "  ".join(f"{k}={v}" for k, v in counts.items()))
    if counts["already_liked_other_version"]:
        print("'already_liked_other_version' rows are skipped unless you change them to 'ok'.")
    print(f"Open {out_path} in Excel/Sheets. For 'review' rows, change status to 'ok' if the match is right,")
    print("or paste a better YouTube Music link into yt_url (status 'ok'). Then run the 'like' step.")

def write_csv(path: Path, rows):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MATCH_FIELDS, restval="", extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


# --------------------------------------------------------------------------
# Phase 1b: rematch (only the uncertain rows, searched more thoroughly)
# --------------------------------------------------------------------------

def needs_rematch(r):
    if r["status"] in ("review", "not_found"):
        return True
    if r["status"] == "ok":  # karaoke/cover matches that slipped through older versions
        sp = {"title": r["spotify_title"], "artist": r["spotify_artist"]}
        return cover_penalty(sp, r["yt_title"], r["yt_artists"]) > 0 or fan_penalty(sp, r["yt_title"]) > 0
    return False

def cmd_rematch(args):
    path = Path(args.matches)
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    done_path = path.with_name("rematch_done.txt")
    done = set(done_path.read_text().split()) if done_path.exists() else set()
    todo = [r for r in rows if needs_rematch(r) and r["order"] not in done]
    print(f"{len(todo)} rows to re-check (review, not_found, and karaoke/fan matches).")
    if not todo:
        return
    yt = get_client(Path(args.auth))
    print("Reading your existing YouTube Music likes for the duplicate check...")
    existing = fetch_existing_likes(yt)
    existing_ids = {t["videoId"] for t in existing}
    index = {r["order"]: i for i, r in enumerate(rows)}
    C = {"ok": 0, "review": 0, "not_found": 0, "already_liked": 0, "already_liked_other_version": 0}
    with done_path.open("a") as done_f:
        for n, r in enumerate(todo, 1):
            sp = {"title": r["spotify_title"], "artist": r["spotify_artist"],
                  "album": r["spotify_album"], "uri": r["spotify_uri"]}
            res, sc, src = with_retries(best_match_thorough, yt, sp)
            new = make_row(r["order"], sp, res, sc, src, args, existing, existing_ids)
            # never make a row worse: keep the old match if the new one scores lower
            if float(new["score"]) < float(r["score"] or 0) and r["status"] != "ok":
                new = dict(r)
            rows[index[r["order"]]] = new
            C[new["status"]] += 1
            mark = {"ok": "✓", "review": "?", "not_found": "✗",
                    "already_liked": "=", "already_liked_other_version": "≈"}[new["status"]]
            print(f"[{n}/{len(todo)}] {r['status']} -> {mark} {new['status']}  "
                  f"{sp['title']} / {sp['artist']}  ->  {new['yt_title']} / {new['yt_artists']}")
            done_f.write(r["order"] + "\n"); done_f.flush()
            if n % 10 == 0:
                write_csv(path, rows)
            time.sleep(args.delay)
    write_csv(path, rows)
    print("\nRe-check done. " + "  ".join(f"{k}={v}" for k, v in C.items()))


# --------------------------------------------------------------------------
# Phase 2: like
# --------------------------------------------------------------------------

def video_id_from(row):
    url = (row.get("yt_url") or "").strip()
    m = re.search(r"[?&]v=([\w-]{11})", url) or re.search(r"youtu\.be/([\w-]{11})", url)
    if m:
        return m.group(1)
    return (row.get("yt_videoId") or "").strip()

def cmd_like(args):
    in_path = Path(args.matches)
    with in_path.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f)]
    todo = [r for r in rows if r.get("status", "").strip().lower() == "ok" and video_id_from(r)]

    # YouTube Music shows the most recently liked song at the top, so to mirror
    # Spotify (newest at top) we like the OLDEST song first.
    todo.sort(key=lambda r: int(r["order"]))
    if not args.file_is_oldest_first:
        todo.reverse()

    progress_path = in_path.with_name("liked_progress.txt")
    already = set(progress_path.read_text().split()) if progress_path.exists() else set()

    yt = get_client(Path(args.auth))
    try:
        from ytmusicapi.models.content.enums import LikeStatus
        LIKE = LikeStatus.LIKE
    except Exception:
        LIKE = "LIKE"

    print("Checking what's already in your Liked music...")
    try:
        liked = yt.get_liked_songs(limit=10000)
        already |= {t["videoId"] for t in liked.get("tracks", []) if t.get("videoId")}
    except Exception as e:
        print(f"   (couldn't read existing likes: {e} -- continuing)")

    remaining = [r for r in todo if video_id_from(r) not in already]
    print(f"{len(todo)} songs marked ok, {len(todo) - len(remaining)} already liked, "
          f"{len(remaining)} to like.")
    if args.dry_run:
        for r in remaining[:15]:
            print(f"  would like: {r['yt_title']} / {r['yt_artists']}")
        print("Dry run only -- nothing changed.")
        return
    if not remaining:
        return
    if not args.yes:
        if input(f"Like {len(remaining)} songs on YouTube Music now? [y/N] ").strip().lower() != "y":
            print("Cancelled.")
            return

    failures = 0
    with progress_path.open("a") as prog:
        for n, r in enumerate(remaining, 1):
            vid = video_id_from(r)
            try:
                with_retries(yt.rate_song, vid, LIKE)
                prog.write(vid + "\n")
                prog.flush()
                print(f"[{n}/{len(remaining)}] 👍 {r['yt_title']} / {r['yt_artists']}")
                failures = 0
            except Exception as e:
                failures += 1
                print(f"[{n}/{len(remaining)}] ✗ {r['yt_title']}: {e}")
                if failures >= 5:
                    sys.exit("5 failures in a row -- YouTube may be rate-limiting. "
                             "Wait a while and run the same command again; it resumes.")
            time.sleep(args.delay)
    print("\nAll done. Check Library -> Liked music on YouTube Music.")


# --------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--auth", default="browser.json", help="ytmusicapi auth file (default browser.json)")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("match", help="search YouTube Music and write matches.csv")
    m.add_argument("input", help="YourLibrary.json (or a CSV)")
    m.add_argument("--out", default="matches.csv")
    m.add_argument("--ok", type=float, default=0.85, help="score needed for auto 'ok' (default 0.85)")
    m.add_argument("--review", type=float, default=0.6, help="score needed for 'review' (default 0.6)")
    m.add_argument("--delay", type=float, default=0.5, help="seconds between searches")
    m.add_argument("--restart", action="store_true", help="ignore an existing matches.csv")
    m.add_argument("--trust-videos", action="store_true",
                   help="allow matches that are regular videos (not official songs) to be auto-'ok'")
    m.set_defaults(func=cmd_match)

    r = sub.add_parser("rematch", help="re-check review/not_found rows more thoroughly")
    r.add_argument("matches", nargs="?", default="matches.csv")
    r.add_argument("--ok", type=float, default=0.85)
    r.add_argument("--review", type=float, default=0.6)
    r.add_argument("--delay", type=float, default=0.3)
    r.set_defaults(func=cmd_rematch)

    l = sub.add_parser("like", help="thumbs-up every 'ok' row in matches.csv")
    l.add_argument("matches", nargs="?", default="matches.csv")
    l.add_argument("--delay", type=float, default=1.0, help="seconds between likes")
    l.add_argument("--file-is-oldest-first", action="store_true",
                   help="use if your export lists your OLDEST like first (default assumes newest first)")
    l.add_argument("--dry-run", action="store_true")
    l.add_argument("-y", "--yes", action="store_true", help="don't ask for confirmation")
    l.set_defaults(func=cmd_like)

    args = p.parse_args()
    args.func(args)

if __name__ == "__main__":
    main()
