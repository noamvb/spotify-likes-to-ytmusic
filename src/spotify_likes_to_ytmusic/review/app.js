"use strict";

const TOKEN = document.querySelector('meta[name="review-token"]').content;
const UNCERTAIN = ["review", "not_found", "already_liked_other_version"];
const TABS = [
  { kind: "review", label: "Needs a look", tone: "look" },
  { kind: "not_found", label: "Not found", tone: "look" },
  { kind: "already_liked_other_version", label: "Already liked", tone: "look" },
  { kind: "ok", label: "Matched automatically", tone: "" },
];

const state = { rows: [], tab: "review", current: null, busy: false, linkOpen: false, stamped: null };

// ---------- helpers ----------
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") node.className = v;
    else if (k.startsWith("on")) node.addEventListener(k.slice(2), v);
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) if (c !== null && c !== undefined && c !== false) node.append(c);
  return node;
}

function icon(name) {
  const paths = {
    check: "M4 12.5l5 5L20 6.5",
    cross: "M6 6l12 12M18 6L6 18",
    link: "M10 14a4 4 0 005.66 0l3-3a4 4 0 00-5.66-5.66l-1 1M14 10a4 4 0 00-5.66 0l-3 3a4 4 0 005.66 5.66l1-1",
    undo: "M9 14L4 9l5-5M4 9h10a6 6 0 010 12h-3",
    out: "M14 4h6v6M20 4l-9 9M18 14v5a1 1 0 01-1 1H5a1 1 0 01-1-1V7a1 1 0 011-1h5",
  };
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2.2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", paths[name]);
  svg.append(p);
  return svg;
}

const kindOf = (r) => r.original_status || r.status;
const isDecided = (r) => Boolean(r.original_status);
const needsDecision = (r) => !isDecided(r) && UNCERTAIN.includes(r.status);
const libNo = (r) => String(Number(r.order) + 1).padStart(4, "0");

const VID = /^[A-Za-z0-9_-]{11}$/;
// Same rules as video_id_from_link / row_video_id in review.py.
const LINK_IDS = [/[?&]v=([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])/, /youtu\.be\/([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])/,
  /\/(?:shorts|embed|live|v)\/([A-Za-z0-9_-]{11})(?![A-Za-z0-9_-])/];
function videoId(r) {
  const url = (r.yt_url || "").trim();
  if (!url) return VID.test(r.yt_videoId || "") ? r.yt_videoId : "";
  if (VID.test(url)) return url;
  const m = LINK_IDS.map((re) => re.exec(url)).find(Boolean);
  return m && m[1] !== "videoseries" ? m[1] : "";
}
const unreadableLink = (r) => Boolean((r.yt_url || "").trim()) && !videoId(r);
function safeHref(url) {
  try { return new URL(url).protocol === "https:" ? url : ""; } catch { return ""; }
}
const SVG_NS = "http://www.w3.org/2000/svg";
// Hand strokes, drawn once by hand in a 100x40 box: a loose ring that overshoots its start (ADD)
// and a slightly rising strike with a hooked tail (PASS). Two passes of differing width read as
// one grease-pencil line of uneven pressure.
const STROKES = {
  add: ["M60 5C30 2 6 9 5 21c-1 12 22 17 48 16 26-1 44-8 43-19C95 8 74 3 47 6",
        "M57 7C32 5 10 11 9 21c0 10 20 14 44 13 23-1 40-7 39-16"],
  pass: ["M3 24C25 21 52 19 97 15", "M5 26c24-3 50-6 89-9l3-2"],
};
function pencil(kind, fresh) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("viewBox", "0 0 100 40");
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("class", "pencil" + (fresh ? " is-new" : ""));
  STROKES[kind].forEach((d, i) => {
    const p = document.createElementNS(SVG_NS, "path");
    p.setAttribute("d", d);
    p.setAttribute("pathLength", "1");
    p.setAttribute("class", i ? "pencil-thin" : "pencil-main");
    svg.append(p);
  });
  return svg;
}
function markOf(r) {
  if (!isDecided(r)) return null;
  return r.status === "skipped" ? { cls: "mark-pass", kind: "pass", text: "Pass", verb: "skipped" }
                                 : { cls: "mark-add", kind: "add", text: "Add", verb: "added" };
}
function spotifyLink(r) {
  const m = /^spotify:track:([A-Za-z0-9]+)$/.exec(r.spotify_uri || "");
  return m ? "https://open.spotify.com/track/" + m[1] : null;
}
function searchLink(r) {
  return "https://music.youtube.com/search?q=" + encodeURIComponent(`${r.spotify_title} ${r.spotify_artist}`);
}
function rowsIn(kind) { return state.rows.filter((r) => kindOf(r) === kind); }

