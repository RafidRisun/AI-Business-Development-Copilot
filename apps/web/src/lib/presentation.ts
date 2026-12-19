export function localDate(value: string) {
  return new Intl.DateTimeFormat("en-GB", {
    timeZone: "Asia/Dhaka",
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date(value));
}

export function reviewState(account: {
  stale: boolean;
  review: { total: number } | { matches: unknown[] } | null;
}) {
  if (account.stale) return "Needs review";
  if (!account.review) return "Not reviewed";
  if ("total" in account.review) return account.review.total + "/4";
  return account.review.matches.length ? "Evidence found" : "Proof gap";
}

export function localHost(host: string | null) {
  return host === "127.0.0.1:3000" || host === "localhost:3000";
}

export function sameOrigin(host: string | null, origin: string | null) {
  return localHost(host) && origin === "http://" + host;
}

export function advice(action: "park" | "research" | "review", stale: boolean) {
  if (stale) return "Review again";
  return { park: "Park", research: "Research further", review: "Human review" }[
    action
  ];
}

export function gapLabel(count: number) {
  return count + (count === 1 ? " gap" : " gaps");
}
