import { randomUUID } from "node:crypto";
import Link from "next/link";
import {
  ArrowUpRight,
  Building2,
  Globe,
  Plus,
  ShieldCheck,
} from "lucide-react";
import { api, type Account, type Target } from "@/lib/api";
import { localDate, reviewState } from "@/lib/presentation";
import { addProspect } from "./actions";
import { type Query, Notice, Unavailable } from "./shared";
import { Submit } from "./Submit";
import TargetPanel from "./TargetPanel";

function EmptyList() {
  return (
    <div className="empty">
      <svg width="148" height="98" viewBox="0 0 148 98" fill="none" aria-hidden>
        <ellipse cx="74" cy="84" rx="60" ry="5" fill="#edf3f3" />
        <g stroke="#8dbbb9" strokeWidth="1.6" strokeLinejoin="round">
          <rect
            x="27"
            y="18"
            width="73"
            height="55"
            rx="6"
            transform="rotate(-12 63 45)"
            fill="#d9eeeb"
          />
          <rect x="38" y="25" width="75" height="55" rx="6" fill="white" />
          <path d="M39 37h73M48 31h1m4 0h1m4 0h1" strokeLinecap="round" />
          <path
            d="M51 69V47h17v22m0-15h12v15M47 69h37"
            stroke="#168276"
            fill="#d9eeeb"
          />
          <path d="M56 53h7m-7 5h7m-7 5h7" stroke="#168276" />
          <circle
            cx="102"
            cy="61"
            r="15"
            fill="#effaf8"
            stroke="#14796f"
            strokeWidth="3"
          />
          <path
            d="m113 72 12 12"
            stroke="#14796f"
            strokeWidth="6"
            strokeLinecap="round"
          />
          <path d="M95 61q0-6 6-7M15 46h8m-4-4v8m101-33h10m-5-5v10" />
        </g>
      </svg>
      <h3>No prospects yet</h3>
      <p>Add a company website above to start your first review.</p>
    </div>
  );
}

export default async function Prospects({
  searchParams,
}: {
  searchParams: Query;
}) {
  const data = await Promise.all([
    api<Account[]>("/v1/prospects"),
    api<Target>("/v1/target"),
  ]).catch(() => null);
  if (!data) return <Unavailable />;
  const [accounts, target] = data;
  return (
    <>
      <h1>Prospects</h1>
      <p className="intro">
        Build your research list and review each company’s fit.
      </p>
      <Notice {...await searchParams} />
      <div className="columns">
        <div className="stack">
          <section className="card intake">
            <form action={addProspect.bind(null, randomUUID())}>
              <label htmlFor="website">Company website</label>
              <div className="entry">
                <div className="website">
                  <Globe size={18} />
                  <input
                    id="website"
                    name="website"
                    required
                    placeholder="example.com"
                    autoComplete="off"
                    autoCapitalize="off"
                    maxLength={2048}
                  />
                </div>
                <Submit>
                  <Plus size={18} />
                  Add prospect
                </Submit>
              </div>
            </form>
            <small>
              <ShieldCheck size={15} />
              Only the domain is saved. Websites aren’t crawled.
            </small>
          </section>
          <section className="card list">
            <h2>
              Research list <span className="count">{accounts.length}</span>
            </h2>
            {accounts.length === 0 ? (
              <EmptyList />
            ) : (
              accounts.map((account) => (
                <Link
                  key={account.id}
                  className="account"
                  href={"/prospects/" + account.id}
                >
                  <span className="tile">
                    <Building2 size={19} />
                  </span>
                  <div>
                    <strong>{account.host}</strong>
                    <small>Added {localDate(account.created_at)}</small>
                  </div>
                  <span className="pill">{reviewState(account)}</span>
                  <ArrowUpRight size={17} />
                </Link>
              ))
            )}
          </section>
        </div>
        <TargetPanel
          key={target.id}
          target={target}
          requestKey={randomUUID()}
        />
      </div>
    </>
  );
}
