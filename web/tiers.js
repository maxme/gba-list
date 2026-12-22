"use strict";
// The tier list: the games marked "Possédé" on the list, placed in the tiers S to D.
// The placement stays in this browser: localStorage "gba-tiers" holds { game id: "S" | "A" | "B" | "C" | "D" }.
// The games are read as on the list (config.json, data/extra.json, then the sheet or its copy).
// The texts come from i18n.js (I18N.t), loaded first.

const TIERS = ["S", "A", "B", "C", "D"];
const TIERS_KEY = "gba-tiers"; // this browser only
const MARKS = "gba-marks"; // read only: the marks made on the list (see app.js)
const COVER = "gba-cover"; // read only: the region of the covers (see settings.html)
const COVER_NAMES = ["jp", "us", "eu"];
const { t } = I18N;
const $ = (selector) => document.querySelector(selector);
const byName = (a, b) => a.name.localeCompare(b.name, "fr", { numeric: true });
let games = [];
let tiers = loadTiers();
let source = { key: "source.loading", vars: {} };

function loadJSON(key) {
  try {
    const saved = JSON.parse(localStorage.getItem(key) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function loadTiers() {
  const saved = loadJSON(TIERS_KEY);
  return Object.fromEntries(Object.entries(saved).filter(([, tier]) => TIERS.includes(tier)));
}

function saveTiers() {
  try { localStorage.setItem(TIERS_KEY, JSON.stringify(tiers)); } catch { /* storage refused */ }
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

function toGames(table, extra) {
  const header = table[0].map((title) => title.replace(/^﻿/, "").trim());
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
      id, name, french: read("Titre français"), japaneseTitle: japaneseTitle || "",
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
  // The usual message is left out on small screens; a failure never is.
  $("#source").classList.toggle("routine", key === "source.copy" || key === "source.sheet");
}

// One game on the board. Dragging it sets its tier; so does choosing it, by touch, click or keyboard,
// which opens the picker. The link still leads to the sheet, in a new tab for instance.
function item(game) {
  const li = document.createElement("li");
  li.className = "tier-item";
  li.draggable = true;
  li.dataset.id = game.id;
  li.addEventListener("dragstart", (event) => {
    event.dataTransfer.effectAllowed = "move";
    event.dataTransfer.setData("text/plain", game.id);
    li.classList.add("dragging");
  });
  li.addEventListener("dragend", () => li.classList.remove("dragging"));
  const link = document.createElement("a");
  link.href = "index.html#" + encodeURIComponent(game.id);
  link.setAttribute("aria-haspopup", "dialog");
  link.addEventListener("click", (event) => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    openPicker(game);
  });
  const title = titleOf(game);
  if (boxArt(game)) {
    const art = document.createElement("img");
    art.src = boxArt(game);
    art.alt = "";
    art.loading = "lazy";
    art.decoding = "async";
    art.addEventListener("error", () => art.remove());
    link.append(art);
  }
  link.title = title; // the whole title on hover, when it is cut short on the board
  const name = document.createElement("span");
  name.className = "tier-name";
  name.textContent = title;
  link.append(name);
  li.append(link);
  return li;
}

// Redraws the board from the marks and the tiers. Games not marked as owned are left out.
function render() {
  const marks = loadJSON(MARKS);
  const owned = games.filter((game) => marks[game.id] === "owned").sort(byName);
  const rows = Object.fromEntries(TIERS.map((tier) => [tier, []]));
  const pool = [];
  for (const game of owned) {
    const tier = tiers[game.id];
    (tier ? rows[tier] : pool).push(game);
  }
  for (const tier of TIERS) $(`#tier-${tier}`).replaceChildren(...rows[tier].map(item));
  $("#pool").replaceChildren(...pool.map(item));
  $("#tiers-count").textContent = t("tiers.count", { n: owned.length });
  $("#tiers-empty").hidden = owned.length > 0;
}

// Dragging a game onto a tier row (or onto the pool) places it there.
for (const zone of document.querySelectorAll("[data-drop]")) {
  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    zone.classList.add("over");
  });
  zone.addEventListener("dragleave", (event) => {
    if (!zone.contains(event.relatedTarget)) zone.classList.remove("over");
  });
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("over");
    const id = event.dataTransfer.getData("text/plain");
    if (!id) return;
    place(id, zone.dataset.drop); // an empty data-drop is the pool
  });
}

// Sets the tier of a game; an empty tier puts it back in the pool.
function place(id, tier) {
  if (tier) tiers[id] = tier;
  else delete tiers[id];
  backup = null;
  undo.hidden = true;
  saveTiers();
  render();
}

// The picker: the five tiers for one game, and the way to its sheet.
const picker = $("#picker");
let picked = "";

function openPicker(game) {
  picked = game.id;
  $("#picker-title").textContent = titleOf(game);
  $("#picker-sheet").href = "index.html#" + encodeURIComponent(game.id);
  for (const button of picker.querySelectorAll("[data-tier]")) {
    if (button.dataset.tier) button.setAttribute("aria-label", t("tiers.place", { tier: button.dataset.tier }));
    button.setAttribute("aria-pressed", String((tiers[game.id] || "") === button.dataset.tier));
  }
  picker.showModal();
}

for (const button of picker.querySelectorAll("[data-tier]")) {
  button.addEventListener("click", () => {
    place(picked, button.dataset.tier);
    picker.close();
    // The board was drawn again: the focus follows the game to its new place.
    document.querySelector(`.tier-item[data-id="${CSS.escape(picked)}"] a`)?.focus();
  });
}
picker.querySelector(".close").addEventListener("click", () => picker.close());
picker.addEventListener("click", (event) => { if (event.target === picker) picker.close(); });
$("#picker-sheet").addEventListener("click", () => { try { sessionStorage.setItem("gba-return", "tiers.html"); } catch {} });

// The tiers before the last reset: "Annuler" brings them back. Any move cancels it.
let backup = null;
const undo = $("#undo");

$("#reset").addEventListener("click", () => {
  if (!confirm(t("tiers.resetConfirm"))) return;
  backup = tiers;
  tiers = {};
  saveTiers();
  render();
  undo.hidden = false;
});

undo.addEventListener("click", () => {
  if (!backup) return;
  tiers = backup;
  backup = null;
  saveTiers();
  render();
  undo.hidden = true;
});

// Another interface language: the texts this script wrote are written again.
document.addEventListener("gba:language", () => {
  showSource(source.key, source.vars);
  render();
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
