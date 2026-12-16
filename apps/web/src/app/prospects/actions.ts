"use server";

import { redirect } from "next/navigation";
import {
  api,
  ApiError,
  type Account,
  type Target,
  type Schema,
} from "@/lib/api";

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

type DraftChange =
  | { action: "create"; evaluation: string }
  | { action: "revise"; draft: string }
  | { action: "approve"; draft: string; hash: string };

export async function changeDraft(
  id: string,
  version: number,
  key: string,
  change: DraftChange,
  data: FormData,
) {
  const uuid = /^[a-f0-9-]{36}$/;
  if (!uuid.test(id) || ("draft" in change && !uuid.test(change.draft)))
    redirect("/prospects");
  const path = "/prospects/" + id;
  const write = { method: "POST" as const, key, version };
  let saved: Schema["Draft"];
  try {
    if (change.action === "approve") {
      saved = await api<Schema["Draft"]>(
        "/v1/drafts/" + change.draft + "/approve",
        {
          ...write,
          body: {
            reviewed: data.get("reviewed") === "on",
            rendered_hash: change.hash,
          },
        },
      );
    } else {
      const tone = data.get("tone");
      if (tone !== "direct" && tone !== "consultative") throw new ApiError(422);
      if (change.action === "create") {
        const body: Schema["InitialRequest"] = {
          evaluation_id: change.evaluation,
          purpose: "initial",
          role: String(data.get("role") ?? ""),
          tone,
        };
        saved = await api<Schema["Draft"]>("/v1" + path + "/drafts", {
          ...write,
          body,
        });
      } else {
        saved = await api<Schema["Draft"]>(
          "/v1/drafts/" + change.draft + "/revisions",
          { ...write, body: { tone } },
        );
      }
    }
  } catch (error) {
    if (error instanceof ApiError && error.status === 503)
      redirect(path + "?error=outreach");
    return failure(error, path, "changed");
  }
  // A fragment-only navigation can retain the previous form in the App Router.
  redirect(
    path + "?revision=" + saved.revision + "-" + saved.status + "#outreach",
  );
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
