import { expect, test } from "vitest";
import { localDate, reviewState, sameOrigin } from "../../src/lib/presentation";

test("an old score is not shown as current", () => {
  expect(reviewState({ stale: true, review: { total: 0 } })).toBe(
    "Needs review",
  );
  expect(reviewState({ stale: false, review: null })).toBe("Not reviewed");
  expect(reviewState({ stale: false, review: { total: 0 } })).toBe("0/4");
});

test("dates roll over at midnight in Dhaka", () => {
  expect(localDate("2026-12-15T18:01:00Z")).toBe("16 Dec 2026");
});

test("local writes require a matching origin and host", () => {
  expect(sameOrigin("127.0.0.1:3000", "http://127.0.0.1:3000")).toBe(true);
  expect(sameOrigin("localhost:3000", "http://outside.example")).toBe(false);
  expect(sameOrigin("outside.example", "http://outside.example")).toBe(false);
  expect(sameOrigin("localhost:3000", null)).toBe(false);
});
