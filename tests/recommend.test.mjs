// Unit tests of web/recommend.js. Run by tests/test_recommend.py (needs node), or: node --test tests/
import { test } from "node:test";
import assert from "node:assert/strict";
import { createRequire } from "node:module";

const R = createRequire(import.meta.url)("../web/recommend.js");

const game = (id, extra = {}) => ({
  id, name: id, french: "", type: "Action", genre: "Action", year: 2003, publisher: "", developer: "",
  series: "", players: 1, score: null, summary: "", ...extra,
});

// Two publishers, a series, and summaries that share words in two groups.
const catalogue = [
  game("liked-1", { publisher: "Konami", developer: "Konami", series: "Castle", summary: "Vampire castle dungeon adventure with whip and vampire hunters." }),
  game("liked-2", { publisher: "Konami", summary: "Dungeon exploration, vampire hunters and a castle siege." }),
  game("disliked", { publisher: "Majesco", genre: "Sports", type: "Sport", summary: "Bowling and paintball sports games." }),
  game("near", { publisher: "Konami", summary: "Castle vampire whip adventure, a dungeon story." }),
  game("sibling", { publisher: "Konami", summary: "Another Konami action game." }),
  game("far", { publisher: "Majesco", genre: "Sports", type: "Sport", summary: "Sports bowling and paintball, again." }),
  game("owned", { publisher: "Konami", summary: "Castle vampire dungeon hunters." }),
  game("plain", { publisher: "Nintendo", genre: "Puzzle", type: "Puzzle", year: 1995, summary: "" }),
];
const tiers = { "liked-1": "S", "liked-2": "A", disliked: "D", owned: "B" };
const marks = { "liked-1": "owned", "liked-2": "owned", disliked: "owned", owned: "owned" };

test("tokens drop accents, short words and common words", () => {
  assert.deepEqual(R.tokens("Le château, très sombre — the Dungeon!"), ["chateau", "tres", "sombre", "dungeon"]);
});

test("metaFeatures lists type, genre parts, publisher, series, players and era", () => {
  const features = R.metaFeatures(game("x", { type: "Plate-forme", genre: "Platform / Action", publisher: "Nintendo", series: "Mario", players: 2, year: 2003 }));
  for (const feature of ["type:Plate-forme", "genre:Platform", "genre:Action", "publisher:Nintendo", "series:Mario", "players:2", "era:2000"]) {
    assert.ok(features.includes(feature), feature);
  }
});

test("byMetadata puts the publisher's games first, unrelated games last", () => {
  const pool = catalogue.filter((g) => !tiers[g.id] && marks[g.id] !== "owned");
  const list = R.byMetadata(pool, catalogue, tiers).map((item) => item.id);
  assert.equal(list[0], "near");
  assert.ok(list.indexOf("sibling") < list.indexOf("plain") || !list.includes("plain"));
});

test("byWeightedProfile pushes away games that look like the badly rated ones", () => {
  const pool = [game("c-konami", { publisher: "Konami" }), game("c-majesco", { publisher: "Majesco", genre: "Sports", type: "Sport" })];
  const list = R.byWeightedProfile(pool, catalogue, tiers).map((item) => item.id);
  assert.deepEqual(list, ["c-konami"]);
});

test("byText ranks summaries close to the liked ones and gives shared words", () => {
  const pool = catalogue.filter((g) => !tiers[g.id] && marks[g.id] !== "owned");
  const list = R.byText(pool, catalogue, tiers);
  assert.equal(list[0].id, "near");
  assert.ok(list[0].words.length > 0);
  assert.ok(!list.some((item) => item.id === "plain"), "a game without summary has no text score");
});

test("weightsFor: seed 0 is 1, 1, 1; other seeds give weights between 0.5 and 1.5, and change", () => {
  assert.deepEqual(R.weightsFor(0), [1, 1, 1]);
  const drawn = [1, 2, 3, 4].map((seed) => R.weightsFor(seed));
  for (const weights of drawn) for (const w of weights) assert.ok(w >= 0.5 && w < 1.5);
  assert.ok(drawn.some((weights) => weights.join() !== drawn[0].join()));
});

test("blend: a game high in two lists beats one that is first in a single list", () => {
  const lists = [[{ id: "a" }, { id: "b" }], [{ id: "b" }, { id: "c" }], [{ id: "d" }]];
  const items = R.blend(lists, [1, 1, 1], 10).map((item) => item.id);
  assert.equal(items[0], "b");
  assert.deepEqual(items.slice(0, 2), ["b", "a"]);
  assert.equal(R.blend(lists, [1, 1, 1], 2).length, 2);
});

test("blend gives the reason of the list with the largest share", () => {
  const items = R.blend([[{ id: "a" }], [], [{ id: "t", words: ["castle"] }]], [1, 1, 3], 10);
  assert.equal(items.find((item) => item.id === "t").reason, "suggestions.reasonText");
  assert.deepEqual(items.find((item) => item.id === "t").vars, { words: "castle" });
});

test("suggest: no tier means no suggestion", () => {
  const result = R.suggest(catalogue, {}, marks);
  assert.deepEqual(result, { empty: true, items: [] });
});

test("suggest: skips owned and ranked games, at most ten, same result twice", () => {
  const first = R.suggest(catalogue, tiers, marks);
  const ids = first.items.map((item) => item.id);
  assert.equal(first.empty, false);
  assert.ok(ids.length <= R.SIZE);
  for (const id of ["liked-1", "liked-2", "disliked", "owned"]) assert.ok(!ids.includes(id), id);
  assert.deepEqual(R.suggest(catalogue, tiers, marks), first);
});

test("suggest: a game marked as wanted is not suggested, it is already on the list of wishes", () => {
  const ids = R.suggest(catalogue, tiers, { ...marks, near: "wanted" }).items.map((item) => item.id);
  assert.ok(ids.length > 0);
  assert.ok(!ids.includes("near"));
});

test("suggest: every seed gives valid suggestions from the pool", () => {
  for (const seed of [0, 1, 2, 3, 4, 5]) {
    const ids = R.suggest(catalogue, tiers, marks, { seed }).items.map((item) => item.id);
    assert.ok(ids.length > 0);
    for (const id of ids) assert.ok(["near", "sibling", "far", "plain"].includes(id), id);
  }
});

test("suggest: tiers that are not S to D are ignored", () => {
  const result = R.suggest(catalogue, { "liked-1": "Z", "liked-2": "constructor" }, marks);
  assert.deepEqual(result, { empty: true, items: [] });
});
