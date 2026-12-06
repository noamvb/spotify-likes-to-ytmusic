"""End-to-end match -> like flow against a fake YouTube Music client (no network)."""
import csv
import json
import sys

import pytest

from spotify_likes_to_ytmusic import cli as T

LIBRARY = {"tracks": [
    {"artist": "The Beatles", "album": "Abbey Road", "track": "Here Comes The Sun - Remastered 2009", "uri": "spotify:track:1"},
    {"artist": "Daft Punk", "album": "RAM", "track": "Get Lucky (feat. Pharrell Williams)", "uri": "spotify:track:2"},
    {"artist": "Some Obscure Band", "album": "x", "track": "Nonexistent Song", "uri": "spotify:track:3"},
    {"artist": "Stromae", "album": "Racine carrée", "track": "Formidable", "uri": "spotify:track:4"},
]}

SEARCH = {
    "songs": {
        "Here Comes The Sun - Remastered 2009 The Beatles": [
            {"title": "Here Comes The Sun (Live)", "artists": [{"name": "The Beatles"}], "videoId": "LIVE0000000"},
            {"title": "Here Comes The Sun", "artists": [{"name": "The Beatles"}], "videoId": "HCTS0000000"}],
        "Get Lucky (feat. Pharrell Williams) Daft Punk": [
            {"title": "Get Lucky (feat. Pharrell Williams and Nile Rodgers)",
             "artists": [{"name": "Daft Punk"}], "videoId": "LUCKY000000"}],
        "Formidable Stromae": [{"title": "Formidable", "artists": [{"name": "Stromae"}], "videoId": "FORMI000000"}],
    },
    "videos": {"Nonexistent Song Some Obscure Band": [
        {"title": "Random vlog", "artists": [{"name": "Vlogger"}], "videoId": "VLOG0000000"}]},
}


class FakeYT:
    def __init__(self):
        self.liked = []
        self.existing = [{"videoId": "FORMI000000", "title": "Formidable", "artists": [{"name": "Stromae"}]}]

    def search(self, q, filter, limit):
        return SEARCH[filter].get(q, [])

    def get_liked_songs(self, limit):
        return {"tracks": self.existing}

    def rate_song(self, vid, status):
        self.liked.append(vid)


@pytest.fixture
def run(tmp_path, monkeypatch):
    yt = FakeYT()
    monkeypatch.setattr(T, "get_client", lambda p: yt)
    monkeypatch.setattr(T.time, "sleep", lambda s: None)
    monkeypatch.chdir(tmp_path)
    (tmp_path / "YourLibrary.json").write_text(json.dumps(LIBRARY), encoding="utf-8")

    def _run(*argv):
        monkeypatch.setattr(sys, "argv", ["x", *argv])
        T.main()
    _run.yt = yt
    return _run


def test_match_then_like(run):
    run("match", "YourLibrary.json", "--delay", "0")
    rows = {r["spotify_uri"]: r for r in csv.DictReader(open("matches.csv", encoding="utf-8"))}
    assert rows["spotify:track:1"]["yt_videoId"] == "HCTS0000000"   # studio version, not Live
    assert rows["spotify:track:3"]["status"] == "not_found"
    assert rows["spotify:track:4"]["status"] == "already_liked"

    run("like", "--delay", "0", "-y")
    # oldest first so YouTube Music shows the newest at the top; already-liked skipped
    assert run.yt.liked == ["LUCKY000000", "HCTS0000000"]

    run.yt.liked.clear()
    run("like", "--delay", "0", "-y")
    assert run.yt.liked == []  # resumable: nothing liked twice
