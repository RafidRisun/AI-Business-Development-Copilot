import Link from "next/link";
import { Download, ListFilter, ArrowUpRight } from "lucide-react";
import { api, type Schema } from "@/lib/api";
import { filterQuery, PipelineRows, type Query } from "./Board";
import "./pipeline.css";

export default async function Pipeline({
  searchParams,
}: {
  searchParams: Promise<Query>;
}) {
  const query = await searchParams;
  const filters = filterQuery(query);
  let board: Schema["Pipeline"];
  try {
    board = await api<Schema["Pipeline"]>("/v1/opportunities?" + filters);
  } catch {
    return (
      <section role="alert" className="card">
        <h1>Pipeline unavailable</h1>
        <p>
          Check the API connection or{" "}
          <Link className="back" href="/pipeline">
            retry without filters
          </Link>
        </p>
      </section>
    );
  }
  const { counts, items, owners } = board;
  const overdue = items.filter((i) => i.due_status === "overdue").length;
  const today = items.filter((i) => i.due_status === "today").length;
  return (
    <div className="crm stack">
      <div className="between">
        <div>
          <h1>Sales pipeline</h1>
          <p>
            Track conversations and plan the next step. Dates use Dhaka time.
          </p>
        </div>
        <a href={"/pipeline/export?" + filters} className="button" download>
          <Download size={17} />
          Export CSV
        </a>
      </div>
      <div className="stages" aria-label="Filter by stage">
        {Object.entries(counts).map(([stage, count]) => (
          <Link
            key={stage}
            className={"card " + stage}
            aria-current={stage === query.stage ? "page" : undefined}
            href={
              "/pipeline?" +
              filterQuery({
                ...query,
                stage: stage === query.stage ? "" : stage,
              })
            }
          >
            <span>
              <i />
              {stage}
            </span>
            <strong>{count}</strong>
            <ArrowUpRight size={17} />
          </Link>
        ))}
      </div>
      <section className="card board">
        <div className="between">
          <h2>
            Opportunities <span className="count">{items.length}</span>
          </h2>
          <div className="due-summary">
            <b className={overdue ? "danger" : ""}>{overdue} overdue</b> ·{" "}
            {today} due today
          </div>
        </div>
        <form
          key={filters}
          className="evidence controls"
          method="get"
          action="/pipeline"
        >
          <label>
            Stage
            <select name="stage" defaultValue={query.stage}>
              <option value="">All stages</option>
              {Object.keys(counts).map((s) => (
                <option key={s} value={s}>
                  {s[0].toUpperCase() + s.slice(1)}
                </option>
              ))}
            </select>
          </label>
          <label>
            Owner
            <select name="owner" defaultValue={query.owner}>
              <option value="">All owners</option>
              {owners.map((owner) => (
                <option key={owner}>{owner}</option>
              ))}
            </select>
          </label>
          <label>
            Due date
            <select name="due" defaultValue={query.due}>
              <option value="">All dates</option>
              <option value="overdue">Overdue</option>
              <option value="today">Today</option>
              <option value="upcoming">Upcoming</option>
              <option value="paused">Paused</option>
            </select>
          </label>
          <button>
            <ListFilter size={16} />
            Apply filters
          </button>
          <Link className="back" href="/pipeline">
            Clear
          </Link>
        </form>
        <PipelineRows items={items} />
      </section>
      <small>
        Stage totals reflect the selected owner and due date. Paused tasks have
        no reminders.
      </small>
    </div>
  );
}
