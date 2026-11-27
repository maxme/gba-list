"use strict";
// The settings of this browser: the language of the titles, and the marks saved
// with "Possédé" and "Envie" (export and import as a JSON file).

const MARKS = "gba-marks"; // { game id: "owned" | "wanted" }, as in app.js
const LANGUAGE = "gba-title-language";
const MARK_VALUES = ["owned", "wanted"];
const $ = (selector) => document.querySelector(selector);

function readMarks() {
  try {
    const saved = JSON.parse(localStorage.getItem(MARKS) || "{}");
    return saved && typeof saved === "object" ? saved : {};
  } catch { return {}; }
}

function writeMarks(marks) {
  localStorage.setItem(MARKS, JSON.stringify(marks));
}

function showMarkCount() {
  const marks = Object.values(readMarks());
  const owned = marks.filter((mark) => mark === "owned").length;
  const wanted = marks.filter((mark) => mark === "wanted").length;
  $("#marks-count").textContent = `${owned} possédé${owned > 1 ? "s" : ""}, ${wanted} envie${wanted > 1 ? "s" : ""}.`;
}

// The language: a value the page does not know is treated as English.
const radios = document.querySelectorAll('input[name="language"]');
let saved = "en";
try { saved = localStorage.getItem(LANGUAGE) || "en"; } catch { /* storage refused */ }
for (const radio of radios) {
  radio.checked = radio.value === saved;
  radio.addEventListener("change", () => {
    try {
      localStorage.setItem(LANGUAGE, radio.value);
      $("#language-saved").textContent = "Enregistré. La liste reprend ce choix à son prochain affichage.";
    } catch {
      $("#language-saved").textContent = "Le réglage n’a pas pu être enregistré dans ce navigateur.";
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
      $("#cover-saved").textContent = "Enregistré. La liste reprend ce choix à son prochain affichage.";
    } catch {
      $("#cover-saved").textContent = "Le réglage n’a pas pu être enregistré dans ce navigateur.";
    }
  });
}

$("#export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(readMarks(), null, 2) + "\n"], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "gba-marks.json";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  $("#marks-message").textContent = "Fichier prêt : gba-marks.json.";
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
    message.textContent = "Ce fichier n’est pas un export des marques.";
    return;
  }
  if (!incoming || typeof incoming !== "object" || Array.isArray(incoming)) {
    message.textContent = "Ce fichier n’est pas un export des marques.";
    return;
  }
  // Only well-formed marks are kept; an imported mark replaces the one already here for that game.
  const valid = Object.entries(incoming).filter(([id, mark]) => id && MARK_VALUES.includes(mark));
  if (!valid.length) {
    message.textContent = "Aucune marque valide dans ce fichier.";
    return;
  }
  try {
    writeMarks({ ...readMarks(), ...Object.fromEntries(valid) });
  } catch {
    message.textContent = "Les marques n’ont pas pu être enregistrées dans ce navigateur.";
    return;
  }
  showMarkCount();
  message.textContent = `${valid.length} marque${valid.length > 1 ? "s" : ""} importée${valid.length > 1 ? "s" : ""}.`;
});

showMarkCount();
