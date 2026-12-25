"""Decisions made while `match` or `rematch` is running must survive its saves. Offline."""
from types import SimpleNamespace

import pytest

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


# --- the file is no longer usable when the run comes to save --------------------------------

def semicolons(path):
    path.write_bytes(path.read_bytes().replace(b",", b";"))


def emptied(path):
    path.write_bytes(b"")


def half_written(path):
    data = path.read_bytes()
    path.write_bytes(data[:len(data) // 2])


def whole_rows_lost(path):
    path.write_bytes(b"".join(path.read_bytes().splitlines(keepends=True)[:2]))


def cut_in_last_row(path):
    path.write_bytes(path.read_bytes().rstrip(b"\r\n,"))


def not_utf8(path):
    path.write_bytes(path.read_bytes() + "é".encode("cp1252"))


def moved_away(path):
    path.replace(path.with_name("elsewhere.csv"))


DAMAGE = [semicolons, emptied, half_written, whole_rows_lost, cut_in_last_row, not_utf8, moved_away]


def run_match(path):
    source = path.with_name("export.csv")
    source.write_text("title,artist,uri\n" + "".join(f"T{i},Artist,spotify:track:T{i}\n" for i in range(8)),
                      encoding="utf-8")
    cli.cmd_match(SimpleNamespace(input=source, out=path, restart=False, auth="unused.json",
                                  delay=0, ok=0.85, review=0.6))


def run_rematch(path):
    cli.cmd_rematch(SimpleNamespace(matches=path, auth="unused.json", delay=0, ok=0.85, review=0.6))


def check_set_aside(path, stopped, before):
    message = str(stopped.value.code)
    side = path.with_name("matches-unsaved-results.csv")
    assert path.name in message and side.name in message
    assert (path.read_bytes() if path.exists() else None) == before
    assert [r["spotify_title"] for r in read_matches(side)] == [f"T{i}" for i in range(8)]


@pytest.mark.parametrize("damage", DAMAGE)
@pytest.mark.parametrize("run, rows", [(run_rematch, 8), (run_match, 3)])
def test_an_unusable_file_is_left_alone_and_results_go_beside_it(tmp_path, monkeypatch, damage, run, rows):
    path = tmp_path / "matches.csv"
    write_csv(path, [row(i, f"T{i}") for i in range(rows)])
    after = []

    def search(yt, track):
        if track["title"] == "T7":
            damage(path)
            after.append(path.read_bytes() if path.exists() else None)
        return None, 0.0, ""
    stub(monkeypatch, search)
    with pytest.raises(SystemExit) as stopped:
        run(path)
    check_set_aside(path, stopped, after[0])
    assert not (tmp_path / "rematch_done.txt").exists() or not (tmp_path / "rematch_done.txt").read_text()


@pytest.mark.parametrize("run, rows", [(run_rematch, 8), (run_match, 3)])
def test_a_locked_file_ends_the_same_way(tmp_path, monkeypatch, run, rows):
    path = tmp_path / "matches.csv"
    write_csv(path, [row(i, f"T{i}") for i in range(rows)])
    before = path.read_bytes()
    stub(monkeypatch, lambda yt, track: (None, 0.0, ""))
    real = cli.write_csv

    def locked(target, out):
        if target == path:
            raise PermissionError(13, "Permission denied")
        real(target, out)
    monkeypatch.setattr(cli, "write_csv", locked)
    with pytest.raises(SystemExit) as stopped:
        run(path)
    check_set_aside(path, stopped, before)
    with pytest.raises(SystemExit):  # an earlier results file is not overwritten
        run(path)
    assert path.with_name("matches-unsaved-results-2.csv").exists()


def test_a_file_sorted_during_the_run_is_still_accepted(tmp_path, monkeypatch):
    path = tmp_path / "matches.csv"
    write_csv(path, [row(i, f"T{i}") for i in range(8)])

    def search(yt, track):
        if track["title"] == "T7":
            write_csv(path, read_matches(path)[::-1])
        return None, 0.0, ""
    stub(monkeypatch, search)
    run_rematch(path)
    assert [r["status"] for r in read_matches(path)] == ["not_found"] * 8
