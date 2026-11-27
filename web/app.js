"use strict";
// The games come from the published tab of the Google Sheet (config.json), or from
// the copy made by "python3 -m gbalist site" when the tab cannot be read.
// Everything read is shown as text: nothing from the data is turned into HTML.

const SOURCES = ["Metacritic", "GameRankings", "IGN", "GameSpot", "Famitsu", "Nintendo Power", "Game Informer", "Gamekult", "GBAmk2"];
const PAGE = 60;
const $ = (selector) => document.querySelector(selector);
const form = $("#filters");
const dialog = $("#game");
const COVER = "gba-cover"; // this browser only: "jp", "us" or "eu" (see settings.html)
const COVER_NAME = { jp: "Japonaise", us: "Américaine", eu: "Européenne" };
let coverMode = loadCover();
const MARKS = "gba-marks"; // this browser only: { game id: "owned" | "wanted" }
const LANGUAGE = "gba-title-language"; // this browser only: "en", "fr" or "ja" (see settings.html)
const MARK_LABEL = { owned: "Possédé", wanted: "Envie" };
const LANGUAGE_NAME = { en: "En anglais", fr: "En français", ja: "En japonais" };
const FILTER_FIELDS = ["q", "type", "year", "time", "sort", "mark", "enough"];
let marks = loadMarks();
let language = loadLanguage();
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

function loadLanguage() {
  try {
    const saved = localStorage.getItem(LANGUAGE);
    return Object.hasOwn(LANGUAGE_NAME, saved) ? saved : "en";
  } catch { return "en"; }
}

// Pressing the same mark again clears it: a game is owned, wanted, or neither.
function toggleMark(id, mark) {
  if (marks[id] === mark) delete marks[id];
  else marks[id] = mark;
  saveMarks();
}

const markOf = (game) => (Object.hasOwn(marks, game.id) ? marks[game.id] : "");

// The title in the chosen language, then the other titles the game has.
// A title missing in the chosen language falls back to the English name.
function titles(game) {
  const all = { en: game.name, fr: game.french, ja: game.japaneseTitle };
  const main = all[language] || game.name;
  const others = Object.keys(LANGUAGE_NAME)
    .filter((lang) => all[lang] && all[lang] !== main)
    .map((lang) => ({ lang, text: all[lang] }));
  return { main, others };
}

const grade = (mark) => (mark === null ? "unrated" : mark >= 75 ? "good" : mark >= 60 ? "fair" : "poor");
const hours = (value) => value.toLocaleString("fr-FR") + " h";
const byName = (a, b) => a.name.localeCompare(b.name, "fr", { numeric: true });
const nullsLast = (a, b, direction) => (a === null) - (b === null) || (a === null ? 0 : (a - b) * direction);
// Owned first, then wanted, then the rest.
const markRank = (game) => ({ owned: 0, wanted: 1 })[markOf(game)] ?? 2;
const byJapanese = (a, b) => (a.japaneseTitle === "") - (b.japaneseTitle === "")
  || a.japaneseTitle.localeCompare(b.japaneseTitle, "ja") || byName(a, b);
const ORDERS = {
  best: (a, b) => (b.count >= 3) - (a.count >= 3) || nullsLast(a.average, b.average, -1) || b.count - a.count || byName(a, b),
  worst: (a, b) => (b.count >= 3) - (a.count >= 3) || nullsLast(a.average, b.average, 1) || byName(a, b),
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
    return Object.hasOwn(COVER_NAME, saved) ? saved : "jp";
  } catch { return "jp"; }
}

// The cover of the region chosen in the settings. When that region has no picture
// for the game, the western one (or the Japanese one) is shown instead.
const boxArt = (game) => {
  const chosen = { jp: game.japaneseCover, us: game.usCover, eu: game.euCover }[coverMode];
  return chosen || game.cover || game.japaneseCover || game.usCover || game.euCover;
};

