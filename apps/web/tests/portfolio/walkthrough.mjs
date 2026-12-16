// Capture verified browser states. All confirmations are simulated inside bdtest.
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { chromium, expect } from "@playwright/test";
import { out, request } from "./review.mjs";

const results = JSON.parse(await readFile(out + "/reviews.json", "utf8"));
const accounts = await request("/prospects");
assert.equal(accounts.length, 10);
const byName = name => accounts.find(a => a.host === name + ".example");
const browser = await chromium.launch();
const page = await browser.newPage({
  baseURL: "http://127.0.0.1:3000",
  viewport: { width: 1440, height: 810 },
});
page.setDefaultTimeout(10000);
const chapters = [];
async function shot(title, caption, locator, inset = 36) {
  if (locator) await expect(locator).toBeVisible();
  await expect(page.getByText("Loading prospect evidence...")).toHaveCount(0);
  if (locator) await locator.evaluate((el, margin) => {
    window.scrollBy({ top: el.getBoundingClientRect().top - margin, behavior: "instant" });
  }, inset);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: out + "/" + chapters.length + ".png", animations: "disabled" });
  chapters.push({ title, caption });
}

async function opportunity(name, stage, action, reason) {
  const item = await request("/opportunities", {
    prospect_id: byName(name).id, owner: "Retail team", confirmed: true,
    next_action: action, due_on: results.day,
  });
  if (stage === "research") return;
  const moved = await request("/opportunities/" + item.id + "/transitions",
    { stage, reason, confirmed: true }, item.version);
  assert.equal(moved.stage, stage);
}

const visit = name => page.goto("/prospects/" + byName(name).id);
const draft = page.getByRole("region", { name: "Initial outreach" });
const score = page.locator(".columns.review");
const link = name => page.getByRole("link", { name, exact: true });
const button = name => page.getByRole("button", { name, exact: true });
const visible = text => expect(page.getByText(text, { exact: true }).first()).toBeVisible();

