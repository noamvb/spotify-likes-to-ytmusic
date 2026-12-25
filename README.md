# spotify-likes-to-ytmusic

Move your **Spotify Liked Songs** into **YouTube Music** as real 👍 likes (in *Liked music*), not as a playlist called "Liked Songs".

- **No Spotify developer app, no Spotify Premium.** It reads Spotify's free *Download your data* export, so it works even after you've cancelled Spotify.
- **Review before anything changes.** Matching writes `matches.csv` first; nothing is liked until you run the like step.
- **Careful matching.** Prefers official songs, accepts videos only from the artist's own channel, and rejects karaoke, covers, lyric videos, translations and slowed/sped-up edits. A remix, live, acoustic or demo track is only matched automatically to the same kind of version, and a title that is only part of another one ("Stay" / "Stay With Me") is left for you to decide.
- **Knows what you already liked**, including other versions of the same song.
- **Resumable** at every step.

> Status: early (0.1). It moved 885 of one user's 941 liked songs (94%), with the rest left for manual review.

![The review page: uncertain matches listed on the left, the open song compared side by side with Add it, Skip and Use a different link buttons](https://raw.githubusercontent.com/noamvb/spotify-likes-to-ytmusic/main/docs/assets/review-page.png)

*The review page, shown with invented demo songs.*

## How it works

| Step | Command | Changes your account? |
|---|---|---|
| 0 | Request Spotify *Account data* (Spotify → Privacy settings → Download your data). You'll get `YourLibrary.json`. | – |
| 1 | `spotify-likes-to-ytmusic login` once, then `spotify-likes-to-ytmusic match YourLibrary.json` → writes `matches.csv` | No |
| 1b | `spotify-likes-to-ytmusic rematch` → re-searches only uncertain rows, more thoroughly | No |
| 2 | `spotify-likes-to-ytmusic review` → opens a page in your browser: listen to each uncertain match and choose **Add it**, **Skip**, or paste a better link. Saves into `matches.csv` as you go (you can also edit the CSV by hand) | No |
| 3 | `spotify-likes-to-ytmusic like` (try `--dry-run` first) | **Yes** |

**Windows, no terminal:** download this repo (green **Code** button → **Download ZIP**), copy the four `.bat` files from `scripts/windows/` into the folder that holds your `YourLibrary.json`, and double-click them in order. They install everything else themselves (you only need [Python](https://www.python.org/downloads/)).

## Install

```bash
pip install spotify-likes-to-ytmusic
```

## Log in to YouTube Music

```bash
spotify-likes-to-ytmusic login
```

It walks you through copying your browser's request headers (the tool uses [ytmusicapi](https://github.com/sigma67/ytmusicapi)'s browser authentication):

1. Open music.youtube.com signed in, press F12 → **Network**, click **Library**.
2. Chrome/Edge: right-click the `browse` request → **Copy → Copy request headers**. Firefox: **Headers → Request Headers → Raw**, copy everything.
3. Paste into the terminal and press Enter on an empty line.

The command checks the login with YouTube Music and tells you which account it's signed in to. If the paste is wrong (response headers, a cURL command, a signed-out page), it says what to copy instead and saves nothing. Already have the headers in a file? `spotify-likes-to-ytmusic login --headers-file headers.txt`.

`browser.json` is equivalent to your YouTube login: never share or commit it. When you're done, sign out of YouTube Music and back in to invalidate it, and delete the file.

To resume an interrupted match, rerun it with the same source tracks in the same order.
For a different export, use a new `--out` filename. The matcher leaves an incompatible
matches file untouched, including any review decisions. Use `--restart` only if you want
to replace it.

## matches.csv statuses

| status | meaning | liked by step 3? |
|---|---|---|
| `ok` | confident match | yes |
| `review` | plausible, needs a look | only if you change it to `ok` |
| `not_found` | no good match | no |
| `already_liked` | exact track already liked | skipped |
| `already_liked_other_version` | you've liked another version (shown in `existing_liked_*`) | skipped unless set to `ok` |
| `skipped` | you chose **Skip** on the review page | no |

The review page also fills `original_status` with what the row was before you decided (and `original_url` when you replace a link), so **Undo** can put it back.

In `yt_url` you can paste a song or video link (including Shorts) or a bare video id. A link that can't be read, such as a playlist, is reported by `like` and nothing is liked for that row.

## Ordering

YouTube Music shows your most recent like first, so the tool likes oldest-first. Spotify's export doesn't preserve like order. There is no built-in option to fix that yet: if you also export *Extended streaming history*, you can sort `YourLibrary.json` by first play yourself before running `match`, using the short snippet in `docs/DECISIONS.md` (D5).

## Getting help

Stuck? [Open an issue](https://github.com/noamvb/spotify-likes-to-ytmusic/issues). Never paste your `browser.json` or the headers you copied into an issue: they work like your password.

## Disclaimer

Not affiliated with Spotify or YouTube/Google. Uses an unofficial YouTube Music API; use at your own risk and within YouTube's terms. Rate-limited by design.

## License

MIT
