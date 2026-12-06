# Handoff

_2026-12-06: from a Claude chat session (prototype) to a coding-agent session (open-source release)_

## State
Working prototype, proven on one real 941-song library (94% transferred). Code moved from a single script into `src/spotify_likes_to_ytmusic/cli.py` with a `pyproject.toml`, MIT license, `.gitignore` for credentials/personal data, Windows launchers, and 14 passing offline tests. **No git history yet. Nothing published.**

## Suggested first session
1. `git init`, initial commit on `main` (this tree as-is), create the GitHub repo (public), push.
2. Feature branch `ci`: GitHub Actions running `pytest` on Ubuntu + Windows, Python 3.10–3.13.
3. Feature branch `split-modules`: split `cli.py` per PROJECT_STATE gap #2 with no behaviour change (tests must stay green).
4. Feature branch `login-cmd`: `spotify-likes-to-ytmusic login` wrapping the header paste, with clear errors.
5. Separate release work: version 0.1.0 tag + PyPI publish (Trusted Publishing from Actions).

## Watch out for
- The Windows `.bat` files now call `python -m spotify_likes_to_ytmusic` and `pip install spotify-likes-to-ytmusic`; until the package is on PyPI they need `pip install .` from a clone. Fix the install line or publish first.
- Searching from cloud/CI IPs returns degraded YT Music results (song search empty, some requests blocked), so don't write tests that hit the network.
- Never add real user exports as fixtures.
