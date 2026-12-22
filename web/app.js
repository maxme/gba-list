"use strict";
// The games come from the published tab of the Google Sheet (config.json), or from
// the copy made by "python3 -m gbalist site" when the tab cannot be read.
// Everything read is shown as text: nothing from the data is turned into HTML.
// The texts of the interface come from i18n.js (I18N.t), loaded first.

const SOURCES = ["Metacritic", "GameRankings", "IGN", "GameSpot", "Famitsu", "Nintendo Power", "Game Informer", "Gamekult", "GBAmk2"];
const PAGE = 60;
const $ = (selector) => document.querySelector(selector);
const form = $("#filters");
const dialog = $("#game");
const COVER = "gba-cover"; // this browser only: "jp", "us" or "eu" (see settings.html)
const COVER_NAMES = ["jp", "us", "eu"];
let coverMode = loadCover();
const MARKS = "gba-marks"; // this browser only: { game id: "owned" | "wanted" }
const PROGRESS = "gba-progress"; // this browser only: { game id: { rating, acquired, note, and older finished/ended values } }, see loadProgress
// The language of the titles: "en", "fr" or "ja", chosen in settings.html, else as I18N.titleLanguage says.
const TITLE_LANGUAGES = ["en", "fr", "ja"];
const MARK_NAMES = ["owned", "wanted"];
const { t } = I18N;
const FILTER_FIELDS = ["q", "type", "year", "time", "sort", "mark"];
let marks = loadMarks();
let progress = loadProgress();
let language = I18N.titleLanguage();
let source = { key: "source.loading", vars: {} }; // the message under the title
let games = [];
let found = [];
let shown = 0;
let openedHere = false;

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined && text !== null) node.textContent = text;
  return node;
}

function parseCSV(text) {
  const rows = [];
  let row = [], cell = "", quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (quoted) {
      if (c !== '"') cell += c;
      else if (text[i + 1] === '"') { cell += '"'; i++; }
      else quoted = false;
    } else if (c === '"') quoted = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
    else if (c !== "\r") cell += c;
  }
  if (cell !== "" || row.length) { row.push(cell); rows.push(row); }
  return rows;
}

const fold = (text) => text.normalize("NFD").replace(/\p{Diacritic}/gu, "").toLowerCase().replace(/’/g, "'");

function number(text) {
  const cleaned = String(text ?? "").replace(/\s/g, "").replace(",", ".");
  const value = Number(cleaned);
  return cleaned !== "" && Number.isFinite(value) ? value : null;
}

function toGames(table, extra) {
  const header = table[0].map((title) => title.replace(/^﻿/, "").trim());
  const column = new Map(header.map((title, position) => [title, position]));
  if (!column.has("ID") || !column.has("Nom")) throw new Error("colonnes « ID » et « Nom » absentes");
  const list = [];
  for (const cells of table.slice(1)) {
    const read = (title) => (column.has(title) ? (cells[column.get(title)] ?? "").trim() : "");
    const name = read("Nom");
    if (!name) continue;
    const id = read("ID") || name;
    const [cover, screen, developer, publisher, article, japaneseCover, japaneseTitle, alternative, americanCover, europeanCover] =
      Object.hasOwn(extra.games, id) ? extra.games[id] : [];
    const image = (path) => (!path ? "" : path.startsWith("https://") ? path : extra.base + path);
    const french = read("Titre français");
    list.push({
      id, name, french, type: read("Type"), year: number(read("Année")), summary: read("Résumé"),
      average: number(read("Note moyenne (/100)")), count: number(read("Nb de notes")) ?? 0,
      marks: SOURCES.map((source) => [source, number(read(source + " /100"))]).filter(([, mark]) => mark !== null),
      others: [number(read("Autres (moyenne /100)")), number(read("Autres (nombre)"))],
      quick: number(read("Durée rapide (h)")), time: number(read("Durée normale (h)")),
      full: number(read("Durée 100 % (h)")), votes: number(read("Votes durée")),
      cover: image(cover), japaneseCover: image(japaneseCover), screen: image(screen), developer, publisher, article,
      translations: (Object.hasOwn(extra.games, id) && extra.games[id][10]) || {},
      japaneseTitle: japaneseTitle || "",
      usCover: image(americanCover), euCover: image(europeanCover),
      search: fold([name, french, japaneseTitle, alternative].filter(Boolean).join(" ")),
    });
  }
  if (!list.length) throw new Error("aucun jeu");
  return list;
}

