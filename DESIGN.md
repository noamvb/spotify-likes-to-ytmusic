---
name: spotify-likes-to-ytmusic review page
description: The radio music meeting's add sheet, where each uncertain match is auditioned and marked ADD or PASS.
colors:
  station-navy: "#14213d"
  navy-raised: "#1e2f55"
  navy-track: "#2c4170"
  on-navy: "#e9edf5"
  on-navy-dim: "#aab6cf"
  sheet: "#f3f5f2"
  paper: "#ffffff"
  ink: "#111a2e"
  ink-quiet: "#44506a"
  rule: "#d6dbe3"
  rule-strong: "#b9c1ce"
  add-teal: "#17766c"
  add-teal-deep: "#0f5f57"
  add-soft: "#dff0ec"
  add-on-navy: "#3fb8a8"
  pass-red: "#b8323b"
  pass-soft: "#f7e3e4"
  pass-on-navy: "#e8737a"
  look-amber: "#e3a21c"
  look-soft: "#fbefd2"
  look-ink: "#7a5200"
  on-air-red: "#e63946"
typography:
  display:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "clamp(2.3rem, 4.2vw, 4.4rem)"
    fontWeight: 700
    lineHeight: 0.98
    letterSpacing: "-0.005em"
  headline:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "clamp(2.2rem, 4vw, 3.6rem)"
    fontWeight: 700
    lineHeight: 1
  tally-figure:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "2.4rem"
    fontWeight: 700
    lineHeight: 1
    fontFeature: "tnum"
  title:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "1.35rem"
    fontWeight: 700
    letterSpacing: "0.04em"
  body:
    fontFamily: "Atkinson, Atkinson Hyperlegible, system-ui, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.5
  body-strong:
    fontFamily: "Atkinson, Atkinson Hyperlegible, system-ui, sans-serif"
    fontSize: "1.1rem"
    fontWeight: 700
    lineHeight: 1
  label:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "0.9rem"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.08em"
  tab:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "0.05em"
  mark:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "1.05rem"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "0.06em"
  library-number:
    fontFamily: "Station, Barlow Condensed, sans-serif"
    fontSize: "0.95rem"
    fontWeight: 600
    lineHeight: 1
    fontFeature: "tnum"
rounded:
  key: "4px"
  sheet: "6px"
  pill: "99px"
spacing:
  hairline: "2px"
  xs: "6px"
  sm: "10px"
  md: "14px"
  lg: "20px"
  xl: "28px"
components:
  button-add:
    backgroundColor: "{colors.add-teal}"
    textColor: "{colors.paper}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.sheet}"
    padding: "15px 22px"
  button-add-hover:
    backgroundColor: "{colors.add-teal-deep}"
  button-pass:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.pass-red}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.sheet}"
    padding: "15px 22px"
  button-pass-hover:
    backgroundColor: "{colors.pass-soft}"
  button-link:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.station-navy}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.sheet}"
    padding: "15px 22px"
  button-undo:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.station-navy}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.sheet}"
    padding: "15px 22px"
  tab:
    backgroundColor: "transparent"
    textColor: "{colors.on-navy-dim}"
    typography: "{typography.tab}"
    padding: "12px 16px 13px"
  tab-hover:
    backgroundColor: "{colors.navy-raised}"
    textColor: "{colors.on-navy}"
  tab-active:
    backgroundColor: "{colors.sheet}"
    textColor: "{colors.ink}"
  tab-count:
    backgroundColor: "{colors.navy-track}"
    textColor: "{colors.on-navy}"
    rounded: "{rounded.pill}"
    padding: "2px 7px"
  tab-count-look:
    backgroundColor: "{colors.look-amber}"
    textColor: "{colors.ink}"
  log-row:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    typography: "{typography.body}"
    padding: "11px 20px"
  log-row-current:
    backgroundColor: "{colors.paper}"
  status-chip-look:
    backgroundColor: "{colors.look-soft}"
    textColor: "{colors.look-ink}"
    rounded: "{rounded.pill}"
    padding: "5px 12px"
  status-chip-add:
    backgroundColor: "{colors.add-soft}"
    textColor: "{colors.add-teal}"
    rounded: "{rounded.pill}"
    padding: "5px 12px"
  status-chip-pass:
    backgroundColor: "{colors.pass-soft}"
    textColor: "{colors.pass-red}"
    rounded: "{rounded.pill}"
    padding: "5px 12px"
  compare-pair:
    backgroundColor: "{colors.paper}"
    rounded: "{rounded.sheet}"
    padding: "16px 18px"
  input-link:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sheet}"
    padding: "11px 12px"
  toast:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.sheet}"
    padding: "10px 10px 10px 18px"
  mark-add:
    textColor: "{colors.add-teal}"
    typography: "{typography.mark}"
    width: "4.6rem"
    height: "44px"
  mark-pass:
    textColor: "{colors.pass-red}"
    typography: "{typography.mark}"
    width: "4.6rem"
    height: "44px"