// The small label on a cover: "Possédé" or "Envie", when the game is marked.
function paintMark(art, game) {
  art.querySelector(":scope > .mark")?.remove();
  const mark = markOf(game);
  if (mark) art.append(element("span", "mark " + mark, MARK_LABEL[mark]));
}

function card(game) {
  const link = element("a", "card");
  link.href = "#" + encodeURIComponent(game.id);
  link.dataset.id = game.id;
  link.addEventListener("click", () => { openedHere = true; });
  const art = element("span", "art");
  const missing = () => element("span", "noimage", "Pas de jaquette");
  if (boxArt(game)) {
    // The frame pulses until the cover has arrived.
    art.classList.add("pending");
    const cover = picture(boxArt(game), "cover", "");
    cover.addEventListener("load", () => { cover.classList.add("loaded"); art.classList.remove("pending"); });
    cover.addEventListener("error", () => { cover.replaceWith(missing()); art.classList.remove("pending"); });
    art.append(cover);
  } else art.append(missing());
  paintMark(art, game);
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
  const facts = [game.type, game.year, game.time === null ? "" : hours(game.time)].filter(Boolean).join(", ");
  const score = element("span", "score " + grade(game.average), game.average === null ? "–" : Math.round(game.average));
  score.title = game.average === null ? "Pas de note" : `Note moyenne sur 100, ${game.count} note(s)`;
  score.setAttribute("aria-label", game.average === null ? "Pas de note" : `Note ${Math.round(game.average)} sur 100`);
  meta.append(element("span", "", facts), score);
  link.append(meta);
  const item = element("li");
  item.append(link);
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
    const value = name === "enough" ? (form.elements.enough.checked ? "1" : "") : form.elements[name].value;
    if (value && !(name === "sort" && value === "best")) params.set(name, value);
  }
  const query = params.toString();
  const address = location.pathname + (query ? "?" + query : "") + location.hash;
  if (address !== location.pathname + location.search + location.hash) history.replaceState(null, "", address);
}

function readAddress() {
  const params = new URLSearchParams(location.search);
  for (const name of FILTER_FIELDS) {
    if (!params.has(name)) continue;
    if (name === "enough") form.elements.enough.checked = params.get(name) === "1";
    else form.elements[name].value = params.get(name);
  }
}

