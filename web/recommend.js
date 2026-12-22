"use strict";
// Suggestions for « Ma collection »: three small recommenders, run in this browser, then mixed into one list.
//   1. metadata: the genre, type, publisher, developer, series, number of players and era of the games
//      rated S or A are averaged into a profile; the games closest to it come first.
//   2. weighted profile: the same features, but every rated game counts by its tier (S +2 … D -2). A game
//      that resembles the badly rated ones is pushed down, since its features cancel out.
//   3. text: TF-IDF on the French summaries. The profile is weighted by tier as in 2.
// The three lists are mixed by reciprocal rank: each game gets, for each list, weight / (60 + rank).
// The weights are 1, 1, 1 for the first list; other draws (seed) give other weights, so the mix changes.
// Pure functions, no dependency: the page loads it as window.GBARecommend, tests load it with require.

(function (root) {
  const TIER_WEIGHT = { S: 2, A: 1, B: 0, C: -1, D: -2 };
  const GOOD = ["S", "A"]; // the only tiers used by the first recommender
  const SIZE = 10; // suggestions shown
  const K = 60; // the constant of reciprocal rank fusion
  const STOP = new Set([
    "les", "des", "une", "est", "dans", "pour", "par", "avec", "qui", "que", "sur", "son", "ses", "aux", "leur",
    "leurs", "cette", "ces", "plus", "sont", "entre", "mais", "comme", "tout", "tous", "elle", "ils", "the",
    "and", "for", "with", "that", "this", "from", "are", "was", "his", "her", "their", "game", "jeu", "jeux",
  ]);

  const has = (object, key) => Object.hasOwn(object, key);
  const fold = (text) => String(text || "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();

  // The words of a text, without accents, short words and common words.
  function tokens(text) {
    return fold(text).split(/[^a-z0-9]+/).filter((word) => word.length >= 3 && !STOP.has(word));
  }

  // The features of a game, each one a label: "publisher:Konami", "era:1990" …
  function metaFeatures(game) {
    const features = [];
    if (game.type) features.push("type:" + game.type);
    for (const part of String(game.genre || "").split("/")) {
      if (part.trim()) features.push("genre:" + part.trim());
    }
    if (game.publisher) features.push("publisher:" + game.publisher);
    if (game.developer) features.push("developer:" + game.developer);
    if (game.series) features.push("series:" + game.series);
    if (game.players) features.push("players:" + game.players);
    if (Number.isInteger(game.year)) features.push("era:" + Math.floor(game.year / 5) * 5);
    return features;
  }

  function vectorOf(features) {
    const vector = new Map();
    for (const feature of features) vector.set(feature, (vector.get(feature) || 0) + 1);
    return vector;
  }

  function normalise(vector) {
    const length = Math.sqrt([...vector.values()].reduce((sum, value) => sum + value * value, 0));
    if (!length) return vector;
    return new Map([...vector].map(([key, value]) => [key, value / length]));
  }

  function cosine(a, b) {
    const [small, large] = a.size <= b.size ? [a, b] : [b, a];
    let dot = 0;
    for (const [key, value] of small) {
      if (large.has(key)) dot += value * large.get(key);
    }
    const length = (vector) => Math.sqrt([...vector.values()].reduce((sum, value) => sum + value * value, 0));
    const product = length(a) * length(b);
    return product ? dot / product : 0;
  }

  // The average of the entries, each weighted; a negative weight pulls the profile away from its vector.
  function profileOf(entries) {
    const total = entries.reduce((sum, entry) => sum + Math.abs(entry.weight), 0);
    const profile = new Map();
    if (!total) return profile;
    for (const { vector, weight } of entries) {
      for (const [key, value] of vector) profile.set(key, (profile.get(key) || 0) + (weight * value) / total);
    }
    return profile;
  }

  // Games of the pool, best score first; only the positive scores are kept.
  function rank(pool, scoreOf) {
    return pool
      .map((game) => ({ id: game.id, ...scoreOf(game) }))
      .filter((item) => item.score > 0)
      .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id));
  }

  function byMetadata(pool, catalogue, tiers) {
    const liked = catalogue
      .filter((game) => has(tiers, game.id) && GOOD.includes(tiers[game.id]))
      .map((game) => ({ vector: vectorOf(metaFeatures(game)), weight: 1 }));
    const profile = profileOf(liked);
    return rank(pool, (game) => ({ score: cosine(vectorOf(metaFeatures(game)), profile) }));
  }

  function byWeightedProfile(pool, catalogue, tiers) {
    const rated = catalogue
      .filter((game) => has(tiers, game.id) && has(TIER_WEIGHT, tiers[game.id]) && TIER_WEIGHT[tiers[game.id]] !== 0)
      .map((game) => ({ vector: vectorOf(metaFeatures(game)), weight: TIER_WEIGHT[tiers[game.id]] }));
    const profile = profileOf(rated);
    return rank(pool, (game) => ({ score: cosine(vectorOf(metaFeatures(game)), profile) }));
  }

  // TF-IDF vectors of the summaries, normalised. Games without a summary have an empty vector.
  function textVectors(catalogue) {
    const documents = new Map(catalogue.map((game) => [game.id, tokens(game.summary)]));
    const documentFrequency = new Map();
    for (const words of documents.values()) {
      for (const word of new Set(words)) documentFrequency.set(word, (documentFrequency.get(word) || 0) + 1);
    }
    const count = catalogue.length;
    const vectors = new Map();
    for (const [id, words] of documents) {
      const vector = new Map();
      for (const word of words) vector.set(word, (vector.get(word) || 0) + 1);
      for (const [word, frequency] of vector) {
        const idf = Math.log((count + 1) / (documentFrequency.get(word) + 1)) + 1;
        vector.set(word, (frequency / words.length) * idf);
      }
      vectors.set(id, normalise(vector));
    }
    return vectors;
  }

  // The words the candidate shares most with the profile, for the reason line.
  function sharedWords(vector, profile) {
    return [...vector]
      .filter(([key]) => profile.has(key) && profile.get(key) > 0)
      .map(([key, value]) => [key, value * profile.get(key)])
      .sort((a, b) => b[1] - a[1])
      .slice(0, 2)
      .map(([key]) => key);
  }

  function byText(pool, catalogue, tiers) {
    const vectors = textVectors(catalogue);
    const rated = catalogue
      .filter((game) => has(tiers, game.id) && has(TIER_WEIGHT, tiers[game.id]) && TIER_WEIGHT[tiers[game.id]] !== 0)
      .filter((game) => vectors.get(game.id).size > 0)
      .map((game) => ({ vector: vectors.get(game.id), weight: TIER_WEIGHT[tiers[game.id]] }));
    const profile = profileOf(rated);
    return rank(pool, (game) => {
      const vector = vectors.get(game.id);
      return { score: cosine(vector, profile), words: sharedWords(vector, profile) };
    });
  }

  // Weights of the three lists. Seed 0 gives 1, 1, 1; another seed draws each weight between 0.5 and 1.5.
  function weightsFor(seed) {
    if (!seed) return [1, 1, 1];
    let state = seed >>> 0;
    const next = () => {
      state = (state + 0x6d2b79f5) >>> 0;
      let t = Math.imul(state ^ (state >>> 15), state | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
    return [0, 1, 2].map(() => 0.5 + next());
  }

  // Mixes the lists by reciprocal rank. The reason is the list that gave the game its largest share.
  function blend(lists, weights, size) {
    const fused = new Map();
    lists.forEach((list, k) => {
      list.forEach((item, position) => {
        const share = weights[k] / (K + position + 1);
        const entry = fused.get(item.id) || { id: item.id, score: 0, shares: [], words: [] };
        entry.score += share;
        entry.shares[k] = share;
        if (item.words) entry.words = item.words;
        fused.set(item.id, entry);
      });
    });
    return [...fused.values()]
      .sort((a, b) => b.score - a.score || a.id.localeCompare(b.id))
      .slice(0, size)
      .map((entry) => {
        const share = (k) => entry.shares[k] || 0;
        const best = [0, 1, 2].reduce((top, k) => (share(k) > share(top) ? k : top), 0);
        const reasons = ["suggestions.reasonMeta", "suggestions.reasonProfile", "suggestions.reasonText"];
        return {
          id: entry.id,
          reason: reasons[best],
          vars: best === 2 ? { words: entry.words.join(", ") } : {},
        };
      });
  }

  // The suggestions. Candidates: the games without a mark (owned or wanted) and not placed in a tier.
  function suggest(catalogue, tiers, marks, options = {}) {
    const seed = options.seed || 0;
    const size = options.size || SIZE;
    const rated = catalogue.filter((game) => has(tiers, game.id) && has(TIER_WEIGHT, tiers[game.id]));
    if (!rated.length) return { empty: true, items: [] };
    const pool = catalogue.filter((game) => !has(tiers, game.id) && !has(marks, game.id));
    const lists = [
      byMetadata(pool, catalogue, tiers),
      byWeightedProfile(pool, catalogue, tiers),
      byText(pool, catalogue, tiers),
    ];
    return { empty: false, items: blend(lists, weightsFor(seed), size) };
  }

  const api = { SIZE, TIER_WEIGHT, tokens, metaFeatures, cosine, byMetadata, byWeightedProfile, byText, weightsFor, blend, suggest };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.GBARecommend = api;
})(typeof window !== "undefined" ? window : globalThis);
