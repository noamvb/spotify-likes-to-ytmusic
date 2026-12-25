"""Matching rules. Every case here is a real mismatch seen on a 941-song library."""
from types import SimpleNamespace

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


# --- versions: a remix / live / acoustic track is only auto-matched to the same kind ----

def status_of(s, r, existing=(), src="songs"):
    args = SimpleNamespace(ok=0.85, review=0.6)
    return T.make_row("0", s, r, T.score_result(s, r), src, args,
                      list(existing), {t["videoId"] for t in existing})["status"]


@pytest.mark.parametrize("s, r", [
    (sp("One More Time - Tiesto Remix", "Daft Punk"), res("One More Time", "Daft Punk")),
    (sp("Hotel California - Live On MTV, 1994", "Eagles"), res("Hotel California", "Eagles")),
    (sp("Layla - Acoustic Version", "Eric Clapton"), res("Layla", "Eric Clapton")),
    (sp("Creep - Acoustic", "Radiohead"), res("Creep", "Radiohead")),
    (sp("Jolene - Demo", "Dolly Parton"), res("Jolene", "Dolly Parton")),
    (sp("Teardrop - Instrumental", "Massive Attack"), res("Teardrop", "Massive Attack")),
    (sp("Breathe (Live)", "Pink Floyd", "Pulse"),
     {**res("Breathe", "Pink Floyd"), "album": {"name": "Pulse"}}),
    (sp("Yellow", "Coldplay"), res("Yellow (Live)", "Coldplay")),
    (sp("One More Time - Tiesto Remix", "Daft Punk"), res("One More Time (Club Remix)", "Daft Punk")),
    (sp("One More Time - Club Mix", "Daft Punk"), res("One More Time (Dub Mix)", "Daft Punk")),
    (sp("Style (Taylor's Version)", "Taylor Swift"), res("Style", "Taylor Swift")),
    (sp("Style", "Taylor Swift"), res("Style (Taylor's Version)", "Taylor Swift")),
    (sp("Hurt - Piano Version", "Johnny Cash"), res("Hurt", "Johnny Cash")),
])
def test_another_version_goes_to_review(s, r):
    assert status_of(s, r) == "review"


@pytest.mark.parametrize("s, r", [
    (sp("One More Time - Tiesto Remix", "Daft Punk"), res("One More Time (Tiesto Remix)", "Daft Punk")),
    (sp("Layla - Acoustic Version", "Eric Clapton"), res("Layla (Acoustic)", "Eric Clapton")),
    (sp("Creep - Acoustic", "Radiohead"), res("Creep (Acoustic Version)", "Radiohead")),
    (sp("Live and Let Die", "Wings"), res("Live And Let Die", "Wings")),
    (sp("Heroes - 2017 Remaster", "David Bowie"), res("Heroes", "David Bowie")),
    (sp("Heroes", "David Bowie"), res("Heroes (Remastered 2017)", "David Bowie")),
    (sp("Starboy - Radio Edit", "The Weeknd"), res("Starboy", "The Weeknd")),
    (sp("Starboy", "The Weeknd"), res("Starboy (Radio Edit)", "The Weeknd")),
    (sp("Africa - Single Version", "Toto"), res("Africa", "Toto")),
    (sp("Africa", "Toto"), res("Africa (Deluxe Version)", "Toto")),
    (sp("Style (Taylor's Version)", "Taylor Swift"), res("Style (Taylor's Version)", "Taylor Swift")),
    (sp("Let It Be - Remastered", "The Beatles"), res("Let It Be (Official HD Video)", "The Beatles")),
])
def test_same_recording_still_matches(s, r):
    assert status_of(s, r) == "ok"


def test_search_prefers_the_asked_for_version():
    s = sp("One More Time - Tiesto Remix", "Daft Punk")
    original = res("One More Time", "Daft Punk")
    remix = res("One More Time (Tiesto Remix)", "Daft Punk")
    assert T.score_result(s, remix) > T.score_result(s, original)


def test_liked_original_does_not_swallow_the_remix():
    liked = res("One More Time", "Daft Punk")
    assert status_of(sp("One More Time - Tiesto Remix", "Daft Punk"), liked, [liked]) != "already_liked"


# --- a title that is only part of another title is never automatic ----------------------

PARTIAL = [("Stay", "Stay With Me"), ("Love", "Fake Love"), ("Home", "Homecoming"),
           ("Stay With Me", "Stay"), ("Love Story", "Love Story 2")]


@pytest.mark.parametrize("wanted, found", PARTIAL)
def test_partial_title_is_not_auto_matched(wanted, found):
    assert status_of(sp(wanted, "Artist"), res(found, "Artist")) != "ok"


