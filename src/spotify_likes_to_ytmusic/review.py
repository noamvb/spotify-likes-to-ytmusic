"""`review` command: a local web page for deciding the uncertain rows of matches.csv.

The page is served on 127.0.0.1 only. Every request needs the random token that is in
the URL printed at start-up, and the Host header must be the local address, so other
web pages cannot read or change the file. Decisions are written to matches.csv
immediately; closing the page loses nothing.
"""

import json
import re
import secrets
import sys
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .matches_file import read_matches, write_csv

# Rows the page asks about, in tab order. "ok" rows are shown too, for spot checks.
QUEUES = ("review", "not_found", "already_liked_other_version", "ok")
DECIDED = {"add": "ok", "skip": "skipped"}
STATIC = {
    "/app.css": "app.css",
    "/app.js": "app.js",
    "/fonts/AtkinsonHyperlegible-Regular.ttf": "fonts/AtkinsonHyperlegible-Regular.ttf",
    "/fonts/AtkinsonHyperlegible-Bold.ttf": "fonts/AtkinsonHyperlegible-Bold.ttf",
    "/fonts/BarlowCondensed-SemiBold.ttf": "fonts/BarlowCondensed-SemiBold.ttf",
    "/fonts/BarlowCondensed-Bold.ttf": "fonts/BarlowCondensed-Bold.ttf",
}
ID = r"[A-Za-z0-9_-]{11}"  # YouTube video ids are ASCII only
VIDEO_ID = re.compile(rf"^{ID}$")
CONTENT_TYPES = {".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".ttf": "font/ttf"}


def video_id_from_link(text: str) -> str:
    """Video id from a YouTube / YouTube Music link (or a bare 11-character id), else ''."""
    text = (text or "").strip()
    if VIDEO_ID.match(text):
        return text
    m = (re.search(rf"[?&]v=({ID})(?![A-Za-z0-9_-])", text) or re.search(rf"youtu\.be/({ID})", text)
         or re.search(rf"/(?:shorts|embed|live)/({ID})", text))
    return m.group(1) if m else ""


class Session:
    """matches.csv, re-read on every request so edits made elsewhere (Excel, rematch) are never
    overwritten with a stale copy; every decision is written straight back to disk."""

    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()

    def public_rows(self) -> list:
        with self.lock:
            rows = read_matches(self.path)
        return [r for r in rows if r.get("original_status") or r.get("status") in QUEUES]

    def decide(self, order: str, action: str, link: str = "") -> dict:
        if action not in ("undo", "link", *DECIDED):
            raise ValueError(f"Unknown action {action!r}.")
        vid = video_id_from_link(link) if action == "link" else ""
        if action == "link" and not vid:
            raise ValueError("That doesn't look like a YouTube or YouTube Music link. "
                             "Copy the address of the song's page and paste it here.")
        with self.lock:
            rows = read_matches(self.path)
            row = next((r for r in rows if r.get("order") == order), None)
            if row is None:
                raise ValueError("That song isn't in matches.csv any more. Reload the page.")
            if action == "add" and not row.get("yt_videoId"):
                raise ValueError("There's no match to add for this song. Paste a link to the right song instead.")
            new = dict(row)
            if action == "undo":
                if new.get("original_status"):
                    new["status"] = new["original_status"]
                    new["original_status"] = ""
                    _reset_link(new)
            else:
                if not new.get("original_status"):
                    new["original_status"] = new.get("status", "")
                if action == "link":
                    new["yt_url"] = f"https://music.youtube.com/watch?v={vid}"
                    new["status"] = "ok"
                else:
                    new["status"] = DECIDED[action]
                    _reset_link(new)
            write_csv(self.path, [new if r is row else r for r in rows])
            return new


def _reset_link(row: dict) -> None:
    """Point yt_url back at the matched song (drops a link pasted earlier)."""
    vid = row.get("yt_videoId", "")
    row["yt_url"] = f"https://music.youtube.com/watch?v={vid}" if vid else ""


def _read_asset(name: str) -> bytes:
    return resources.files(__package__).joinpath("review", name).read_bytes()


def make_handler(session: Session, token: str, port_holder: dict):
    class Handler(BaseHTTPRequestHandler):
        server_version = "spotify-likes-to-ytmusic"

        def log_message(self, fmt, *args):  # keep the terminal quiet
            pass

        def _host_ok(self) -> bool:
            host = (self.headers.get("Host") or "").lower()
            port = port_holder["port"]
            return host in (f"127.0.0.1:{port}", f"localhost:{port}")

        def _send(self, status, body: bytes, ctype: str, extra=None):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status, obj):
            self._send(status, json.dumps(obj).encode("utf-8"), "application/json; charset=utf-8")

        def _authorised(self, query_token: str = "") -> bool:
            given = (self.headers.get("X-Review-Token") or query_token or "").encode("utf-8", "replace")
            return self._host_ok() and secrets.compare_digest(given, token.encode())

        def do_GET(self):
            url = urlsplit(self.path)
            if not self._host_ok():
                return self._send(HTTPStatus.FORBIDDEN, b"Forbidden", "text/plain")
            if url.path == "/":
                if not self._authorised(parse_qs(url.query).get("t", [""])[0]):
                    return self._send(HTTPStatus.FORBIDDEN,
                                      b"Open the full address printed by the review command.",
                                      "text/plain; charset=utf-8")
                html = _read_asset("index.html").replace(b"__TOKEN__", token.encode())
                csp = ("default-src 'self'; frame-src https://www.youtube-nocookie.com; "
                       "img-src 'self' https://i.ytimg.com; style-src 'self'; script-src 'self'; "
                       "connect-src 'self'; base-uri 'none'; form-action 'none'")
                return self._send(HTTPStatus.OK, html, "text/html; charset=utf-8",
                                  {"Content-Security-Policy": csp})
            if url.path in STATIC:
                name = STATIC[url.path]
                # fixed types: Windows can map .js to text/plain in the registry, which nosniff then blocks
                return self._send(HTTPStatus.OK, _read_asset(name), CONTENT_TYPES[Path(name).suffix])
            if url.path == "/api/rows":
                if not self._authorised():
                    return self._json(HTTPStatus.FORBIDDEN, {"error": "forbidden"})
                try:
                    rows = session.public_rows()
                except OSError as e:
                    return self._json(HTTPStatus.CONFLICT, {"error": f"Couldn't read {session.path.name} ({e.strerror})."})
                return self._json(HTTPStatus.OK, {"file": session.path.name, "rows": rows})
            self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")

        def do_POST(self):
            if urlsplit(self.path).path != "/api/decide":
                return self._send(HTTPStatus.NOT_FOUND, b"Not found", "text/plain")
            if not self._authorised():
                return self._json(HTTPStatus.FORBIDDEN, {"error": "forbidden"})
            try:
                length = max(0, min(int(self.headers.get("Content-Length") or 0), 10_000))
                data = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(data, dict):
                    raise ValueError("Bad request.")
                row = session.decide(str(data.get("order", "")), str(data.get("action", "")),
                                     str(data.get("link", "")))
            except ValueError as e:
                return self._json(HTTPStatus.BAD_REQUEST, {"error": str(e)})
            except OSError as e:
                return self._json(HTTPStatus.CONFLICT,
                                  {"error": f"Couldn't save {session.path.name} ({e.strerror}). "
                                            "Is it open in Excel? Close it there and try again."})
            self._json(HTTPStatus.OK, {"row": row})

    return Handler


def serve(path: Path, port: int = 0):
    """Create the server (not started). Returns (server, url)."""
    session = Session(path)
    token = secrets.token_urlsafe(16)
    holder = {"port": port}
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(session, token, holder))
    holder["port"] = server.server_address[1]
    return server, f"http://127.0.0.1:{holder['port']}/?t={token}"


def cmd_review(args) -> None:
    path = Path(args.matches)
    if not path.exists():
        sys.exit(f"{path} not found. Run the match step first.")
    server, url = serve(path, args.port)
    waiting = sum(1 for r in read_matches(path)
                  if r.get("status") in ("review", "not_found", "already_liked_other_version"))
    print(f"{waiting} songs need a decision. Opening the review page:\n  {url}")
    print("Keep this window open while you review. Press Ctrl+C here when you're done.")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    print("\nReview page closed. Your decisions are saved in", path)
