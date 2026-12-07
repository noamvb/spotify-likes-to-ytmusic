"""The guided login step. All header values here are invented."""
import io
import json
import sys

import pytest

from spotify_likes_to_ytmusic import cli as T
from spotify_likes_to_ytmusic import login as L

RAW = """accept: */*
authorization: SAPISIDHASH 0000_fakehash
content-type: application/json
cookie: SAPISID=fake/value; HSID=fakehsid
x-goog-authuser: 0
x-origin: https://music.youtube.com
"""

# Chrome's newer "Copy request headers" output: name and value on alternating lines
CHROME_ALTERNATING = """accept
*/*
authorization
SAPISIDHASH 0000_fakehash
cookie
SAPISID=fake/value; HSID=fakehsid
x-goog-authuser
0
"""

RESPONSE = """content-type: application/json; charset=UTF-8
set-cookie: YSC=fake; path=/
vary: Origin
"""


@pytest.mark.parametrize("text", [RAW, CHROME_ALTERNATING])
def test_headers_to_json_accepts_both_paste_formats(text):
    headers = json.loads(L.headers_to_json(text))
    assert headers["cookie"] == "SAPISID=fake/value; HSID=fakehsid"
    assert headers["x-goog-authuser"] == "0"


@pytest.mark.parametrize("text, hint", [
    ("", "Nothing was pasted"),
    (RESPONSE, "RESPONSE headers"),
    ("curl 'https://music.youtube.com/youtubei/v1/browse' -H 'cookie: x'", "cURL"),
    ("accept: */*\nx-goog-authuser: 0\n", "missing: cookie"),
])
def test_bad_pastes_get_specific_hints(text, hint):
    with pytest.raises(L.LoginError, match=hint):
        L.headers_to_json(text)


def test_paste_ends_on_empty_line_once_required_headers_seen():
    stream = io.StringIO("\n" + RAW + "\nthis line is never read\n")
    text = L.read_pasted_headers(stream)
    assert "x-goog-authuser: 0" in text and "never read" not in text


def test_paste_keeps_reading_past_empty_line_until_complete():
    stream = io.StringIO("accept: */*\n\ncookie: a=b\nx-goog-authuser: 0\n")
    assert L.read_pasted_headers(stream).splitlines() == ["accept: */*", "cookie: a=b", "x-goog-authuser: 0"]


@pytest.fixture
def run(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(L, "check_login", lambda h: "Test Account")

    def _run(*argv, stdin=""):
        monkeypatch.setattr(sys, "stdin", io.StringIO(stdin))
        monkeypatch.setattr(sys, "argv", ["x", *argv])
        T.main()
    return _run


def test_login_saves_auth_file(run, tmp_path, capsys):
    run("login", stdin=RAW + "\n")
    saved = json.loads((tmp_path / "browser.json").read_text(encoding="utf-8"))
    assert saved["cookie"].startswith("SAPISID=")
    assert "Logged in as Test Account" in capsys.readouterr().out


def test_login_from_headers_file_and_custom_auth_path(run, tmp_path):
    (tmp_path / "h.txt").write_text(CHROME_ALTERNATING, encoding="utf-8")
    run("--auth", "me.json", "login", "--headers-file", "h.txt")
    assert json.loads((tmp_path / "me.json").read_text(encoding="utf-8"))["x-goog-authuser"] == "0"


def test_bad_paste_saves_nothing(run, tmp_path):
    with pytest.raises(SystemExit, match="RESPONSE headers"):
        run("login", stdin=RESPONSE)
    assert not (tmp_path / "browser.json").exists()


def test_failed_check_saves_nothing(run, tmp_path, monkeypatch):
    def reject(h):
        raise L.LoginError("signed out")
    monkeypatch.setattr(L, "check_login", reject)
    with pytest.raises(SystemExit, match="signed out"):
        run("login", stdin=RAW + "\n")
    assert not (tmp_path / "browser.json").exists()


def test_failed_check_keeps_existing_login(run, tmp_path, monkeypatch):
    """Re-logging in with stale headers must not destroy a working browser.json."""
    (tmp_path / "browser.json").write_text('{"cookie": "old"}', encoding="utf-8")

    def reject(h):
        raise L.LoginError("signed out")
    monkeypatch.setattr(L, "check_login", reject)
    with pytest.raises(SystemExit, match="existing browser.json was kept"):
        run("login", "--force", stdin=RAW + "\n")
    assert (tmp_path / "browser.json").read_text(encoding="utf-8") == '{"cookie": "old"}'


def test_offline_check_still_saves(run, tmp_path, monkeypatch, capsys):
    def offline(h):
        raise L.CheckUnavailable("connection refused")
    monkeypatch.setattr(L, "check_login", offline)
    run("login", stdin=RAW + "\n")
    assert "cookie" in json.loads((tmp_path / "browser.json").read_text(encoding="utf-8"))
    assert "couldn't reach YouTube Music" in capsys.readouterr().out
    assert not list(tmp_path.glob("*.tmp"))


def test_curl_paste_stops_at_empty_line():
    stream = io.StringIO("curl 'https://music.youtube.com/x' \\\n  -H 'cookie: a'\n\nnever read\n")
    assert "never read" not in L.read_pasted_headers(stream)


def test_existing_auth_file_needs_force(run, tmp_path):
    (tmp_path / "browser.json").write_text("{}", encoding="utf-8")
    with pytest.raises(SystemExit, match="--force"):
        run("login", stdin=RAW + "\n")
    assert (tmp_path / "browser.json").read_text(encoding="utf-8") == "{}"
    run("login", "--force", stdin=RAW + "\n")
    assert "cookie" in json.loads((tmp_path / "browser.json").read_text(encoding="utf-8"))