@pytest.mark.parametrize("wanted, found", PARTIAL)
def test_partial_title_is_not_already_liked(wanted, found):
    assert T.find_existing_like(sp(wanted, "Artist"), [res(found, "Artist")]) is None


def test_partial_title_with_a_liked_video_id_is_still_reviewed():
    liked = res("Stay With Me", "Artist")
    assert status_of(sp("Stay", "Artist"), liked, [liked]) != "already_liked"


@pytest.mark.parametrize("liked", ["Yellow (Live)", "Coldplay - Yellow (Official Video)", "Yellow - Acoustic"])
def test_liked_other_versions_are_still_flagged(liked):
    assert T.find_existing_like(sp("Yellow", "Coldplay"), [res(liked, "Coldplay")])


# --- "from ..." parts, edition marks, part numbers, other scripts ------------------------

@pytest.mark.parametrize("found", [
    "Golden Days (From The Live Album)", "Golden Days - From The Remix EP",
    "Golden Days (from the acoustic sessions)", "Golden Days - Extended Version",
    'Golden Days - 7" Version', "Golden Days - Spotify Singles", "Golden Days - Re-Recorded",
    "Golden Days - Remastered Extended Version", "Golden Days (Deluxe Dub)",
])
@pytest.mark.parametrize("swap", [False, True])
def test_other_recording_is_not_auto_matched(found, swap):
    wanted, got = "Golden Days", found
    if swap:
        wanted, got = got, wanted
    assert status_of(sp(wanted, "The Testers"), res(got, "The Testers")) != "ok"


@pytest.mark.parametrize("part", [
    "Remastered Version", "2015 Remastered Version", "Remaster Version", "2011 Remastered Mix",
    "Bonus Track Version", "Album Version", "Main Version", "Deluxe Edition", "Expanded Edition",
    "Anniversary Edition", "20th Anniversary Deluxe Edition", 'From "Some Film"',
    'From "Some Film" / Soundtrack Version', 'From "Live and Let Die"', "From 'Some Show'",
    'From the Netflix Series "Some Show"', "From the Motion Picture Some Film",
    "From The Original Motion Picture Soundtrack", "From the video game Some Game",
    "Deluxe", "Special Edition", "LP Version", "50th Anniversary", "Remastered 2009 Version",
    "24-Bit Remaster", "Mono / 2009 Remaster",
])
@pytest.mark.parametrize("shape", ["{} - {}", "{} ({})"])
def test_edition_marks_name_the_same_recording(part, shape):
    marked = shape.format("Golden Days", part)
    assert status_of(sp(marked, "The Testers"), res("Golden Days", "The Testers")) == "ok"
    assert status_of(sp("Golden Days", "The Testers"), res(marked, "The Testers")) == "ok"


@pytest.mark.parametrize("wanted, found", [
    ("Golden Days - Pt. 1", "Golden Days - Pt. 2"),
    ("Golden Days, Vol. 1", "Golden Days, Vol. 3"),
    ("Golden Days Part II", "Golden Days Part III"),
    ("Golden Days No. 5", "Golden Days No. 6"),
    ("Golden Days (Part One)", "Golden Days (Part Two)"),
    ("Golden Days 2", "Golden Days"),
])
def test_different_part_or_number_goes_to_review(wanted, found):
    assert status_of(sp(wanted, "The Testers"), res(found, "The Testers")) != "ok"
    assert T.find_existing_like(sp(wanted, "The Testers"), [res(found, "The Testers")]) is None


def test_same_part_written_differently_still_matches():
    assert status_of(sp("Golden Days, Pt. II", "The Testers"), res("Golden Days, Pt. 2", "The Testers")) == "ok"


@pytest.mark.parametrize("a, b", [("がらす", "からす"), ("パン", "ハン"), ("की", "का")])
def test_marks_outside_latin_greek_cyrillic_are_part_of_the_word(a, b):
    assert T.norm(a) != T.norm(b)


def test_latin_greek_cyrillic_accents_are_still_ignored():
    assert T.norm("Racine Carrée") == "racine carree"
    assert T.norm("Αγάπη") == T.norm("Αγαπη")
    assert T.norm("Ёлка") == T.norm("Елка")


@pytest.mark.parametrize("part", ["From The Vault", "From Wembley", "From The BBC Sessions", "From Paris",
                                  "Remaster Dub", "Remastered Reprise"])
@pytest.mark.parametrize("shape", ["{} - {}", "{} ({})"])
def test_other_from_parts_and_remaster_variants_go_to_review(part, shape):
    marked = shape.format("Golden Days", part)
    assert status_of(sp(marked, "The Testers"), res("Golden Days", "The Testers")) != "ok"
    assert status_of(sp("Golden Days", "The Testers"), res(marked, "The Testers")) != "ok"
