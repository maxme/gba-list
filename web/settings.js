"use strict";
// The settings of this browser: the language of the titles, the region of the covers, and the
// marks and personal progress (finished, rating) saved for each game. Both can be exported as a
// JSON file (a backup) or as a CSV file with the columns of the sheet. The language of the
// interface is chosen at the top of the page (i18n.js, loaded first).

const MARKS = "gba-marks"; // { game id: "owned" | "wanted" }, as in app.js
const PROGRESS = "gba-progress"; // { game id: { finished, rating, acquired, ended, note } }, as in app.js
const NOTE_MAX = 2000; // as in app.js
const TIERS = "gba-tiers"; // { game id: "S" | "A" | "B" | "C" | "D" }, as in tiers.js
const LANGUAGE = "gba-title-language";
const MARK_VALUES = ["owned", "wanted"];
const TIER_VALUES = ["S", "A", "B", "C", "D"];
const FORMAT = "gba-collection"; // the JSON backup: { format, marks, progress, tiers }
const $ = (selector) => document.querySelector(selector);
const { t } = I18N;

function readMarks() {
  try {
    const saved = JSON.parse(localStorage.getItem(MARKS) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function writeMarks(marks) {
  localStorage.setItem(MARKS, JSON.stringify(marks));
}

function readProgress() {
  try {
    const saved = JSON.parse(localStorage.getItem(PROGRESS) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function writeProgress(progress) {
  localStorage.setItem(PROGRESS, JSON.stringify(progress));
}

function readTiers() {
  try {
    const saved = JSON.parse(localStorage.getItem(TIERS) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function writeTiers(tiers) {
  localStorage.setItem(TIERS, JSON.stringify(tiers));
}

// Only what the page knows is kept: "finished" when true, "rating" as a whole number from 0 to 10,
// "acquired" and "ended" as dates (YYYY-MM-DD), "note" as text.
const isDate = (value) => typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)
  && !Number.isNaN(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;

function cleanProgress(entry) {
  if (!entry || typeof entry !== "object") return null;
  const clean = {};
  if (entry.finished === true) clean.finished = true;
  if (Number.isInteger(entry.rating) && entry.rating >= 0 && entry.rating <= 10) clean.rating = entry.rating;
  if (isDate(entry.acquired)) clean.acquired = entry.acquired;
  if (isDate(entry.ended)) clean.ended = entry.ended;
  if (typeof entry.note === "string" && entry.note.trim()) clean.note = entry.note.slice(0, NOTE_MAX);
  return Object.keys(clean).length ? clean : null;
}

function showMarkCount() {
  const marks = Object.values(readMarks());
  const owned = marks.filter((mark) => mark === "owned").length;
  const wanted = marks.filter((mark) => mark === "wanted").length;
  $("#marks-count").textContent = t("settings.marksCount", { owned: t("list.owned", { n: owned }), wanted: t("list.wanted", { n: wanted }) });
}

// The language of the titles: until one is saved, the one I18N.titleLanguage gives.
const radios = document.querySelectorAll('input[name="language"]');
const checkTitleLanguage = () => {
  const saved = I18N.titleLanguage();
  for (const radio of radios) radio.checked = radio.value === saved;
};
checkTitleLanguage();
for (const radio of radios) {
  radio.addEventListener("change", () => {
    try {
      localStorage.setItem(LANGUAGE, radio.value);
      $("#language-saved").textContent = t("settings.saved");
    } catch {
      $("#language-saved").textContent = t("settings.notSaved");
    }
  });
}

// The region of the covers, as in app.js: a value the page does not know is "jp".
const COVER = "gba-cover";
const coverRadios = document.querySelectorAll('input[name="cover"]');
let savedCover = "jp";
try { savedCover = localStorage.getItem(COVER) || "jp"; } catch { /* storage refused */ }
for (const radio of coverRadios) {
  radio.checked = radio.value === savedCover;
  radio.addEventListener("change", () => {
    try {
      localStorage.setItem(COVER, radio.value);
      $("#cover-saved").textContent = t("settings.saved");
    } catch {
      $("#cover-saved").textContent = t("settings.notSaved");
    }
  });
}

// Saves a file to the computer. The object URL is released a second later.
function download(name, text, type) {
  const blob = new Blob([text], { type });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = name;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
}

$("#export").addEventListener("click", () => {
  const backup = { format: FORMAT, marks: readMarks(), progress: readProgress(), tiers: readTiers() };
  download("gba-marks.json", JSON.stringify(backup, null, 2) + "\n", "application/json");
  $("#marks-message").textContent = t("settings.exported");
});

// The columns of the sheet, in French as they are titled there: "python3 -m gbalist import-collection"
// reads this file. A game with no mark or rating gets an empty cell, which clears that value in the sheet.
const SHEET_TITLES = ["ID", "Possédé", "Terminé", "Envie", "Ma note (/10)"];

function csvCell(value) {
  const text = String(value);
  return /[",;\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

$("#export-sheet").addEventListener("click", () => {
  const marks = readMarks(), progress = readProgress();
  const ids = [...new Set([...Object.keys(marks), ...Object.keys(progress)])].sort();
  const lines = [SHEET_TITLES];
  for (const id of ids) {
    const mark = MARK_VALUES.includes(marks[id]) ? marks[id] : "";
    const entry = cleanProgress(progress[id]) || {};
    lines.push([
      id,
      mark === "owned" ? "Oui" : "",
      entry.finished ? "Oui" : "",
      mark === "wanted" ? "Oui" : "",
      entry.rating === undefined ? "" : String(entry.rating),
    ]);
  }
  // A byte order mark so that spreadsheet programs read the accents correctly.
  const text = "﻿" + lines.map((line) => line.map(csvCell).join(",")).join("\n") + "\n";
  download("gba-collection.csv", text, "text/csv;charset=utf-8");
  $("#marks-message").textContent = t("settings.exportedSheet");
});

$("#import").addEventListener("change", async (event) => {
  const file = event.target.files[0];
  event.target.value = "";
  if (!file) return;
  const message = $("#marks-message");
  let incoming;
  try {
    incoming = JSON.parse(await file.text());
  } catch {
    message.textContent = t("settings.notExport");
    return;
  }
  if (!incoming || typeof incoming !== "object" || Array.isArray(incoming)) {
    message.textContent = t("settings.notExport");
    return;
  }
  // Files saved before the progress existed hold the marks alone.
  const isBackup = incoming.format === FORMAT;
  const incomingMarks = isBackup ? incoming.marks || {} : incoming;
  const incomingProgress = isBackup ? incoming.progress || {} : {};
  // Tiers exist only in the JSON backup, not in the files of the earlier versions.
  const incomingTiers = isBackup ? incoming.tiers || {} : {};
  // Only well-formed entries are kept; an imported entry replaces the one already here for that game.
  const validMarks = Object.entries(incomingMarks).filter(([id, mark]) => id && MARK_VALUES.includes(mark));
  const validProgress = Object.entries(incomingProgress)
    .map(([id, entry]) => [id, cleanProgress(entry)])
    .filter(([id, entry]) => id && entry);
  const validTiers = Object.entries(incomingTiers).filter(([id, tier]) => id && TIER_VALUES.includes(tier));
  if (!validMarks.length && !validProgress.length && !validTiers.length) {
    message.textContent = t("settings.noValid");
    return;
  }
  try {
    if (validMarks.length) writeMarks({ ...readMarks(), ...Object.fromEntries(validMarks) });
    if (validProgress.length) writeProgress({ ...readProgress(), ...Object.fromEntries(validProgress) });
    if (validTiers.length) writeTiers({ ...readTiers(), ...Object.fromEntries(validTiers) });
  } catch {
    message.textContent = t("settings.marksNotSaved");
    return;
  }
  showMarkCount();
  const games = new Set([...validMarks, ...validProgress, ...validTiers].map(([id]) => id)).size;
  message.textContent = t("settings.imported", { n: games });
});

// Another interface language: the texts written here are written again, and messages that
// answered an earlier action are cleared.
document.addEventListener("gba:language", () => {
  showMarkCount();
  checkTitleLanguage();
  for (const id of ["#language-saved", "#cover-saved", "#marks-message"]) $(id).textContent = "";
});

showMarkCount();
