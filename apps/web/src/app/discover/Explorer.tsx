"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle, BriefcaseBusiness, Building2, FileText, RefreshCw,
  Search, SearchX, Telescope,
} from "lucide-react";
import type { Schema } from "@/lib/api";
import Result from "./Result";
import Sidebar from "./Sidebar";

type Kind = Schema["DiscoveryItem"]["kind"];
const modes = {
  job: { label: "Remote jobs", icon: BriefcaseBusiness,
    note: "Check where you can work from before applying. Remote roles may have country restrictions." },
  project: { label: "Freelance projects", icon: FileText,
    note: "Fixed-price and hourly projects, plus contract roles. Projects with no location listed are included." },
  client: { label: "Potential clients", icon: Building2,
    note: "Research these companies before contacting them. Directory matches show similar interests. Tender notices describe work a buyer wants." },
};

export default function Explorer({ initial }: { initial: Kind }) {
  const [mode, setMode] = useState<Kind>(initial);
  const [data, setData] = useState<Schema["Discovery"] | null>(null);
  const [search, setSearch] = useState("");
  const [everywhere, setEverywhere] = useState(false);
  const [refresh, setRefresh] = useState(0);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    let running = false;
    async function update() {
      if (running) return;
      running = true;
      try {
        const response = await fetch("/discover/feed?everywhere=" + everywhere, {
          cache: "no-store", signal,
        });
        if (!response.ok) throw new Error("Unavailable");
        const current = await response.json();
        if (!signal.aborted) {
          setData(current);
          setError(false);
        }
      } catch {
        if (!signal.aborted) {
          setData(null);
          setError(true);
        }
      } finally {
        running = false;
        if (!signal.aborted) setBusy(false);
      }
    }
    void update();
    const timer = setInterval(() => {
      if (document.visibilityState === "visible") void update();
    }, 15 * 60 * 1000);
    const resume = () => {
      if (document.visibilityState === "visible") void update();
    };
    document.addEventListener("visibilitychange", resume);
    return () => {
      controller.abort();
      clearInterval(timer);
      document.removeEventListener("visibilitychange", resume);
    };
  }, [everywhere, refresh]);

  const failed = data?.sources.filter(s => s.unavailable) ?? [];
  const offline = failed.length > 0 && failed.length === data?.sources.length;
  const needsProfile = data?.sources.length === 0;
  const items = data?.items ?? [];
  const query = search.trim().toLowerCase();
  const results = items.filter(item => item.kind === mode && [
    item.title, item.detail, item.location, item.organization, item.host,
    item.source, ...item.profile_terms, ...item.portfolio_terms,
  ].join(" ").toLowerCase().includes(query));

  return (
    <div className="discover">
      <div className="discoverTitle">
        <div>
          <h1>Discover</h1>
          <p>Find work and companies that match your target and portfolio.</p>
        </div>
        <button disabled={busy} onClick={() => {
          setBusy(true);
          setRefresh(n => n + 1);
        }}>
          <RefreshCw size={16} className={busy ? "spinning" : ""} />
          {busy ? "Searching…" : "Refresh"}
        </button>
      </div>
      {error && !busy && (
        <div className="card empty" role="alert">
          <AlertTriangle /><h2>Couldn’t load your search</h2>
          <p>Check the local services, then refresh to try again.</p>
        </div>
      )}
      {!data && busy && (
        <div className="card empty" role="status">
          <Telescope size={32} /><h2>Looking for matches</h2>
          <p>Checking public listings against your saved preferences…</p>
        </div>
      )}
      {data && (
        <div className="discoverColumns">
          <section aria-label="Discovery results" aria-busy={busy}>
            <div className="modeTabs" role="group" aria-label="Opportunity type">
              {(Object.keys(modes) as Kind[]).map(key => {
                const { label, icon: Icon } = modes[key];
                return (
                  <button key={key} aria-pressed={mode === key} onClick={() => {
                    setSearch("");
                    setMode(key);
                    window.history.replaceState(null, "", "/discover?mode=" + key);
                  }}>
                    <Icon size={17} />{label}
                    <span>{items.filter(item => item.kind === key).length}</span>
                  </button>
                );
              })}
            </div>
            {needsProfile ? (
              <div className="card empty">
                <Telescope size={32} />
                <h2>What work are you looking for?</h2>
                <p>Set your service or industry to start. You can add portfolio material later.</p>
                <Link className="button" href="/prospects#target">Set target profile</Link>
              </div>
            ) : (
              <>
                <div className="discoverFilters">
                  <div>
                    <Search size={17} />
                    <input type="search" aria-label="Filter results" placeholder="Filter results by keyword"
                      value={search} onChange={e => setSearch(e.target.value)} />
                  </div>
                  <select aria-label="Region filter" value={everywhere ? "all" : "target"}
                    disabled={busy || !data.target.regions.length}
                    onChange={e => {
                      setBusy(true);
                      setSearch("");
                      setEverywhere(e.target.value === "all");
                    }}>
                    <option value="target">{data.target.regions.length ?
                      "Target region · " + data.target.regions.join(", ") : "All regions"}</option>
                    <option value="all">All regions</option>
                  </select>
                </div>
                {failed.length > 0 && (
                  <div className="notice" role="alert">
                    <AlertTriangle size={18} />
                    {offline ? "All sources are unavailable. Try again in a minute." :
                      "Unavailable right now: " + failed.map(f => f.name).join(", ") + ". Other results are still shown."}
                  </div>
                )}
                {!offline && (
                  <>
                    <p className="modeNote">{modes[mode].note}</p>
                    <div className="resultList">
                      {busy ? <div role="status" className="card empty">Updating your matches…</div> :
                        results.length > 0 ?
                          results.map(row => <Result key={row.url} row={row} />) :
                          <div className="card empty" role="status">
                            <SearchX /><h2>No matches here</h2>
                            <p>{query ? "Try a shorter keyword or clear the filter." :
                              "Try all regions, update your target, or check back for new listings."}</p>
                            {query && <button onClick={() => setSearch("")}>Clear filter</button>}
                          </div>}
                    </div>
                  </>
                )}
              </>
            )}
          </section>
          <Sidebar data={data} />
        </div>
      )}
    </div>
  );
}
