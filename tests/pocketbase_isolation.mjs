// Vérifie que la collection gba_collection isole bien les comptes sur une instance PocketBase.
// Usage : PB_URL=https://pb.bia.is node tests/pocketbase_isolation.mjs
// Crée deux comptes de test, vérifie que l'un ne voit, ne modifie, ne supprime et ne transfère
// jamais les lignes de l'autre, puis supprime la ligne de test. Aucun identifiant n'est écrit ici.
// Ne le lancez pas contre une instance que vous ne contrôlez pas : il crée deux comptes.
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";

const BASE = process.env.PB_URL;
if (!BASE) {
  console.error("Définissez PB_URL, par exemple PB_URL=https://pb.bia.is");
  process.exit(2);
}
const COLLECTION = "gba_collection";
const PASSWORD = "Test-" + randomBytes(12).toString("hex");

async function call(path, { method = "GET", body, token } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (token) headers.Authorization = token;
  const res = await fetch(BASE + path, { method, headers, body: body === undefined ? undefined : JSON.stringify(body) });
  const json = res.status === 204 ? null : await res.json().catch(() => null);
  return { status: res.status, json };
}

async function account(label) {
  const email = `gba-test-${label}-${randomBytes(6).toString("hex")}@example.org`;
  const created = await call("/api/collections/users/records", { method: "POST", body: { email, password: PASSWORD, passwordConfirm: PASSWORD } });
  assert.equal(created.status, 200, `création du compte ${label}`);
  const login = await call("/api/collections/users/auth-with-password", { method: "POST", body: { identity: email, password: PASSWORD } });
  assert.equal(login.status, 200, `connexion ${label}`);
  return { id: login.json.record.id, token: login.json.token };
}

const denied = (res) => assert.ok([400, 403, 404].includes(res.status), `refus attendu, reçu ${res.status} ${JSON.stringify(res.json)}`);

const a = await account("a");
const b = await account("b");
const results = [];
const check = async (name, fn) => {
  await fn();
  results.push(`ok  ${name}`);
};

let rowA;
await check("A crée sa ligne", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records`, { method: "POST", token: a.token, body: { user: a.id, data: { marks: { "test-a": { v: 1 } } } } });
  assert.equal(res.status, 200, JSON.stringify(res.json));
  rowA = res.json;
});

await check("A ne peut pas créer une ligne au nom de B", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records`, { method: "POST", token: a.token, body: { user: b.id, data: {} } });
  denied(res);
});

await check("B ne voit aucune ligne de A", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records?perPage=100`, { token: b.token });
  assert.equal(res.status, 200);
  assert.equal(res.json.totalItems, 0);
});

await check("un visiteur sans compte ne voit rien", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records?perPage=100`);
  if (res.status === 200) assert.equal(res.json.totalItems, 0);
  else denied(res);
});

await check("B ne lit pas la ligne de A", async () => {
  denied(await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { token: b.token }));
});

await check("B ne modifie pas la ligne de A", async () => {
  denied(await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { method: "PATCH", token: b.token, body: { data: { hacked: true } } }));
});

await check("A ne transfère pas sa ligne à B", async () => {
  denied(await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { method: "PATCH", token: a.token, body: { user: b.id } }));
});

await check("B ne supprime pas la ligne de A", async () => {
  denied(await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { method: "DELETE", token: b.token }));
});

await check("A modifie ses propres données", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { method: "PATCH", token: a.token, body: { data: { marks: { "test-a": { v: 2 } } } } });
  assert.equal(res.status, 200, JSON.stringify(res.json));
});

await check("une donnée de plus d'1 Mo est refusée", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { method: "PATCH", token: a.token, body: { data: { big: "x".repeat(1100000) } } });
  assert.equal(res.status, 400, `reçu ${res.status}`);
});

await check("A ne peut pas avoir deux lignes", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records`, { method: "POST", token: a.token, body: { user: a.id, data: {} } });
  assert.equal(res.status, 400, `reçu ${res.status}`);
});

await check("A supprime sa ligne", async () => {
  const res = await call(`/api/collections/${COLLECTION}/records/${rowA.id}`, { method: "DELETE", token: a.token });
  assert.equal(res.status, 204);
});

console.log(results.join("\n"));
console.log(`\n${results.length} vérifications réussies.`);
