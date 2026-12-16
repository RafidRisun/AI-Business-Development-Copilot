import { randomUUID } from "node:crypto";
import Link from "next/link";
import { BookOpenCheck, FileSearch } from "lucide-react";
import type { Account, Schema } from "@/lib/api";
import { localDate } from "@/lib/presentation";
import { capture, decide } from "../../evidence";
import { Submit } from "../Submit";

export function Evidence({
  account,
  signals,
}: {
  account: Account;
  signals: Schema["Signal"][];
}) {
  return (
    <div className="columns sources">
      <section className="card evidence">
        <h2>
          <BookOpenCheck size={19} />
          Prospect evidence <span className="count">{signals.length}</span>
        </h2>
        <p>
          Open the original source and check the subject, wording and date
          before verifying a passage for {account.host}.
        </p>
        {signals.map((s) => (
          <article key={s.id + ":" + s.version} id={s.id}>
            <div className="between">
              <a href={s.url} target="_blank" rel="noreferrer">
                {s.publisher} ↗
              </a>
              <span className="pill">{s.state}</span>
            </div>
            <blockquote>{s.excerpt}</blockquote>
            <small>
              {s.kind} · {s.use_cases?.join(", ")}{" "}
              {s.conflict_group && " · Conflict group " + s.conflict_group}
            </small>
            <small>
              Published {s.published_on || "unknown"} · Captured{" "}
              {localDate(s.captured_at)}
            </small>
            {s.reviewed_at && (
              <small>Reviewed {localDate(s.reviewed_at)}</small>
            )}
            <p>
              {[s.industry, s.region, s.buyer_role, s.function]
                .filter(Boolean)
                .join(" · ")}
            </p>
            {s.state !== "revoked" && (
              <form
                action={decide.bind(
                  null,
                  account.id,
                  s.id,
                  s.version,
                  randomUUID(),
                )}
              >
                <label>
                  Review reason
                  <input name="reason" required maxLength={100} />
                </label>
                <div className="entry">
                  {s.state !== "verified" && (
                    <button name="action" value="verify">
                      Verify
                    </button>
                  )}
                  {s.state !== "disputed" && (
                    <button className="secondary" name="action" value="dispute">
                      Dispute
                    </button>
                  )}
                  <button className="secondary" name="action" value="revoke">
                    Revoke
                  </button>
                </div>
              </form>
            )}
          </article>
        ))}
      </section>
      <aside className="card evidence target">
        <h2>Add a public source</h2>
        <p>
          Paste one fact from the company’s website. A link alone stays
          unverified.
        </p>
        <form
          className="fields"
          action={capture.bind(null, account.id, account.version, randomUUID())}
        >
          <label>
            Public source URL
            <input
              type="url"
              required
              name="url"
              placeholder={"https://" + account.host}
            />
          </label>
          <label>
            Publisher
            <input required name="publisher" maxLength={100} />
          </label>
          <label>
            Fact type
            <select name="kind">
              <option value="need">Stated need</option>
              <option value="event">Event</option>
              <option value="profile">Company profile</option>
              <option value="route">Buyer route</option>
            </select>
          </label>
          <label>
            Publication date
            <input type="date" name="published" />
          </label>
          <label>
            Exact passage
            <textarea
              name="excerpt"
              required
              rows={4}
              placeholder="Up to 100 words"
            />
          </label>
          <label>
            Use cases
            <input name="tags" placeholder="checkout_regression" />
          </label>
          <small>
            Needs and events require tags shared with your target and seller
            proof. Events also need a publication date to match.
          </small>
          <details>
            <summary>Profile, route or conflict details</summary>
            <label>
              Profile industry
              <input name="industry" />
            </label>
            <label>
              Profile region
              <input name="region" />
            </label>
            <small>
              Use an official team or supplier page with a specific path.
              Confirm that the passage covers the target role.
            </small>
            <label>
              Route buyer role
              <input name="buyer" />
            </label>
            <label>
              Route function
              <input name="function" />
            </label>
            <label>
              Conflict group
              <input name="conflict" />
            </label>
          </details>
          <Submit>Save passage</Submit>
        </form>
      </aside>
    </div>
  );
}

export function Matches({
  review,
  cited,
}: {
  review: Schema["Review"];
  cited?: string;
}) {
  const gaps = review.search_gaps ?? [];
  const matches = review.matches.slice(0, 3);
  const proof = review.matches.find((m) => m.proof_id === cited);
  if (proof && !matches.includes(proof)) matches[2] = proof;
  return (
    <section className="card evidence">
      <h2>
        <FileSearch size={19} />
        Evidence matches{" "}
        <span className="count">{Math.min(3, review.matches.length)}</span>
      </h2>
      <p>
        {localDate(review.reviewed_at)} · Unranked candidates · AI
        recommendations unavailable
      </p>
      {gaps.includes("no_eligible_signal") && (
        <p>
          Verify a recent event or stated need with a matching target tag.
          Search skipped.
        </p>
      )}
      {gaps.includes("no_matching_proof") && (
        <p>No matching approved seller proof.</p>
      )}
      {gaps.includes("no_case_study") && (
        <p>No matching case study retrieved.</p>
      )}
      {matches.map((m) => (
        <article key={m.chunk_id} id={m.proof_id}>
          <h3>
            {m.relation === "stated_need"
              ? "Stated need"
              : "Possible application"}{" "}
            · {m.use_case}
          </h3>
          <p>
            {m.relation === "stated_need"
              ? "The verified requirement and seller passage share this use case."
              : "The event suggests a scenario to explore. It establishes no reported failure."}
          </p>
          <div className="pair">
            <div>
              <a href={"#" + m.signal_id}>Prospect passage</a>
              <blockquote>{m.passage}</blockquote>
            </div>
            <div>
              <Link href={"/portfolio#" + m.chunk_id}>
                {m.seller} · {m.kind === "service" ? "Service" : "Case study"}
              </Link>
              <blockquote>{m.excerpt}</blockquote>
              <small>
                {m.title} · {m.section} · Revision {m.revision} · {m.start}–
                {m.end}
                {m.expires_at && <> · Expires {localDate(m.expires_at)}</>}
              </small>
            </div>
          </div>
          <details>
            <summary>Retrieval details</summary>
            <small>Chunk {m.chunk_id}</small>
            <small>
              Dense rank {m.dense_rank ?? "—"} · Sparse rank{" "}
              {m.sparse_rank ?? "—"}
            </small>
          </details>
        </article>
      ))}
    </section>
  );
}
