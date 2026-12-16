"use server";
import { api, ApiError, type Schema } from "@/lib/api";
import { redirect } from "next/navigation";

function field(data: FormData, name: string) {
  return String(data.get(name) ?? "").trim();
}
function task(data: FormData) {
  return {
    owner: field(data, "owner"),
    next_action: field(data, "next_action"),
    due_on: field(data, "due_on"),
  };
}
const uuid = /^[a-f0-9-]{36}$/;

export async function createOpportunity(
  id: string,
  key: string,
  data: FormData,
) {
  if (!uuid.test(id)) redirect("/prospects");
  let saved: Schema["CrmOpportunity"];
  try {
    saved = await api<Schema["CrmOpportunity"]>("/v1/opportunities", {
      method: "POST",
      key,
      body: {
        ...task(data),
        prospect_id: id,
        confirmed: data.has("confirmed"),
      },
    });
  } catch (error) {
    redirect(
      "/prospects/" +
        id +
        "?error=" +
        (error instanceof ApiError && error.status === 409 ? "changed" : "crm"),
    );
  }
  redirect("/pipeline/" + saved.id);
}

type Command =
  | { kind: "task" | "log" | "transition" }
  | { kind: "compose"; prospect: string; role: string; evaluation: string }
  | { kind: "approve"; draft: string; hash: string }
  | { kind: "revise"; draft: string; tone: "consultative" | "direct" };

export async function update(
  id: string,
  version: number,
  key: string,
  cmd: Command,
  data: FormData,
) {
  if (!uuid.test(id)) redirect("/pipeline");
  const url = "/pipeline/" + id;
  const endpoint = "/v1/opportunities/" + id;
  const write = { method: "POST" as const, key, version };
  try {
    switch (cmd.kind) {
      case "task":
        await api(endpoint, { ...write, method: "PATCH", body: task(data) });
        break;
      case "log": {
        type Log = Schema["LogInteraction"];
        const time = field(data, "occurred_at");
        if (!time) throw new ApiError(422);
        const body: Log = {
          channel: field(data, "channel") as Log["channel"],
          direction: field(data, "direction") as Log["direction"],
          outcome: field(data, "outcome") as Log["outcome"],
          occurred_at: time + "+06:00",
          note: field(data, "note"),
          verified: data.has("verified"),
          draft_id: field(data, "draft_id") || null,
          corrects_id: field(data, "corrects_id") || null,
          correction_reason: field(data, "correction_reason") || null,
          resume_on: field(data, "resume_on") || null,
        };
        await api(endpoint + "/interactions", { ...write, body });
        break;
      }
      case "transition": {
        const body: Schema["Transition"] = {
          stage: field(data, "stage") as Schema["Transition"]["stage"],
          reason: field(data, "reason"),
          confirmed: data.has("confirmed"),
          next_action: field(data, "next_action") || null,
          due_on: field(data, "due_on") || null,
        };
        await api(endpoint + "/transitions", { ...write, body });
        break;
      }
      case "compose": {
        if (!uuid.test(cmd.prospect)) throw new ApiError(422);
        const draft = await api<Schema["Draft"]>(
          "/v1/prospects/" + cmd.prospect + "/drafts",
          {
            ...write,
            body: {
              purpose: "follow_up",
              role: cmd.role,
              evaluation_id: cmd.evaluation,
              opportunity_id: id,
              tone:
                field(data, "tone") === "direct" ? "direct" : "consultative",
            },
          },
        );
        if (draft.status === "blocked") throw new ApiError(409);
        break;
      }
      case "approve":
      case "revise":
        if (!uuid.test(cmd.draft)) throw new ApiError(422);
        if (cmd.kind === "approve")
          await api("/v1/drafts/" + cmd.draft + "/approve", {
            ...write,
            body: { reviewed: data.has("reviewed"), rendered_hash: cmd.hash },
          });
        else
          await api("/v1/drafts/" + cmd.draft + "/revisions", {
            ...write,
            body: { tone: cmd.tone },
          });
    }
  } catch (error) {
    redirect(
      url + "?error=" + (error instanceof ApiError ? error.status : 503),
    );
  }
  redirect(url + "?saved=" + cmd.kind);
}