---

# Design System: spotify-likes-to-ytmusic review page

## Overview

**Creative North Star: "The Music Meeting Add Sheet"**

The review page is a radio station's weekly music meeting. Every uncertain match is a candidate: it gets auditioned beside what Spotify had, then marked ADD or PASS on the week's log sheet in grease pencil. A navy station shell holds an off-white sheet. On the left the queue runs as log rows with library numbers, and on the right the booth shows the song being auditioned. The page is built to be the opposite of a spreadsheet in a browser or a grey admin list.

Density is medium. Each row carries a number, a title, an artist and a mark; nothing else. The booth runs the song title at poster size in condensed station caps and leaves reading text in a sturdy, highly legible sans. State is carried by colour and nothing more ornate: teal means ADD, red means PASS, amber means "needs a look", and each colour holds that meaning everywhere it appears. Motion is a 90ms two-step change with no easing, like acetate cels swapping.

**Provenance.** The surface ships no raster imagery, so there is no raster provenance to record. Every visual is CSS or inline SVG written for this page: the shell, the rules, the segmented progress track, the grease-pencil strokes (hand-drawn path data in `app.js`), the button icons and the on-air dot. The two typefaces are self-hosted TTFs under the SIL Open Font License, with the licence texts beside them in `review/fonts/`: Atkinson Hyperlegible 400/700 and Barlow Condensed 600/700, the latter served as "Station". The page's content security policy allows only its own origin plus a youtube-nocookie frame, so no external fonts, scripts or images load. The only outside pixels are the embedded player, which is content, not design.

**Key Characteristics:**
- Navy station shell over an off-white log sheet, separated by ruled lines, not cards.
- Three state colours, each locked to one meaning: teal ADD, red PASS, amber needs-a-look.
- Condensed station caps (Barlow Condensed, served as "Station") for titles, labels, marks and numbers; Atkinson Hyperlegible for reading.
- Strict zero-padded library numbering (0002) in tabular figures.
- A hand-drawn grease-pencil mark is the signature, and it also undoes the decision.
- 90ms stepped transitions (`steps(2)`), never eased.

## Colors

A cool station navy and an off-white sheet carry the page; three saturated state colours do all the signalling.

### Primary
- **Station Navy** (station-navy): the top bar, the current-row rule, the player well and the gaps between progress segments. It is the frame of the whole page.
- **Navy Raised** (navy-raised): hover ground for tabs inside the bar.
- **Navy Track** (navy-track): the empty progress track and the resting tab-count pill. Also the link colour on the sheet.

