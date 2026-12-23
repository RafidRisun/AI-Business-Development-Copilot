import "server-only";
import { headers } from "next/headers";
import { localHost, sameOrigin } from "./presentation";
import type { components } from "./schema";

export type Schema = components["schemas"];
export type Account = Schema["Account"];
export type Target = Schema["Target"];
export type Profile = Schema["Profile"];

export class ApiError extends Error {
  constructor(public status: number) {
    super("Request failed");
  }
}

export async function api<T>(
  path: string,
  write?: {
    method: "PUT" | "POST" | "PATCH";
    key: string;
    version?: number;
    body:
      | Profile
      | Schema[
          | "Website"
          | "Contract"
          | "Upload"
          | "Approval"
          | "Revocation"
          | "Passage"
          | "InitialRequest"
          | "FollowRequest"
          | "CreateOpportunity"
          | "EditTask"
          | "Transition"
          | "LogInteraction"
          | "RevisionRequest"
          | "ConfirmDraft"
          | "Decision"];
  },
): Promise<T> {
  const incoming = await headers();
  const host = incoming.get("host");
  const token = process.env.OPERATOR_TOKEN;
  if (
    !localHost(host) ||
    (write && !sameOrigin(host, incoming.get("origin")))
  ) {
    throw new ApiError(403);
  }
  if (
    !["local", "test"].includes(process.env.APP_ENV ?? "") ||
    process.env.API_INTERNAL_URL !== "http://api:8000" ||
    !token ||
    token.length < 32
  ) {
    throw new ApiError(503);
  }
  const auth = new Headers({ Authorization: "Bearer " + token });
  if (write) {
    auth.set("Idempotency-Key", write.key);
    auth.set("Content-Type", "application/json");
    if (write.version !== undefined)
      auth.set("If-Match", String(write.version));
  }
  const response = await fetch(process.env.API_INTERNAL_URL + path, {
    method: write?.method ?? "GET",
    headers: auth,
    cache: "no-store",
    redirect: "error",
    body: write ? JSON.stringify(write.body) : undefined,
    signal: AbortSignal.timeout(
      write ? 45000 : path.startsWith("/v1/discover?") ? 20000 : 10000,
    ),
  });
  if (!response.ok) throw new ApiError(response.status);
  if (path.startsWith("/v1/pipeline.csv?"))
    return (await response.arrayBuffer()) as T;
  return response.json();
}
