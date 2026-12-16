import { randomUUID } from "node:crypto";
import { FileText, Upload } from "lucide-react";
import { api, type Schema } from "@/lib/api";
import { localDate } from "@/lib/presentation";
import { revise, upload } from "../evidence";
import { Notice, type Query, Unavailable } from "../prospects/shared";
import { Submit } from "../prospects/Submit";

function Edition({ item }: { item: Schema["Revision"] }) {
  const pending = item.state === "pending";
  const approved = item.state === "approved";
  const action = (intent: "approve" | "revoke" | "reindex") =>
    revise.bind(null, item.id, item.version, randomUUID(), intent);
  return (
    <article className="card evidence" id={item.id}>
      <div className="between">
        <h2>
          <FileText size={19} />
          {item.title}
        </h2>
        <span className="pill">
          {item.state}
          {approved && " · " + item.index_state}
        </span>
      </div>
      <p>
        {item.publisher} · {item.kind === "service" ? "Service" : "Case study"}{" "}
        · Revision {item.revision}
      </p>
      <small>
        {item.reference} · {localDate(item.created_at)}
      </small>
      <form action={action("approve")}>
        {pending && (
          <p>
            Check only passages authorized for external use, including their
            headings. Leave private passages unchecked. Split mixed claims
            before uploading.
          </p>
        )}
        {item.chunks.map((c) => (
          <label className="passage" key={c.id} id={c.id}>
            {pending && (
              <input
                type="checkbox"
                name="span"
                value={c.ordinal}
                disabled={c.oversized}
              />
            )}
            <span>
              <small>
                {c.section || "Body"} · {c.start}–{c.end}{" "}
                {c.permission && " · " + c.permission}
              </small>
              <span className="quote">{c.excerpt}</span>
              {c.oversized && (
                <small>
                  Over 400 tokens. Split the source and upload a revision.
                </small>
              )}
              {c.permission === "external" && (
                <small>
                  {c.use_cases.join(", ")}{" "}
                  {c.expires_at && " · Expires " + localDate(c.expires_at)}
                </small>
              )}
            </span>
          </label>
        ))}
        {pending && (
          <div className="fields">
            <label>
              Use cases
              <input required name="tags" placeholder="checkout_regression" />
            </label>
            <label>
              Markets
              <input name="region" required defaultValue="global" />
            </label>
            <label>
              Domains
              <input name="domain" placeholder="retail" />
            </label>
            <label>
              Technologies
              <input name="tech" />
            </label>
            <label>
              Permission expires at midnight in Dhaka
              <input name="expiry" type="date" />
            </label>
            <p>
              Use commas between tags. Approval replaces earlier proof for this
              file immediately.
            </p>
            <Submit>Approve selected passages</Submit>
          </div>
        )}
      </form>
      {approved && (
        <>
          {item.index_state !== "ready" && (
            <div role="alert" className="notice">
              Index {item.index_state}. Matching reviews are unavailable.
            </div>
          )}
          <form action={action("reindex")}>
            <button className="secondary">
              {item.index_state === "ready"
                ? "Rebuild index"
                : "Retry indexing"}
            </button>
          </form>
          <form className="entry" action={action("revoke")}>
            <label>
              Revocation reason
              <input name="reason" required maxLength={100} />
            </label>
            <Submit>Revoke</Submit>
          </form>
        </>
      )}
    </article>
  );
}

export default async function Portfolio({
  searchParams,
}: {
  searchParams: Query;
}) {
  const items = await api<Schema["Revision"][]>("/v1/portfolio").catch(
    () => null,
  );
  if (!items) return <Unavailable />;
  return (
    <>
      <h1>Portfolio</h1>
      <p className="intro">
        Review your organization’s service and case study evidence before it can
        appear in a match.
      </p>
      <Notice {...await searchParams} />
      <div className="columns">
        <section className="stack">
          <h2>
            Source revisions <span className="count">{items.length}</span>
          </h2>
          {!items.length && (
            <div className="card empty">
              <FileText />
              <h3>No sources yet</h3>
              <p>Upload an authorized source to inspect its passages.</p>
            </div>
          )}
          {items.map((item) => (
            <Edition key={item.id + ":" + item.version} item={item} />
          ))}
        </section>
        <aside className="card target evidence">
          <h2>
            <Upload size={18} />
            Add a source
          </h2>
          <p>
            Use the same filename, title, seller and type to submit a
            replacement. Only use material your organization owns and permits.
          </p>
          <form className="fields" action={upload.bind(null, randomUUID())}>
            <label>
              Title
              <input required maxLength={100} name="title" />
            </label>
            <label>
              Seller
              <input required maxLength={100} name="publisher" />
            </label>
            <label>
              Type
              <select name="kind">
                <option value="service">Service</option>
                <option value="case_study">Case study</option>
              </select>
            </label>
            <label>
              Source file
              <input required type="file" name="file" accept=".txt,.md" />
            </label>
            <small>UTF-8 text or Markdown up to 1 MiB</small>
            <Submit>Upload for review</Submit>
          </form>
        </aside>
      </div>
    </>
  );
}
