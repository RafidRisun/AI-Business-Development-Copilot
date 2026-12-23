import { expect, test } from "@playwright/test";
import { syntheticShop } from "./synthetic";

test("Discover handles unavailable sources without inventing leads", async ({page, request}) => {
  await syntheticShop(request);
  await page.goto("/discover");
  await expect(page.getByRole("heading", { name: "Discover", exact: true })).toBeVisible();
  await expect(page.getByText(/sources are unavailable/i)).toBeVisible();
  await expect(page.getByRole("link", {name: /View job/})).toHaveCount(0);
  await expect(page.getByRole("button", {name: "Refresh"})).toBeEnabled();
});

test("search runs automatically, switches modes, and imports only a chosen host", async ({
  page, request,
}) => {
  const { host, read } = await syntheticShop(request);
  const target = await read("/target");
  const newHost = "new-" + host;
  const shared = {
    source: "Himalayas", kind: "job", title: "Synthetic QA Engineer",
    url: "https://himalayas.app/companies/example/jobs/qa",
    location: "United Kingdom", detail: "Full time", organization: "Store",
    host: "", profile_terms: ["qa"], portfolio_terms: ["testing"], pay: "",
    chunk_id: target.id, prospect_id: null, deadline: null, published: null,
  };
  let queries = 0;
  await page.route("**/discover/feed?*", route => {
    queries++;
    return route.fulfill({
      json: {
        target, portfolio_count: 1, tag_mismatch: false,
        sources: [
          { name: "Himalayas", unavailable: false, count: 1, checked: new Date().toISOString() },
          { name: "Find a Tender", unavailable: true, count: 0, checked: new Date().toISOString() },
        ],
        items: [
          shared,
          {
            ...shared, kind: "project", source: "Freelancer", title: "Test payment retry",
            url: "https://www.freelancer.com/projects/qa/test", detail: "Hourly",
          },
          {
            ...shared, kind: "client", source: "YC-OSS", title: "Example shop",
            url: "https://www.ycombinator.com/companies/shop", host: newHost, detail: "Online store",
          },
        ],
      },
    });
  });
  await page.goto("/");
  await expect(page).toHaveURL(/\/discover$/);
  await expect(page.getByRole("heading", { name: shared.title })).toBeVisible();
  await expect(page.getByRole("link", { name: "View job" })).toHaveAttribute("href", shared.url);
  await expect(page.getByText(/Unavailable right now/)).toContainText("Find a Tender");
  await page.getByRole("button", { name: /Freelance projects/ }).click();
  await expect(page.getByText("Test payment retry")).toBeVisible();
  await page.getByLabel("Filter results").fill("unrelated");
  await expect(page.getByText("No matches here")).toBeVisible();
  await page.getByRole("button", { name: "Clear filter" }).click();
  await page.getByRole("button", { name: /Potential clients/ }).click();
  await expect(page.getByText(newHost, { exact: true })).toBeVisible();
  expect(queries).toBe(1);
  await page.getByLabel("Region filter").selectOption("all");
  await expect.poll(() => queries).toBe(2);
  await page.setViewportSize({ width: 375, height: 812 });
  await expect(page.getByText(newHost, { exact: true })).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
  expect(JSON.stringify(await read("/prospects"))).not.toContain(newHost);
  await page.getByRole("button", { name: "Add to Prospects" }).click();
  await expect(page.getByRole("heading", { name: newHost })).toBeVisible();
  await expect(page.getByRole("button", { name: "Run review" })).toBeVisible();
  const saved = (await read("/prospects")).find((row: {host: string}) => row.host === newHost);
  expect(saved.review).toBeNull();
  expect(saved.opportunity_id).toBeNull();
});