### Secondary (state colours)
- **Add Teal** (add-teal): every ADD: the primary button, the ADD mark and ring, the ADD tally, the decided-add chip. **Add Teal Deep** (add-teal-deep) is its hover only. **Add Soft** (add-soft) is its chip ground. **Add On Navy** (add-on-navy) is the lighter teal for the filled progress segments, where full teal would vanish on navy.
- **Pass Red** (pass-red): every PASS: the Skip button's text and border, the PASS strike, the PASS tally, link-box errors. **Pass Soft** (pass-soft) is its hover and chip ground. **Pass On Navy** (pass-on-navy) fills PASS progress segments.
- **Look Amber** (look-amber): "needs a look": the counts on tabs that still hold undecided songs. **Look Soft** (look-soft) is the ground of the status chip and the explanatory notes; **Look Ink** (look-ink) is the chip's text.

### Tertiary
- **On-Air Red** (on-air-red): the dot by the product name and the dot on the row being auditioned. It marks "playing now" and nothing else. It is brighter than Pass Red so the two never read as the same signal.

### Neutral
- **Sheet** (sheet): the page ground, the sticky queue heading and the active tab, which joins the bar to the sheet.
- **Paper** (paper): raised writing surfaces: the current and hovered log row, the compare pair, the link box, inputs, secondary buttons.
- **Ink** (ink): body text, and the toast ground.
- **Ink Quiet** (ink-quiet): artists, library numbers, labels, help text.
- **Rule** (rule) and **Rule Strong** (rule-strong): the log-sheet lines between rows (Rule) and the edges of boxes and the queue heading (Rule Strong).
- **On Navy** (on-navy) and **On Navy Dim** (on-navy-dim): text on the bar, bright for figures and dim for words.

### Named Rules
**The One Colour Per State Rule.** Teal is only ADD, red is only PASS, amber is only "needs a look", the bright red dot is only "on air". A new surface uses these colours for these meanings and for nothing decorative.

**The Lighter-On-Navy Rule.** When a state colour sits on navy, it uses its On Navy tint (add-on-navy, pass-on-navy), never the sheet value.

## Typography

**Display Font:** Barlow Condensed 600/700, self-hosted and served as "Station" (fallback sans-serif)
**Body Font:** Atkinson Hyperlegible 400/700, self-hosted as "Atkinson" (fallback system-ui, sans-serif)

**Character:** Condensed station-identity caps against a humanist sans built for legibility. Station speaks in labels, numbers and the poster-scale title; Atkinson does all the reading.

### Hierarchy
- **Display** (Station 700, clamp(2.3rem, 4.2vw, 4.4rem), 0.98): the auditioned song's title in the booth, balanced and allowed to break anywhere so long titles stay on the sheet.
- **Headline** (Station 700, clamp(2.2rem, 4vw, 3.6rem), 1): the finished screen's heading.
- **Tally Figure** (Station 700, 2.4rem, tabular): the ×N counts on the finished screen.
- **Title** (Station 700, 1.35rem, 0.04em, uppercase): the product name in the bar.
- **Tab** (Station 600, 1.05rem, 0.05em, uppercase): filter tabs.
- **Mark** (Station 700, 1.05rem, 0.06em, uppercase): the ADD / PASS words inside the pencil marks; 1.6rem in the tally.
- **Label** (Station 600, 0.9-0.95rem, 0.08em, uppercase, ink-quiet): field labels of the compare pair ("From Spotify", "Found on YouTube Music") and the queue heading.
- **Library Number** (Station 600, 0.95rem, tabular): the row number in the log.
- **Body** (Atkinson 400, 1rem, 1.5): everything read. Finished-screen paragraphs at 1.15rem, capped at 60ch.
- **Body Strong** (Atkinson 700, 1.1rem, 1): button labels, row titles, compare-pair titles at 1.1rem.

### Named Rules
**The Tabular Figures Rule.** Every number a person compares (progress counts, tab counts, library numbers, match scores, tally figures) uses `font-variant-numeric: tabular-nums`.

**The Library Number Rule.** Song numbers are zero-padded to four digits (0002), in the log rows and after the artist on the booth's artist line. The number is the song's position in the Spotify likes, plus one.

**The Station Speaks In Caps Rule.** Uppercase belongs to Station only, for names, labels, tabs and marks. Atkinson is never set in caps.

## Layout

