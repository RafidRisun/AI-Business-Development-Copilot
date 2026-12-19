"use server";

import { redirect } from "next/navigation";
import { api, ApiError, type Schema } from "@/lib/api";

const valid = (id: string) => /^[a-f0-9-]{36}$/.test(id);
const value = (form: FormData, name: string) =>
  String(form.get(name) ?? "").trim();
const tags = (form: FormData, name: string) =>
  value(form, name)
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);

async function write(
  path: string,
  back: string,
  key: string,
  version: number | undefined,
  body: Schema["Upload" | "Passage" | "Decision" | "Approval" | "Contract"],
) {
  try {
    await api("/v1" + path, { method: "POST", key, version, body });
  } catch (err) {
    const status = err instanceof ApiError ? err.status : 503;
    const code =
      status === 422
        ? "evidence"
        : status === 409 || status === 412
          ? "changed"
          : "unavailable";
    redirect(back + "?error=" + code);
  }
  redirect(back);
}

export async function upload(key: string, data: FormData) {
  const file = data.get("file");
  if (!(file instanceof File) || file.size > 1048576 || !file.size)
    redirect("/portfolio?error=evidence");
  let text: string;
  try {
    text = new TextDecoder("utf-8", { fatal: true }).decode(
      await file.arrayBuffer(),
    );
  } catch {
    redirect("/portfolio?error=evidence");
  }
  return write("/portfolio", "/portfolio", key, undefined, {
    title: value(data, "title"),
    publisher: value(data, "publisher"),
    reference: file.name,
    kind: value(data, "kind") as Schema["Upload"]["kind"],
    text,
  });
}

export async function revise(
  id: string,
  version: number,
  key: string,
  intent: "approve" | "revoke" | "reindex",
  data: FormData,
) {
  if (!valid(id)) redirect("/portfolio");
  const path = "/portfolio/" + id;
  if (intent === "reindex")
    return write(path + "/reindex", "/portfolio", key, version, {});
  const day = value(data, "expiry");
  const body: Schema["Approval" | "Revocation"] =
    intent === "approve"
      ? {
          action: "approve",
          spans: data.getAll("span").map(Number),
          use_cases: tags(data, "tags"),
          region: tags(data, "region"),
          domain: tags(data, "domain"),
          tech_stack: tags(data, "tech"),
          expires_at: day ? day + "T00:00:00+06:00" : null,
        }
      : { action: "revoke", reason: value(data, "reason") };
  return write(path + "/decision", "/portfolio", key, version, body);
}

export async function capture(
  id: string,
  version: number,
  key: string,
  data: FormData,
) {
  if (!valid(id)) redirect("/prospects");
  const path = "/prospects/" + id;
  return write(path + "/signals", path, key, version, {
    kind: value(data, "kind") as Schema["Passage"]["kind"],
    url: value(data, "url"),
    publisher: value(data, "publisher"),
    excerpt: value(data, "excerpt"),
    use_cases: tags(data, "tags"),
    published_on: value(data, "published") || null,
    conflict_group: value(data, "conflict") || null,
    industry: value(data, "industry") || null,
    region: value(data, "region") || null,
    buyer_role: value(data, "buyer") || null,
    function: value(data, "function") || null,
  });
}

export async function decide(
  id: string,
  signal: string,
  version: number,
  key: string,
  data: FormData,
) {
  if (!valid(id) || !valid(signal)) redirect("/prospects");
  return write(
    "/signals/" + signal + "/decision",
    "/prospects/" + id,
    key,
    version,
    {
      action: value(data, "action") as Schema["Decision"]["action"],
      reason: value(data, "reason"),
    },
  );
}
