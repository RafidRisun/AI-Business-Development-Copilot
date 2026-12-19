"use client";
import { useState } from "react";
import type { Schema } from "@/lib/api";
import { Submit } from "../../prospects/Submit";

export const outcomes = {
  note: "General note",
  contact: "External contact made",
  reply: "Reply",
  agreed: "Agreed to a discussion",
  meeting_confirmed: "Meeting confirmed",
  receipt: "Delivery receipt",
  objection: "Objection",
  follow_up_requested: "Follow-up requested",
  deferred: "Deferred",
  opt_out: "Opt-out",
  conflict: "Conflicting information",
};

export default function InteractionForm({
  action,
  initial,
  follow,
  entries,
}: {
  action: (data: FormData) => Promise<void>;
  initial: string | null;
  follow?: string;
  entries: { id: string; label: string }[];
}) {
  const [outcome, setOutcome] =
    useState<Schema["LogInteraction"]["outcome"]>("note");
  const [correct, setCorrect] = useState("");
  const [time, setTime] = useState("");
  const contact = outcome === "contact";
  return (
    <form action={action}>
      <div className="task-grid">
        <label>
          Outcome
          <select
            name="outcome"
            value={outcome}
            onChange={(e) => setOutcome(e.target.value as typeof outcome)}
          >
            {Object.entries(outcomes).map(([value, text]) => (
              <option key={value} value={value}>
                {text}
              </option>
            ))}
          </select>
        </label>
        <label>
          Direction
          <select
            name="direction"
            key={outcome}
            defaultValue={contact ? "outbound" : "inbound"}
          >
            <option value="inbound">Inbound</option>
            <option value="outbound">Outbound</option>
          </select>
        </label>
        <label>
          Channel
          <select name="channel">
            <option value="email">Email</option>
            <option value="phone">Phone</option>
            <option value="meeting">Meeting</option>
          </select>
        </label>
      </div>
      <div className="task-grid two">
        <div>
          <label>
            Event time · Dhaka
            <input
              name="occurred_at"
              type="datetime-local"
              step="0.001"
              required
              value={time}
              onChange={(e) => setTime(e.target.value)}
            />
          </label>
          <button
            type="button"
            className="text-action"
            onClick={() =>
              setTime(
                new Date(Date.now() + 21600000).toISOString().slice(0, 23),
              )
            }
          >
            Use current time
          </button>
        </div>
        <label>
          Related draft
          <select
            key={contact ? "contact" : "other"}
            name="draft_id"
            defaultValue={contact ? (initial ?? "") : ""}
            required={contact}
          >
            <option value="">{contact ? "Approval required" : "None"}</option>
            {initial && (
              <option value={initial}>Approved initial outreach</option>
            )}
            {follow && <option value={follow}>Approved follow-up</option>}
          </select>
        </label>
      </div>
      {contact && !initial && (
        <p role="alert">Review and approve initial outreach first.</p>
      )}
      {outcome === "deferred" && (
        <label>
          Resume on
          <input type="date" name="resume_on" required />
        </label>
      )}
      {entries.length > 0 && (
        <label>
          Correct an earlier record
          <select
            name="corrects_id"
            value={correct}
            onChange={(e) => setCorrect(e.target.value)}
          >
            <option value="">New interaction</option>
            {entries.map((e) => (
              <option key={e.id} value={e.id}>
                {e.label}
              </option>
            ))}
          </select>
        </label>
      )}
      {correct && (
        <label>
          Correction reason
          <input name="correction_reason" required maxLength={100} />
        </label>
      )}
      <label>
        Verified note
        <textarea
          name="note"
          rows={3}
          required
          maxLength={600}
          placeholder="Record what happened. Omit private contact details."
        />
      </label>
      <label className="passage">
        <input required type="checkbox" name="verified" />I verified this
        interaction, its time and any correction against the original record.
      </label>
      <Submit>Save interaction</Submit>
    </form>
  );
}
