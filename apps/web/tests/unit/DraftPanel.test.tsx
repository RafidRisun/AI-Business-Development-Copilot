import { renderToStaticMarkup } from "react-dom/server";
import { expect, test } from "vitest";
import type { Schema } from "../../src/lib/api";
import { DraftReview } from "../../src/app/prospects/[id]/DraftPanel";

const event = { kind: "signal", id: "event-id" } as const;
const proof = { kind: "proof", id: "proof-id" } as const;
const draft: Schema["Draft"] = {
  purpose: "initial",
  id: "example",
  evaluation_id: "review",
  revision: 1,
  role: "QA",
  tone: "direct",
  gaps: ["R"],
  status: "preview_only",
  copy: {
    subject: "Your update",
    body: "A question about testing.",
    questions: [
      "What would you test?",
      "What constraints apply?",
      "Who decides?",
    ],
    claims: { subject: [event], opening: [event], proof: [proof] },
  },
};

function show(value: Schema["Draft"]) {
  return renderToStaticMarkup(
    <DraftReview draft={value}>Approval controls</DraftReview>,
  );
}

test("a preview links the event and proof but cannot be approved", () => {
  const html = show(draft);
  expect(html).toContain("Internal preview");
  expect(html).toContain('href="#event-id"');
  expect(html).toContain('href="#proof-id"');
  expect(html).not.toContain("Approval controls");
});

test("historical approval hides even previously loaded copy", () => {
  const html = show({
    ...draft,
    status: "historical",
    approved_at: "2026-12-16T10:00:00Z",
  });
  expect(html).toContain("Historical revision");
  expect(html).not.toContain("Your update");
  expect(html).not.toContain("Approval controls");
});

test("only a fresh reviewable revision offers approval", () => {
  expect(show({ ...draft, status: "human_review", gaps: [] })).toContain(
    "Approval controls",
  );
  expect(show({ ...draft, status: "approved", gaps: [] })).not.toContain(
    "Approval controls",
  );
});
