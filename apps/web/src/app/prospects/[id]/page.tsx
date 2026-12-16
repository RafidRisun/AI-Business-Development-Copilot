import { randomUUID } from "node:crypto";
import Link from "next/link";
import {
  ArrowLeft,
  ClipboardCheck,
  FileSearch,
  ShieldCheck,
  CircleMinus,
} from "lucide-react";
import { api, ApiError, type Account, type Schema } from "@/lib/api";
import { Evidence, Matches } from "./Evidence";
import { localDate } from "@/lib/presentation";
import { runReview } from "../actions";
import { type Query, Notice, Unavailable } from "../shared";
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
  try {
    account = await api<Account>("/v1/prospects/" + id);
    signals = await api<Schema["Signal"][]>("/v1/prospects/" + id + "/signals");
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
          <p>Unverified website · Added {localDate(account.created_at)}</p>
        </div>
        <form action={runReview.bind(null, id, account.version, randomUUID())}>
          <Submit>
            <ClipboardCheck size={18} />
            {review ? "Review again" : "Run review"}
          </Submit>
        </form>
      </div>
      <Notice {...await searchParams} />
      {stale && (
        <div role="alert" className="notice">
          Historical review. Run a new review to check current evidence and
          target settings.
        </div>
      )}
      {review && !("factors" in review) ? (
        stale ? null : (
          <Matches review={review} />
        )
      ) : review ? (
        <div className="columns review">
          <section className="card list">
            <h2>
              Evidence gaps <span className="count">{review.gaps.length}</span>
            </h2>
            <ul>
              {review.factors.map((f) => (
                <li key={f.key}>
                  <span className="tile">{f.key}</span>
                  <div>
                    <h3>{factors[f.key]}</h3>
                    <p>{f.reason}</p>
                  </div>
                  <span className="pill">
                    <CircleMinus size={14} />
                    {review.gaps.includes(f.key)
                      ? "Missing"
                      : "Supported"} · {f.points}/{f.weight}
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
                  <span key={f.key} />
                ))}
              </div>
              <div className="between">
                Recommendation{" "}
                <b className="action">
                  {review.next_action === "park" ? "Park" : review.next_action}
                </b>
              </div>
              <small>
                Rubric {review.rubric} · {localDate(review.reviewed_at)}
              </small>
            </section>
            <section className="card note">
              <h2>
                <ShieldCheck size={20} />
                Outreach withheld
              </h2>
              <p>
                A website alone gives no verified evidence for personalized
                outreach.
              </p>
              {review.model_calls === 0 && (
                <small>No model call · No draft created</small>
              )}
            </section>
          </div>
        </div>
      ) : (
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
