"use strict";
// Its own scope: the classic scripts of the page share one global scope (dashboard.js declares the same names).
(function () {
// « Suggestions » on « Ma collection »: ten games to look at, mixed from three recommenders (recommend.js).
// It reads the tiers ("gba-tiers") and the marks ("gba-marks") saved in this browser, and data/recommend.json,
// which the site build writes from data/games.json. Nothing is stored or sent.
// The texts come from i18n.js (I18N.t), loaded first.

const TIERS_KEY = "gba-tiers"; // read only
const MARKS = "gba-marks"; // read only
const COVER = "gba-cover"; // read only: the region of the covers (see settings.html)
const COVER_NAMES = ["jp", "us", "eu"];
const { t } = I18N;
const $ = (selector) => document.querySelector(selector);
let catalogue = [];
let covers = {};
let base = "";
let seed = 0;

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

// The pictures and French titles are in data/extra.json, at the same positions as in the list (app.js).
function boxArt(id) {
  const [western, , , , , japanese, , , american, european] = covers[id] || [];
  const path = { jp: japanese, us: american, eu: european }[coverMode()] || western || japanese || american || european;
  if (!path) return "";
  return path.startsWith("https://") ? path : base + path;
}

function titleOf(game) {
  return I18N.titleLanguage() === "fr" && game.french ? game.french : game.name;
}

// The reason the engine gives (reason, vars) is not shown: the card is only the game.
function card({ id }) {
  const game = catalogue.find((entry) => entry.id === id);
  const li = document.createElement("li");
  li.className = "shelf-item";
  const link = document.createElement("a");
  link.href = "index.html#" + encodeURIComponent(id);
  link.addEventListener("click", () => { try { sessionStorage.setItem("gba-return", "dashboard.html"); } catch {} });
  const art = document.createElement("span");
  art.className = "shelf-art";
  const src = boxArt(id);
  if (src) {
    const img = document.createElement("img");
    img.src = src;
    img.alt = "";
    img.loading = "lazy";
    img.decoding = "async";
    img.addEventListener("error", () => img.remove());
    art.append(img);
  }
  link.append(art);
  const title = titleOf(game);
  link.title = title;
  const name = document.createElement("span");
  name.className = "shelf-name";
  name.textContent = title;
  link.append(name);
  li.append(link);
  return li;
}

function render() {
  if (!catalogue.length) return;
  const result = GBARecommend.suggest(catalogue, loadJSON(TIERS_KEY), loadJSON(MARKS), { seed });
  // Nothing ranked yet: dashboard.js shows the best-rated games instead.
  $("#suggestions").hidden = result.empty;
  $("#suggestions-empty").hidden = result.items.length > 0;
  $("#suggestions-again").hidden = result.items.length === 0;
  $("#suggestion-list").replaceChildren(...result.items.map(card));
}

$("#suggestions-again").addEventListener("click", () => {
  seed += 1;
  render();
});

// Another interface language: the texts this script wrote are written again.
document.addEventListener("gba:language", render);

async function start() {
  try {
    const [recommend, extra] = await Promise.all([
      fetch("data/recommend.json", { cache: "no-cache", signal: AbortSignal.timeout(30000) }).then((r) => {
        if (!r.ok) throw new Error(`réponse ${r.status}`);
        return r.json();
      }),
      fetch("data/extra.json", { cache: "no-cache", signal: AbortSignal.timeout(30000) }).then((r) => r.json()),
    ]);
    catalogue = recommend;
    covers = extra.games;
    base = extra.base;
  } catch (error) {
    console.error(error);
    $("#suggestions").hidden = false;
    $("#suggestions-empty").textContent = t("suggestions.failed");
    $("#suggestions-empty").hidden = false;
    return;
  }
  render();
}

start();
})();
