import { randomUUID } from "node:crypto";
import Link from "next/link";
import {
  ArrowLeft,
  ClipboardCheck,
  FileSearch,
  ShieldCheck,
  CircleMinus,
  CircleCheck,
} from "lucide-react";
import { api, ApiError, type Account, type Schema } from "@/lib/api";
import { Evidence, Matches } from "./Evidence";
import { Outreach } from "./Outreach";
import { advice, gapLabel, localDate } from "@/lib/presentation";
import { runReview } from "../actions";
import { type Query, Notice, Unavailable } from "../shared";
import { Track } from "../../pipeline/Track";
import { Submit } from "../Submit";

const factors = { M: "Market", T: "Trigger", P: "Proof", R: "Route" };

export default async function Prospect({
  params,
  searchParams,
}: {
  params: Promise<{ id: string }>;
  searchParams: Query;
}) {
  const { id } = await params;
  if (!/^[a-f0-9-]{36}$/.test(id)) return <Unavailable missing />;
  let account: Account;
  let signals: Schema["Signal"][];
  let drafts: Schema["DraftPanel"] | null = null;
  try {
    account = await api<Account>("/v1/prospects/" + id);
    signals = await api<Schema["Signal"][]>("/v1/prospects/" + id + "/signals");
    if (account.review && "factors" in account.review)
      drafts = await api<Schema["DraftPanel"]>(
        "/v1/prospects/" + id + "/drafts",
      ).catch(() => null);
  } catch (error) {
    return (
      <Unavailable
        missing={error instanceof ApiError && error.status === 404}
      />
    );
  }
  const { review, stale } = account;
  return (
    <>
      <Link href="/prospects" className="back">
        <ArrowLeft size={16} />
        All prospects
      </Link>
      <div className="between title">
        <div>
          <h1>{account.host}</h1>
          <p>Company website · Added {localDate(account.created_at)}</p>
        </div>
        <form action={runReview.bind(null, id, account.version, randomUUID())}>
          <Submit>
            <ClipboardCheck size={18} />
            {review ? "Review again" : "Run review"}
          </Submit>
        </form>
      </div>
      <Notice {...await searchParams} />
      <Track account={account} />
      {stale && (
        <div role="alert" className="notice">
          Historical review. Run a new review to check current evidence and
          target settings.
        </div>
      )}
      {review && "factors" in review ? (
        <>
          <div className="columns review">
            <section className="card list">
              <h2>
                Fit breakdown{" "}
                <span className="count">{gapLabel(review.gaps.length)}</span>
              </h2>
              <ul>
                {review.factors.map((f) => (
                  <li key={f.key}>
                    <span className="tile">{f.key}</span>
                    <div>
                      <h3>{factors[f.key]}</h3>
                      <p>{f.reason}</p>
                      {f.key === "T" && review.event_date && (
                        <small>Published {review.event_date}</small>
                      )}
                      {!stale && (
                        <div className="refs">
                          {f.refs.map((ref) => (
                            <a key={ref.id} href={"#" + ref.id}>
                              {ref.kind === "proof"
                                ? "Seller proof"
                                : f.key === "P"
                                  ? "Prospect source"
                                  : factors[f.key] + " source"}
                            </a>
                          ))}
                        </div>
                      )}
                    </div>
                    <span className={"pill" + (f.points ? " earned" : "")}>
                      {f.points ? (
                        <CircleCheck size={14} />
                      ) : (
                        <CircleMinus size={14} />
                      )}
                      {review.gaps.includes(f.key) ? "Missing" : "Supported"} ·{" "}
                      {f.points}/{f.weight}
                    </span>
                  </li>
                ))}
              </ul>
            </section>
            <div className="stack">
              <section className="card score">
                <h2>{stale ? "Historical fit" : "Research fit"}</h2>
                <strong>{review.total}/4</strong>
                <div className="meter">
                  {review.factors.map((f) => (
                    <span key={f.key} className={f.points ? "filled" : ""} />
                  ))}
                </div>
                <div className="between">
                  Recommendation{" "}
                  <b className="action">{advice(review.next_action, stale)}</b>
                </div>
                <small>
                  Rubric {review.rubric} · {localDate(review.reviewed_at)}
                </small>
                {!stale && review.first_expiry && (
                  <small>
                    Recheck by {localDate(review.first_expiry)} · Dhaka
                  </small>
                )}
              </section>
              <section className="card note">
                <h2>
                  <ShieldCheck size={20} />
                  Next step
                </h2>
                <p>
                  {account.suppressed
                    ? "Do not contact. Check the verified opt-out in the pipeline."
                    : stale
                      ? "Refresh the evidence before using this decision."
                      : review.conflict
                        ? "Resolve disputed evidence before considering outreach."
                        : review.total === 4
                          ? "Review the evidence and buyer route with a human before outreach."
                          : review.factors.find((f) => !f.points)?.reason}
                </p>
                {review.tasks?.some((t) => t.status === "context_overflow") && (
                  <p>
                    Required context exceeds the task budget. Narrow the
                    evidence selection.
                  </p>
                )}
                {review.model_calls === 0 && (
                  <small>No model call · Evidence review</small>
                )}
              </section>
            </div>
          </div>
          {drafts && drafts.evaluation_id === review.id ? (
            <Outreach account={account} panel={drafts} review={review} />
          ) : (
            <p role="alert" className="notice sources">
              Draft status unavailable. Refresh the account to check the latest
              review.
            </p>
          )}
          {!stale && (
            <div className="sources">
              <Matches
                review={review}
                cited={drafts?.latest?.selection?.proof.id}
              />
            </div>
          )}
        </>
      ) : review ? null : (
        <section className="card empty">
          <span className="tile">
            <FileSearch size={28} />
          </span>
          <h2>Ready for a first review</h2>
          <p>
            Check market, trigger, proof and route. A website alone earns no
            points.
          </p>
        </section>
      )}
      <Evidence account={account} signals={signals} />
    </>
  );
}