function toastArm(t) {
  clearTimeout(toast.timer);
  toast.timer = setTimeout(() => { t.hidden = true; }, toast.ms);
}
function toast(message, undoOrder = null) {
  const t = document.getElementById("toast");
  t.replaceChildren(el("span", {}, message));
  if (undoOrder !== null) {
    const b = el("button", { type: "button", class: "toast-undo" }, "Undo");
    b.addEventListener("click", () => { t.hidden = true; decide("undo", "", undoOrder); });
    t.append(b);
  }
  t.hidden = false;
  toast.ms = undoOrder !== null ? 10000 : 6000;
  if (!toast.wired) {  // the note waits while it is pointed at or holds keyboard focus
    toast.wired = true;
    const hold = () => clearTimeout(toast.timer);
    const release = () => setTimeout(() => { if (!t.matches(":hover, :focus-within")) toastArm(t); });
    t.addEventListener("mouseenter", hold);
    t.addEventListener("focusin", hold);
    t.addEventListener("mouseleave", release);
    t.addEventListener("focusout", release);
  }
  if (t.matches(":hover, :focus-within")) clearTimeout(toast.timer); else toastArm(t);
}

// ---------- data ----------
async function api(path, body) {
  const res = await fetch(path, {
    method: body ? "POST" : "GET",
    headers: { "X-Review-Token": TOKEN, "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  let data = {};
  try { data = await res.json(); } catch (_) { /* not JSON */ }
  if (!res.ok) throw new Error(data.error || "Something went wrong. Check that the review window is still open.");
  return data;
}

async function load() {
  try {
    const data = await api("/api/rows");
    state.rows = data.rows;
  } catch (e) {
    document.getElementById("booth").replaceChildren(
      el("p", { class: "booth-loading" }, "Couldn't load your matches. Make sure the review window is still open, then reload this page."));
    return;
  }
  const first = TABS.find((t) => rowsIn(t.kind).some(needsDecision)) || TABS[0];
  state.showFinish = !state.rows.some(needsDecision);
  state.tab = first.kind;
  state.current = (rowsIn(state.tab).find(needsDecision) || rowsIn(state.tab)[0] || {}).order ?? null;
  render();
}

const DONE_WORD = { add: "Added", skip: "Skipped", link: "Saved your link for" };
async function decide(action, link = "", order = state.current) {
  const r = state.rows.find((x) => x.order === order);
  if (!r || state.busy) return;
  state.busy = true;
  renderBooth();
  try {
    const { row } = await api("/api/decide", {
      order: r.order, action, link,
      // what is on screen, so the server can refuse if matches.csv has moved on
      song: [r.spotify_uri, r.spotify_title, r.spotify_artist, r.spotify_album].map((v) => v || ""),
      match: [r.yt_url, r.yt_videoId].map((v) => v || ""),
    });
    Object.assign(r, row);
    state.stamped = action === "undo" ? null : r.order;
    state.linkOpen = false;
    state.linkError = "";
    state.linkDraft = "";
    if (action !== "undo") {
      advance(r);
      toast(`${DONE_WORD[action]} “${r.spotify_title}”.`, r.order);
    } else {
      state.current = r.order;
      state.tab = kindOf(r);
      document.getElementById("toast").hidden = true;
    }
  } catch (e) {
    if (action === "link") state.linkError = e.message;
    else toast(e.message);
  } finally {
    state.busy = false;
    render();
  }
}

function advance(fromRow) {
  const list = rowsIn(state.tab);
  const i = list.indexOf(fromRow);
  const after = [...list.slice(i + 1), ...list.slice(0, i)].find(needsDecision);
  if (after) { state.current = after.order; return; }
  const otherTab = TABS.find((t) => rowsIn(t.kind).some(needsDecision));
  if (otherTab) {
    state.tab = otherTab.kind;
    state.current = rowsIn(otherTab.kind).find(needsDecision).order;
    return;
  }
  state.current = fromRow.order; // everything decided: stay, booth shows the finish
}

// ---------- render ----------
function render() { renderBar(); renderLog(); renderBooth(); }

function renderBar() {
  const uncertain = state.rows.filter((r) => UNCERTAIN.includes(kindOf(r)));
  const added = uncertain.filter((r) => isDecided(r) && r.status !== "skipped").length;
  const passed = uncertain.filter((r) => isDecided(r) && r.status === "skipped").length;
  const total = uncertain.length || 1;
  document.getElementById("decided-count").textContent = added + passed;
  document.getElementById("total-count").textContent = uncertain.length;
  document.getElementById("progress-add").style.width = (100 * added / total) + "%";
  document.getElementById("progress-pass").style.width = (100 * passed / total) + "%";
  // one segment per song; past 60 songs, one per ten
  const track = document.querySelector(".progress-track");
  track.style.setProperty("--segs", uncertain.length > 60 ? Math.ceil(uncertain.length / 10) : total);

  const tabs = TABS.map((t) => {
    const list = rowsIn(t.kind);
    const open = t.kind === "ok" ? list.length : list.filter(needsDecision).length;
    return el("button", {
      class: "tab", type: "button", "data-tone": open && t.tone ? t.tone : null,
      "aria-current": t.kind === state.tab ? "page" : null,
      onclick: () => { state.tab = t.kind; state.current = (list.find(needsDecision) || list[0] || {}).order ?? null; state.linkOpen = false; render(); },
    }, t.label, el("span", { class: "tab-count", "aria-label": t.kind === "ok" ? `${open} songs` : `${open} left` }, String(open)));
  });
  document.getElementById("tabs").replaceChildren(...tabs);
}

function renderLog() {
  const list = rowsIn(state.tab);
  const log = document.getElementById("log");
  const empty = document.getElementById("queue-empty");
  empty.hidden = list.length > 0;
  empty.textContent = {
    review: "No songs need a look.",
    not_found: "Every song was found on YouTube Music.",
    already_liked_other_version: "None of these songs were already in your likes.",
    ok: "No songs were matched automatically.",
  }[state.tab];
  log.replaceChildren(...list.map((r) => {
    const mark = markOf(r);
    const fresh = state.stamped === r.order;
    const stamp = mark && el("button", {
      class: `mark ${mark.cls}`, type: "button", title: "Undo",
      "aria-label": `Undo: ${mark.verb} ${r.spotify_title}`,
      onclick: () => { state.current = r.order; decide("undo", "", r.order); },
    }, el("span", { class: "mark-word" }, mark.text), pencil(mark.kind, fresh));
    return el("li", { class: "log-item" }, el("button", {
      class: "log-row", type: "button", "aria-current": r.order === state.current ? "true" : null,
      onclick: () => { state.current = r.order; state.linkOpen = false; state.stamped = null; state.showFinish = false; render(); },
    },
    el("span", { class: "log-no" }, libNo(r)),
    el("span", { class: "log-song" }, el("span", { class: "log-title" }, r.spotify_title), el("span", { class: "log-artist" }, r.spotify_artist)),
    el("span", { class: "mark-slot", "aria-hidden": "true" })), stamp);
  }));
  const cur = log.querySelector('[aria-current="true"]');
  if (cur) cur.scrollIntoView({ block: "nearest" });
}

function statusChip(r) {
  if (r.status === "ok" && unreadableLink(r)) return el("span", { class: "status-chip chip-look" }, "Link can't be read: won't be liked");
  if (isDecided(r)) {
    if (r.status === "skipped") return el("span", { class: "status-chip chip-pass" }, "Skipped: won't be liked");
    return el("span", { class: "status-chip chip-add" }, r.yt_url && videoId(r) !== r.yt_videoId ? "Added, with your link" : "Added: will be liked");
  }
  if (r.status === "ok") return el("span", { class: "status-chip chip-add" }, "Matched automatically: will be liked");
  return el("span", { class: "status-chip chip-look" }, {
    review: "Not sure this is the right song",
    not_found: "Not found on YouTube Music",
    already_liked_other_version: "You may already have this one",
  }[r.status]);
}

function renderBooth() {
  const booth = document.getElementById("booth");
  if (booth.dataset.shown !== String(state.current)) { booth.scrollTop = 0; booth.dataset.shown = String(state.current); }
  const anyLeft = state.rows.some(needsDecision);
  const uncertainCount = state.rows.filter((x) => UNCERTAIN.includes(kindOf(x))).length;
  if (!anyLeft && (state.stamped || state.showFinish) && uncertainCount) return booth.replaceChildren(finishView());
  const r = state.rows.find((x) => x.order === state.current);
  if (!r) {
    booth.replaceChildren(anyLeft || uncertainCount ? el("p", { class: "booth-loading" }, "Pick a song from the list.")
      : finishView(true));
    return;
  }
  const kind = kindOf(r);
  const vid = videoId(r);
  const hasCandidate = Boolean(vid);
  const ytTitle = r.yt_url && vid !== r.yt_videoId ? "Your link" : (r.yt_title || "No match");

  const spotify = el("div", { class: "side" },
    el("p", { class: "side-label" }, "From Spotify"),
    el("p", { class: "side-title" }, r.spotify_title),
    el("p", { class: "side-meta" }, [r.spotify_artist, r.spotify_album].filter(Boolean).join(" · ")),
    spotifyLink(r) && el("p", { class: "side-links" }, el("a", { href: spotifyLink(r), target: "_blank", rel: "noopener noreferrer" }, "Open in Spotify")));
  const found = el("div", { class: "side" },
    el("p", { class: "side-label" }, "Found on YouTube Music"),
    hasCandidate
      ? [el("p", { class: "side-title" }, ytTitle),
         el("p", { class: "side-meta" }, [r.yt_artists, r.score && ytTitle !== "Your link" ? `Match ${Math.round(Number(r.score) * 100)}%` : ""].filter(Boolean).join(" · ")),
         el("p", { class: "side-links" },
           el("a", { href: `https://music.youtube.com/watch?v=${vid}`, target: "_blank", rel: "noopener noreferrer" }, "Open in YouTube Music"),
           el("a", { href: searchLink(r), target: "_blank", rel: "noopener noreferrer" }, "Search for other versions"))]
      : [el("p", { class: "side-title" }, unreadableLink(r) ? "Your link can't be read" : "Nothing close enough"),
         el("p", { class: "side-links" }, el("a", { href: searchLink(r), target: "_blank", rel: "noopener noreferrer" }, "Search YouTube Music for it"))]);

  const notes = [];
  if (kind === "already_liked_other_version" && r.existing_liked_title) {
    notes.push(el("p", { class: "note" }, "You already liked ", el("strong", {}, r.existing_liked_title),
      r.existing_liked_artists ? ` by ${r.existing_liked_artists}` : "", ". Add this version too, or skip it to keep just that one. ",
      safeHref(r.existing_liked_url) && el("a", { href: safeHref(r.existing_liked_url), target: "_blank", rel: "noopener noreferrer" }, "Hear the one you have")));
  }
  if (hasCandidate && r.yt_type === "videos" && ytTitle !== "Your link") {
    notes.push(el("p", { class: "note" }, "This is a regular video, not the official song. Listen for a moment to check it isn't a cover, a live version or a lyrics video."));
  }

  const player = el("div", { class: "player" }, hasCandidate
    ? el("iframe", {
        src: `https://www.youtube-nocookie.com/embed/${vid}?rel=0`, title: `Player: ${ytTitle}`,
        allow: "autoplay; encrypted-media; picture-in-picture", allowfullscreen: true, referrerpolicy: "strict-origin-when-cross-origin",
      })
    : el("div", { class: "player-missing" }, el("p", {}, "No song to play yet. Search YouTube Music, then paste the link below.")));

  const labels = {
    review: ["Add it", "Skip"],
    not_found: [ytTitle === "Your link" ? "Add it" : null, "Skip it"],
    already_liked_other_version: ["Add this version too", "Skip, keep mine"],
    ok: ["Keep it", "Skip"],
  }[kind];
  const disabled = state.busy ? true : null;
  const actions = el("div", { class: "actions" },
    labels[0] && hasCandidate && el("button", { class: "btn btn-add", type: "button", disabled, onclick: () => decide("add") }, icon("check"), labels[0]),
    el("button", { class: "btn btn-pass", type: "button", disabled, onclick: () => decide("skip") }, icon("cross"), labels[1]),
    el("button", { class: "btn btn-link", type: "button", disabled, "aria-expanded": String(state.linkOpen || !hasCandidate),
      onclick: () => { state.linkOpen = !state.linkOpen; state.linkError = ""; renderBooth(); document.getElementById("link-input")?.focus(); } },
    icon("link"), hasCandidate ? "Use a different link" : "Paste a link"),
    isDecided(r) && el("button", { class: "btn btn-undo", type: "button", disabled, onclick: () => decide("undo") }, icon("undo"), "Undo"));

  const linkbox = (state.linkOpen || !hasCandidate) && el("form", { class: "linkbox", onsubmit: (e) => { e.preventDefault(); state.linkDraft = e.target.link.value; decide("link", e.target.link.value); } },
    el("label", { for: "link-input" }, "Link to the right song"),
    el("p", { class: "linkbox-help", id: "link-help" }, "Find the song on YouTube Music, copy the address from the browser bar, and paste it here. It will be liked instead."),
    el("div", { class: "linkbox-row" },
      el("input", { id: "link-input", name: "link", type: "text", inputmode: "url", spellcheck: "false", autocomplete: "off", placeholder: "https://music.youtube.com/watch?v=…", "aria-describedby": "link-help", required: true, value: state.linkError ? (state.linkDraft || "") : null }),
      el("button", { class: "btn btn-add", type: "submit", disabled }, "Use this link")),
    state.linkError && el("p", { class: "linkbox-error" }, state.linkError));

  booth.replaceChildren(...[
    el("h1", { class: "booth-title" }, r.spotify_title),
    el("p", { class: "booth-artist" }, r.spotify_artist, el("span", { class: "booth-no", title: "Position in your Spotify likes" }, " · " + libNo(r))),
    el("div", { class: "booth-status" }, statusChip(r)),
    el("div", { class: "compare" }, spotify, found),
    ...notes,
    actions,
    linkbox,
    player,
    el("p", { class: "keys" }, "Keys: ", el("kbd", {}, "A"), " add · ", el("kbd", {}, "S"), " skip · ", el("kbd", {}, "L"), " link · ",
      el("kbd", {}, "U"), " undo · ", el("kbd", {}, "↑"), " ", el("kbd", {}, "↓"), " move"),
  ].filter(Boolean));
}

function finishView(nothingToDo = false) {
  const uncertain = state.rows.filter((r) => UNCERTAIN.includes(kindOf(r)));
  const added = uncertain.filter((r) => r.status === "ok").length;
  const skipped = uncertain.filter((r) => r.status === "skipped").length;
  return el("div", { class: "done" },
    el("h2", {}, nothingToDo ? "Nothing needs a decision" : "Every song has a decision"),
    !nothingToDo && el("ul", { class: "done-counts" },
      el("li", { class: "tally tally-add" }, el("span", { class: "tally-mark", "aria-hidden": "true" }, el("span", { class: "mark-word" }, "Add"), pencil("add", false)),
        el("strong", {}, `×${added}`), el("span", { class: "tally-label" }, added === 1 ? "song will be liked" : "songs will be liked")),
      el("li", { class: "tally tally-pass" }, el("span", { class: "tally-mark", "aria-hidden": "true" }, el("span", { class: "mark-word" }, "Pass"), pencil("pass", false)),
        el("strong", {}, `×${skipped}`), el("span", { class: "tally-label" }, skipped === 1 ? "song skipped" : "songs skipped"))),
    el("p", {}, "Everything is saved. You can close this page and the review window, then run the last step, ",
      el("strong", {}, "Like songs"), " (2_like_songs.bat). Nothing is liked until you do."),
    el("p", {}, "Changed your mind? Pick any song in the list to change or undo its decision."));
}

// ---------- keyboard ----------
document.addEventListener("keydown", (e) => {
  if (e.target.closest("input, textarea") || e.ctrlKey || e.metaKey || e.altKey) return;
  const list = rowsIn(state.tab);
  const i = list.findIndex((r) => r.order === state.current);
  const key = e.key.toLowerCase();
  const r = list[i];
  if (key === "arrowdown" || key === "j" || key === "arrowup" || key === "k") {
    const next = list[i + ((key === "arrowdown" || key === "j") ? 1 : -1)];
    if (next) { state.current = next.order; state.linkOpen = false; state.stamped = null; render(); }
    e.preventDefault();
  } else if (key === "a" && r && videoId(r) && (kindOf(r) !== "not_found" || videoId(r) !== r.yt_videoId)) decide("add");
  else if (key === "s" && r) decide("skip");
  else if (key === "u" && r && isDecided(r)) decide("undo");
  else if (key === "l" && r) {
    state.linkOpen = true; renderBooth();
    document.getElementById("link-input")?.focus();
    e.preventDefault();
  }
});

load();