function loadMarks() {
  try {
    const saved = JSON.parse(localStorage.getItem(MARKS) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function saveMarks() {
  try { localStorage.setItem(MARKS, JSON.stringify(marks)); } catch { /* storage refused */ }
}

// Pressing the same mark again clears it: a game is owned, wanted, or neither.
function toggleMark(id, mark) {
  if (marks[id] === mark) delete marks[id];
  else marks[id] = mark;
  saveMarks();
}

const markOf = (game) => (Object.hasOwn(marks, game.id) ? marks[game.id] : "");

// This browser only, kept apart from the marks: { game id: { rating: 0 to 10, acquired: "YYYY-MM-DD",
// note: "text" } }. The rating matches the sheet's "Ma note (/10)", exported with the settings; the
// others stay in the JSON backup. Entries saved before the "finished" flag was retired keep their
// old "finished" and "ended" values: they are kept as they are, and never shown or changed here.
const NOTE_MAX = 2000; // as in settings.js
const isDate = (value) => typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)
  && !Number.isNaN(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;

function loadProgress() {
  try {
    const saved = JSON.parse(localStorage.getItem(PROGRESS) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function saveProgress() {
  try { localStorage.setItem(PROGRESS, JSON.stringify(progress)); } catch { /* storage refused */ }
}

// Changes the rating, the date or the note of a game; an entry with nothing left is removed.
function setProgress(id, change) {
  const entry = { ...progress[id], ...change };
  if (!Number.isInteger(entry.rating)) delete entry.rating;
  if (!isDate(entry.acquired)) delete entry.acquired;
  if (typeof entry.note !== "string" || !entry.note.trim()) delete entry.note;
  else entry.note = entry.note.slice(0, NOTE_MAX);
  if (Object.keys(entry).length) progress[id] = entry;
  else delete progress[id];
  saveProgress();
}

const ratingOf = (game) => {
  const rating = progress[game.id]?.rating;
  return Number.isInteger(rating) && rating >= 0 && rating <= 10 ? rating : "";
};
const dateOf = (game, key) => (isDate(progress[game.id]?.[key]) ? progress[game.id][key] : "");
const noteOf = (game) => (typeof progress[game.id]?.note === "string" ? progress[game.id].note : "");

// The title in the chosen language, then the other titles the game has.
// A title missing in the chosen language falls back to the English name.
function titles(game) {
  const all = { en: game.name, fr: game.french, ja: game.japaneseTitle };
  const main = all[language] || game.name;
  const others = TITLE_LANGUAGES
    .filter((lang) => all[lang] && all[lang] !== main)
    .map((lang) => ({ lang, text: all[lang] }));
  return { main, others };
}

const grade = (mark) => (mark === null ? "unrated" : mark >= 75 ? "good" : mark >= 60 ? "fair" : "poor");
const hours = (value) => t("unit.hours", { n: value });
const byName = (a, b) => a.name.localeCompare(b.name, "fr", { numeric: true });
const nullsLast = (a, b, direction) => (a === null) - (b === null) || (a === null ? 0 : (a - b) * direction);
// Owned first, then wanted, then the rest.
const markRank = (game) => ({ owned: 0, wanted: 1 })[markOf(game)] ?? 2;
const byJapanese = (a, b) => (a.japaneseTitle === "") - (b.japaneseTitle === "")
  || a.japaneseTitle.localeCompare(b.japaneseTitle, "ja") || byName(a, b);
const ORDERS = {
  best: (a, b) => nullsLast(a.average, b.average, -1) || byName(a, b),
  worst: (a, b) => nullsLast(a.average, b.average, 1) || byName(a, b),
  most: (a, b) => b.count - a.count || nullsLast(a.average, b.average, -1) || byName(a, b),
  name: byName,
  zname: (a, b) => byName(b, a),
  japanese: byJapanese,
  old: (a, b) => nullsLast(a.year, b.year, 1) || byName(a, b),
  new: (a, b) => nullsLast(a.year, b.year, -1) || byName(a, b),
  short: (a, b) => nullsLast(a.time, b.time, 1) || byName(a, b),
  long: (a, b) => nullsLast(a.time, b.time, -1) || byName(a, b),
  marks: (a, b) => markRank(a) - markRank(b) || byName(a, b),
};

function picture(url, className, alt) {
  const image = element("img", className);
  image.alt = alt;
  image.loading = "lazy";
  image.decoding = "async";
  image.src = url;
  return image;
}

function loadCover() {
  try {
    const saved = localStorage.getItem(COVER);
    return COVER_NAMES.includes(saved) ? saved : "jp";
  } catch { return "jp"; }
}

// The cover of the region chosen in the settings. When that region has no picture
// for the game, the western one (or the Japanese one) is shown instead.
const boxArt = (game) => {
  const chosen = { jp: game.japaneseCover, us: game.usCover, eu: game.euCover }[coverMode];
  return chosen || game.cover || game.japaneseCover || game.usCover || game.euCover;
};

// The marks of a game in the grid: the pressed button when it is owned, a label when it is wanted.
function paintMark(item, game) {
  const mark = markOf(game);
  item.querySelector(".quick").setAttribute("aria-pressed", String(mark === "owned"));
  item.querySelector(".mark")?.remove();
  if (mark === "wanted") item.querySelector(".art").append(element("span", "mark wanted", t("mark.wanted")));
}

function card(game) {
  const link = element("a", "card");
  link.href = "#" + encodeURIComponent(game.id);
  link.dataset.id = game.id;
  link.addEventListener("click", () => { openedHere = true; });
  const art = element("span", "art");
  const missing = () => element("span", "noimage", t("card.noCover"));
  if (boxArt(game)) {
    // The frame pulses until the cover has arrived.
    art.classList.add("pending");
    const cover = picture(boxArt(game), "cover", "");
    cover.addEventListener("load", () => { cover.classList.add("loaded"); art.classList.remove("pending"); });
    cover.addEventListener("error", () => { cover.replaceWith(missing()); art.classList.remove("pending"); });
    art.append(cover);
  } else art.append(missing());
  // The screenshot is only downloaded when the card is pointed at.
  if (game.screen) {
    const preview = () => {
      const image = picture(game.screen, "preview", "");
      image.addEventListener("load", () => image.classList.add("ready"));
      art.append(image);
    };
    let done = false;
    const once = () => { if (!done) { done = true; preview(); } };
    link.addEventListener("pointerenter", (event) => { if (event.pointerType === "mouse") once(); });
    link.addEventListener("focus", () => { if (link.matches(":focus-visible")) once(); });
  }
  const { main, others } = titles(game);
  link.append(art, element("span", "title", main));
  for (const { lang, text } of others) {
    const line = element("span", "subtitle", text);
    line.lang = lang;
    link.append(line);
  }
  const meta = element("span", "meta");
  const facts = [I18N.type(game.type), game.year, game.time === null ? "" : hours(game.time)].filter(Boolean).join(t("card.join"));
  const score = element("span", "score " + grade(game.average), game.average === null ? "–" : Math.round(game.average));
  score.title = game.average === null ? t("score.none") : t("score.title", { n: game.count });
  score.setAttribute("aria-label", game.average === null ? t("score.none") : t("score.aria", { score: Math.round(game.average) }));
  const basis = element("span", "", facts);
  // A single review is weak evidence: it is said beside the score.
  if (game.count === 1) basis.append(element("small", "", t("game.reviews", { n: 1 })));
  meta.append(basis, score);
  link.append(meta);
  // Beside the link and not inside it: marks the game as owned without opening its sheet. The list
  // is not filtered again, so that the game stays under the finger.
  const quick = element("button", "quick");
  quick.type = "button";
  quick.setAttribute("aria-label", t("card.own", { name: main }));
  const item = element("li");
  quick.addEventListener("click", () => {
    toggleMark(game.id, "owned");
    updateProgress();
    paintMark(item, game);
  });
  item.append(link, quick);
  paintMark(item, game);
  return item;
}

function showMore() {
  $("#games").append(...found.slice(shown, shown + PAGE).map(card));
  shown = Math.min(found.length, shown + PAGE);
  $("#more").hidden = shown >= found.length;
}

// The filters in the address bar, so that a search can be shared or come back to.
function writeAddress() {
  const params = new URLSearchParams();
  for (const name of FILTER_FIELDS) {
    const value = form.elements[name].value;
    if (value && !(name === "sort" && value === "best")) params.set(name, value);
  }
  const query = params.toString();
  const address = location.pathname + (query ? "?" + query : "") + location.hash;
  if (address !== location.pathname + location.search + location.hash) history.replaceState(null, "", address);
}

function readAddress() {
  const params = new URLSearchParams(location.search);
  for (const name of FILTER_FIELDS) {
    if (params.has(name)) form.elements[name].value = params.get(name);
  }
}

function refresh() {
  const wanted = new FormData(form);
  const words = fold(wanted.get("q")).split(/\s+/).filter(Boolean);
  const type = wanted.get("type"), year = number(wanted.get("year")), time = number(wanted.get("time"));
  const mark = wanted.get("mark");
  found = games.filter((game) => words.every((word) => game.search.includes(word))
    && (!type || game.type === type) && (year === null || game.year === year)
    && (time === null || (game.time !== null && game.time <= time))
    && (!mark || (mark === "none" ? !markOf(game) : markOf(game) === mark)));
  found.sort(ORDERS[wanted.get("sort")]);
  $("#count").textContent = t("list.count", { n: found.length });
  $("#empty").hidden = found.length > 0;
  $("#random").hidden = found.length === 0;
  // The folded filters say how many are in use.
  const active = ["type", "year", "time", "mark"].filter((name) => wanted.get(name)).length;
  $("#filter-toggle").textContent = active ? t("filter.toggleCount", { n: active }) : t("filter.toggle");
  $("#clear").hidden = found.length === 0 || !(active || words.length);
  $("#games").replaceChildren();
  shown = 0;
  showMore();
  writeAddress();
}

// How many games are owned, wanted, or still to discover.
function updateProgress() {
  const owned = games.filter((game) => markOf(game) === "owned").length;
  const wanted = games.filter((game) => markOf(game) === "wanted").length;
  const rest = games.length - owned - wanted;
  $("#progress").textContent = [t("list.owned", { n: owned }), t("list.wanted", { n: wanted }), t("list.rest", { n: rest })].join(" · ");
}

function fact(list, label, value) {
  if (value === null || value === undefined || value === "") return;
  const group = element("div");
  group.append(element("dt", "", label), element("dd", "", value));
  list.append(group);
}

function section(title, ...content) {
  const node = element("section");
  node.append(element("h3", "", title), ...content);
  return node;
}

function describe(game) {
  const head = element("header");
  const { main, others } = titles(game);
  const name = element("h2", "", main);
  name.id = "game-name";
  head.append(name);
  for (const { lang, text } of others) {
    const line = element("p", "", t("game.titleLine", { language: t("game.titleIn." + lang), title: text }));
    line.lang = lang;
    head.append(line);
  }
  const kind = [I18N.type(game.type), game.year].filter(Boolean).join(" · ");
  if (kind) head.append(element("p", "kind", kind));

  // The average, with the number of reviews behind it: 91 from one review is not 91 from seventeen.
  const verdict = element("div", "verdict");
  verdict.append(element("b", "score " + grade(game.average), game.average === null ? "–" : Math.round(game.average)));
  const basis = element("span", "", game.average === null ? t("score.none") : t("game.averageOf"));
  if (game.average !== null) basis.append(element("small", "", t("game.reviews", { n: game.count })));
  verdict.append(basis);

  const marking = element("div", "marking");
  for (const mark of MARK_NAMES) {
    const button = element("button", "button mark-toggle " + mark, t("mark." + mark));
    button.type = "button";
    button.setAttribute("aria-pressed", String(markOf(game) === mark));
    button.addEventListener("click", () => {
      toggleMark(game.id, mark);
      // The buttons change in place: drawing the sheet again would lose the keyboard focus.
      for (const other of MARK_NAMES) {
        marking.querySelector("." + other).setAttribute("aria-pressed", String(markOf(game) === other));
      }
      updateCard(game);
    });
    marking.append(button);
  }
  const rating = element("label", "rating", t("game.myRating") + " ");
  const select = document.createElement("select");
  select.append(new Option(t("game.noRating"), ""));
  for (let number = 0; number <= 10; number++) select.append(new Option(String(number), String(number)));
  select.value = String(ratingOf(game));
  select.addEventListener("change", () => {
    setProgress(game.id, { rating: select.value === "" ? "" : Number(select.value) });
  });
  rating.append(select);

  // The rating, the acquisition date and the personal note, saved as they are typed.
  const personal = element("div", "personal");
  personal.append(rating);
  const field = element("label", "field", t("game.acquired") + " ");
  const input = document.createElement("input");
  input.type = "date";
  input.value = dateOf(game, "acquired");
  input.addEventListener("input", () => setProgress(game.id, { acquired: input.value }));
  field.append(input);
  personal.append(field);
  const noteField = element("label", "note", t("game.note"));
  const area = document.createElement("textarea");
  area.maxLength = NOTE_MAX;
  area.value = noteOf(game);
  area.addEventListener("input", () => setProgress(game.id, { note: area.value }));
  noteField.append(area);
  personal.append(noteField);

  // The top of the sheet: the cover, beside the title, the average and the marks.
  const hero = element("div", "hero");
  const intro = element("div", "intro");
  intro.append(head, verdict, marking);
  if (boxArt(game)) {
    const box = picture(boxArt(game), "box", t("game.coverAlt", { name: game.name }));
    box.addEventListener("error", () => { box.remove(); hero.classList.add("coverless"); });
    hero.append(box);
  } else hero.classList.add("coverless");
  hero.append(intro);

  const screen = element("div", "screen");
  const glass = element("div");
  const none = t("game.noScreen");
  if (game.screen) {
    const image = picture(game.screen, "", t("game.screenAlt", { name: game.name }));
    image.addEventListener("error", () => image.replaceWith(none));
    glass.append(image);
  } else glass.append(none);
  screen.append(glass);

  const facts = element("dl", "facts");
  fact(facts, t("game.developer"), game.developer);
  fact(facts, t("game.publisher"), game.publisher);
  fact(facts, t("game.quick"), game.quick === null ? "" : hours(game.quick));
  fact(facts, t("game.normal"), game.time === null ? "" : hours(game.time));
  fact(facts, t("game.full"), game.full === null ? "" : hours(game.full));
  fact(facts, t("game.votes"), game.votes === null ? "" : game.votes.toLocaleString(I18N.locale()));

  const display = element("div", "display");
  display.append(screen, facts);

  const parts = [hero];
  // The summaries are written in French. A translation is shown in the interface language when there is one.
  const translated = I18N.lang !== "fr" ? game.translations[I18N.lang] : "";
  if (translated) {
    const story = element("p", "story", translated);
    story.lang = I18N.lang;
    parts.push(section(t("game.summaryTranslated"), story, element("p", "", t("game.summaryNote"))));
  } else if (game.summary) {
    const story = element("p", "story", game.summary);
    story.lang = "fr";
    parts.push(section(t("game.summary"), story));
  }

  parts.push(display);
  const mine = section(t("game.mine"), personal);
  mine.className = "mine";
  parts.push(mine);

  const marks = element("ul", "marks");
  const [otherMean, otherCount] = game.others;
  const rows = [...game.marks];
  if (otherMean !== null) rows.push([t("game.others", { n: otherCount ?? "?" }), otherMean]);
  for (const [source, mark] of rows) {
    const bar = element("span", "bar");
    const fill = element("span", grade(mark));
    fill.style.width = Math.max(0, Math.min(100, mark)) + "%";
    bar.append(fill);
    const item = element("li");
    item.append(element("span", "", source), bar, element("b", "", Math.round(mark)));
    marks.append(item);
  }
  parts.push(section(t("game.scores"), rows.length ? marks : element("p", "", t("game.noScores"))));

  if (game.article && game.article.startsWith("https://")) {
    const link = element("a", "", t("game.wikipedia"));
    link.href = game.article;
    const line = element("p");
    line.append(link);
    parts.push(line);
  }
  $("#sheet").replaceChildren(...parts);
}

// After a mark changes: the cover label updates in place, unless the list is filtered by mark.
function updateCard(game) {
  updateProgress();
  if (form.elements.mark.value) { refresh(); return; }
  const link = $("#games").querySelector(`a[data-id="${CSS.escape(game.id)}"]`);
  if (link) paintMark(link.parentElement, game);
}

// Previous or next game in the list shown, from the sheet or the keyboard arrows.
function step(delta) {
  const current = found.findIndex((game) => game.id === currentId());
  const target = found[current + delta];
  if (current === -1 || !target) return;
  history.replaceState(null, "", location.pathname + location.search + "#" + encodeURIComponent(target.id));
  followAddress();
}

function currentId() {
  try { return decodeURIComponent(location.hash.slice(1)); } catch { return ""; }
}

function followAddress() {
  const id = currentId();
  const game = games.find((candidate) => candidate.id === id);
  if (!game) { if (dialog.open) dialog.close(); return; }
  describe(game);
  const place = found.findIndex((candidate) => candidate.id === id);
  $("#prev").disabled = place <= 0;
  $("#next").disabled = place === -1 || place >= found.length - 1;
  $("#position").textContent = place === -1 ? "" : `${place + 1} / ${found.length}`;
  document.title = t("game.page", { name: game.name });
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}

// A sheet opened from the ranking or the collection page goes back there when it is closed.
const RETURN_KEY = "gba-return";
let returnTo = "";
try {
  returnTo = location.hash ? sessionStorage.getItem(RETURN_KEY) || "" : "";
  sessionStorage.removeItem(RETURN_KEY);
} catch { returnTo = ""; }
if (!["tiers.html", "dashboard.html"].includes(returnTo)) returnTo = "";

dialog.addEventListener("close", () => {
  document.title = t("site.title");
  if (returnTo && !openedHere) { location.href = returnTo; return; }
  returnTo = "";
  if (location.hash) {
    if (openedHere) history.back();
    else history.replaceState(null, "", location.pathname + location.search);
  }
  openedHere = false;
});
dialog.addEventListener("click", (event) => { if (event.target === dialog) dialog.close(); });
$(".close").addEventListener("click", () => dialog.close());
$("#prev").addEventListener("click", () => step(-1));
$("#next").addEventListener("click", () => step(1));
document.addEventListener("keydown", (event) => {
  if (!dialog.open || event.altKey || event.ctrlKey || event.metaKey) return;
  // In a field, the arrows move the cursor or change the value, not the game.
  if (event.target.closest("input, select, textarea")) return;
  if (event.key === "ArrowLeft") step(-1);
  else if (event.key === "ArrowRight") step(1);
});
window.addEventListener("hashchange", followAddress);
form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("input", refresh);
form.elements.sort.addEventListener("input", refresh); // outside the form in the page, beside the count
$("#filter-toggle").addEventListener("click", (event) => {
  const open = $("#filter-list").classList.toggle("open");
  event.currentTarget.setAttribute("aria-expanded", String(open));
});
// Clears the filters and keeps the order. The button pressed disappears: the focus goes to the count.
for (const button of [$("#reset"), $("#clear")]) {
  button.addEventListener("click", () => {
    const order = form.elements.sort.value;
    form.reset();
    form.elements.sort.value = order;
    refresh();
    $("#count").focus();
  });
}
$("#more").addEventListener("click", showMore);
// Japanese boxes are wide: the frames of the grid follow.
const frames = () => $("#games").classList.toggle("wide", coverMode === "jp");
$("#random").addEventListener("click", () => {
  if (!found.length) return;
  openedHere = true;
  location.hash = encodeURIComponent(found[Math.floor(Math.random() * found.length)].id);
});

async function download(url, wait) {
  const response = await fetch(url, { cache: "no-cache", signal: AbortSignal.timeout(wait) });
  if (!response.ok) throw new Error(`réponse ${response.status}`);
  return response.text();
}

function options(select, values) {
  select.append(...values.map((value) => new Option(value, value)));
}

function showSource(key, vars = {}) {
  source = { key, vars };
  $("#source").textContent = t(key, vars);
  // The usual message is left out on small screens; a failure never is.
  $("#source").classList.toggle("routine", key === "source.copy" || key === "source.sheet");
}

// The game types of the data, by their name in the interface language; the value stays the French name.
function fillTypes() {
  const select = form.elements.type;
  const chosen = select.value;
  select.replaceChildren(select.options[0]);
  const values = [...new Set(games.map((g) => g.type).filter(Boolean))];
  const named = values.map((value) => [I18N.type(value), value]).sort(([a], [b]) => a.localeCompare(b, I18N.locale()));
  select.append(...named.map(([label, value]) => new Option(label, value)));
  select.value = chosen;
}

// Another interface language: everything this script wrote is written again.
document.addEventListener("gba:language", () => {
  language = I18N.titleLanguage();
  showSource(source.key, source.vars);
  if (!games.length) return;
  fillTypes();
  refresh();
  updateProgress();
  if (dialog.open) followAddress();
});

async function start() {
  try {
    const config = JSON.parse(await download("config.json", 20000));
    const extra = JSON.parse(await download("data/extra.json", 30000));
    const built = new Date(extra.built + "T12:00:00");
    let message = ["source.copy", { day: built }];
    if (config.csv) {
      try {
        games = toGames(parseCSV(await download(config.csv, 12000)), extra);
        message = ["source.sheet", {}];
      } catch (error) {
        console.warn("Feuille non lue :", error);
        message = ["source.sheetFailed", { day: built }];
      }
    }
    if (!games.length) games = toGames(parseCSV(await download("data/snapshot.csv", 30000)), extra);
    coverMode = loadCover();
    frames();
    showSource(...message);
  } catch (error) {
    console.error(error);
    showSource("source.failed");
    return;
  }
  fillTypes();
  options(form.elements.year, [...new Set(games.map((g) => g.year).filter((y) => y !== null))].sort((a, b) => a - b));
  const timed = games.some((game) => game.time !== null);
  $("#time-filter").hidden = !timed;
  $("#time-credit").hidden = !timed;
  for (const value of ["short", "long"]) form.elements.sort.querySelector(`[value="${value}"]`).hidden = !timed;
  readAddress();
  refresh();
  updateProgress();
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((entries) => { if (entries[0].isIntersecting && !$("#more").hidden) showMore(); },
      { rootMargin: "600px" }).observe($(".more"));
  }
  followAddress();
}

start();