Two columns under a full-width bar. The bar holds the product name left and the progress readout right, with the filter tabs hanging from its foot. Below it the desk is a grid of `minmax(300px, 38fr)` queue and `62fr` booth, each scrolling on its own (max height `100vh - 110px`), separated by a single Rule line. The queue heading is sticky.

Booth content reads top to bottom: title, artist and number, status chip, compare pair, notes, the three action buttons, the link box when open, the player, then the key hints. Reading measures cap at 720px (compare pair, actions, notes, link box) and 600px (player, 16:9).

Spacing rhythm steps 2 / 6 / 10 / 14 / 20 / 28px. Log rows are 11px by 20px with a 3.6rem number column, a flexible song column and a 4.4rem mark slot. The booth pads 28px top and `clamp(20px, 4vw, 56px)` at the sides.

**Breakpoint: 860px.** Below it the page stops being a grid. The booth moves above the queue and both scroll with the page. The compare pair stacks, the key hints are hidden, and the bar pads 12px 16px. The toast centres along the bottom edge.

**The Nothing Disappears Rule.** Deciding a song never removes it. The row stays in its list with a mark, the count moves, and the progress track fills.

## Elevation & Depth

Depth comes from tone and rules, not shadow. The sheet is flat. Rows and boxes separate with 1px lines, and the "raised" surfaces are simply Paper white on the Sheet ground. One soft ambient shadow exists and is used only on things that float over the sheet or hold moving content.

### Shadow Vocabulary
- **Float** (`box-shadow: 0 1px 2px rgb(17 26 46 / 0.08), 0 6px 18px -6px rgb(17 26 46 / 0.18)`): the player well and the decision toast.
- **On-air halo** (`box-shadow: 0 0 0 3px rgb(230 57 70 / 0.25)`): the on-air dot by the product name only.
- **Current-row rule** (`box-shadow: inset 3px 0 0 #14213d`): a 3px navy bar on the left edge of the row being auditioned. It is a rule drawn with a shadow, not elevation.

### Named Rules
**The Ruled Sheet Rule.** Lists are separated by lines on one surface, never by stacked cards with shadows.

## Shapes

Corners are gently rounded at 6px on everything rectangular: buttons, boxes, the player, tabs (top corners only, so the active tab joins the sheet), the toast and the mark's hover ground. Keyboard hints use 4px with a 2px bottom border, like a keycap. Counts and status chips are full pills (99px). The progress track is square-ended and made of segments: one per uncertain song with a 2px navy gap between them, or one per ten songs above 60.

The one irregular shape is the grease-pencil stroke, which is drawn by hand on purpose. Every other edge is straight.

## Components

### Buttons
Large, plain, decisive. Each decision is one big target.
- **Shape:** gently rounded (6px), 2px border, 15px by 22px padding, Atkinson 700 at 1.1rem with a 20px inline-SVG stroke icon (check, cross, link, undo) before the label.
- **Add it (primary):** solid Add Teal with white text, growing from 200px. Hover deepens to Add Teal Deep.
- **Skip:** Paper ground, Pass Red text and border, growing from 160px. Hover fills Pass Soft.
- **Use a different link:** Paper ground, navy text, Rule Strong border; hover turns the border navy.
- **Undo:** Paper ground with navy text and border; hover fills Sheet.
- **Transitions:** background and border step over 90ms in two frames. Disabled buttons drop to 50% opacity with a progress cursor.

### Tabs
- **Style:** Station caps in On Navy Dim on the bar, with a pill count after the label.
- **States:** hover raises to Navy Raised; the current tab takes the Sheet ground and Ink text so it reads as the top of the sheet. A tab that still holds undecided songs shows its count in Look Amber.
- **Built set:** Needs a look, Not found, Already liked, Matched automatically.

### Log Rows (queue)
- **Style:** full-width button rows on the sheet, ruled by 1px Rule lines; library number, bold title over quiet artist (both truncate), mark slot.
- **States:** hover and current take a Paper ground. The current row also gets the 3px navy left rule and an on-air dot before its number.

