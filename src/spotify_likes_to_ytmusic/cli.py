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

Auth:  run the "login" step once; it saves browser.json (ytmusicapi browser auth).
"""

import argparse
import csv
import sys
import time
from collections import Counter
from pathlib import Path

from . import matching
from .matching import (  # noqa: F401  (re-exported for tests and callers)
    COVER_MARKERS, FAN_MARKERS, MATCH_FIELDS, OFFICIAL_SUFFIX, VERSION_WORDS,
    best_match, best_match_thorough, clean_title, cover_penalty, fan_penalty,
    find_existing_like, is_official_video, make_row, norm, score_result, sim,
    strip_accents, version_penalty,
)
from .login import cmd_login
from .matches_file import read_matches, write_csv
from .review import cmd_review, row_video_id
from .spotify_export import load_spotify_tracks
from .ytm import fetch_existing_likes, get_client, with_retries  # noqa: F401


# --------------------------------------------------------------------------
# Phase 1: match
# --------------------------------------------------------------------------

def resume_matches(out_path, tracks):
    """Only reuse a saved row if it still identifies the track at that position."""
    done = {}
    for row in read_matches(out_path):
        key = row.get("order") or ""
        try:
            index = int(key)
        except ValueError:
            index = -1
        if key != str(index) or not 0 <= index < len(tracks) or key in done:
            break
        track = tracks[index]
        saved_uri = (row.get("spotify_uri") or "").strip()
        source_uri = (track.get("uri") or "").strip()
        if saved_uri or source_uri:
            same_track = saved_uri == source_uri
        else:
            same_track = all(
                (row.get("spotify_" + field) or "").strip() == (track.get(field) or "").strip()
                for field in ("title", "artist", "album")
            )
        if not same_track:
            break
        done[key] = row
    else:
        return done

    sys.exit(
        f"Cannot safely resume from {out_path}: a saved row does not match this input "
        f"(order {key!r}). The file was not changed. Use --out with a new filename, or "
        "use --restart to deliberately replace the existing matches."
    )


def snapshot(row):
    """A row as it reads back from the file."""
    return tuple("" if row.get(f) is None else str(row.get(f)) for f in MATCH_FIELDS)

def song_key(r):
    """Which song a row is about, wherever it sits in the file."""
    key = r.get("spotify_uri") or "\t".join(
        r.get("spotify_" + field) or "" for field in ("title", "artist", "album"))
    return " ".join(key.splitlines())

class CannotSave(Exception):
    pass

def read_before_save(path, columns, songs):
    """The file as it is now, refused unless it is still the whole table this run knows:
    every one of `columns`, and every song in `songs` (song_key -> how many rows)."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows, found = list(reader), set(reader.fieldnames or [])
    except FileNotFoundError:
        raise CannotSave("it is no longer there")
    except OSError:
        raise CannotSave("it can't be opened (is it open in Excel?)")
    except (UnicodeError, csv.Error):
        raise CannotSave("it can no longer be read as a UTF-8 CSV")
    if not columns <= found:
        raise CannotSave("its columns have changed (was it saved with ';' between them?)")
    if any(r[column] is None for r in rows for column in columns):
        raise CannotSave("a row in it is cut short")
    missing = songs - Counter(map(song_key, rows))
    if missing:
        raise CannotSave(f"{sum(missing.values())} songs are missing from it")
    return rows

def replace_file(path, rows):
    try:
        write_csv(path, rows)
    except OSError:
        raise CannotSave("it can't be written (is it open in Excel?)")

def set_aside(path, rows, reason):
    """Keep this run's results in a new file beside `path`, and stop with an error."""
    side, n = path.with_name(f"{path.stem}-unsaved-results.csv"), 1
    while side.exists():
        n += 1
        side = path.with_name(f"{path.stem}-unsaved-results-{n}.csv")
    try:
        write_csv(side, rows)
    except OSError as e:
        sys.exit(f"\nCouldn't save to {path}: {reason}. It was left as it is, and {side} couldn't "
                 f"be written either ({e.strerror}).")
    sys.exit(f"\nCouldn't save to {path}: {reason}. It was left as it is.\n"
             f"This run's results are in {side} instead.")

