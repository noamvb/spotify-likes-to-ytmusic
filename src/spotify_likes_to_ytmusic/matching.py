"""Normalisation, scoring and search: turning a Spotify track into the best YouTube Music result."""

import re
import time
import unicodedata
from difflib import SequenceMatcher


VERSION_WORDS = ["live", "remix", "acoustic", "cover", "karaoke", "instrumental",
                 "sped up", "slowed", "nightcore", "8d", "reverb", "demo", "edit",
                 "mix", "unplugged", "acapella", "a cappella", "orchestral", "re-recorded", "version"]
VERSION_WORD = r"\b(" + "|".join(VERSION_WORDS) + r")\b"
# suffixes that name the same recording, so they can be ignored
SAME_RECORDING = re.compile(
    r"(radio|single|album|original) (edit|mix|version)|video version|(\d{4} )?(mono|stereo)( mix| version)?|"
    r"\d{4} (mix|version)|explicit( version)?", re.I)
# edition marks, which may sit next to other words in the same suffix
EDITION = re.compile(
    r"\b(?:\d{4} |\d+[ -]?bit )?(?:(?:digital(?:ly)? )?re-?master(?:ed)?(?: in)?(?: \d{4})?(?: (?:version|mix))?(?: \d{4})?"
    r"|bonus track(?: version)?|(?:album|main|soundtrack|lp) version"
    r"|\d+(?:st|nd|rd|th) anniversary(?: (?:super )?deluxe)?(?: (?:edition|version))?"
    r"|(?:(?:super )?(?:deluxe|expanded|anniversary|special) )+(?:edition|version)|(?:super )?deluxe)(?!\w)", re.I)
# a "from ..." part is the same recording only when it names a film, show or game
QUOTED = re.compile(r"\"[^\"]*\"|“[^”]*”|(?<!\w)'.+?'(?!\w)")
SOUNDTRACK = re.compile(
    r"\bsoundtrack\b|\bfrom (?:the )?(?:(?:original|netflix|tv|video) )?"
    r"(?:motion picture|film|movie|series|musical|game)\b", re.I)
