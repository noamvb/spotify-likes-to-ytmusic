# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack
Python CLI (`spotify-likes-to-ytmusic`, single runtime dependency `ytmusicapi`). Browser surfaces are plain HTML/CSS/JS shipped inside the package and served from localhost by Python's standard library (`http.server`): no framework, no build step, no extra install.

## Users
People leaving Spotify for YouTube Music who want their liked songs to come with them. Mostly non-technical: many run the double-click Windows launchers and have never opened a terminal. They review matches once, in a single sitting, for a library of a few hundred to a few thousand songs.

## Product Purpose
Move Spotify Liked Songs into YouTube Music as real likes (thumbs-up, so they land in *Liked music*), from Spotify's free data export. Success is a correct Liked music list with no wrong songs in it: a wrong like pollutes recommendations and is tedious to undo.

## Positioning
Works from Spotify's data export, so it needs no Spotify developer app or Premium (since Feb 2026 Development Mode apps require Premium). Gives real likes, not a playlist, and puts a human review step between matching and liking.

## Operating Context
Three steps: `login` (paste browser request headers once), `match` (writes `matches.csv`, changes nothing), `like`. Between match and like the user reviews uncertain rows. Row statuses: `ok`, `review`, `not_found`, `already_liked`, `already_liked_other_version`. Only `ok` rows are liked. A real library left about 6% of songs needing manual review: mostly songs only available as fan uploads, or not on YouTube Music.

## Capabilities and Constraints
- Review decisions are stored in `matches.csv` (status column, optional `yt_url` override); the CSV stays the source of truth and must remain hand-editable.
- Video matches are second-class: fan uploads, lyric videos and covers are common, so nothing that isn't the artist's own upload is auto-approved.
- Tests run offline; nothing may hit the network in tests.
- Some YouTube videos refuse embedding; a link to YouTube Music is the fallback.

## Brand Commitments
Name: spotify-likes-to-ytmusic. Not affiliated with Spotify or YouTube/Google: do not use their logos or brand colours as if official. Plain, friendly, direct voice; never blame the user.

## Evidence on Hand
One real run: 941 liked songs, 885 transferred (94%), 56 left for manual review. No testimonials, user counts or press: do not invent any.

## Product Principles
1. Nothing changes on the user's account without an explicit step.
2. When unsure, ask the human; never guess a like.
3. Every step is resumable; closing the window loses nothing.
4. Written for someone who has never seen a terminal or a CSV.
5. Credentials (`browser.json`, copied headers) are handled like passwords.
