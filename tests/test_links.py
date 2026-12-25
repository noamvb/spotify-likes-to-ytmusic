"""Hand-pasted links in matches.csv, and the file's encoding. Offline."""
from types import SimpleNamespace

import pytest

from spotify_likes_to_ytmusic import cli
from spotify_likes_to_ytmusic.matches_file import read_matches, write_csv

VID = "dQw4w9WgXcQ"


@pytest.mark.parametrize("link", [
    VID, f"  {VID} ", f"https://music.youtube.com/watch?v={VID}&si=x", f"youtu.be/{VID}?t=3",
    f"https://www.youtube.com/shorts/{VID}", f"https://youtube.com/live/{VID}?si=x",
    f"https://www.youtube-nocookie.com/embed/{VID}", f"https://www.youtube.com/v/{VID}",
])
def test_every_link_shape_is_read(link):
    assert cli.video_id_from({"yt_url": link, "yt_videoId": "REJECTED000"}) == VID


@pytest.mark.parametrize("link", [
    "https://music.youtube.com/playlist?list=PL123", "https://www.youtube.com/embed/videoseries?list=PL1",
    f"https://youtu.be/{VID}x", "https://music.youtube.com/channel/UC123", "the second one",
])
def test_unreadable_link_never_falls_back_to_the_old_match(link):
    assert cli.video_id_from({"yt_url": link, "yt_videoId": "REJECTED000"}) == ""


def test_like_reports_unreadable_links(tmp_path, monkeypatch, capsys):
    path = tmp_path / "matches.csv"
    write_csv(path, [{"order": "0", "status": "ok", "spotify_title": "Listed Song", "spotify_artist": "A",
                      "yt_videoId": "REJECTED000", "yt_url": "https://music.youtube.com/playlist?list=PL1"}])
    liked = []
    yt = SimpleNamespace(get_liked_songs=lambda limit: {"tracks": []},
                         rate_song=lambda vid, status: liked.append(vid))
    monkeypatch.setattr(cli, "get_client", lambda p: yt)
    cli.cmd_like(SimpleNamespace(matches=path, auth="unused.json", delay=0, yes=True, dry_run=False,
                                 file_is_oldest_first=False))
    out = capsys.readouterr().out
    assert liked == [] and "can't be read" in out and "Listed Song" in out


def test_csv_has_a_bom_for_excel_and_old_files_still_load(tmp_path):
    path = tmp_path / "matches.csv"
    write_csv(path, [{"order": "0", "spotify_title": "Racine carrée"}])
    assert path.read_bytes().startswith(b"\xef\xbb\xbforder,")
    assert read_matches(path)[0]["spotify_title"] == "Racine carrée"
    path.write_bytes(path.read_bytes()[3:])
    row = read_matches(path)[0]
    assert (row["order"], row["spotify_title"]) == ("0", "Racine carrée")
