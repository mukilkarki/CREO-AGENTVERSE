"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, Agent, useLoad } from "@/lib/api";
import { ActivityList, State } from "@/components/ui";

export default function Dashboard() {
  const router = useRouter();
  const stats = useLoad<any>("/dashboard");
  const agents = useLoad<Agent[]>("/agents");
  const activity = useLoad<Activity[]>("/activity?limit=8");
  const [command, setCommand] = useState("");
  const atlas = agents.data?.find((a) => a.slug === "atlas");
  const s = stats.data;

  function send(e: React.FormEvent) {
    e.preventDefault();
    if (!atlas || !command.trim()) return;
    sessionStorage.setItem("draft", command);
    router.push(`/agents/${atlas.id}/chat`);
  }

  return (
    <>
      <h1 className="text-2xl font-semibold">Command Center</h1>
      <form onSubmit={send} className="card space-y-2">
        <label className="label" htmlFor="cmd">Ask ATLAS to plan something. Delegation to other agents is not built yet.</label>
        <div className="flex flex-col gap-2 sm:flex-row">
          <input id="cmd" className="input" value={command} onChange={(e) => setCommand(e.target.value)}
            placeholder="Plan a comparison of five AI agent frameworks" />
          <button className="btn-primary shrink-0 whitespace-nowrap" disabled={!atlas || !command.trim()}>Open in chat</button>
        </div>
        {agents.data && !atlas && <p className="text-sm text-muted">The ATLAS template was deleted.</p>}
      </form>
      <State error={stats.error} loading={!s} retry={stats.reload} />
      {s && (
        <>
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-3">
            {[["Total agents", s.total_agents], ["Active agents", s.active_agents], ["Conversations", s.conversations],
              ["Replies", s.replies], ["Failed runs", s.failures],
              ["Tokens reported", s.prompt_tokens + s.completion_tokens]].map(([label, value]) => (
              <div key={label} className="card">
                <p className="text-sm text-muted">{label}</p>
                <p className="font-display text-3xl font-semibold">{Number(value).toLocaleString()}</p>
              </div>
            ))}
          </div>
          <div className="card text-sm">
            <h2 className="mb-1 font-semibold">System</h2>
            {s.configured_providers.length
              ? <p>API and database up. Model keys set for: {s.configured_providers.join(", ")}.</p>
              : <p className="text-amber-300">API and database up, but no model provider is configured, so agents cannot reply. See Models.</p>}
          </div>
        </>
      )}
      <div className="card">
        <h2 className="mb-1 font-semibold">Recent activity</h2>
        <State error={activity.error} loading={!activity.data} retry={activity.reload} />
        {activity.data && <ActivityList items={activity.data} />}
      </div>
    </>
  );
}
