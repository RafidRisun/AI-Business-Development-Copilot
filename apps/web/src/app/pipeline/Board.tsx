import Link from "next/link";
import type { Schema } from "../../lib/api";
import { localDate } from "../../lib/presentation";
import { ChevronRight, CalendarDays } from "lucide-react";

export type Query = Record<string, string | undefined>;
export function filterQuery(query: Query) {
  const params = new URLSearchParams();
  for (const key of ["stage", "owner", "due"]) {
    const value = query[key];
    if (value) params.set(key, value);
  }
  return params.toString();
}

export function Fit({ item }: { item: Schema["CrmOpportunity"] }) {
  return (
    <span className="fit">
      {item.score_status === "current"
        ? item.score + "/4"
        : item.score_status === "stale"
          ? "Stale"
          : "Unreviewed"}
    </span>
  );
}

export function PipelineRows({ items }: { items: Schema["CrmOpportunity"][] }) {
  if (!items.length)
    return (
      <div className="empty">
        <CalendarDays size={26} />
        <h3>No opportunities in this view</h3>
        <p>Clear filters or open a prospect to assign its first task.</p>
        <Link className="button" href="/prospects">
          Browse prospects
        </Link>
      </div>
    );
  return (
    <div className="rows">
      <div className="pipe-row headings" aria-hidden="true">
        <span>Opportunity / Owner</span>
        <span>Stage</span>
        <span>Fit</span>
        <span>Next action</span>
        <span>Due · Dhaka</span>
        <span>Last activity</span>
      </div>
      {items.map((i) => (
        <Link key={i.id} href={"/pipeline/" + i.id} className="pipe-row">
          <div>
            <strong>{i.host}</strong>
            <small>{i.owner}</small>
          </div>
          <span className={"stage " + i.stage}>{i.stage}</span>
          <Fit item={i} />
          <div className="todo">
            {i.next_action}
            {i.suppressed ? (
              <small className="danger">Do not contact</small>
            ) : i.conflict ? (
              <small className="danger">Conflicting evidence</small>
            ) : i.resume_on && i.due_status === "paused" ? (
              <small>Deferred until {i.resume_on}</small>
            ) : null}
          </div>
          <div className={i.due_status === "overdue" ? "danger" : ""}>
            {localDate(i.due_on)}
            <small>{i.due_status}</small>
          </div>
          <span className="activity">{localDate(i.last_activity)}</span>
          <ChevronRight size={17} />
        </Link>
      ))}
    </div>
  );
}
