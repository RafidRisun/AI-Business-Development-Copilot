import { expect, test } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { PipelineRows, filterQuery } from "../../src/app/pipeline/Board";

test("Empty pipeline offers research without invented accounts", () => {
  const html = renderToStaticMarkup(<PipelineRows items={[]} />);
  expect(html).toContain("No opportunities");
  expect(html).toContain("/prospects");
});
test("Only pipeline filters reach export", () => {
  expect(
    filterQuery({
      owner: "East & West",
      stage: "qualified",
      due: "today",
      error: "private",
    }),
  ).toBe("stage=qualified&owner=East+%26+West&due=today");
});
