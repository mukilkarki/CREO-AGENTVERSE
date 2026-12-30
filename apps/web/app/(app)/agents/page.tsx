"use client";
import { useState } from "react";
import Link from "next/link";
import { Agent, api, useLoad } from "@/lib/api";
import { State } from "@/components/ui";

export default function Agents() {
  const { data, error, reload } = useLoad<Agent[]>("/agents");
  const [archived, setArchived] = useState(false);
  const [actionError, setActionError] = useState("");
  const list = data?.filter((a) => (a.status === "archived") === archived) ?? [];

  async function act(path: string, method: string, body?: unknown) {
    setActionError("");
    await api(path, method, body).then(reload).catch((e) => setActionError(e.message));
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">Agent Studio</h1>
        <div className="flex gap-2">
          <button className="btn" onClick={() => setArchived(!archived)}>{archived ? "Show current" : "Show archived"}</button>
          <Link href="/agents/new" className="btn-primary">New agent</Link>
        </div>
      </div>
      <State error={error || actionError} loading={!data} retry={reload} />
      {data && !list.length && <p className="card text-muted">{archived ? "No archived agents." : "No agents yet. Create one."}</p>}
      <div className="grid gap-3 sm:grid-cols-2">
        {list.map((a) => (
          <article key={a.id} className="card flex flex-col gap-3">
            <div className="flex gap-3">
              <span className="text-3xl" aria-hidden>{a.avatar}</span>
              <div className="min-w-0">
                <h2 className="font-semibold break-words">{a.name}</h2>
                <p className="text-sm text-cyan">{a.role}</p>
                <p className="text-sm text-muted">{a.description}</p>
                <p className="text-xs text-muted">{a.status} · {a.model_provider}</p>
              </div>
            </div>
            <div className="mt-auto flex flex-wrap gap-2">
              {a.status === "active" && <Link className="btn-primary" href={`/agents/${a.id}/chat`}>Chat</Link>}
              <Link className="btn" href={`/agents/${a.id}`}>Edit</Link>
              <button className="btn" onClick={() => act(`/agents/${a.id}`, "PATCH", { status: a.status === "active" ? "paused" : "active" })}>
                {a.status === "active" ? "Pause" : "Activate"}</button>
              <button className="btn" onClick={() => act(`/agents/${a.id}/duplicate`, "POST")}>Duplicate</button>
              {a.status !== "archived" && <button className="btn" onClick={() => act(`/agents/${a.id}`, "PATCH", { status: "archived" })}>Archive</button>}
              <Link className="btn" href={`/activity?agent=${a.id}`}>Logs</Link>
              <button className="btn text-red-300" onClick={() =>
                confirm(`Delete ${a.name} and all its conversations?`) && act(`/agents/${a.id}`, "DELETE")}>Delete</button>
            </div>
          </article>
        ))}
      </div>
    </>
  );
}
