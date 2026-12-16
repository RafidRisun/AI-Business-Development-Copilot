import { randomUUID } from "node:crypto";
import Link from "next/link";
import {
  ArrowLeft,
  History,
  CalendarDays,
  Milestone,
  MessageSquarePlus,
} from "lucide-react";
import { api, type Schema } from "@/lib/api";
import { Submit } from "../../prospects/Submit";
import { Fit, type Query } from "../Board";
import { TaskFields } from "../Track";
import { update } from "../actions";
import InteractionForm from "./InteractionForm";
import Follow from "./Follow";
import "../pipeline.css";

function stamp(value: string) {
  return new Intl.DateTimeFormat("en-GB", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "Asia/Dhaka",
  }).format(new Date(value));
}
function unavailable() {
  return (
    <div role="alert" className="card">
      <h1>Opportunity unavailable</h1>
      <p>Check the account link and API connection.</p>
      <Link className="back" href="/pipeline">
        Return to pipeline
      </Link>
    </div>
  );
}
const errors: Record<string, string> = {
  "412":
    "This record changed. Review the refreshed details before trying again.",
  "409":
    "Check the current approval, event time and supporting records. The change was declined.",
  "422": "Check required fields, event time, direction and any correction.",
  "403": "Review permission is required.",
};

export default async function Opportunity({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Query>;
}) {
  const { id } = await params;
  if (!/^[a-f0-9-]{36}$/.test(id)) return unavailable();
  let item: Schema["OpportunityDetail"];
  try {
    item = await api<Schema["OpportunityDetail"]>("/v1/opportunities/" + id);
  } catch {
    return unavailable();
  }
  const query = await searchParams;
  const { stage, version, interactions, changes, permitted } = item;
  const path = "/prospects/" + item.prospect_id;
  const timeline = interactions.toReversed();
  const reopen = stage === "parked";
  const advice = {
    research:
      "Qualification requires a current 4/4 review with no unresolved conflicts.",
    qualified:
      "Approve initial outreach, then log the actual external contact.",
    contacted:
      "Verify a positive reply or a confirmed meeting before discovery.",
    discovery:
      "Review the agenda, questions and open objections before meeting.",
    parked:
      "Reminders and drafting are paused. Reopen with a reason and a new task.",
  };
  return (
    <div className="crm stack">
      <Link href="/pipeline" className="back">
        <ArrowLeft size={17} />
        Sales pipeline
      </Link>
      <div className="between">
        <div>
          <h1>{item.host}</h1>
          <p>
            {item.owner} · Updated {stamp(item.last_activity)} Dhaka · Version{" "}
            {version}
          </p>
        </div>
        <div className="badges">
          <span data-testid="current-stage" className={"stage " + stage}>
            {stage}
          </span>
          <Fit item={item} />
          <Link className="back" href={path}>
            Review evidence ↗
          </Link>
        </div>
      </div>
      {query.error && (
        <div className="notice" role="alert">
          {errors[query.error] ??
            "Unable to save. Check the service and evidence budget."}
        </div>
      )}
      {query.saved && !query.error && (
        <small role="status">Saved · Review the current record below.</small>
      )}
      {item.suppressed && (
        <div role="alert" className="notice">
          Do not contact · Suppression remains active until a verified
          correction.
        </div>
      )}
      {item.conflict && (
        <div role="alert" className="notice">
          Resolve conflicting evidence before progression.
        </div>
      )}
      {item.resume_on && (
        <div className="notice">
          Recorded deferral until {item.resume_on} · Dhaka
        </div>
      )}
      {item.score_status === "stale" && (
        <div className="notice">Stale fit · Refresh the prospect review.</div>
      )}
      <div className="columns">
        <div className="stack">
          <section className="card evidence">
            <h2>
              <CalendarDays size={19} />
              Next action
            </h2>
            <div className="between task">
              <strong>{item.next_action}</strong>
              <span className={item.due_status === "overdue" ? "danger" : ""}>
                {item.due_on} · {item.due_status}
              </span>
            </div>
            <details>
              <summary>Edit task and owner</summary>
              <form
                action={update.bind(null, id, version, randomUUID(), {
                  kind: "task",
                })}
              >
                <div className="task-grid">
                  <TaskFields item={item} />
                </div>
                <Submit>Save task</Submit>
              </form>
            </details>
          </section>
          <section className="card evidence">
            <h2>
              <MessageSquarePlus size={20} />
              Log interaction
            </h2>
            <p>
              Record only verified events. Select the original entry to correct
              it.
            </p>
            <InteractionForm
              key={version}
              action={update.bind(null, id, version, randomUUID(), {
                kind: "log",
              })}
              initial={item.approved_initial}
              follow={
                item.follow?.status === "approved" ? item.follow.id : undefined
              }
              entries={timeline
                .filter((i) => !i.superseded)
                .map((i) => ({
                  id: i.id,
                  label:
                    "#" +
                    i.version +
                    " · " +
                    i.outcome +
                    " · " +
                    stamp(i.occurred_at),
                }))}
            />
          </section>
          <section className="card">
            <h2>
              <History size={20} />
              Interaction timeline
            </h2>
            {!timeline.length && <p>No verified interactions yet.</p>}
            {timeline.map((i) => (
              <article className="event" id={i.id} key={i.id}>
                <small>
                  #{i.version} · {stamp(i.occurred_at)} Dhaka · {i.direction}{" "}
                  {i.channel}
                </small>
                <strong>
                  {i.outcome.replaceAll("_", " ")}
                  {i.superseded ? " · Superseded" : ""}
                </strong>
                <p>{i.note}</p>
                {i.corrects_id && (
                  <a className="back" href={"#" + i.corrects_id}>
                    Correction · {i.correction_reason}
                  </a>
                )}
                {i.resume_on && <small>Resume on {i.resume_on}</small>}
                <small>
                  Operator {i.actor_id.slice(0, 8)}
                  {i.draft_id ? " · Draft " + i.draft_id.slice(0, 8) : ""}
                </small>
              </article>
            ))}
          </section>
        </div>
        <aside className="stack">
          <section className="card target evidence">
            <h2>
              <Milestone size={20} />
              Change stage
            </h2>
            <p>{advice[stage]}</p>
            <form
              key={version}
              action={update.bind(null, id, version, randomUUID(), {
                kind: "transition",
              })}
            >
              <label>
                Move to
                <select required name="stage" defaultValue="">
                  <option value="" disabled>
                    Select a stage
                  </option>
                  {permitted.map((s) => (
                    <option key={s} value={s}>
                      {s}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Reason
                <input required name="reason" maxLength={100} />
              </label>
              {reopen && (
                <>
                  <label>
                    New next action
                    <input name="next_action" required maxLength={100} />
                  </label>
                  <label>
                    New due date
                    <input type="date" name="due_on" required />
                  </label>
                </>
              )}
              <label className="passage">
                <input type="checkbox" name="confirmed" required />I confirm
                this stage change and its supporting records.
              </label>
              <Submit>Confirm change</Submit>
            </form>
          </section>
          <Follow item={item} />
          <section className="card">
            <h2>Stage history</h2>
            {changes.toReversed().map((c) => (
              <article key={c.id} className="event">
                <strong>
                  {c.previous ?? "New"} → {c.stage}
                </strong>
                <p>{c.reason}</p>
                <small>
                  {stamp(c.created_at)} · v{c.version}
                </small>
                <small>Operator {c.actor_id.slice(0, 8)}</small>
                {c.interaction_id && (
                  <a className="back" href={"#" + c.interaction_id}>
                    Supporting interaction
                  </a>
                )}
              </article>
            ))}
          </section>
        </aside>
      </div>
    </div>
  );
}
