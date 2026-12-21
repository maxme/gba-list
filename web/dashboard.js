"use strict";
// « Ma collection »: how much of the catalogue is owned, finished, wanted and ranked, then the games
// themselves (owned, wanted), the owned games by type, and well-rated games not marked yet.
// It only reads what this browser already holds: the marks (localStorage "gba-marks", see app.js),
// the progress ("gba-progress", see app.js) and the tiers ("gba-tiers", see tiers.js). Nothing is stored here.
// The games are read as on the list (config.json, data/extra.json, then the sheet or its copy).
// The texts come from i18n.js (I18N.t), loaded first.

const MARKS = "gba-marks"; // read only
const PROGRESS = "gba-progress"; // read only
const TIERS_KEY = "gba-tiers"; // read only
const COVER = "gba-cover"; // read only: the region of the covers (see settings.html)
const COVER_NAMES = ["jp", "us", "eu"];
const SHELF = 12; // games shown on a shelf, the rest is in the catalogue
const DISCOVER = 6;
const { t } = I18N;
const $ = (selector) => document.querySelector(selector);
let games = [];
let source = { key: "source.loading", vars: {} };

function loadJSON(key) {
  try {
    const saved = JSON.parse(localStorage.getItem(key) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function coverMode() {
  try {
    const saved = localStorage.getItem(COVER);
    return COVER_NAMES.includes(saved) ? saved : "jp";
  } catch { return "jp"; }
}

// The same choice as on the list: the chosen region first, then the others.
function boxArt(game) {
  const chosen = { jp: game.japaneseCover, us: game.usCover, eu: game.euCover }[coverMode()];
  return chosen || game.cover || game.japaneseCover || game.usCover || game.euCover;
}

// The title in the language chosen for the titles, else the English name.
function titleOf(game) {
  const all = { en: game.name, fr: game.french, ja: game.japaneseTitle };
  return all[I18N.titleLanguage()] || game.name;
}

const byTitle = (a, b) => titleOf(a).localeCompare(titleOf(b), I18N.locale(), { numeric: true });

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

function number(text) {
  const cleaned = text.replace(",", ".").trim();
  const value = Number(cleaned);
  return cleaned !== "" && Number.isFinite(value) ? value : null;
}

function toGames(table, extra) {
  const header = table[0].map((title) => title.replace(/^\uFEFF/, "").trim());
  const column = new Map(header.map((title, position) => [title, position]));
  if (!column.has("ID") || !column.has("Nom")) throw new Error("colonnes « ID » et « Nom » absentes");
  const image = (path) => (!path ? "" : path.startsWith("https://") ? path : extra.base + path);
  const list = [];
  for (const cells of table.slice(1)) {
    const read = (title) => (column.has(title) ? (cells[column.get(title)] ?? "").trim() : "");
    const name = read("Nom");
    if (!name) continue;
    const id = read("ID") || name;
    // The same positions as in the list (app.js): the cover, then the Japanese cover and title, then the western covers.
    const [cover, , , , , japaneseCover, japaneseTitle, , americanCover, europeanCover] =
      Object.hasOwn(extra.games, id) ? extra.games[id] : [];
    list.push({
      id, name, french: read("Titre français"), japaneseTitle: japaneseTitle || "", type: read("Type"),
      average: number(read("Note moyenne (/100)")), count: number(read("Nb de notes")) ?? 0,
      cover: image(cover), japaneseCover: image(japaneseCover),
      usCover: image(americanCover), euCover: image(europeanCover),
    });
  }
  if (!list.length) throw new Error("aucun jeu");
  return list;
}

async function download(url, wait) {
  const response = await fetch(url, { cache: "no-cache", signal: AbortSignal.timeout(wait) });
  if (!response.ok) throw new Error(`réponse ${response.status}`);
  return response.text();
}

function showSource(key, vars = {}) {
  source = { key, vars };
  $("#source").textContent = t(key, vars);
}

// A share in percent, with one decimal: 2 games out of 1,540 is 0.1 %, not 0 %.
const percent = (part, whole) => (whole ? Math.round((part * 1000) / whole) / 10 : 0);
const grade = (mark) => (mark === null ? "unrated" : mark >= 75 ? "good" : mark >= 60 ? "fair" : "poor");

// One game on a shelf: its cover and title open its sheet in the list, which comes back here.
function item(game, finished) {
  const li = document.createElement("li");
  li.className = "shelf-item";
  const link = document.createElement("a");
  link.href = "index.html#" + encodeURIComponent(game.id);
  link.addEventListener("click", () => { try { sessionStorage.setItem("gba-return", "dashboard.html"); } catch {} });
  const art = document.createElement("span");
  art.className = "shelf-art";
  if (boxArt(game)) {
    const img = document.createElement("img");
    img.src = boxArt(game);
    img.alt = "";
    img.loading = "lazy";
    img.decoding = "async";
    img.addEventListener("error", () => img.remove());
    art.append(img);
  }
  if (finished) {
    const badge = document.createElement("span");
    badge.className = "mark owned";
    badge.textContent = "✓ " + t("mark.finished");
    art.append(badge);
  }
  link.append(art);
  const title = titleOf(game);
  link.title = title;
  const name = document.createElement("span");
  name.className = "shelf-name";
  name.textContent = title;
  link.append(name);
  if (game.average !== null) {
    const score = document.createElement("span");
    score.className = "score " + grade(game.average);
    score.textContent = Math.round(game.average);
    link.append(score);
  }
  li.append(link);
  return li;
}

function fillShelf(name, list, finished = new Set()) {
  $(`#${name}-shelf`).hidden = list.length === 0;
  $(`#${name}-total`).textContent = list.length ? `(${list.length.toLocaleString(I18N.locale())})` : "";
  $(`#${name}-list`).replaceChildren(...list.slice(0, SHELF).map((game) => item(game, finished.has(game.id))));
  const rest = list.length - SHELF;
  $(`#${name}-more`).textContent = rest > 0 ? t("dashboard.more", { n: rest }) : "";
}

// The owned games by type, the largest first, as bars.
function fillTypes(owned) {
  const counts = new Map();
  for (const game of owned) {
    const type = game.type || "?";
    counts.set(type, (counts.get(type) || 0) + 1);
  }
  const rows = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const most = rows.length ? rows[0][1] : 0;
  $("#types").hidden = rows.length < 2;
  $("#types-list").replaceChildren(...rows.map(([type, n]) => {
    const li = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = type === "?" ? "–" : I18N.type(type);
    const bar = document.createElement("span");
    bar.className = "bar";
    const fill = document.createElement("span");
    fill.className = "good";
    fill.style.width = `${(n * 100) / most}%`;
    bar.append(fill);
    const count = document.createElement("b");
    count.textContent = n.toLocaleString(I18N.locale());
    li.append(label, bar, count);
    return li;
  }));
}

function render() {
  const marks = loadJSON(MARKS);
  const progress = loadJSON(PROGRESS);
  const tiers = loadJSON(TIERS_KEY);
  const markOf = (game) => (Object.hasOwn(marks, game.id) ? marks[game.id] : "");
  const owned = games.filter((game) => markOf(game) === "owned").sort(byTitle);
  const wanted = games.filter((game) => markOf(game) === "wanted").sort(byTitle);
  const finished = new Set(owned.filter((game) => progress[game.id]?.finished === true).map((game) => game.id));
  const ranked = owned.filter((game) => Object.hasOwn(tiers, game.id)).length;
  const total = games.length;
  const ownedPercent = percent(owned.length, total);
  const finishedPercent = percent(finished.size, owned.length);
  const rankedPercent = percent(ranked, owned.length);
  const count = (n) => n.toLocaleString(I18N.locale());

  $("#owned-count").textContent = count(owned.length);
  $("#owned-share").textContent = t("dashboard.ownedShare", { pct: ownedPercent, total });
  $("#owned-bar").value = ownedPercent;
  $("#finished-count").textContent = count(finished.size);
  $("#finished-share").textContent = t("dashboard.finishedShare", { pct: finishedPercent, n: owned.length });
  $("#finished-bar").value = finishedPercent;
  $("#wanted-count").textContent = count(wanted.length);
  $("#ranked-count").textContent = count(ranked);
  $("#ranked-share").textContent = t("dashboard.rankedShare", { n: owned.length });
  $("#ranked-bar").value = rankedPercent;

  // Owned games come first, the finished ones first among them.
  const shelf = [...owned].sort((a, b) => finished.has(b.id) - finished.has(a.id) || byTitle(a, b));
  fillShelf("owned", shelf, finished);
  fillShelf("wanted", wanted);
  fillTypes(owned);
  $("#start").hidden = owned.length + wanted.length > 0;

  // Well-rated games, with enough reviews, that carry no mark yet.
  const discover = games
    .filter((game) => !markOf(game) && game.average !== null && game.count >= 3)
    .sort((a, b) => b.average - a.average || b.count - a.count || byTitle(a, b))
    .slice(0, DISCOVER);
  $("#discover").hidden = discover.length === 0;
  $("#discover-list").replaceChildren(...discover.map((game) => item(game, false)));
}

// Another interface language: the texts this script wrote are written again.
document.addEventListener("gba:language", () => {
  showSource(source.key, source.vars);
  if (games.length) render();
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
    showSource(...message);
  } catch (error) {
    console.error(error);
    showSource("source.failed");
    return;
  }
  render();
}

start();
