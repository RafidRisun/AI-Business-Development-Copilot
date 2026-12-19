// Build the read-only portfolio from the recorded Day 7 run, without a service connection.
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";

const read = (path) => readFileSync(path, "utf8");
const digest = (data) => createHash("sha256").update(data).digest("hex");
const sample = JSON.parse(read("apps/web/tests/portfolio/sample.json"));
const report = JSON.parse(read("evals/results/day7-portfolio.json"));
const film = readFileSync("evals/results/day7.webm");
const template = read("apps/portfolio/index.template.html");

// Parse only the JSON packet. Never execute the review form or include reviewer responses.
const match = read("evals/paired-review.html").match(/const packet = (\{[\s\S]*?\r?\n\});/);
assert.ok(match, "The saved review packet is missing");
const packet = JSON.parse(match[1]);
assert.equal(report.mode, "synthetic portfolio");
assert.equal(report.model, "disabled");
assert.equal(report.sample_sha256, digest(JSON.stringify(sample)));
assert.equal(packet.day, report.day);
assert.deepEqual(packet.shortlist, report.shortlist);
assert.equal(packet.profile, sample.profile);
assert.equal(packet.route, sample.route);

const rows = report.rows.map(({ name, bits, status }) => {
  const review = packet.accounts.find((account) => account.name === name);
  const [, tag, age, event, hasRoute, expected] = sample.accounts.find(([id]) => id === name);
  assert.equal(bits, expected);
  assert.equal(review.bits, bits);
  assert.equal(review.event, event);
  assert.equal(review.route, hasRoute);
  assert.equal(review.proof, bits[2] === "1" ? sample.services[tag] : undefined);
  const { proof, copy } = review;
  assert.equal(copy === null, status === "blocked");
  return {
    name, bits, status, age, event, proof,
    route: hasRoute ? sample.route : null,
    rank: report.shortlist.indexOf(name) + 1,
    copy: copy && { subject: copy.subject, body: copy.body, questions: copy.questions },
  };
});

const snapshot = JSON.stringify({ profile: sample.profile, seller: sample.seller, rows })
  .replaceAll("<", "\\u003c");
// Pin the two public assets to the reviewed demo. A new recording or new text needs review.
assert.equal(digest(snapshot), "e91edf2f1af3579bd6d1dfc3c803d3e6ad4ea1ce89675fee3fc8a05ff2dc7e61");
assert.equal(digest(film), "8f040422531795bec57677cf7693c740621e01ff292a24e871cf1b52fe4d9f37");

assert.ok(template.includes("/*SNAPSHOT*/null") && template.includes("__RECORDING__"));
const html = template
  .replace("/*SNAPSHOT*/null", () => snapshot)
  .replace("__RECORDING__", () => film.toString("base64"));
const output = "dist/vercel";
mkdirSync(output, { recursive: true });
assert.ok(readdirSync(output).every((file) => file === "index.html"), "Unexpected public file");
writeFileSync(output + "/index.html", html);
console.log("Built the read-only portfolio at " + output + "/index.html");
