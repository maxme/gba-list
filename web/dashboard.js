"use strict";
// The collection dashboard: how much of the catalogue is owned, and how many owned games are finished.
// It only reads what this browser already holds: the marks (localStorage "gba-marks", see app.js)
// and the progress ("gba-progress", see app.js). Nothing is stored here.
// The games are read from the catalogue only for their ids: config.json, then the sheet or its copy.
// The texts come from i18n.js (I18N.t), loaded first.

const MARKS = "gba-marks"; // read only
const PROGRESS = "gba-progress"; // read only
const { t } = I18N;
const $ = (selector) => document.querySelector(selector);
let catalogue = []; // the ids of the games
let source = { key: "source.loading", vars: {} };

function loadJSON(key) {
  try {
    const saved = JSON.parse(localStorage.getItem(key) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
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

// The ids of the games, as the list makes them: the "ID" column, else the name.
function idsOf(table) {
  const header = table[0].map((title) => title.replace(/^﻿/, "").trim());
  const column = new Map(header.map((title, position) => [title, position]));
  if (!column.has("ID") || !column.has("Nom")) throw new Error("colonnes « ID » et « Nom » absentes");
  const ids = [];
  for (const cells of table.slice(1)) {
    const read = (title) => (cells[column.get(title)] ?? "").trim();
    const name = read("Nom");
    if (name) ids.push(read("ID") || name);
  }
  if (!ids.length) throw new Error("aucun jeu");
  return ids;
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

function render() {
  const marks = loadJSON(MARKS);
  const progress = loadJSON(PROGRESS);
  const owned = catalogue.filter((id) => Object.hasOwn(marks, id) && marks[id] === "owned");
  const finished = owned.filter((id) => Object.hasOwn(progress, id) && progress[id]?.finished === true);
  const total = catalogue.length;
  const ownedPercent = percent(owned.length, total);
  const finishedPercent = percent(finished.length, owned.length);

  $("#catalogue-count").textContent = total.toLocaleString(I18N.locale());
  $("#owned-count").textContent = owned.length.toLocaleString(I18N.locale());
  $("#owned-share").textContent = t("dashboard.ownedShare", { pct: ownedPercent, total });
  $("#owned-bar").value = ownedPercent;
  $("#finished-count").textContent = finished.length.toLocaleString(I18N.locale());
  $("#finished-share").textContent = t("dashboard.finishedShare", { pct: finishedPercent, n: owned.length });
  $("#finished-bar").value = finishedPercent;
  $("#dashboard-empty").hidden = owned.length > 0 || finished.length > 0;
}

// Another interface language: the texts this script wrote are written again.
document.addEventListener("gba:language", () => {
  showSource(source.key, source.vars);
  render();
});

async function start() {
  try {
    const config = JSON.parse(await download("config.json", 20000));
    let message = ["source.sheet", {}];
    try {
      if (!config.csv) throw new Error("pas de lien");
      catalogue = idsOf(parseCSV(await download(config.csv, 12000)));
    } catch (error) {
      console.warn("Feuille non lue :", error);
      const extra = JSON.parse(await download("data/extra.json", 30000));
      const built = new Date(extra.built + "T12:00:00");
      message = ["source.copy", { day: built }];
      catalogue = idsOf(parseCSV(await download("data/snapshot.csv", 30000)));
    }
    showSource(...message);
  } catch (error) {
    console.error(error);
    showSource("source.failed");
    return;
  }
  render();
}

start();
