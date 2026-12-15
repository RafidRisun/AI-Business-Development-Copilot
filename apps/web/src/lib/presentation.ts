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
  review: { total: number } | null;
}) {
  if (account.stale) return "Needs review";
  return account.review ? account.review.total + "/4" : "Not reviewed";
}

export function localHost(host: string | null) {
  return host === "127.0.0.1:3000" || host === "localhost:3000";
}

export function sameOrigin(host: string | null, origin: string | null) {
  return localHost(host) && origin === "http://" + host;
}
