"""YouTube Music client helpers (ytmusicapi)."""

import sys
import time
from pathlib import Path


def get_client(auth_path: Path):
    try:
        from ytmusicapi import YTMusic
    except ImportError:
        sys.exit("ytmusicapi isn't installed. Run:  pip install ytmusicapi")
    if not auth_path.exists():
        sys.exit(f"Auth file {auth_path} not found. Log in first:  spotify-likes-to-ytmusic login")
    return YTMusic(str(auth_path))

def with_retries(fn, *args, tries=4, **kwargs):
    delay = 5
    for attempt in range(1, tries + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            if attempt == tries:
                raise
            print(f"   ! {e} -- retrying in {delay}s")
            time.sleep(delay)
            delay *= 2


def fetch_existing_likes(yt):
    """Return the list of songs already in YouTube Music 'Liked music'."""
    try:
        liked = yt.get_liked_songs(limit=10000)
        return [t for t in liked.get("tracks", []) if t.get("videoId")]
    except Exception as e:
        print(f"   (couldn't read existing likes: {e} -- duplicate check disabled)")
        return []