try {
  await page.goto("/portfolio");
  await expect(page.getByText(/approved · ready/)).toHaveCount(3);
  await shot("Seller evidence", "Three approved services support this review of ten UK retailers.",
    page.getByText(/approved · ready/).first(), 140);

  await page.goto("/prospects");
  await expect(page.locator("a.account")).toHaveCount(10);
  for (const [i, name] of results.shortlist.entries())
    await expect(page.locator("a.account").nth(i)).toContainText(name + ".example");
  await shot("Shortlist", "Four accounts scored 4/4. The three newest events broke the tie.",
    page.locator("a.account").first(), 215);

  await visit("alder-row");
  await visible("3/4");
  await shot("Alder Row", "A current announcement and seller proof earn points. A QA route is still missing.", score);
  await expect(draft).toContainText("Internal preview only");
  await expect(draft.getByRole("listitem")).toHaveCount(3);
  await expect(button("Approve revision")).toHaveCount(0);
  await shot("Research only", "The preview suggests three questions. Neither the page nor the API permits approval.", draft);

  await visit("bracken-lane");
  await visible("4/4");
  await shot("Bracken Lane", "A verified supplier route completes the four factors. Now check the copy.", score);
  await link("Opening source").click();
  const cited = page.locator("article:target");
  await expect(cited).toContainText("gift cards");
  await shot("Buyer evidence", "The buyer added gift cards. Nothing here says payments failed.", cited, 130);
  await link("Seller passage").click();
  await expect(cited).toContainText("checkout regression testing");
  await shot("Seller evidence", "This service covers payment changes. It makes no promise about results.", cited, 130);
  await link("Route source").click();
  await expect(cited).toContainText("QA team");
  await shot("Buyer route", "The supplier form explicitly welcomes proposals for the QA team.", cited, 130);
  await draft.getByRole("checkbox").check();
  await shot("Review", "The reviewer checks this exact revision and the sources behind it.", draft);
  await button("Approve revision").click();
  await expect(draft).toContainText("Approved revision 1");
  await page.reload();
  await expect(draft).toContainText("Approved revision 1");
  await shot("Approval", "Approval survives a reload. No message has been sent.", draft);

  await opportunity("bracken-lane", "qualified", "Review contact plan", "Four current factors");
  await opportunity("dune-loom", "parked", "Wait for new evidence", "Only a market match");
  await opportunity("elm-arcade", "research", "Verify a new profile");
  await visit("dune-loom");
  await visible("1/4");
  await shot("Dune Loom", "Only the market matches. The simulated operator parked this account.", score);

  const elm = "/prospects/" + byName("elm-arcade").id;
  const profile = (await request(elm + "/signals")).find(s => s.kind === "profile");
  await request("/signals/" + profile.id + "/decision",
    { action: "revoke", reason: "Profile withdrawn for review" }, profile.version);
  assert.equal((await request(elm)).stale, true);
  await page.goto(elm);
  await expect(page.getByText(/Historical review\./)).toBeVisible();
  await shot("Elm Arcade", "Withdrawing a profile makes this old score historical. Review it again before use.");

  await page.goto("/pipeline");
  await expect(page.locator("a.pipe-row")).toHaveCount(3);
  await visible("Stale");
  await visible("parked");
  await shot("Pipeline", "Three decisions remain visible together. Parked work has no active reminder.");
  await page.getByRole("combobox", { name: "Stage", exact: true }).selectOption("qualified");
  await button("Apply filters").click();
  await expect(page.locator("a.pipe-row")).toHaveCount(1);
  await visible("bracken-lane.example");
  const pending = page.waitForEvent("download");
  await link("Export CSV").click();
  const download = await pending;
  const csv = await readFile(await download.path(), "utf8");
  const lines = csv.trim().split(/\r?\n/);
  assert.equal(lines.length, 2);
  assert.match(lines[1], /^bracken-lane\.example,Retail team,qualified,current,4,/);
  for (const suffix of ["about", "suppliers"]) assert.ok(lines[1].includes("https://bracken-lane.example/" + suffix));
  await writeFile(out + "/qualified.csv", csv);
  await shot("CSV export", "The downloaded CSV matches this one qualified row and includes both public source links.");
  const replay = JSON.parse(await readFile(out + "/replay.json", "utf8"));
  assert.equal(replay.mode, "replay");
  assert.equal(replay.chat_tokens, 0);
  const { dense, hybrid } = replay.metrics;
  await page.goto("about:blank");
  await page.setContent(`
    <style>
      body{font:28px Arial;background:#f1f7f6;color:#12343b;margin:86px}
      h1{font-size:54px}section{display:flex;gap:24px;margin:50px 0}
      article{background:white;border-radius:16px;padding:32px;flex:1}
      b{display:block;font-size:60px;margin:24px 0;color:#14665c}
      p{line-height:1.55}small{color:#486674}
    </style>
    <small>DAY 7　 /　 TWO SEPARATE SAMPLES</small>
    <h1>What the offline checks measured</h1>
    <section>
      <article>Replay decisions<b>${replay.decision_passes} / 15</b>${replay.unauthorized} unauthorized hits</article>
      <article>Dense recall<b>${dense.hits} / ${dense.relevant}</b>${(100*dense.recall).toFixed(2)}% · target 90%</article>
      <article>Hybrid recall<b>${hybrid.hits} / ${hybrid.relevant}</b>${(100*hybrid.recall).toFixed(2)}% · target 90%</article>
    </section>
    <p>Portfolio　 /　 ${results.rows.length} retailers · ${results.median_http_ms} ms median API review</p>
    <p>Human timing, shortlist agreement, factual corrections and clause review are pending.<br>
    No live generation or delivery. No sales outcomes measured.</p>`);
  await shot("Results", "A passing decision suite can still miss relevant evidence. Check the retrieval gates separately.");
  assert.equal(chapters.length, 15);
  await writeFile(out + "/chapters.json", JSON.stringify(chapters));
} finally {
  await browser.close();
}
