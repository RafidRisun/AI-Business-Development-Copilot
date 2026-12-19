import { randomUUID } from "node:crypto";
import type { Schema } from "@/lib/api";
import { Submit } from "../../prospects/Submit";
import { update } from "../actions";
import { MailCheck } from "lucide-react";

const reasons: Record<string, string> = {
  stage: "Record actual outreach and confirm the contacted stage first.",
  approval: "Check the current approved initial outreach.",
  contact: "Record verified contact with the approved initial revision.",
  conflict: "Resolve the conflicting evidence first.",
  deferred: "Wait until the agreed date.",
  parked: "Reopen for research before preparing copy.",
  suppressed: "Do not contact. A verified opt-out remains active.",
  stale: "Refresh the prospect review before drafting.",
};

export default function Follow({
  item,
}: {
  item: Schema["OpportunityDetail"];
}) {
  const {
    id,
    follow: draft,
    follow_reason: reason,
    role,
    evaluation_id: evaluation,
  } = item;
  const path = "/prospects/" + item.prospect_id;
  return (
    <section className="card evidence follow">
      <h2>
        <MailCheck size={20} />
        Follow-up
      </h2>
      <small>Reviewed templates · Live AI disabled · No sending</small>
      {draft?.status === "historical" && (
        <p>
          Historical revision {draft.revision}. The record or evidence changed.
        </p>
      )}
      {reason || !role || !evaluation ? (
        <p>
          {reasons[reason ?? ""] ??
            "Check the current 4/4 score and supporting passages."}
        </p>
      ) : draft?.copy && draft.follow_up ? (
        <div className="copy">
          <h3>{draft.copy.subject}</h3>
          <p className="email-body">{draft.copy.body}</p>
          {draft.follow_up.proposed_stage && (
            <p className="suggestion">Suggested stage · Discovery</p>
          )}
          <h3>Evidence map</h3>
          <div className="refs">
            {draft.copy.claims.opening.map((ref, i) => (
              <a key={ref.id} href={"#" + ref.id}>
                Interaction {i + 1}
              </a>
            ))}
            <a href={path + "#" + draft.follow_up.proof.id}>Seller evidence</a>
          </div>
          <small>
            Revision {draft.revision} · {draft.task?.total} / 4,800 local budget
            units
          </small>
          {draft.status === "approved" ? (
            <p className="suggestion">Follow-up approved</p>
          ) : (
            draft.rendered_hash && (
              <form
                action={update.bind(null, id, draft.revision, randomUUID(), {
                  kind: "approve",
                  draft: draft.id,
                  hash: draft.rendered_hash,
                })}
              >
                <label className="passage">
                  <input type="checkbox" name="reviewed" required />I reviewed
                  the follow-up, contact history and evidence.
                </label>
                <Submit>Approve follow-up</Submit>
              </form>
            )
          )}
          <form
            action={update.bind(null, id, draft.revision, randomUUID(), {
              kind: "revise",
              draft: draft.id,
              tone: draft.tone === "direct" ? "consultative" : "direct",
            })}
          >
            <Submit>
              Switch to {draft.tone === "direct" ? "consultative" : "direct"}{" "}
              wording
            </Submit>
          </form>
        </div>
      ) : (
        <form
          action={update.bind(null, id, item.version, randomUUID(), {
            kind: "compose",
            role,
            evaluation,
            prospect: item.prospect_id,
          })}
        >
          <label>
            Tone
            <select name="tone">
              <option value="direct">Direct</option>
              <option value="consultative">Consultative</option>
            </select>
          </label>
          <Submit>Create follow-up</Submit>
        </form>
      )}
    </section>
  );
}
