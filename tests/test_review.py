"""The review page's server: decisions, undo, links, and access control. Offline (127.0.0.1 only)."""
import csv
import json
import threading
import urllib.error
import urllib.request
from urllib.parse import urlsplit

import pytest

from spotify_likes_to_ytmusic import review as R
from spotify_likes_to_ytmusic.matches_file import write_csv

ROWS = [
    {"order": "0", "status": "ok", "spotify_title": "Auto Song", "spotify_artist": "A", "yt_videoId": "AUTO0000000",
     "yt_url": "https://music.youtube.com/watch?v=AUTO0000000"},
    {"order": "1", "status": "review", "spotify_title": "Unsure Song", "spotify_artist": "B", "yt_videoId": "UNSURE00000",
     "yt_url": "https://music.youtube.com/watch?v=UNSURE00000"},
    {"order": "2", "status": "not_found", "spotify_title": "Missing <b>Song</b>", "spotify_artist": "C"},
    {"order": "3", "status": "already_liked", "spotify_title": "Have It", "spotify_artist": "D", "yt_videoId": "HAVEIT00000"},
]


@pytest.fixture
def site(tmp_path):
    path = tmp_path / "matches.csv"
    write_csv(path, [dict(r) for r in ROWS])
    server, url = R.serve(path)
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    parts = urlsplit(url)
    token = parts.query.split("t=", 1)[1]
    base = f"{parts.scheme}://{parts.netloc}"

    def call(route, body=None, token_value=token, host=None):
        req = urllib.request.Request(base + route, method="POST" if body is not None else "GET",
                                     data=json.dumps(body).encode() if body is not None else None)
        if token_value:
            req.add_header("X-Review-Token", token_value)
        if host:
            req.add_header("Host", host)
        try:
            with urllib.request.urlopen(req, timeout=5) as res:
                raw = res.read()
                return res.status, (json.loads(raw) if res.headers.get_content_type() == "application/json" else raw)
        except urllib.error.HTTPError as e:
            raw = e.read()
            return e.code, (json.loads(raw) if e.headers.get_content_type() == "application/json" else raw)

    call.path, call.url, call.base, call.token = path, url, base, token
    yield call
    server.shutdown()
    server.server_close()


def saved(path):
    return {r["order"]: r for r in csv.DictReader(open(path, encoding="utf-8-sig"))}


def test_rows_lists_only_what_needs_a_look_plus_auto_matches(site):
    status, data = site("/api/rows")
    assert status == 200
    assert [r["order"] for r in data["rows"]] == ["0", "1", "2"]  # already_liked is not shown


def test_skip_then_undo_round_trips_through_the_file(site):
    assert site("/api/decide", {"order": "1", "action": "skip"})[0] == 200
    row = saved(site.path)["1"]
    assert (row["status"], row["original_status"]) == ("skipped", "review")
    site("/api/decide", {"order": "1", "action": "undo"})
    row = saved(site.path)["1"]
    assert (row["status"], row["original_status"]) == ("review", "")


def test_add_marks_ok_so_the_like_step_picks_it_up(site):
    site("/api/decide", {"order": "1", "action": "add"})
    row = saved(site.path)["1"]
    assert row["status"] == "ok" and row["yt_url"].endswith("UNSURE00000")


@pytest.mark.parametrize("link", [
    "https://music.youtube.com/watch?v=dQw4w9WgXcQ&si=abc",
    "https://www.youtube.com/watch?list=PL1&v=dQw4w9WgXcQ",
    "https://youtu.be/dQw4w9WgXcQ?t=3",
    "https://www.youtube.com/shorts/dQw4w9WgXcQ",
    "dQw4w9WgXcQ",
])
def test_pasted_links_in_common_shapes(site, link):
    assert site("/api/decide", {"order": "2", "action": "link", "link": link})[0] == 200
    row = saved(site.path)["2"]
    assert (row["status"], row["yt_url"]) == ("ok", "https://music.youtube.com/watch?v=dQw4w9WgXcQ")


def test_bad_link_is_rejected_and_leaves_the_song_undecided(site):
    status, data = site("/api/decide", {"order": "2", "action": "link", "link": "not a link"})
    assert status == 400 and "doesn't look like a YouTube" in data["error"]
    row = next(r for r in site("/api/rows")[1]["rows"] if r["order"] == "2")
    assert (row["status"], row["original_status"]) == ("not_found", "")


