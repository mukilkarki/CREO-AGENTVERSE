"use client";
import { useEffect, useState } from "react";
import { Activity, useLoad } from "@/lib/api";
import { ActivityList, State } from "@/components/ui";

export default function ActivityPage() {
  const [q, setQ] = useState("");
  const [agent, setAgent] = useState<string | null>(null);
  useEffect(() => setAgent(new URLSearchParams(window.location.search).get("agent") ?? ""), []);
  const { data, error, reload } = useLoad<Activity[]>(
    agent === null ? null : `/activity?limit=200&q=${encodeURIComponent(q)}${agent ? `&agent_id=${agent}` : ""}`);

  return (
    <>
      <h1 className="text-2xl font-semibold">Activity</h1>
      <input className="input" type="search" placeholder="Search activity" aria-label="Search activity"
        value={q} onChange={(e) => setQ(e.target.value)} />
      {agent && <a className="btn" href="/activity">Showing one agent. Show all</a>}
      <State error={error} loading={!data} retry={reload} />
      {data && <div className="card"><ActivityList items={data} /></div>}
    </>
  );
}
