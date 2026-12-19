import type { ReactNode } from "react";
import type { Schema } from "../../../lib/api";
import { localDate } from "../../../lib/presentation";

const slots: Record<string, string> = {
  subject: "Subject source",
  opening: "Opening source",
  proof: "Seller passage",
  case: "Case passage",
  workflow: "Workflow",
  constraints: "Constraints",
  ownership: "Ownership",
};

export function DraftReview({
  draft,
  children,
}: {
  draft: Schema["Draft"];
  children: ReactNode;
}) {
  const { status, revision, copy, approved_at: approved } = draft;
  if (status === "historical")
    return (
      <p className="notice">
        Historical revision {revision}.{" "}
        {approved && "Approval is no longer valid. "}
        Check the latest evidence before preparing new copy.
      </p>
    );
  if (!copy || status === "blocked") return <p>No draft available.</p>;
  const preview = status === "preview_only";
  return (
    <>
      <div className={preview ? "notice" : "notice success"} role="status">
        {preview
          ? "Internal preview only · Verify the buyer route before approval."
          : status === "approved"
            ? "Approved revision " +
              revision +
              (approved ? " · " + localDate(approved) + " Dhaka" : "")
            : "Needs human review · Revision " + revision}
      </div>
      <div className="columns">
        <div>
          <small>
            Email · {draft.role} · {draft.tone}
          </small>
          <h3>{copy.subject}</h3>
          <p className="email-body">{copy.body}</p>
          <h3>Discovery questions</h3>
          <ol>
            {copy.questions.map((q, i) => (
              <li key={q}>
                <span className="tile">{i + 1}</span>
                {q}
              </li>
            ))}
          </ol>
        </div>
        <aside>
          <h3>Evidence map</h3>
          <p>
            Open each passage to check the wording and scope. Questions are for
            discovery only.
          </p>
          <div className="claim-list">
            {Object.entries(slots).map(([slot, label]) =>
              copy.claims[slot]?.map((ref) => {
                const citation = draft.manifest?.find(
                  (c) => c.ref.id === ref.id,
                );
                return (
                  <a key={slot + ref.id} href={"#" + ref.id} aria-label={label}>
                    {label}
                    <span>
                      {citation && citation.start + "–" + citation.end} ↗
                    </span>
                  </a>
                );
              }),
            )}
          </div>
          {status === "human_review" && draft.gaps.length === 0 && children}
        </aside>
      </div>
    </>
  );
}
