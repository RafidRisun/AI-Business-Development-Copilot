"use server";

import { redirect } from "next/navigation";
import { api, ApiError, type Account, type Target } from "@/lib/api";

function failure(error: unknown, path: string, invalid: string) {
  const status = error instanceof ApiError ? error.status : 503;
  const message =
    status === 422
      ? invalid
      : status === 412 || status === 409
        ? "changed"
        : "unavailable";
  redirect(path + "?error=" + message);
}

export async function addProspect(key: string, data: FormData) {
  let account: Account;
  try {
    account = await api<Account>("/v1/prospects", {
      method: "POST",
      key,
      body: { website: String(data.get("website") ?? "") },
    });
  } catch (error) {
    return failure(error, "/prospects", "website");
  }
  redirect("/prospects/" + account.id);
}

export async function runReview(id: string, version: number, key: string) {
  if (!/^[a-f0-9-]{36}$/.test(id)) redirect("/prospects");
  const path = "/prospects/" + id;
  try {
    await api("/v1" + path + "/reviews", {
      method: "POST",
      key,
      version,
      body: {},
    });
  } catch (error) {
    if (error instanceof ApiError && error.status === 503)
      redirect(path + "?error=search");
    return failure(error, path, "changed");
  }
  redirect(path);
}

export async function saveTarget(version: number, key: string, data: FormData) {
  const value = (field: string) => String(data.get(field) ?? "").trim();
  const tags = (field: string) =>
    value(field)
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);
  try {
    await api<Target>("/v1/target", {
      method: "PUT",
      key,
      version,
      body: {
        regions: tags("regions"),
        industries: tags("industries"),
        service: value("service") || null,
        buyer_role: value("buyer_role") || null,
        use_cases: tags("use_cases"),
        required_domains: tags("required_domains"),
        required_technologies: tags("required_technologies"),
      },
    });
  } catch (error) {
    return failure(error, "/prospects", "target");
  }
  redirect("/prospects?saved=1");
}
