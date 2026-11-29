import assert from "node:assert/strict";
import { test } from "node:test";

import { FIRST_MOVE, LOG_DETECTIVE, MATCH_PAIRS, PASSWORD_DUELS, PHISH_OR_LEGIT, URL_DETECTIVE, shuffled } from "./games.ts";
import { CARDS, TIERS } from "./questionbank.ts";

test("every game round explains its answer", () => {
  for (const r of [...PHISH_OR_LEGIT, ...URL_DETECTIVE, ...PASSWORD_DUELS]) assert.ok(r.why.length > 40, r.why);
});

test("both kinds of message appear in Phish or legit", () => {
  assert.ok(PHISH_OR_LEGIT.some((r) => r.phish));
  assert.ok(PHISH_OR_LEGIT.some((r) => !r.phish));
});

test("every URL answer is one of its options", () => {
  for (const r of URL_DETECTIVE) assert.ok(r.answer >= 0 && r.answer < r.options.length, r.url);
});

test("suspicious addresses use the reserved .example domain, never a live one", () => {
  const addresses = PHISH_OR_LEGIT.filter((r) => r.phish)
    .flatMap((r) => `${r.from} ${r.body}`.replace(/[\w.+-]+@/g, "").match(/\b[a-z0-9-]+(?:\.[a-z0-9-]+)+\b/gi) ?? [])
    .filter((a) => /[a-z]/i.test(a) && !/^\d/.test(a) && !/\.(html?|xlsx|docx|pdf|zip)$/i.test(a));
  for (const a of addresses) assert.match(a, /\.example$/i, a);
});

test("match pairs never repeat a term or a meaning", () => {
  assert.equal(new Set(MATCH_PAIRS.map((p) => p.term)).size, MATCH_PAIRS.length);
  assert.equal(new Set(MATCH_PAIRS.map((p) => p.meaning)).size, MATCH_PAIRS.length);
});

test("shuffling keeps every item and is the same for the same seed", () => {
  const a = shuffled(MATCH_PAIRS, 3);
  assert.deepEqual([...a].sort((x, y) => x.term.localeCompare(y.term)), [...MATCH_PAIRS].sort((x, y) => x.term.localeCompare(y.term)));
  assert.deepEqual(shuffled(MATCH_PAIRS, 3), a);
});

test("every practice level has questions, and none repeats", () => {
  for (const t of TIERS) assert.ok(CARDS.filter((c) => c.tier === t.id).length >= 6, t.id);
  assert.equal(new Set(CARDS.map((c) => c.q)).size, CARDS.length);
});

test("every log and first-move round explains itself, and its answer is one of its options", () => {
  for (const r of [...LOG_DETECTIVE, ...FIRST_MOVE]) {
    assert.ok(r.why.length > 60, r.why);
    assert.ok(r.answer >= 0 && r.answer < r.options.length, r.why);
    assert.equal(new Set(r.options).size, r.options.length, "options repeat");
  }
});

test("public IP addresses in the games are documentation addresses (RFC 5737), never live ones", () => {
  const text = JSON.stringify([PHISH_OR_LEGIT, URL_DETECTIVE, LOG_DETECTIVE, FIRST_MOVE]);
  for (const ip of text.match(/\b\d{1,3}(?:\.\d{1,3}){3}\b/g) ?? []) {
    const [a, b] = ip.split(".").map(Number);
    const documentation = /^(192\.0\.2|198\.51\.100|203\.0\.113)\./.test(ip);
    const internal = a === 10 || (a === 192 && b === 168) || (a === 172 && b >= 16 && b <= 31);
    assert.ok(documentation || internal, ip);
  }
});

test("a phishing game draws ten of its messages, and every one is reachable", () => {
  assert.ok(PHISH_OR_LEGIT.length >= 10);
  const seen = new Set<string>();
  for (let seed = 1; seed < 60; seed++) for (const r of shuffled(PHISH_OR_LEGIT, seed).slice(0, 10)) seen.add(r.body);
  assert.equal(seen.size, PHISH_OR_LEGIT.length);
});
