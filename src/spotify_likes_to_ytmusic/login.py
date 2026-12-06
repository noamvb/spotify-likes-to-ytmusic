"""Guided YouTube Music login: turn pasted browser request headers into browser.json."""

import os
import platform
import re
import sys
from pathlib import Path

INSTRUCTIONS = """\
================= YouTube Music login =================
1. In Chrome, Edge or Firefox, open https://music.youtube.com
   and make sure you're signed in to the account that should get the likes.
2. Press F12, open the Network tab, then click Library on the page.
3. Click a request named "browse" and find its REQUEST headers
   (not the response headers).
   Chrome/Edge: right-click "browse" > Copy > Copy request headers.
   Firefox: Headers tab > Request Headers > turn on Raw > copy everything.
4. Paste here, then press Enter on an empty line.
   (If that doesn't finish it, press {eof}.)
=======================================================
"""

REQUIRED = ("cookie", "x-goog-authuser")


class LoginError(Exception):
    """A problem the user can fix by copying the headers again."""


def _header_names(text: str) -> set:
    """Lower-cased header names in either 'name: value' lines or Chrome's alternating
    'name' / 'value' lines."""
    names = set()
    for line in text.splitlines():
        m = re.match(r"^\s*([A-Za-z0-9-]+):?(\s|$)", line)
        if m:
            names.add(m.group(1).lower())
    return names


def read_pasted_headers(stream=None) -> str:
    """Read pasted headers until EOF, or until an empty line once the required headers
    have appeared (so users don't need Ctrl+Z / Ctrl+D)."""
    stream = stream or sys.stdin
    lines = []
    for line in stream:
        line = line.rstrip("\r\n")
        if not line.strip():
            if lines and (all(r in _header_names("\n".join(lines)) for r in REQUIRED)
                          or lines[0].lstrip().lower().startswith(("curl ", "fetch("))):
                break
            continue
        lines.append(line)
    return "\n".join(lines)


def diagnose(text: str) -> None:
    """Raise LoginError with a specific hint if the paste can't be login headers."""
    if not text.strip():
        raise LoginError("Nothing was pasted.")
    names = _header_names(text)
    if "set-cookie" in names and "cookie" not in names:
        raise LoginError("These look like the RESPONSE headers. Copy the REQUEST headers of the "
                         "'browse' request instead.")
    if text.lstrip().lower().startswith(("curl ", "fetch(")):
        raise LoginError("That's a 'Copy as cURL/fetch' command. Use 'Copy request headers' instead.")
    missing = [r for r in REQUIRED if r not in names]
    if missing:
        hint = ("Make sure you're signed in to music.youtube.com and copied the headers of a request "
                "named 'browse' (click Library on the page to make one appear).")
        raise LoginError(f"The pasted headers are missing: {', '.join(missing)}. {hint}")


def headers_to_json(text: str) -> str:
    """Convert pasted headers into the JSON ytmusicapi expects (raises LoginError)."""
    diagnose(text)
    try:
        from ytmusicapi.auth.browser import setup_browser
    except ImportError:
        sys.exit("ytmusicapi isn't installed. Run:  pip install ytmusicapi")
    try:
        return setup_browser(None, text)
    except Exception as e:  # ytmusicapi's own parsing/validation error
        raise LoginError(str(e)) from e


def write_private(path: Path, content: str) -> None:
    """Write a credential file readable only by the current user (where the OS supports it)."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.unlink(missing_ok=True)  # a leftover may have looser permissions
    try:
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(content)
        os.replace(tmp, path)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


class CheckUnavailable(Exception):
    """The check couldn't reach YouTube Music (offline, timeout): says nothing about the headers."""


def check_login(headers_json: str) -> str:
    """Return the signed-in account name for these headers, or raise LoginError /
    CheckUnavailable. Nothing is written to disk."""
    import requests
    from ytmusicapi import YTMusic
    try:
        info = YTMusic(headers_json).get_account_info()
    except requests.exceptions.RequestException as e:
        raise CheckUnavailable(str(e)) from e
    except Exception as e:
        raise LoginError(f"YouTube Music didn't accept these headers ({e}). They may be from a "
                         "signed-out page or already expired; copy them again.") from e
    return (info or {}).get("accountName") or "unknown account"


def cmd_login(args) -> None:
    path = Path(args.auth)
    if path.exists() and not args.force:
        if not sys.stdin.isatty():
            sys.exit(f"{path} already exists. Use --force to replace it.")
        if input(f"{path} already exists. Replace it? [y/N] ").strip().lower() != "y":
            print("Kept the existing login.")
            return

    if args.headers_file:
        text = Path(args.headers_file).read_text(encoding="utf-8-sig")
    else:
        eof = "Enter, then Ctrl+Z, then Enter" if platform.system() == "Windows" else "Ctrl+D"
        print(INSTRUCTIONS.format(eof=eof))
        text = read_pasted_headers()

    try:
        content = headers_to_json(text)
    except LoginError as e:
        sys.exit(f"\nLogin failed: {e}\nNothing was saved. Run the login step again.")

    if args.no_check:
        write_private(path, content)
        print(f"Saved {path} (not checked).")
    else:
        print("Checking the login with YouTube Music...")
        try:
            name = check_login(content)
        except LoginError as e:
            kept = f" Your existing {path} was kept." if path.exists() else ""
            sys.exit(f"\nLogin failed: {e}\nNothing was saved.{kept} Run the login step again.")
        except CheckUnavailable as e:
            write_private(path, content)
            print(f"Saved {path}, but couldn't reach YouTube Music to check it ({e}).\n"
                  "If the match step later says the login is expired, run the login step again.")
        else:
            write_private(path, content)
            print(f"Logged in as {name}. Saved {path}.")
    print(f"{path} works like your YouTube password: don't share it, and delete it when you're done.")