def save_matches(path, rows, seen, columns):
    """Write a `match` run's rows, keeping any that were decided or edited in the file since this
    run last read or wrote them (`seen`: order -> snapshot). Returns what was written."""
    out, ours = [], {}
    try:
        current = {}
        if seen:  # otherwise there is nothing of ours in the file yet
            songs = Counter(song_key(dict(zip(MATCH_FIELDS, row))) for row in seen.values())
            current = {r.get("order"): r for r in read_before_save(path, columns, songs)}
        for row in rows:
            key = row["order"]
            theirs = current.get(key)
            if key in seen and theirs is not None and snapshot(theirs) != seen[key]:
                out.append(theirs)
            else:
                out.append(row)
                ours[key] = snapshot(row)
        replace_file(path, out)
    except CannotSave as e:
        set_aside(path, rows, e)
    seen.update(ours)
    return out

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
        done = resume_matches(out_path, tracks)
        print(f"Resuming: {len(done)} already matched in {out_path}")
    rematch_log = out_path.with_name("rematch_done.txt")
    if not done and rematch_log.exists():  # starting afresh: every song may be re-checked again
        rematch_log.write_text("", encoding="utf-8")

    yt = get_client(Path(args.auth))
    print("Reading your existing YouTube Music likes for the duplicate check...")
    existing = fetch_existing_likes(yt)
    existing_ids = {t["videoId"] for t in existing}
    print(f"   {len(existing)} songs already liked")
    rows = []
    seen = {key: snapshot(row) for key, row in done.items()}
    columns = set(MATCH_FIELDS)
    if done:
        columns &= set(next(iter(done.values())))
    for i, sp in enumerate(tracks):
        key = str(i)
        if key in done:
            rows.append(done[key])
            continue
        res, sc, src = with_retries(best_match, yt, sp)
        # Safety check: if "songs" search never returns anything, YouTube Music is giving
        # us a degraded/signed-out view and matches would all be random video uploads.
        if matching.SONG_SEARCHES >= 8 and matching.EMPTY_SONG_SEARCHES == matching.SONG_SEARCHES:
            save_matches(out_path, rows, seen, columns)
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
            save_matches(out_path, rows, seen, columns)
        time.sleep(args.delay)

    rows = save_matches(out_path, rows, seen, columns)
    counts = {s: sum(1 for r in rows if r["status"] == s)
              for s in ("ok", "review", "not_found", "already_liked", "already_liked_other_version")}
    print("\nDone. " + "  ".join(f"{k}={v}" for k, v in counts.items()))
    if counts["already_liked_other_version"]:
        print("'already_liked_other_version' rows are skipped unless you change them to 'ok'.")
    print(f"Open {out_path} in Excel/Sheets. For 'review' rows, change status to 'ok' if the match is right,")
    print("or paste a better YouTube Music link into yt_url (status 'ok'). Then run the 'like' step.")

# --------------------------------------------------------------------------
# Phase 1b: rematch (only the uncertain rows, searched more thoroughly)
# --------------------------------------------------------------------------

def needs_rematch(r, ok=0.85):
    if r.get("original_status"):  # decided by the user on the review page: never re-search
        return False
    url = (r.get("yt_url") or "").strip()
    if url and url != f"https://music.youtube.com/watch?v={r.get('yt_videoId')}":  # edited by hand
        return False
    if r["status"] in ("review", "not_found"):
        return True
    if r["status"] == "ok":  # karaoke/cover matches that slipped through older versions
        try:
            score = float(r.get("score") or 0)
        except ValueError:
            return False
        if score < ok:  # too low to have been automatic, so it was approved by hand
            return False
        sp = {"title": r["spotify_title"], "artist": r["spotify_artist"]}
        return cover_penalty(sp, r["yt_title"], r["yt_artists"]) > 0 or fan_penalty(sp, r["yt_title"]) > 0
    return False

