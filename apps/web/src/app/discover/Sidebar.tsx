import Link from "next/link";
import { AlertCircle, ArrowUpRight, CheckCircle2, Library, Radio, Target } from "lucide-react";
import type { Schema } from "@/lib/api";

const time = new Intl.DateTimeFormat("en-GB", {
  timeZone: "Asia/Dhaka",
  hour: "2-digit",
  minute: "2-digit",
});

export default function Sidebar({ data }: {data: Schema["Discovery"]}) {
  const { target, portfolio_count: count, sources } = data;
  const fields = [
    ["Service", target.service],
    ["Industry", target.industries.join(", ")],
    ["Region", target.regions.join(", ")],
    ["Buyer role", target.buyer_role],
    ["Use cases", target.use_cases.join(", ").replaceAll("_", " ")],
    ["Required sectors", target.required_domains.join(", ")],
    ["Required tools", target.required_technologies.join(", ")],
  ];
  return (
    <aside className="discoverAside">
      <section className="card">
        <h2><Target />Your search profile</h2>
        <dl>
          {fields.map(([label, value]) => value && (
            <div key={label}><dt>{label}</dt><dd>{value}</dd></div>
          ))}
        </dl>
        <Link href="/prospects#target">Edit target profile <ArrowUpRight /></Link>
        <div className="portfolioLink">
          <Link href="/portfolio"><Library />Portfolio <ArrowUpRight /></Link>
          <p>{count ? count + " approved passage" + (count === 1 ? "" : "s") + " included."
            : "Add approved service descriptions to improve matching."}</p>
          {data.tag_mismatch && <p className="mismatch">
            Your portfolio and target use different labels. Discover can still find work. Use the same label in both places for a prospect review.
          </p>}
        </div>
      </section>
      {sources.length > 0 && (
        <section className="card">
          <h2><Radio />Public sources</h2>
          <p>Last checked in Dhaka time</p>
          {sources.map(source => (
            <div className="feedStatus" key={source.name}>
              {source.unavailable ? <AlertCircle className="warning" /> : <CheckCircle2 />}
              {source.name}
              <span>{source.unavailable ? "Unavailable" : time.format(new Date(source.checked))}</span>
            </div>
          ))}
          <details>
            <summary>How matching works</summary>
            <p>Discover searches public feeds with broad keywords and a country code when available. Your portfolio text stays local.</p>
            <p>Shared words in your profile, approved services and listings determine the order. Open the original source to verify the details.</p>
            <p>Up to 30 suggestions per category. The page checks listings every 15 minutes while visible and the company directory hourly.</p>
            <p>UK notices contain public sector information licensed under the Open Government Licence v3.0.</p>
          </details>
        </section>
      )}
    </aside>
  );
}
