// Invoke only inside a fresh private bdtest web service.
import assert from "node:assert/strict";
import { createHash, randomUUID } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import sample from "./sample.json" with { type: "json" };

export const out = "/tmp/day7";
const api = "http://api:8000";
const day = new Date().toISOString().slice(0, 10);

function guard() {
  assert.equal(process.env.APP_ENV, "test");
  assert.equal(process.env.API_INTERNAL_URL, api);
  assert.ok(process.env.OPERATOR_TOKEN);
  assert.ok(!Object.keys(process.env).some(k => k.startsWith("LLM_")));
}

export async function request(path, data, version, expected) {
  guard();
  const headers = { Authorization: "Bearer " + process.env.OPERATOR_TOKEN };
  if (data) {
    headers["Content-Type"] = "application/json";
    headers["Idempotency-Key"] = randomUUID();
    if (version !== undefined) headers["If-Match"] = String(version);
  }
  const response = await fetch(api + "/v1" + path, {
    method: !data ? "GET" : path === "/target" ? "PUT" : "POST",
    headers, body: JSON.stringify(data), redirect: "error",
  });
  assert.ok(expected ? response.status === expected : response.ok,
    path.split("/")[1] + " returned " + response.status);
  return response.json();
}

async function source(tag, text) {
  const file = await request("/portfolio", {
    reference: tag + ".md", title: tag.replaceAll("_", " "),
    publisher: sample.seller, kind: "service", text,
  });
  const ready = await request("/portfolio/" + file.id + "/decision", {
    action: "approve", spans: [0], use_cases: [tag], region: ["GB"], domain: ["retail"],
  }, file.version);
  assert.equal(ready.index_state, "ready");
}

async function account([name, tag, age, event, route, bits]) {
  const host = name + ".example";
  const { id } = await request("/prospects", { website: host });
  const path = "/prospects/" + id;
  async function verify(kind, excerpt, fields) {
    const signal = await request(path + "/signals", {
      kind, excerpt, publisher: host, url: "https://" + host +
        (kind === "route" ? "/suppliers" : "/about"), ...fields,
    }, (await request(path)).version);
    return request("/signals/" + signal.id + "/decision",
      { action: "verify", reason: "Synthetic portfolio review" }, signal.version);
  }
  await verify("profile", sample.profile, { region: "GB", industry: "retail" });
  const published = age === null ? null :
    new Date(Date.parse(day) - age * 86400000).toISOString().slice(0, 10);
  if (event) await verify("event", event, { use_cases: [tag], published_on: published });
  if (route) await verify("route", sample.route, { buyer_role: "QA", function: "QA" });

  const version = (await request(path)).version;
  const start = performance.now();
  const review = await request(path + "/reviews", {}, version);
  const review_ms = Math.round(performance.now() - start);
  assert.equal(review.generation, "disabled");
  assert.equal(review.model_calls, 0);
  const actual = review.factors.map(f => f.points).join("");
  assert.equal(actual, bits, name);
  assert.equal(review.total, bits.split("1").length - 1);
  assert.deepEqual(review.matches.map(p => p.excerpt), bits[2] === "1" ? [sample.services[tag]] : []);

  const status = { "1111": "human_review", "1110": "preview_only" }[bits] ?? "blocked";
  const draft = await request(path + "/drafts", {
    evaluation_id: review.id, purpose: "initial", role: "QA", tone: "direct",
  }, version, status === "blocked" ? 200 : 201);
  assert.equal(draft.status, status);
  if (status === "blocked") assert.equal(draft.copy, null);
  else {
    assert.equal(draft.copy.questions.length, 3);
    assert.equal(draft.task.status, "disabled");
    assert.deepEqual(draft.copy.claims.opening, review.factors[1].refs);
    assert.deepEqual(draft.copy.claims.proof, review.factors[2].refs.slice(1));
    if (!route) await request("/drafts/" + draft.id + "/approve",
      { reviewed: true, rendered_hash: draft.rendered_hash }, draft.revision, 409);
  }
  const row = { name, bits: actual, review_ms, status: draft.status };
  const copy = draft.copy && {
    subject: draft.copy.subject, body: draft.copy.body, questions: draft.copy.questions,
  };
  return { row, packet: {
    name, event, published, route, bits: actual, copy, proof: review.matches[0]?.excerpt,
    reasons: review.factors.map(f => f.reason),
  } };
}

async function measure() {
  guard();
  const health = await (await fetch(api + "/health/ready")).json();
  assert.equal(health.model, "disabled");
  assert.equal(health.index, "ready");
  assert.equal((await request("/target")).version, 0, "Requires a fresh bdtest project");
  assert.equal((await request("/prospects")).length, 0);
  await mkdir(out);
  await request("/target", {
    regions: ["GB"], industries: ["retail"], required_domains: ["retail"],
    buyer_role: "QA", service: "E-commerce testing", use_cases: Object.keys(sample.services),
  }, 0);
  for (const entry of Object.entries(sample.services)) await source(...entry);
  const accounts = [];
  for (const tuple of sample.accounts) accounts.push(await account(tuple));
  const list = await request("/prospects");
  assert.equal(list.length, 10);
  const shortlist = list.filter(a => a.rank).map(a => a.host.split(".")[0]);
  assert.deepEqual(shortlist, sample.shortlist);
  assert.equal(new Date().toISOString().slice(0, 10), day);
  const rows = accounts.map(a => a.row);
  const ms = rows.map(r => r.review_ms).sort((a,b) => a-b);
  const results = {
    mode: "synthetic portfolio", day, model: health.model,
    sample_sha256: createHash("sha256").update(JSON.stringify(sample)).digest("hex"),
    rows, shortlist, median_http_ms: (ms[4] + ms[5]) / 2,
    human: { paired_accounts: 0, manual_minutes: null, assisted_minutes: null,
      shortlist_overlap: null, drafts_needing_correction: null },
  };
  const packet = { day, profile: sample.profile, services: Object.values(sample.services),
    route: sample.route, accounts: accounts.map(a => a.packet), shortlist };
  await writeFile(out + "/packet.json", JSON.stringify(packet));
  await writeFile(out + "/reviews.json", JSON.stringify(results, null, 2) + "\n");
}

if (process.argv[1] === import.meta.filename) await measure();
