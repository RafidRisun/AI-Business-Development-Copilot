import Link from "next/link";
import {
  ArrowUpRight, BriefcaseBusiness, Building2, CalendarDays, FileText,
  Globe2, Library, MapPin, Plus, Target, Wallet,
} from "lucide-react";
import type { Schema } from "@/lib/api";
import { localDate } from "@/lib/presentation";
import { addProspect } from "../prospects/actions";
import { Submit } from "../prospects/Submit";

type Item = Schema["DiscoveryItem"];

function readable(words: string[]) {
  return words.map(word => {
    if (["qa", "ui", "ux", "ai", "sql", "aws"].includes(word)) return word.toUpperCase();
    return word === "ecommerce" ? "e-commerce" : word;
  }).join(", ");
}

function ClientAction({ row }: { row: Item }) {
  if (row.prospect_id)
    return <Link href={"/prospects/" + row.prospect_id}>Open prospect <ArrowUpRight /></Link>;
  return (
    <form action={async (data) => addProspect(crypto.randomUUID(), data)}>
      <input type="hidden" name="website" value={row.host} />
      <Submit><Plus /> Add to Prospects</Submit>
    </form>
  );
}

export default function Result({ row }: { row: Item }) {
  const isClient = row.kind === "client";
  const isTender = row.source === "Find a Tender";
  const Icon = isClient ? Building2 : row.kind === "job" ? BriefcaseBusiness : FileText;
  const action = isTender ? "View notice" : isClient ? "Company profile" :
    row.kind === "job" ? "View job" : "View project";
  return (
    <article className={"opportunity " + row.kind}>
      <div className="opHeading">
        <span className="opIcon"><Icon size={21} /></span>
        <div>
          <h3>{row.title}</h3>
          <div className="opByline">
            {isClient ? <span>{row.host}</span> : row.organization && <span>{row.organization}</span>}
            <span>{row.source}</span>
            {row.published && <time dateTime={row.published}>{localDate(row.published)}</time>}
          </div>
        </div>
      </div>
      {isClient && <p>{row.detail}</p>}
      <div className="opMeta">
        <span><MapPin />{row.location}</span>
        {isClient ?
          <span><Globe2 />{isTender ? "Contract notice" : "Company directory"}</span> :
          <span><Icon />{row.detail}</span>}
        {row.pay && <span><Wallet />{row.pay}</span>}
        {isTender && row.deadline && <span><CalendarDays />Deadline {localDate(row.deadline)}</span>}
      </div>
      <div className="opReasons">
        {row.profile_terms.length > 0 && (
          <span><Target />Target · {readable(row.profile_terms)}</span>
        )}
        {row.chunk_id && (
          <Link href={"/portfolio#" + row.chunk_id}>
            <Library />Portfolio · {readable(row.portfolio_terms)}
          </Link>
        )}
      </div>
      <div className="opActions">
        <a href={row.url} target="_blank" rel="noopener noreferrer">
          {action} <ArrowUpRight />
        </a>
        {isClient && <ClientAction row={row} />}
      </div>
    </article>
  );
}
