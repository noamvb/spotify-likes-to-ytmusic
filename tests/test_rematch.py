"""`rematch`: what it remembers between runs, and what it never touches. Offline."""
from types import SimpleNamespace

import pytest

from spotify_likes_to_ytmusic import cli
from spotify_likes_to_ytmusic.matches_file import read_matches, write_csv


def row(order, title, *, status="review", uri=None, score="0.5", vid="", url=None, yt_title=""):
    return dict(order=order, status=status, score=score, spotify_title=title, spotify_artist="Artist",
                spotify_album="", spotify_uri=f"spotify:track:{title}" if uri is None else uri,
                yt_title=yt_title, yt_videoId=vid,
                yt_url=(f"https://music.youtube.com/watch?v={vid}" if vid else "") if url is None else url)


@pytest.fixture
def rematch(tmp_path, monkeypatch):
    path = tmp_path / "matches.csv"
    searched = []
    monkeypatch.setattr(cli, "get_client", lambda p: object())
    monkeypatch.setattr(cli, "fetch_existing_likes", lambda yt: [])
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)

    def search(yt, track):
        searched.append(track["title"])
        return None, 0.0, ""
    monkeypatch.setattr(cli, "best_match_thorough", search)

    def run(rows=None):
        if rows is not None:
            write_csv(path, rows)
        searched.clear()
        cli.cmd_rematch(SimpleNamespace(matches=path, auth="unused.json", delay=0, ok=0.85, review=0.6))
        return list(searched)
    run.path = path
    return run


def test_a_failed_save_marks_nothing_done(rematch, monkeypatch):
    real = cli.write_csv

    def locked(*a):
        raise PermissionError(13, "Permission denied")
    rows = [row("0", "One"), row("1", "Two")]
    write_csv(rematch.path, rows)
    monkeypatch.setattr(cli, "write_csv", locked)
    with pytest.raises(PermissionError):
        rematch()
    monkeypatch.setattr(cli, "write_csv", real)
    assert rematch() == ["One", "Two"]


def test_a_killed_run_only_skips_rows_that_were_saved(rematch, monkeypatch):
    def search(yt, track):
        if track["title"] == "T12":
            raise KeyboardInterrupt
        return None, 0.0, ""
    good = cli.best_match_thorough
    monkeypatch.setattr(cli, "best_match_thorough", search)
    with pytest.raises(KeyboardInterrupt):
        rematch([row(str(i), f"T{i}") for i in range(15)])
    monkeypatch.setattr(cli, "best_match_thorough", good)
    assert rematch() == ["T10", "T11", "T12", "T13", "T14"]


@pytest.mark.parametrize("uri", [None, ""])
def test_done_rows_are_remembered_by_song_not_position(rematch, uri):
    assert rematch([row("0", "Old song", uri=uri)]) == ["Old song"]
    assert rematch() == []
    assert rematch([row("0", "New song", uri=uri), row("1", "Old song", uri=uri)]) == ["New song"]


@pytest.mark.parametrize(("out", "restart"), [("matches.csv", True), ("new-export.csv", False)])
def test_restart_or_a_new_matches_file_forgets_what_was_done(rematch, tmp_path, monkeypatch, out, restart):
    assert rematch([row("0", "Song")]) == ["Song"]
    source = tmp_path / "export.csv"
    source.write_text("title,artist,uri\nSong,Artist,spotify:track:Song\n", encoding="utf-8")
    monkeypatch.setattr(cli, "best_match", lambda yt, track: (None, 0.0, ""))
    cli.cmd_match(SimpleNamespace(input=source, out=tmp_path / out, restart=restart, auth="unused.json",
                                  delay=0, ok=0.85, review=0.6))
    rematch.path = tmp_path / out
    write_csv(rematch.path, [row("0", "Song")])
    assert rematch() == ["Song"]


@pytest.mark.parametrize("approved", [
    # approved by changing status in the CSV: it scored too low to have been automatic
    row("0", "Song", status="ok", score="0.45", vid="a" * 11, yt_title="Song (karaoke)"),
    # a pasted link, approved or not yet
    row("0", "Song", status="ok", score="0.9", vid="a" * 11, yt_title="Song (karaoke)",
        url="https://youtu.be/bbbbbbbbbbb"),
    row("0", "Song", status="review", vid="a" * 11, url="https://youtu.be/bbbbbbbbbbb"),
    row("0", "Song", status="not_found", url="https://example.com/unreadable"),
])
def test_rows_touched_by_hand_are_never_replaced(rematch, approved):
    assert rematch([approved]) == []
    assert read_matches(rematch.path)[0]["yt_url"] == approved["yt_url"]


def test_automatic_karaoke_matches_are_still_rechecked(rematch):
    assert rematch([row("0", "Song", status="ok", score="0.95", vid="a" * 11,
                        yt_title="Song (karaoke)")]) == ["Song"]