### Compare Pair
- **Style:** one Paper box (Rule Strong border, 6px) split into two halves by a Rule line: "From Spotify" and "Found on YouTube Music", each with a Station label, a bold title, quiet meta and underlined links. The match score sits in the meta line as tabular "Match 66%". Below 860px the halves stack.

### Status Chip and Notes
- **Chip:** a pill with an 8px dot in its own colour; the needs-a-look chip uses Look Soft with Look Ink text, the decided chips use Add Soft and Pass Soft.
- **Notes:** Look Soft blocks (6px, 12px by 14px) that explain a risk in plain words, such as a fan-upload video or a song you already liked.

### Link Box (input)
- **Style:** a Paper box holding a bold label, help text and an input with a 2px Rule Strong border and 6px radius. The submit button is a compact Add button (11px by 18px).
- **Focus:** the border turns navy and the amber focus ring sits flush (offset 0).
- **Error:** bold Pass Red text under the row.

### Decision Toast
- **Style:** an Ink bar with 6px corners, white text and an outlined Station-caps Undo button (44px tall).
- **Placement:** fixed at the foot of the queue column on desktop, never over the player. Its width is capped to the column. Below 860px it centres along the bottom.
- **Behaviour:** it holds 10s when it offers Undo and 6s otherwise. The countdown pauses while it is hovered or focused, and restarts when the pointer and focus have left.

### Grease-Pencil Mark (signature)
The mark is what the sheet is for. When a song is decided, a hand stroke in its state colour is drawn over the word on the log row: a loose ring that overshoots its start around ADD (Add Teal, tilted -3deg), or a slightly rising strike with a hooked tail through PASS (Pass Red).
- **Construction:** inline SVG in a 100 by 40 box, stretched to the slot. Each mark is two paths, a 2.4 main stroke and a 1.2 thin stroke at 70% opacity, so it reads as one line of uneven pressure. Round caps and joins.
- **Draw-on:** a newly made mark draws over 180ms in two frames (`steps(2)`). Marks that already exist render complete. Reduced motion shows the mark complete.
- **Undo:** the mark is a button (4.6rem by at least 44px). One click undoes that song; its label reads "Undo: added/skipped [title]". Hover gives it a Paper ground and underlines the word.
- **Tally:** the finished screen repeats the same marks at 1.6rem with a 46px stroke beside tabular ×N figures: "×12 songs will be liked", "×4 songs skipped".

### Progress Track
- **Style:** a 10px Navy Track bar in the shell beside "12 of 56 decided". ADD fills from the left in Add On Navy, then PASS in Pass On Navy. A navy overlay cuts it into one segment per uncertain song, 2px gaps; above 60 songs, one segment per ten. Widths step in two frames over 90ms.

## Do's and Don'ts

### Do:
- **Do** mark every decision with the grease-pencil stroke in its state colour, and make that mark the one-click undo.
- **Do** keep each state colour locked to its meaning: Add Teal for ADD, Pass Red for PASS, Look Amber for needs-a-look, On-Air Red for the song being auditioned.
- **Do** set every comparable number in tabular figures, and number songs as four zero-padded digits (0002).
- **Do** step state changes over 90ms in two frames (`steps(2)`), and drop them under `prefers-reduced-motion`.
- **Do** separate list items with 1px ruled lines on the sheet, and raise a surface only by switching it to Paper white.
- **Do** draw every visual in CSS or inline SVG; the page ships no raster images.
- **Do** keep touch targets at 44px or more for marks and the toast's Undo.

### Don't:
- **Don't** remove a decided song from view; mark it and leave it in the list.
- **Don't** use eased curves or long fades for state changes.
- **Don't** set Atkinson in uppercase, or set reading text in Station.
- **Don't** use teal, red or amber as decoration, or put the full sheet-value state colours on navy.
- **Don't** separate rows with shadowed cards.
- **Don't** use Spotify or YouTube logos or brand colours; the page names them in plain text only.
