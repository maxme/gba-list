"use strict";
// Synchronisation de la collection (marques, avancement, tier list) avec PocketBase.
// Le serveur est https://pb.bia.is ; la collection « gba_collection » y garde une ligne par compte.
// Sans connexion, rien ne quitte ce navigateur. Aucun mot de passe n'est gardé : seul le jeton
// de session est gardé (localStorage « gba-sync-auth »), et il n'est envoyé qu'à PB_URL.
//
// Fusion à trois voies : « gba-sync-base » garde l'état convenu à la dernière synchro. Une entrée
// modifiée seulement d'un côté prend cette valeur ; modifiée des deux côtés, c'est la valeur de
// cet appareil qui gagne. Une entrée supprimée est une absence : rien à stocker de plus.
// Les textes viennent de i18n.js (I18N.t), chargé avant.


// Wrapped: settings.js shares the global scope, and its names must not collide with these.
(() => {
  const PB_URL = "https://pb.bia.is";
  const COLLECTION = "gba_collection";
  const AUTH_KEY = "gba-sync-auth"; // { token, userId }, this browser only
  const BASE_KEY = "gba-sync-base"; // { marks, progress, tiers } as agreed at the last sync
  const KEYS = { marks: "gba-marks", progress: "gba-progress", tiers: "gba-tiers" };
  const SECTIONS = Object.keys(KEYS);
  const TIER_VALUES = ["S", "A", "B", "C", "D"];
  const ID_PATTERN = /^[a-z0-9][a-z0-9-]{0,199}$/; // the game ids of data/games.json
  const MAX_BYTES = 900000; // under the 1 MB limit of the server's field
  const TIMEOUT_MS = 15000;

  class SyncError extends Error {
    constructor(reason) { super(reason); this.reason = reason; }
  }

  // The same limits as web/app.js: dates as YYYY-MM-DD, notes as text of at most 2000 characters.
  const NOTE_MAX = 2000;
  const isDate = (value) => typeof value === "string" && /^\d{4}-\d{2}-\d{2}$/.test(value)
    && !Number.isNaN(Date.parse(value)) && new Date(value).toISOString().slice(0, 10) === value;

  // One value of a section, cleaned, or null when the value is not one the site knows.
  function cleanValue(section, value) {
    if (section === "marks") return value === "owned" || value === "wanted" ? value : null;
    if (section === "tiers") return TIER_VALUES.includes(value) ? value : null;
    if (!value || typeof value !== "object") return null;
    const clean = {};
    if (value.finished === true) clean.finished = true;
    if (Number.isInteger(value.rating) && value.rating >= 0 && value.rating <= 10) clean.rating = value.rating;
    if (isDate(value.acquired)) clean.acquired = value.acquired;
    if (isDate(value.ended)) clean.ended = value.ended;
    if (typeof value.note === "string" && value.note.trim()) clean.note = value.note.slice(0, NOTE_MAX);
    return Object.keys(clean).length ? clean : null;
  }

  // A section as a plain object, with only the well-formed entries kept.
  function cleanSection(section, raw) {
    const clean = {};
    if (!raw || typeof raw !== "object" || Array.isArray(raw)) return clean;
    for (const id of Object.keys(raw).sort()) {
      if (!ID_PATTERN.test(id)) continue;
      const value = raw[id];
      const cleaned = cleanValue(section, value);
      if (cleaned !== null) clean[id] = cleaned;
    }
    return clean;
  }

  function readLocal(section) {
    try {
      return cleanSection(section, JSON.parse(localStorage.getItem(KEYS[section]) || "{}"));
    } catch { return {}; }
  }

  function readJSON(key) {
    try {
      const value = JSON.parse(localStorage.getItem(key) || "null");
      return value && typeof value === "object" ? value : null;
    } catch { return null; }
  }

  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

  // Three-way merge of one section. Pure: the tests of the page use the same rule.
  function mergeSection(local, remote, base) {
    const merged = {};
    const ids = new Set([...Object.keys(local), ...Object.keys(remote), ...Object.keys(base)]);
    for (const id of [...ids].sort()) {
      const localChanged = !same(local[id], base[id]);
      const remoteChanged = !same(remote[id], base[id]);
      const value = localChanged ? local[id] : remoteChanged ? remote[id] : base[id];
      if (value !== undefined) merged[id] = value;
    }
    return merged;
  }

  function readAuth() {
    const auth = readJSON(AUTH_KEY);
    return auth && typeof auth.token === "string" && typeof auth.userId === "string" ? auth : null;
  }

  async function request(path, { method = "GET", body, token } = {}) {
    const headers = { "Content-Type": "application/json" };
    if (token) headers.Authorization = token; // the raw token, without "Bearer"
    let response;
    try {
      response = await fetch(PB_URL + path, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
        credentials: "omit",
        referrerPolicy: "no-referrer",
        signal: AbortSignal.timeout(TIMEOUT_MS),
      });
    } catch {
      throw new SyncError("network");
    }
    if (response.status === 204) return null;
    const json = await response.json().catch(() => ({}));
    if (!response.ok) {
      const status = response.status;
      if (status === 401 || status === 403) throw new SyncError("auth");
      if (status === 400) throw new SyncError("badRequest");
      throw new SyncError("server");
    }
    return json;
  }

  async function signIn(email, password) {
    const result = await request("/api/collections/users/auth-with-password", {
      method: "POST",
      body: { identity: email, password },
    }).catch((error) => {
      if (error.reason === "badRequest") throw new SyncError("badLogin");
      throw error;
    });
    localStorage.setItem(AUTH_KEY, JSON.stringify({ token: result.token, userId: result.record.id }));
  }

  async function createAccount(email, password) {
    await request("/api/collections/users/records", {
      method: "POST",
      body: { email, password, passwordConfirm: password },
    }).catch((error) => {
      if (error.reason === "badRequest") throw new SyncError("badSignup");
      throw error;
    });
    await signIn(email, password);
  }

  function signOut() {
    localStorage.removeItem(AUTH_KEY);
    localStorage.removeItem(BASE_KEY); // the agreed state belongs to the account that was synced
  }

  // One sync: read the account's row, merge it with this browser, write both sides, then store the result.
  async function syncNow() {
    const auth = readAuth();
    if (!auth) throw new SyncError("needLogin");
    let row;
    try {
      const list = await request(`/api/collections/${COLLECTION}/records?perPage=1`, { token: auth.token });
      row = list.items[0] || null;
    } catch (error) {
      if (error.reason === "auth") signOut();
      throw error;
    }
    const remote = cleanRemote(row ? row.data : null);
    const base = readJSON(BASE_KEY) || {};
    const local = Object.fromEntries(SECTIONS.map((section) => [section, readLocal(section)]));
    const merged = Object.fromEntries(SECTIONS.map((section) => [
      section,
      mergeSection(local[section], remote[section], cleanSection(section, base[section])),
    ]));

    if (!same(merged, remote)) {
      const body = { data: merged };
      const text = JSON.stringify(body);
      if (text.length > MAX_BYTES) throw new SyncError("tooBig");
      try {
        if (row) await request(`/api/collections/${COLLECTION}/records/${row.id}`, { method: "PATCH", body, token: auth.token });
        else await request(`/api/collections/${COLLECTION}/records`, { method: "POST", body: { user: auth.userId, ...body }, token: auth.token });
      } catch (error) {
        if (error.reason === "auth") signOut();
        throw error;
      }
    }
    for (const section of SECTIONS) localStorage.setItem(KEYS[section], JSON.stringify(merged[section]));
    localStorage.setItem(BASE_KEY, JSON.stringify(merged));
  }

  function cleanRemote(data) {
    return Object.fromEntries(SECTIONS.map((section) => [section, cleanSection(section, data && data[section])]));
  }

  // ----- The form of the settings page -----
  const form = document.querySelector("#sync-form");
  if (form) {
    const { t } = I18N;
    const message = document.querySelector("#sync-message");
    const status = document.querySelector("#sync-status");
    const email = document.querySelector("#sync-email");
    const password = document.querySelector("#sync-password");
    const signOutButton = document.querySelector("#sync-out");
    const syncButton = document.querySelector("#sync-now");
    const reasons = { network: "sync.netError", auth: "sync.needLogin", needLogin: "sync.needLogin", badLogin: "sync.badLogin", badSignup: "sync.badSignup", badRequest: "sync.netError", server: "sync.netError", tooBig: "sync.tooBig" };

    const showStatus = () => {
      status.textContent = readAuth() ? t("sync.connected") : t("sync.notConnected");
      signOutButton.hidden = !readAuth();
      syncButton.hidden = !readAuth();
    };

    const fail = (error) => {
      message.textContent = t(reasons[error.reason] || "sync.netError");
    };

    const busy = async (action, done) => {
      message.textContent = t("sync.working");
      try {
        await action();
        password.value = "";
        showStatus();
        message.textContent = done;
      } catch (error) {
        password.value = "";
        showStatus();
        fail(error);
      }
    };

    const credentials = () => ({ email: email.value.trim(), password: password.value });

    form.addEventListener("submit", (event) => event.preventDefault());
    // Signing in or creating an account syncs at once.
    document.querySelector("#sync-signin").addEventListener("click", () => {
      const { email: address, password: secret } = credentials();
      busy(async () => { await signIn(address, secret); await syncNow(); }, t("sync.done"));
    });
    document.querySelector("#sync-signup").addEventListener("click", () => {
      const { email: address, password: secret } = credentials();
      busy(async () => { await createAccount(address, secret); await syncNow(); }, t("sync.done"));
    });
    syncButton.addEventListener("click", () => busy(syncNow, t("sync.done")));
    signOutButton.addEventListener("click", () => {
      signOut();
      showStatus();
      message.textContent = t("sync.signedOut");
    });
    showStatus();
  }

  window.GbaSync = { signIn, createAccount, signOut, syncNow, mergeSection };
})();