function refresh() {
  const wanted = new FormData(form);
  const words = fold(wanted.get("q")).split(/\s+/).filter(Boolean);
  const type = wanted.get("type"), year = number(wanted.get("year")), time = number(wanted.get("time"));
  const enough = wanted.has("enough"), mark = wanted.get("mark");
  found = games.filter((game) => words.every((word) => game.search.includes(word))
    && (!type || game.type === type) && (year === null || game.year === year)
    && (time === null || (game.time !== null && game.time <= time)) && (!enough || game.count >= 3)
    && (!mark || (mark === "none" ? !markOf(game) : markOf(game) === mark)));
  found.sort(ORDERS[wanted.get("sort")]);
  $("#count").textContent = found.length === 1 ? "1 jeu" : `${found.length.toLocaleString("fr-FR")} jeux`;
  $("#sort-help").hidden = wanted.get("sort") !== "best";
  $("#empty").hidden = found.length > 0;
  $("#random").hidden = found.length === 0;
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
  const count = (number) => number.toLocaleString("fr-FR");
  $("#progress").textContent = `${count(owned)} possédé${owned > 1 ? "s" : ""} · ${count(wanted)} envie${wanted > 1 ? "s" : ""} · ${count(rest)} à découvrir`;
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
    const line = element("p", "", `${LANGUAGE_NAME[lang]} : ${text}`);
    line.lang = lang;
    head.append(line);
  }

  const marking = element("div", "marking");
  for (const [mark, label] of Object.entries(MARK_LABEL)) {
    const button = element("button", "button mark-toggle " + mark, label);
    button.type = "button";
    button.setAttribute("aria-pressed", String(markOf(game) === mark));
    button.addEventListener("click", () => {
      toggleMark(game.id, mark);
      describe(game);
      updateCard(game);
    });
    marking.append(button);
  }

  const display = element("div", "display");
  const screen = element("div", "screen");
  const glass = element("div");
  const none = "Pas de capture d’écran";
  if (game.screen) {
    const image = picture(game.screen, "", "Capture d’écran de " + game.name);
    image.addEventListener("error", () => image.replaceWith(none));
    glass.append(image);
  } else glass.append(none);
  screen.append(glass);
  display.append(screen);
  if (boxArt(game)) {
    const box = picture(boxArt(game), "box", "Jaquette de " + game.name);
    box.addEventListener("error", () => box.remove());
    display.append(box);
  }

  const facts = element("dl", "facts");
  fact(facts, "Type de jeu", game.type);
  fact(facts, "Année", game.year);
  fact(facts, "Développeur", game.developer);
  fact(facts, "Éditeur", game.publisher);
  fact(facts, "Durée rapide", game.quick === null ? "" : hours(game.quick));
  fact(facts, "Durée normale", game.time === null ? "" : hours(game.time));
  fact(facts, "Pour tout finir", game.full === null ? "" : hours(game.full));
  fact(facts, "Envois pour la durée", game.votes);

  const parts = [head, marking, display, facts];
  if (game.summary) parts.push(section("Résumé", element("p", "story", game.summary)));

  const marks = element("ul", "marks");
  const [otherMean, otherCount] = game.others;
  const rows = [...game.marks];
  if (otherMean !== null) rows.push([`Autres (${otherCount ?? "?"})`, otherMean]);
  for (const [source, mark] of rows) {
    const bar = element("span", "bar");
    const fill = element("span", grade(mark));
    fill.style.width = Math.max(0, Math.min(100, mark)) + "%";
    bar.append(fill);
    const item = element("li");
    item.append(element("span", "", source), bar, element("b", "", Math.round(mark)));
    marks.append(item);
  }
  const title = game.average === null ? "Notes sur 100" : `Note moyenne : ${Math.round(game.average)} sur 100`;
  parts.push(section(title, rows.length ? marks : element("p", "", "Aucune note trouvée pour ce jeu.")));

  if (game.article && game.article.startsWith("https://")) {
    const link = element("a", "", "Article Wikipédia");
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
  if (link) paintMark(link.querySelector(".art"), game);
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
  document.title = game.name + " (Game Boy Advance)";
  if (!dialog.open) dialog.showModal();
  dialog.scrollTop = 0;
}

dialog.addEventListener("close", () => {
  document.title = "Les jeux Game Boy Advance";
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
  if (event.key === "ArrowLeft") step(-1);
  else if (event.key === "ArrowRight") step(1);
});
window.addEventListener("hashchange", followAddress);
form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("input", refresh);
$("#reset").addEventListener("click", () => { form.reset(); refresh(); });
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

async function start() {
  try {
    const config = JSON.parse(await download("config.json", 20000));
    const extra = JSON.parse(await download("data/extra.json", 30000));
    const day = new Date(extra.built + "T12:00:00").toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric" });
    let message = `Copie des données du ${day}.`;
    if (config.csv) {
      try {
        games = toGames(parseCSV(await download(config.csv, 12000)), extra);
        message = "Données lues dans la feuille Google.";
      } catch (error) {
        console.warn("Feuille non lue :", error);
        message = `La feuille Google n’a pas pu être lue. Copie des données du ${day}.`;
      }
    }
    if (!games.length) games = toGames(parseCSV(await download("data/snapshot.csv", 30000)), extra);
    coverMode = loadCover();
    frames();
    $("#source").textContent = message;
  } catch (error) {
    console.error(error);
    $("#source").textContent = "Les jeux n’ont pas pu être chargés. Rechargez la page.";
    return;
  }
  options(form.elements.type, [...new Set(games.map((g) => g.type).filter(Boolean))].sort((a, b) => a.localeCompare(b, "fr")));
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