PART_WORDS = {"pt", "part", "vol", "volume", "no", "chapter", "episode"}
ROMAN = {"ii": 2, "iii": 3, "iv": 4, "vi": 6, "vii": 7, "viii": 8, "ix": 9}
AFTER_PART_WORD = {"i": 1, "v": 5, "x": 10, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
                   "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
BRACKETED = r"[\(\[]([^\(\)\[\]]*)[\)\]]"
DASH = r"\s[-–—]\s"

def strip_accents(s: str) -> str:
    """Drop accents from Latin, Greek and Cyrillic letters. Marks in other scripts (the
    Japanese voicing mark, for one) make a different word, so they stay."""
    out, accented = [], False
    for c in unicodedata.normalize("NFKD", s):
        if not unicodedata.combining(c):
            accented = unicodedata.name(c, "").startswith(("LATIN", "GREEK", "CYRILLIC"))
        elif accented:
            continue
        out.append(c)
    return unicodedata.normalize("NFC", "".join(out))

def _drop_parts(s: str, unwanted) -> str:
    """Remove the "(...)", "[...]" and " - ..." parts of a title that `unwanted` picks."""
    s = re.sub(BRACKETED, lambda m: " " if unwanted(m.group(1).strip()) else m.group(0), s)
    head, *tail = re.split(DASH, s)
    return " - ".join([head] + [p for p in tail if not unwanted(p.strip())]).strip()

def _is_same_recording(part: str) -> bool:
    rest = EDITION.sub(" ", part).strip(" /,;|")
    if not rest:
        return bool(part)
    if rest.lower().startswith("from "):
        unquoted = QUOTED.sub(" ", rest)  # 'From "Live and Let Die"' is a film's title
        named = unquoted != rest or SOUNDTRACK.search(rest)
        return bool(named) and not re.search(VERSION_WORD, unquoted, re.I)
    return SAME_RECORDING.fullmatch(rest) is not None

def version_kinds(title: str) -> set:
    """Which kinds of alternative version a title names (live, remix, ...)."""
    s = _drop_parts(strip_accents((title or "").lower()), _is_same_recording)
    s = re.sub(VERSION_WORD + " version\\b", r"\1", s)  # "acoustic version" is just acoustic
    return {w for w in VERSION_WORDS if re.search(rf"\b{re.escape(w)}\b", s)}

def base_title(title: str) -> str:
    """The song's title without any version suffix."""
    return _drop_parts(title or "", lambda p: bool(version_kinds(p)) or _is_same_recording(p))

def norm(s: str) -> str:
    """Normalise a title/artist for comparison."""
    s = strip_accents((s or "").lower())
    s = re.sub(r"\((feat|ft|with)\.?[^)]*\)", " ", s)          # (feat. X)
    s = re.sub(r"\[(feat|ft|with)\.?[^\]]*\]", " ", s)
    s = _drop_parts(s, _is_same_recording)                      # - Remastered 2011, (Radio Edit)
    s = re.sub(r"\b(feat|ft)\.?\s.*?(?=\s-\s|[\(\[]|$)", " ", s)
    s = s.replace("&", " and ")
    # punctuation goes; combining marks left by strip_accents are part of their word
    s = re.sub(r"[^\w\s]", lambda m: m.group(0) if unicodedata.category(m.group(0)).startswith("M")
               and not "\ufe00" <= m.group(0) <= "\ufe0f" else " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\b(pt|part|vol|volume) (i{1,3}|iv|vi{0,3}|ix)\b",
               lambda m: f"{m.group(1)} {ROMAN.get(m.group(2)) or AFTER_PART_WORD[m.group(2)]}", s)
    return re.sub(VERSION_WORD + " version\\b", r"\1", s)        # "acoustic version" = "acoustic"

def sim(a: str, b: str, strict: bool = False) -> float:
    a = norm(a) or (a or "").lower().strip()
    b = norm(b) or (b or "").lower().strip()
    if not a or not b:
        return 0.0
    if a == b:
        return 1.0
    r = SequenceMatcher(None, a, b).ratio()
    # one fully containing the other ("song" vs "song original mix") is a strong signal
    if not strict and (a in b or b in a):
        r = max(r, 0.9)
    return r

def version_penalty(sp_title: str, yt_title: str) -> float:
    sp, yt = version_kinds(sp_title), version_kinds(yt_title)
    # an extra kind costs more than a missing one; either way it is not the version asked for
    return 0.25 * len(yt - sp) + (0.2 if sp - yt else 0.0)

COVER_MARKERS = ["karaoke", "originally performed", "made famous", "in the style of", "tribute",
                 "sunfly", "cover version", "as made famous", "backing track", "instrumental version"]

def cover_penalty(sp: dict, yt_title: str, yt_artists: str) -> float:
    """Karaoke/cover uploads often credit the real artist ('Made famous by X'), so they
    can look like perfect matches. Penalise them unless the Spotify track says so too."""
    yt = f"{yt_title} {yt_artists}".lower()
    sp_text = f"{sp.get('title', '')} {sp.get('artist', '')}".lower()
    return 0.5 if any(m in yt and m not in sp_text for m in COVER_MARKERS) else 0.0

OFFICIAL_SUFFIX = re.compile(
    r"[\(\[]\s*(official\s+)?((hd|4k)\s+)?(music\s+video|video|audio|visuali[sz]er|lyric\s+video|lyrics?\s+video|hq\s+audio)\s*[\)\]]",
    re.I)
FAN_MARKERS = ["lyrics", "legendado", "tradução", "traducción", "traduction", "和訳", "مترجمة", "magyar",
               "türkçe", "sub esp", "subtitulado", "slowed", "reverb", "sped up", "8d audio", "432hz",
               "acapella", "amv", "nightcore", "reupload", "unreleased", "type beat", "prod.", "snippet",
               "leak", "extended", "tiktok", "dance studio", "only)", "(hq", "{", "reaction", "voice track",
               "choreography", "piano", "guitar", "chopped", "screwed", "ao vivo", "trailer", "but better"]

def clean_title(t: str) -> str:
    """Drop '(Official Video)' style suffixes, which official channels add."""
    return OFFICIAL_SUFFIX.sub(" ", t or "").strip()

def fan_penalty(sp: dict, yt_title: str) -> float:
    """Lyric/translation/edit uploads by fans: wrong even when the title matches."""
    t = clean_title(yt_title).lower()
    sp_t = sp.get("title", "").lower()
    return 0.4 if any(m in t and m not in sp_t for m in FAN_MARKERS) else 0.0

def _yt_title(sp: dict, res: dict) -> str:
    yt_title = clean_title(res.get("title") or "")
    # "Artist - Title" uploads: drop a leading artist name so the title compares fairly
    lead = re.match(r"^\s*(.+?)\s+[-–—]\s+(.+)$", yt_title)
    if lead and sim(sp["artist"], lead.group(1)) > 0.85:
        yt_title = lead.group(2)
    return yt_title

def _is_part_of(a: str, b: str) -> bool:
    a = norm(a) or (a or "").lower().strip()
    b = norm(b) or (b or "").lower().strip()
    return a != b and (a in b or b in a)

def part_numbers(title: str) -> list:
    """The part, volume and other numbers a title carries: "Pt. II" and "Part 2" are both [2]."""
    numbers, previous = [], ""
    for word in norm(title).split():
        if word in ROMAN:
            numbers.append(ROMAN[word])
        elif previous in PART_WORDS and word in AFTER_PART_WORD:
            numbers.append(AFTER_PART_WORD[word])
        else:
            numbers += [int(n) for n in re.findall(r"\d+", word)]
        previous = word
    return sorted(numbers)

def needs_a_look(sp: dict, res: dict) -> bool:
    """True when the result must not be accepted automatically, however high it scores:
    another kind of version, another remix, another part or number, or a title that is only part of the other."""
    wanted, found = sp["title"], _yt_title(sp, res)
    kinds = version_kinds(wanted)
    if kinds != version_kinds(found) or part_numbers(wanted) != part_numbers(found):
        return True
    if kinds and norm(wanted) != norm(found):
        return True
    return _is_part_of(wanted, found)

def score_result(sp: dict, res: dict) -> float:
    yt_title = _yt_title(sp, res)
    yt_artists = [a.get("name", "") for a in (res.get("artists") or []) if a]
    if version_kinds(sp["title"]) == version_kinds(yt_title):
        title_s = sim(sp["title"], yt_title, strict=True)
    else:  # compare the songs; version_penalty accounts for the difference
        title_s = sim(base_title(sp["title"]), base_title(yt_title), strict=True)
    artist_s = max([sim(sp["artist"], a) for a in yt_artists] or [0.0])
    # artist sometimes only appears in the title for video results
    if artist_s < 0.5 and norm(sp["artist"]) and norm(sp["artist"]) in norm(yt_title):
        artist_s = 0.85
    s = 0.6 * title_s + 0.4 * artist_s
    album = (res.get("album") or {}).get("name") if isinstance(res.get("album"), dict) else None
    if album and sp.get("album") and sim(sp["album"], album) > 0.85:
        s += 0.05
    s -= version_penalty(sp["title"], yt_title)
    s -= cover_penalty(sp, yt_title, " ".join(yt_artists))
    s -= fan_penalty(sp, res.get("title") or "")
    return round(max(0.0, min(1.0, s)), 3)

def is_official_video(sp: dict, res: dict) -> bool:
    """A video is trustworthy when it comes from the artist's own channel (the artist is in
    the uploader/artist list, not just the title) and carries no fan/cover markers."""
    yt_artists = [a.get("name", "") for a in (res.get("artists") or []) if a]
    artist_ok = max([sim(sp["artist"], a, strict=True) for a in yt_artists] or [0.0]) >= 0.9
    title = res.get("title") or ""
    return (artist_ok and fan_penalty(sp, title) == 0
            and cover_penalty(sp, title, " ".join(yt_artists)) == 0
            and version_penalty(sp["title"], _yt_title(sp, res)) == 0)

def best_match_thorough(yt, sp: dict):
    """Several query phrasings, more results each; used by 'rematch'."""
    base = re.sub(r"\s*[\(\[](feat|ft|with)\.?[^\)\]]*[\)\]]", "", sp["title"], flags=re.I)
    base = re.sub(r"\s+-\s+.*$", "", base).strip() or sp["title"]
    queries = [f"{sp['title']} {sp['artist']}", f"{sp['artist']} {base}", base]
    best = (None, 0.0, "")
    seen = set()
    for flt in ("songs", "videos"):
        for q in queries:
            if (flt, q) in seen:
                continue
            seen.add((flt, q))
            results = yt.search(q, filter=flt, limit=10) or []
            for r in results[:10]:
                if not r.get("videoId"):
                    continue
                sc = score_result(sp, r) - (0.05 if flt == "videos" else 0)
                if sc > best[1]:
                    best = (r, sc, flt)
            if best[1] >= 0.95:
                return best
            time.sleep(0.3)
    return best

SONG_SEARCHES = 0
EMPTY_SONG_SEARCHES = 0

def best_match(yt, sp: dict):
    """Search songs first, then videos. Returns (result, score, source)."""
    query = f"{sp['title']} {sp['artist']}"
    best = (None, 0.0, "")
    global SONG_SEARCHES, EMPTY_SONG_SEARCHES
    for flt in ("songs", "videos"):
        try:
            results = yt.search(query, filter=flt, limit=5) or []
        except Exception as e:  # network hiccup: let caller retry
            raise RuntimeError(f"search failed: {e}") from e
        if flt == "songs":
            SONG_SEARCHES += 1
            EMPTY_SONG_SEARCHES += (len(results) == 0)
        for r in results[:5]:
            if not r.get("videoId"):
                continue
            sc = score_result(sp, r)
            if flt == "videos":
                sc -= 0.05  # prefer official "song" entries when tied
            if sc > best[1]:
                best = (r, sc, flt)
        if best[1] >= 0.9:  # good enough, skip the video search
            break
    return best


MATCH_FIELDS = ["order", "status", "score", "spotify_title", "spotify_artist", "spotify_album",
                "spotify_uri", "yt_title", "yt_artists", "yt_type", "yt_videoId", "yt_url",
                "existing_liked_title", "existing_liked_artists", "existing_liked_url",
                "original_status", "original_url"]  # set by the review page so a decision can be undone


def find_existing_like(sp: dict, existing: list, threshold: float = 0.88):
    """Best already-liked song that looks like the same song (any version), or None."""
    best, best_sc = None, 0.0
    for t in existing:
        # ignore version penalties here: a live/remix of the same song still counts as a
        # near-duplicate worth flagging for review
        wanted, found = base_title(sp["title"]), base_title(_yt_title(sp, t))
        # "Stay" is not "Stay With Me", and "Pt. 1" is not "Pt. 2"
        if _is_part_of(wanted, found) or part_numbers(wanted) != part_numbers(found):
            continue
        title_s = sim(wanted, found, strict=True)
        artist_s = max([sim(sp["artist"], a.get("name", "")) for a in (t.get("artists") or []) if a] or [0.0])
        sc = 0.6 * title_s + 0.4 * artist_s
        if sc > best_sc:
            best, best_sc = t, sc
    return best if best_sc >= threshold else None


def make_row(key, sp, res, sc, src, args, existing, existing_ids):
    """Turn a search result into a matches.csv row with its status."""
    if res and sc >= args.ok and src == "videos" and not getattr(args, "trust_videos", False) \
            and not is_official_video(sp, res):
        status = "review"  # fan uploads / lyric videos are never auto-approved
    elif res and sc >= args.ok:
        status = "review" if needs_a_look(sp, res) else "ok"
    elif res and sc >= args.review:
        status = "review"
    else:
        status = "not_found"
    dup = None
    if res and res.get("videoId") in existing_ids and not needs_a_look(sp, res):
        status = "already_liked"
        dup = next(t for t in existing if t["videoId"] == res["videoId"])
    else:
        dup = find_existing_like(sp, existing)
        if dup:
            status = "already_liked_other_version"
    return {
        "order": key, "status": status, "score": round(sc, 3),
        "spotify_title": sp["title"], "spotify_artist": sp["artist"],
        "spotify_album": sp.get("album", ""), "spotify_uri": sp.get("uri", ""),
        "yt_title": (res or {}).get("title", ""),
        "yt_artists": ", ".join(a.get("name", "") for a in ((res or {}).get("artists") or []) if a),
        "yt_type": src,
        "yt_videoId": (res or {}).get("videoId", ""),
        "yt_url": f"https://music.youtube.com/watch?v={res['videoId']}" if res else "",
        "existing_liked_title": (dup or {}).get("title", ""),
        "existing_liked_artists": ", ".join(a.get("name", "") for a in ((dup or {}).get("artists") or []) if a),
        "existing_liked_url": f"https://music.youtube.com/watch?v={dup['videoId']}" if dup else "",
    }