def cmd_rematch(args):
    path = Path(args.matches)
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    done_path = path.with_name("rematch_done.txt")
    done = set(done_path.read_text(encoding="utf-8").split("\n")) if done_path.exists() else set()
    todo = [r for r in rows if needs_rematch(r, args.ok) and song_key(r) not in done]
    print(f"{len(todo)} rows to re-check (review, not_found, and karaoke/fan matches).")
    if not todo:
        return
    yt = get_client(Path(args.auth))
    print("Reading your existing YouTube Music likes for the duplicate check...")
    existing = fetch_existing_likes(yt)
    existing_ids = {t["videoId"] for t in existing}
    C = {"ok": 0, "review": 0, "not_found": 0, "already_liked": 0, "already_liked_other_version": 0}
    seen = {r["order"]: snapshot(r) for r in rows}
    pending = {}  # order -> re-checked row that is not in the saved file yet

    columns = set(MATCH_FIELDS) & set(rows[0])
    songs = Counter(map(song_key, rows))
    latest = rows  # the file as last read or written

    def save():
        # start from the file as it is now: the review page may have changed it since we read it
        nonlocal latest
        out, applied = [], []
        try:
            for current in read_before_save(path, columns, songs):
                key = current.get("order")
                if key in pending and snapshot(current) == seen.get(key):
                    out.append(pending[key])
                    applied.append(pending[key])
                else:
                    out.append(current)
            replace_file(path, out)
        except CannotSave as e:
            set_aside(path, [pending.get(r["order"], r) for r in latest], e)
        latest = out
        seen.update((r["order"], snapshot(r)) for r in applied)
        with done_path.open("a", encoding="utf-8") as f:
            f.writelines(song_key(r) + "\n" for r in applied)
        if len(applied) < len(pending):
            print(f"   {len(pending) - len(applied)} rows changed while this ran were left as they are.")
        pending.clear()

    for n, r in enumerate(todo, 1):
        sp = {"title": r["spotify_title"], "artist": r["spotify_artist"],
              "album": r["spotify_album"], "uri": r["spotify_uri"]}
        res, sc, src = with_retries(best_match_thorough, yt, sp)
        new = make_row(r["order"], sp, res, sc, src, args, existing, existing_ids)
        # never make a row worse: keep the old match if the new one scores lower
        if float(new["score"]) < float(r["score"] or 0) and r["status"] != "ok":
            new = dict(r)
        C[new["status"]] += 1
        mark = {"ok": "✓", "review": "?", "not_found": "✗",
                "already_liked": "=", "already_liked_other_version": "≈"}[new["status"]]
        print(f"[{n}/{len(todo)}] {r['status']} -> {mark} {new['status']}  "
              f"{sp['title']} / {sp['artist']}  ->  {new['yt_title']} / {new['yt_artists']}")
        pending[r["order"]] = new
        if n % 10 == 0:
            save()
        time.sleep(args.delay)
    save()
    print("\nRe-check done. " + "  ".join(f"{k}={v}" for k, v in C.items()))


# --------------------------------------------------------------------------
# Phase 2: like
# --------------------------------------------------------------------------

video_id_from = row_video_id

def cmd_like(args):
    in_path = Path(args.matches)
    with in_path.open(encoding="utf-8-sig", newline="") as f:
        rows = [r for r in csv.DictReader(f)]
    approved = [r for r in rows if r.get("status", "").strip().lower() == "ok"]
    todo = [r for r in approved if video_id_from(r)]
    unreadable = [r for r in approved if not video_id_from(r) and (r.get("yt_url") or "").strip()]
    if unreadable:
        print(f"{len(unreadable)} songs marked ok have a link that can't be read, so they will NOT be liked."
              "\nPaste the address of the song's own page into yt_url (or use the review page):")
        for r in unreadable:
            print(f"  - {r.get('spotify_title', '')} / {r.get('spotify_artist', '')}")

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

    g = sub.add_parser("login", help="log in to YouTube Music by pasting browser request headers")
    g.add_argument("--headers-file", help="read the copied request headers from this file instead of pasting")
    g.add_argument("--force", action="store_true", help="replace an existing auth file without asking")
    g.add_argument("--no-check", action="store_true", help="don't test the login with YouTube Music")
    g.set_defaults(func=cmd_login)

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

    v = sub.add_parser("review", help="open a page in your browser to decide the uncertain matches")
    v.add_argument("matches", nargs="?", default="matches.csv")
    v.add_argument("--port", type=int, default=0, help="port to serve on (default: any free port)")
    v.add_argument("--no-browser", action="store_true", help="print the address instead of opening it")
    v.set_defaults(func=cmd_review)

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
