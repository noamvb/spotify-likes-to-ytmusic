---
version: 1
slug: "src-spotify-likes-to-ytmusic-review-index-html"
primary_target: "src/spotify_likes_to_ytmusic/review/index.html"
related_targets: []
---

# Review page

Scope: the `review` command's local page for `matches.csv`. Mode: Operate.
Audience: non-technical people leaving Spotify, one sitting, 20-200 uncertain songs.
Task: for each uncertain row, listen and decide Add it / Skip / Use a different link; decisions save straight into matches.csv.
Constraints: plain words (no CSV or status jargon in the UI), stdlib server, works offline except the embedded player, keyboard optional, never likes anything itself.

## Direction contract

THESIS: Reviewing matches is the radio music meeting: every candidate is auditioned, then marked ADD or PASS on the week's sheet. Refuses the spreadsheet-in-a-browser and the grey admin list.

OWN-WORLD: Station navy shell (#14213d family) with an off-white sheet ground; teal ADD, red PASS, amber "needs a look", each held everywhere. Condensed station-identity caps for the small labels, a sturdy humanist sans for reading, tabular figures for numbers and scores. Rows in log-sheet rhythm with ruled lines; the on-air red dot marks the song playing now.

STORY: The visitor sees how many songs need them, hears each candidate side by side with what Spotify had, marks it, and sees the sheet fill with marks until nothing is left; then it says the like step is safe to run.

FIRST VIEWPORT: Navy top bar: product name left, progress "12 of 56 decided" with a segmented bar, filter tabs (Needs a look / Not found / Already liked another version / Decided). Left column (~38%): the queue as log rows (library number, title, artist, mark). Right: current song title at poster scale, "From Spotify" vs "Found on YouTube Music" pair, embedded player, three large buttons in a row: Add it (teal, primary), Skip, Use a different link.

FORM: Music Meeting Add Sheet, candidate 5 of my grounded list. seed:99329c5301f80fa9. Signature move: the grease-pencil mark: deciding stamps ADD or PASS onto the log row with a two-frame step; it stays, one click undoes it. Raises: nothing disappears (ticket wallet); one colour per state (transit); tabular figures (datamatics); poster-scale title, no chrome (metro); strict library numbering (catalog sleeve); 90ms stepped state changes, no easing (acetate).

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance
