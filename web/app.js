"use strict";
// The games come from the published tab of the Google Sheet (config.json), or from
// the copy made by "python3 -m gbalist site" when the tab cannot be read.
// Everything read is shown as text: nothing from the data is turned into HTML.

const SOURCES = ["Metacritic", "GameRankings", "IGN", "GameSpot", "Famitsu", "Nintendo Power", "Game Informer", "Gamekult", "GBAmk2"];
const PAGE = 60;
const $ = (selector) => document.querySelector(selector);
const form = $("#filters");
const dialog = $("#game");
const japanese = $("#japanese");
const CHOICE = "gba-japanese-covers"; // remembered in this browser only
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
    const [cover, screen, developer, publisher, article, japaneseCover] = Object.hasOwn(extra.games, id) ? extra.games[id] : [];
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
      search: fold(name + " " + french),
    });
  }
  if (!list.length) throw new Error("aucun jeu");
  return list;
}

const grade = (mark) => (mark === null ? "unrated" : mark >= 75 ? "good" : mark >= 60 ? "fair" : "poor");
const hours = (value) => value.toLocaleString("fr-FR") + " h";
const byName = (a, b) => a.name.localeCompare(b.name, "fr", { numeric: true });
const nullsLast = (a, b, direction) => (a === null) - (b === null) || (a === null ? 0 : (a - b) * direction);
const ORDERS = {
  best: (a, b) => (b.count >= 3) - (a.count >= 3) || nullsLast(a.average, b.average, -1) || b.count - a.count || byName(a, b),
  name: byName,
  old: (a, b) => nullsLast(a.year, b.year, 1) || byName(a, b),
  new: (a, b) => nullsLast(a.year, b.year, -1) || byName(a, b),
  short: (a, b) => nullsLast(a.time, b.time, 1) || byName(a, b),
};

function picture(url, className, alt) {
  const image = element("img", className);
  image.alt = alt;
  image.loading = "lazy";
  image.decoding = "async";
  image.src = url;
  return image;
}

// The cover to show: the other one when the preferred one does not exist.
const boxArt = (game) => (japanese.checked && game.japaneseCover) || game.cover || game.japaneseCover;

function card(game) {
  const link = element("a", "card");
  link.href = "#" + encodeURIComponent(game.id);
  link.addEventListener("click", () => { openedHere = true; });
  const art = element("span", "art");
  const missing = () => element("span", "noimage", "Pas de jaquette");
  if (boxArt(game)) {
    const cover = picture(boxArt(game), "", "");
    cover.addEventListener("error", () => cover.replaceWith(missing()));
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
  link.append(art, element("span", "title", game.name));
  if (game.french) link.append(element("span", "french", game.french));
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

function refresh() {
  const wanted = new FormData(form);
  const words = fold(wanted.get("q")).split(/\s+/).filter(Boolean);
  const type = wanted.get("type"), year = number(wanted.get("year")), time = number(wanted.get("time"));
  const enough = wanted.has("enough");
  found = games.filter((game) => words.every((word) => game.search.includes(word))
    && (!type || game.type === type) && (year === null || game.year === year)
    && (time === null || (game.time !== null && game.time <= time)) && (!enough || game.count >= 3));
  found.sort(ORDERS[wanted.get("sort")]);
  $("#count").textContent = found.length === 1 ? "1 jeu" : `${found.length.toLocaleString("fr-FR")} jeux`;
  $("#sort-help").hidden = wanted.get("sort") !== "best";
  $("#empty").hidden = found.length > 0;
  $("#random").hidden = found.length === 0;
  $("#games").replaceChildren();
  shown = 0;
  showMore();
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
  const name = element("h2", "", game.name);
  name.id = "game-name";
  head.append(name);
  if (game.french) head.append(element("p", "", "En français : " + game.french));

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

  const parts = [head, display, facts];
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

function followAddress() {
  let id = "";
  try { id = decodeURIComponent(location.hash.slice(1)); } catch { /* a damaged address */ }
  const game = games.find((candidate) => candidate.id === id);
  if (!game) { if (dialog.open) dialog.close(); return; }
  describe(game);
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
window.addEventListener("hashchange", followAddress);
form.addEventListener("submit", (event) => event.preventDefault());
form.addEventListener("input", refresh);
$("#reset").addEventListener("click", () => { form.reset(); refresh(); });
$("#more").addEventListener("click", showMore);
// Japanese boxes are wide: the frames of the grid follow.
const frames = () => $("#games").classList.toggle("wide", japanese.checked);
japanese.addEventListener("change", () => {
  try { localStorage.setItem(CHOICE, japanese.checked ? "1" : "0"); } catch { /* storage refused */ }
  frames();
  refresh();
});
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
    let choice = null;
    try { choice = localStorage.getItem(CHOICE); } catch { /* storage refused */ }
    japanese.checked = choice === null ? extra.japanese !== false : choice === "1";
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
  form.elements.sort.querySelector('[value="short"]').hidden = !timed;
  refresh();
  if ("IntersectionObserver" in window) {
    new IntersectionObserver((entries) => { if (entries[0].isIntersecting && !$("#more").hidden) showMore(); },
      { rootMargin: "600px" }).observe($(".more"));
  }
  followAddress();
}

start();
