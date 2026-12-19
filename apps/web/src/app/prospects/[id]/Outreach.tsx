import { randomUUID } from "node:crypto";
import { MailCheck } from "lucide-react";
import type { Account, Schema } from "@/lib/api";
import { Submit } from "../Submit";
import { changeDraft } from "../actions";
import { DraftReview } from "./DraftPanel";

const reasons: Record<string, string> = {
  parked: "This opportunity is parked.",
  deferred: "Respect the recorded deferral date in the pipeline.",
  suppressed: "Do not contact. Review the suppression record.",
  missing_role: "Set a buyer role in the target profile, then review again.",
  stale: "Refresh the review and check the evidence.",
  missing_evidence:
    "Verify market, trigger and matching seller proof before drafting.",
  unmatched_trigger:
    "Find approved proof for the selected event. A separate need cannot support this opening.",
  conflict: "Resolve disputed evidence before drafting.",
};

export function Outreach({
  account,
  panel,
  review,
}: {
  account: Account;
  panel: Schema["DraftPanel"];
  review: Schema["Review"];
}) {
  const { latest, role, reason } = panel;
  const draft = latest?.status === "historical" ? null : latest;
  const preview = review.gaps.includes("R");
  const alternate = draft?.tone === "direct" ? "consultative" : "direct";
  const blocked = account.stale ? "stale" : reason;
  return (
    <section
      id="outreach"
      aria-label="Initial outreach"
      className="card evidence sources outreach"
    >
      <div className="between">
        <h2>
          <MailCheck size={20} />
          Initial outreach
        </h2>
        <small>Reviewed templates · Live AI disabled · No sending</small>
      </div>
      {latest?.status === "historical" && (
        <DraftReview draft={latest}>{null}</DraftReview>
      )}
      {blocked || !role ? (
        <p>No draft available. {reasons[blocked ?? "missing_role"]}</p>
      ) : draft ? (
        <>
          <DraftReview draft={draft}>
            {draft.rendered_hash && (
              <form
                key={draft.id}
                action={changeDraft.bind(
                  null,
                  account.id,
                  draft.revision,
                  randomUUID(),
                  {
                    action: "approve",
                    draft: draft.id,
                    hash: draft.rendered_hash,
                  },
                )}
              >
                <label className="passage">
                  <input type="checkbox" name="reviewed" required />I checked
                  this revision, its sources and the buyer route.
                </label>
                <Submit>Approve revision</Submit>
              </form>
            )}
          </DraftReview>
          <form
            className="between revision"
            action={changeDraft.bind(
              null,
              account.id,
              draft.revision,
              randomUUID(),
              {
                action: "revise",
                draft: draft.id,
              },
            )}
          >
            <input type="hidden" name="tone" value={alternate} />
            <p>
              Switch to {alternate} wording. The new revision requires fresh
              approval.
            </p>
            <Submit>Revise wording</Submit>
          </form>
        </>
      ) : (
        <>
          <p>
            {preview
              ? "Internal preview only. A verified route is missing."
              : "Review the email and three questions before approving."}{" "}
            Change the buyer role in your target profile.
          </p>
          <form
            className="entry"
            action={changeDraft.bind(
              null,
              account.id,
              account.version,
              randomUUID(),
              {
                action: "create",
                evaluation: review.id,
              },
            )}
          >
            <label>
              Buyer role
              <select name="role">
                <option>{role}</option>
              </select>
            </label>
            <label>
              Tone
              <select name="tone">
                <option value="consultative">Consultative</option>
                <option value="direct">Direct</option>
              </select>
            </label>
            <Submit>{preview ? "Create preview" : "Create draft"}</Submit>
          </form>
        </>
      )}
    </section>
  );
}
