"""Decisions made while `match` or `rematch` is running must survive its saves. Offline."""
from types import SimpleNamespace

from spotify_likes_to_ytmusic import cli
from spotify_likes_to_ytmusic.matches_file import read_matches, write_csv


def row(order, title, **extra):
    return dict(order=str(order), status="review", score="0", spotify_title=title, spotify_artist="Artist",
                spotify_uri=f"spotify:track:{title}", **extra)


def edit(path, order, **changes):
    rows = read_matches(path)
    rows[order].update(changes)
    write_csv(path, rows)


def stub(monkeypatch, search):
    monkeypatch.setattr(cli, "get_client", lambda p: object())
    monkeypatch.setattr(cli, "fetch_existing_likes", lambda yt: [])
    monkeypatch.setattr(cli.time, "sleep", lambda s: None)
    monkeypatch.setattr(cli, "best_match", search)
    monkeypatch.setattr(cli, "best_match_thorough", search)


def test_rematch_keeps_what_was_decided_while_it_ran(tmp_path, monkeypatch):
    path = tmp_path / "matches.csv"
    write_csv(path, [row(i, f"T{i}") for i in range(15)])

    def search(yt, track):
        if track["title"] == "T12":  # after the first save: one row already saved, one not yet reached
            edit(path, 2, status="skipped", original_status="review")
            edit(path, 11, status="ok", original_status="review")
            edit(path, 14, yt_url="https://youtu.be/bbbbbbbbbbb")
        return None, 0.0, ""
    stub(monkeypatch, search)
    cli.cmd_rematch(SimpleNamespace(matches=path, auth="unused.json", delay=0, ok=0.85, review=0.6))
    rows = read_matches(path)
    assert (rows[2]["status"], rows[2]["original_status"]) == ("skipped", "review")
    assert (rows[11]["status"], rows[11]["original_status"]) == ("ok", "review")
    assert rows[14]["yt_url"] == "https://youtu.be/bbbbbbbbbbb"
    assert rows[13]["status"] == "not_found" and len(rows) == 15
    done = (tmp_path / "rematch_done.txt").read_text(encoding="utf-8").split()
    assert "spotify:track:T13" in done and "spotify:track:T14" not in done


def test_resumed_match_keeps_what_was_decided_while_it_ran(tmp_path, monkeypatch):
    path, source = tmp_path / "matches.csv", tmp_path / "export.csv"
    source.write_text("title,artist,uri\n" + "".join(f"T{i},Artist,spotify:track:T{i}\n" for i in range(25)),
                      encoding="utf-8")
    write_csv(path, [row(i, f"T{i}") for i in range(3)])

    def search(yt, track):
        if track["title"] == "T5":  # before the first save
            edit(path, 1, status="skipped", original_status="review")
        if track["title"] == "T15":  # a row this run added, decided before the next save
            edit(path, 4, status="skipped", original_status="not_found")
        return None, 0.0, ""
    stub(monkeypatch, search)
    cli.cmd_match(SimpleNamespace(input=source, out=path, restart=False, auth="unused.json",
                                  delay=0, ok=0.85, review=0.6))
    rows = read_matches(path)
    assert [rows[1]["status"], rows[4]["status"]] == ["skipped", "skipped"]
    assert len(rows) == 25
