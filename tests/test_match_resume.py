from types import SimpleNamespace

import pytest

from spotify_likes_to_ytmusic import cli
from spotify_likes_to_ytmusic.matches_file import read_matches, write_csv


def match_args(tmp_path, tracks, *, restart=False):
    source = tmp_path / "export.csv"
    source.write_text("title,artist,album,uri\n" + "\n".join(tracks) + "\n", encoding="utf-8")
    return SimpleNamespace(input=source, out=tmp_path / "matches.csv",
                           restart=restart, auth=tmp_path / "unused.json", delay=0,
                           ok=0.9, review=0.5)


def saved(order="0", *, uri=""):
    return dict(order=order, status="ok", spotify_title="Old song", spotify_artist="Artist",
                spotify_album="Album", spotify_uri=uri, yt_videoId="old_match01",
                original_status="review")


def unexpected(*args, **kwargs):
    pytest.fail("An invalid resume should fail before any YouTube call")


@pytest.mark.parametrize(("tracks", "rows"), [
    (["New song,Artist,Album,"], [saved()]),
    (["New song,Artist,Album,", "Old song,Artist,Album,"], [saved()]),
    (["Old song,Artist,Another album,"], [saved()]),
    (["Old song,Artist,Album,spotify:track:other"], [saved(uri="spotify:track:old")]),
    (["Old song,Artist,Album,"], [saved(uri="spotify:track:old")]),
    (["Old song,Artist,Album,"], [saved(), saved()]),
    (["Old song,Artist,Album,"], [saved("1")]),
    (["Old song,Artist,Album,"], [saved("not-an-order")]),
])
def test_bad_resume_preserves_existing_review_file(tmp_path, monkeypatch, tracks, rows):
    args = match_args(tmp_path, tracks)
    write_csv(args.out, rows)
    before = args.out.read_bytes()
    monkeypatch.setattr(cli, "get_client", unexpected)
    with pytest.raises(SystemExit, match=r"Cannot safely resume.*--out.*--restart"):
        cli.cmd_match(args)
    assert args.out.read_bytes() == before


@pytest.mark.parametrize(("first", "uri"), [
    ("Old song,Artist,Album,", ""),
    ("Updated title,Artist,Album,spotify:track:old", "spotify:track:old"),
])
def test_resume_preserves_review_and_searches_only_new_tracks(tmp_path, monkeypatch, first, uri):
    args = match_args(tmp_path, [first, "New song,Artist,Album,"])
    write_csv(args.out, [saved(uri=uri)])
    monkeypatch.setattr(cli, "get_client", lambda path: object())
    monkeypatch.setattr(cli, "fetch_existing_likes", lambda yt: [])
    searched = []
    def search(yt, track):
        searched.append(track["title"])
        return None, 0.0, ""
    monkeypatch.setattr(cli, "best_match", search)
    cli.cmd_match(args)
    old, new = read_matches(args.out)
    assert (old["status"], old["original_status"], old["yt_videoId"]) == ("ok", "review", "old_match01")
    assert new["spotify_title"] == "New song"
    assert searched == ["New song"]


def test_explicit_restart_replaces_old_rows(tmp_path, monkeypatch):
    args = match_args(tmp_path, ["New song,Artist,Album,"], restart=True)
    write_csv(args.out, [saved()])
    monkeypatch.setattr(cli, "get_client", lambda path: object())
    monkeypatch.setattr(cli, "fetch_existing_likes", lambda yt: [])
    monkeypatch.setattr(cli, "best_match", lambda yt, track: (None, 0.0, ""))
    cli.cmd_match(args)
    row, = read_matches(args.out)
    assert row["spotify_title"] == "New song" and row["yt_videoId"] == ""