def test_undo_after_a_pasted_link_restores_the_matched_song(site):
    site("/api/decide", {"order": "1", "action": "link", "link": "dQw4w9WgXcQ"})
    site("/api/decide", {"order": "1", "action": "undo"})
    site("/api/decide", {"order": "1", "action": "add"})
    assert saved(site.path)["1"]["yt_url"].endswith("UNSURE00000")


def test_failed_save_changes_nothing(site, monkeypatch):
    def locked(*a, **k):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(R, "write_csv", locked)
    status, data = site("/api/decide", {"order": "1", "action": "skip"})
    assert status == 409 and "Excel" in data["error"]
    row = next(r for r in site("/api/rows")[1]["rows"] if r["order"] == "1")
    assert row["status"] == "review" and not row["original_status"]


def test_requests_without_the_token_are_refused(site):
    assert site("/api/rows", token_value=None)[0] == 403
    assert site("/api/decide", {"order": "1", "action": "skip"}, token_value="wrong")[0] == 403
    assert saved(site.path)["1"]["status"] == "review"


def test_other_host_names_are_refused(site):
    """Blocks DNS-rebinding: a page on evil.example resolving to 127.0.0.1 can't use the API."""
    port = urlsplit(site.base).port
    assert site("/api/rows", host=f"evil.example:{port}")[0] == 403


def test_page_needs_token_in_url_and_carries_it(site):
    assert site("/", token_value=None)[0] == 403
    status, html = site("/?t=" + site.token, token_value=None)
    assert status == 200 and site.token.encode() in html
    assert b"__TOKEN__" not in html


def test_static_assets_are_packaged(site):
    for route in ("/app.js", "/app.css", "/fonts/AtkinsonHyperlegible-Regular.ttf", "/fonts/BarlowCondensed-Bold.ttf"):
        status, body = site(route, token_value=None)
        assert status == 200 and len(body) > 100, route


def test_edits_made_to_the_file_elsewhere_are_kept(site):
    rows = list(csv.DictReader(open(site.path, encoding="utf-8-sig")))
    rows[2]["yt_title"] = "edited in Excel"
    write_csv(site.path, rows)
    site("/api/decide", {"order": "1", "action": "skip"})
    assert saved(site.path)["2"]["yt_title"] == "edited in Excel"


def test_non_ascii_video_ids_are_rejected(site):
    status, _ = site("/api/decide", {"order": "2", "action": "link", "link": "https://youtu.be/ABCDEFGHIJ٣"})
    assert status == 400
    assert saved(site.path)["2"]["original_status"] == ""


def test_add_needs_a_candidate(site):
    status, _ = site("/api/decide", {"order": "2", "action": "add"})
    assert status == 400
    assert saved(site.path)["2"]["status"] == "not_found"


def test_rematch_leaves_reviewed_songs_alone():
    from spotify_likes_to_ytmusic.cli import needs_rematch
    assert needs_rematch({"status": "review", "original_status": ""})
    assert not needs_rematch({"status": "skipped", "original_status": "review"})
    assert not needs_rematch({"status": "ok", "original_status": "review", "spotify_title": "x", "spotify_artist": "y",
                              "yt_title": "x (karaoke)", "yt_artists": "z"})


def set_url(path, order, url):
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
    next(r for r in rows if r["order"] == order)["yt_url"] = url
    write_csv(path, rows)


def saved_bom(path):
    return {r["order"]: r for r in csv.DictReader(open(path, encoding="utf-8-sig"))}


def test_add_after_a_pasted_link_keeps_the_link(site):
    site("/api/decide", {"order": "1", "action": "link", "link": "dQw4w9WgXcQ"})
    site("/api/decide", {"order": "1", "action": "add"})
    assert saved_bom(site.path)["1"]["yt_url"].endswith("dQw4w9WgXcQ")


@pytest.mark.parametrize("order", ["1", "2"])  # with and without a candidate of its own
def test_add_keeps_a_link_pasted_into_the_csv(site, order):
    set_url(site.path, order, "https://youtu.be/dQw4w9WgXcQ")
    assert site("/api/decide", {"order": order, "action": "add"})[0] == 200
    row = saved_bom(site.path)[order]
    assert (row["status"], row["yt_url"]) == ("ok", "https://youtu.be/dQw4w9WgXcQ")


def test_add_refuses_an_unreadable_link(site):
    set_url(site.path, "1", "https://music.youtube.com/playlist?list=PL1")
    status, data = site("/api/decide", {"order": "1", "action": "add"})
    assert status == 400 and "can't be read" in data["error"]
    assert saved_bom(site.path)["1"]["status"] == "review"


