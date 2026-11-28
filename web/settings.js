"use strict";
// The settings of this browser: the language of the titles, the region of the covers, and the
// marks saved with "owned" and "wanted" (export and import as a JSON file). The language of the
// interface is chosen at the top of the page (i18n.js, loaded first).

const MARKS = "gba-marks"; // { game id: "owned" | "wanted" }, as in app.js
const LANGUAGE = "gba-title-language";
const MARK_VALUES = ["owned", "wanted"];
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

$("#export").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify(readMarks(), null, 2) + "\n"], { type: "application/json" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = "gba-marks.json";
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  $("#marks-message").textContent = t("settings.exported");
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
  // Only well-formed marks are kept; an imported mark replaces the one already here for that game.
  const valid = Object.entries(incoming).filter(([id, mark]) => id && MARK_VALUES.includes(mark));
  if (!valid.length) {
    message.textContent = t("settings.noValid");
    return;
  }
  try {
    writeMarks({ ...readMarks(), ...Object.fromEntries(valid) });
  } catch {
    message.textContent = t("settings.marksNotSaved");
    return;
  }
  showMarkCount();
  message.textContent = t("settings.imported", { n: valid.length });
});

// Another interface language: the texts written here are written again, and messages that
// answered an earlier action are cleared.
document.addEventListener("gba:language", () => {
  showMarkCount();
  checkTitleLanguage();
  for (const id of ["#language-saved", "#cover-saved", "#marks-message"]) $(id).textContent = "";
});

showMarkCount();
