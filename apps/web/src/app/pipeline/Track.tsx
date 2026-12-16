import { randomUUID } from "node:crypto";
import Link from "next/link";
import type { Account, Schema } from "@/lib/api";
import { Submit } from "../prospects/Submit";
import { createOpportunity } from "./actions";
import "./pipeline.css";

export function TaskFields({ item }: { item?: Schema["CrmOpportunity"] }) {
  return (
    <>
      <label>
        Owner
        <input
          name="owner"
          required
          maxLength={100}
          defaultValue={item?.owner}
        />
      </label>
      <label>
        Next action
        <input
          name="next_action"
          required
          maxLength={100}
          defaultValue={item?.next_action}
        />
      </label>
      <label>
        Due date
        <input name="due_on" type="date" required defaultValue={item?.due_on} />
      </label>
    </>
  );
}

export function Track({ account }: { account: Account }) {
  return account.opportunity_id ? (
    <Link
      className="back tracking"
      href={"/pipeline/" + account.opportunity_id}
    >
      Open opportunity →
    </Link>
  ) : (
    <details className="card crm tracking evidence">
      <summary>Track in pipeline</summary>
      <p>Create one research opportunity. This records no contact.</p>
      <form action={createOpportunity.bind(null, account.id, randomUUID())}>
        <div className="task-grid">
          <TaskFields />
        </div>
        <label className="passage">
          <input type="checkbox" name="confirmed" required />I confirm creation
          of this opportunity.
        </label>
        <Submit>Create opportunity</Submit>
      </form>
    </details>
  );
}