def test_skip_then_undo_keeps_a_link_pasted_into_the_csv(site):
    set_url(site.path, "0", "https://youtu.be/dQw4w9WgXcQ")
    site("/api/decide", {"order": "0", "action": "skip"})
    site("/api/decide", {"order": "0", "action": "undo"})
    row = saved_bom(site.path)["0"]
    assert (row["status"], row["yt_url"]) == ("ok", "https://youtu.be/dQw4w9WgXcQ")


@pytest.mark.parametrize("before", ["https://youtu.be/AAAAAAAAAAA", ""])
def test_undo_of_a_page_link_restores_what_was_there(site, before):
    set_url(site.path, "2", before)
    site("/api/decide", {"order": "2", "action": "link", "link": "dQw4w9WgXcQ"})
    site("/api/decide", {"order": "2", "action": "link", "link": "BBBBBBBBBBB"})
    site("/api/decide", {"order": "2", "action": "undo"})
    assert saved_bom(site.path)["2"]["yt_url"] == before


@pytest.mark.parametrize("action", ["skip", "add", "link"])
def test_undo_of_a_link_of_unknown_origin_keeps_it_for_review(site, action):
    rows = list(csv.DictReader(open(site.path, encoding="utf-8-sig")))
    rows[1].update(status="ok", original_status="review", yt_url="https://music.youtube.com/watch?v=dQw4w9WgXcQ")
    write_csv(site.path, rows)
    site("/api/decide", {"order": "1", "action": action, "link": "BBBBBBBBBBB"})
    site("/api/decide", {"order": "1", "action": "undo"})
    row = saved_bom(site.path)["1"]
    kept = "BBBBBBBBBBB" if action == "link" else "dQw4w9WgXcQ"
    assert (row["status"], row["yt_url"]) == ("review", f"https://music.youtube.com/watch?v={kept}")


@pytest.mark.parametrize("was", ["ok", "review"])
def test_undo_never_leaves_an_unknown_link_marked_ok(site, was):
    rows = list(csv.DictReader(open(site.path, encoding="utf-8-sig")))
    rows[1].update(status="skipped", original_status=was, yt_url="https://youtu.be/dQw4w9WgXcQ")
    write_csv(site.path, rows)
    site("/api/decide", {"order": "1", "action": "undo"})
    row = saved_bom(site.path)["1"]
    assert (row["status"], row["yt_url"]) == ("review", "https://youtu.be/dQw4w9WgXcQ")


def test_undo_of_an_old_decision_without_a_pasted_link_restores_ok(site):
    rows = list(csv.DictReader(open(site.path, encoding="utf-8-sig")))
    rows[0].update(status="skipped", original_status="ok")
    write_csv(site.path, rows)
    site("/api/decide", {"order": "0", "action": "undo"})
    assert saved_bom(site.path)["0"]["status"] == "ok"


def as_shown(row):
    return {"order": row["order"],
            "song": [row.get(f) or "" for f in ("spotify_uri", "spotify_title", "spotify_artist", "spotify_album")],
            "match": [row.get(f) or "" for f in ("yt_url", "yt_videoId")]}


@pytest.mark.parametrize("action", ["add", "skip", "link", "undo"])
def test_a_page_left_open_across_a_new_match_asks_for_a_reload(site, action):
    shown = as_shown(saved_bom(site.path)["1"])
    rows = list(csv.DictReader(open(site.path, encoding="utf-8-sig")))
    rows[1].update(spotify_title="Another Song")
    write_csv(site.path, rows)
    before = site.path.read_bytes()
    status, data = site("/api/decide", {**shown, "action": action, "link": "dQw4w9WgXcQ"})
    assert status == 400 and "reload" in data["error"]
    assert site.path.read_bytes() == before


def test_add_after_the_match_changed_asks_for_a_reload(site):
    shown = as_shown(saved_bom(site.path)["1"])
    set_url(site.path, "1", "https://youtu.be/dQw4w9WgXcQ")
    status, data = site("/api/decide", {**shown, "action": "add"})
    assert status == 400 and "reload" in data["error"]
    assert site("/api/decide", {**shown, "action": "skip"})[0] == 200


def test_the_page_sends_what_the_server_checks(site):
    assert site("/api/decide", {**as_shown(saved_bom(site.path)["1"]), "action": "add"})[0] == 200
    script = site("/app.js", token_value=None)[1].decode("utf-8")
    assert "song:" in script and "match:" in script
