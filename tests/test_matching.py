"""Matching rules. Every case here is a real mismatch seen on a 941-song library."""
import pytest

from spotify_likes_to_ytmusic import cli as T


def res(title, *artists, vid="x" * 11):
    return {"title": title, "artists": [{"name": a} for a in artists], "videoId": vid}


def sp(title, artist, album=""):
    return {"title": title, "artist": artist, "album": album, "uri": ""}


# --- things that must score as good matches -------------------------------------------

@pytest.mark.parametrize("s, r", [
    (sp("Here Comes The Sun - Remastered 2009", "The Beatles"), res("Here Comes The Sun", "The Beatles")),
    (sp("Get Lucky (feat. Pharrell Williams)", "Daft Punk"),
     res("Get Lucky (feat. Pharrell Williams and Nile Rodgers)", "Daft Punk", "Pharrell Williams")),
    (sp("PROMOTION", "¥$"), res("PROMOTION", "¥$", "Kanye West", "Ty Dolla $ign")),  # symbol-only artist name
    (sp("CUP FULL", "21 Savage"), res("CUP FULL (Official Audio)", "21 Savage")),      # official suffix
])
def test_good_matches(s, r):
    assert T.score_result(s, r) >= 0.85


# --- things that must NOT be accepted -------------------------------------------------

@pytest.mark.parametrize("s, r", [
    # karaoke uploads credit the real artist ("Made famous by ...")
    (sp("Billionaire (feat. Bruno Mars)", "Travie McCoy"),
     res("Billionaire (feat. Bruno Mars)", "Dj Tobe", "Made famous by Travie McCoy")),
    (sp("Feel Good Inc.", "Gorillaz"), res("Feel Good Inc In the Style of Gorillaz", "Sunfly Karaoke")),
    (sp("Get Lucky", "Daft Punk"), res("Get Lucky [Originally Performed by Daft Punk]", "Sunfly House Band")),
    # fan lyric / translation / edit uploads
    (sp("National Treasures", "Drake"), res("Drake - National Treasures (Lyrics)", "Mr_Madex")),
    (sp("ALL RED", "Playboi Carti"), res("Playboi Carti - ALL RED (slowed + reverb)", "OnlyMusic")),
    (sp("eternal sunshine", "Ariana Grande"), res("eternal sunshine (label reactions)", "Ariana Grande")),
])
def test_bad_matches_rejected(s, r):
    assert T.score_result(s, r) < 0.85 or not T.is_official_video(s, r)


def test_fan_channel_named_after_artist_is_not_official():
    s = sp("Can't Stop", "Red Hot Chili Peppers")
    assert not T.is_official_video(s, res("Can't Stop", "Red Hot Chili Peppers Argentina"))
    assert T.is_official_video(s, res("Can't Stop", "Red Hot Chili Peppers"))


def test_same_title_different_artist_is_not_a_duplicate():
    existing = [res("Hello", "Lionel Richie")]
    assert T.find_existing_like(sp("Hello", "Adele"), existing) is None


def test_other_version_of_liked_song_is_flagged():
    existing = [res("Here Comes The Sun (Official Video)", "The Beatles")]
    assert T.find_existing_like(sp("Here Comes The Sun - Remastered 2009", "The Beatles"), existing)
