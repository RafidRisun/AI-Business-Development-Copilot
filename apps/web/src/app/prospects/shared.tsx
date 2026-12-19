import Link from "next/link";
import { AlertCircle, CheckCircle2 } from "lucide-react";

export type Query = Promise<{
  error?: string;
  saved?: string;
  region?: string;
  industry?: string;
  status?: string;
  freshness?: string;
  min_fit?: string;
}>;

export function Notice({ error, saved }: { error?: string; saved?: string }) {
  if (error)
    return (
      <div className="notice" role="alert">
        <AlertCircle size={18} />
        {error === "search"
          ? "Review unavailable. Check the evidence index and retry. Any earlier result is historical."
          : error === "outreach"
            ? "Draft unavailable. Check the local services and try a shorter verified passage."
            : error === "evidence"
              ? "Check file size and format, dates, subject, selected passages and use-case tags."
              : error === "website"
                ? "Enter a valid company website, such as shop.example."
                : error === "target"
                  ? "Check your target fields for duplicate or invalid entries."
                  : error === "changed"
                    ? "The record changed. Review the latest version and try again."
                    : "Could not save. Check the local services and try again."}
      </div>
    );
  if (saved === "1")
    return (
      <div className="notice success" role="status">
        <CheckCircle2 size={18} />
        Target saved
      </div>
    );
}

export function Unavailable({ missing = false }: { missing?: boolean }) {
  return (
    <section className="card empty" role="alert">
      <AlertCircle />
      <h1>
        {missing ? "Prospect not found" : "Research workspace unavailable"}
      </h1>
      <p>
        {missing
          ? "Check the account link."
          : "Check that the local API and database are running."}
      </p>
      <Link className="button" href="/prospects">
        Return to prospects
      </Link>
    </section>
  );
}
