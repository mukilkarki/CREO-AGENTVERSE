"use client";
import { useState } from "react";
import { Provider, api, useLoad } from "@/lib/api";
import { State } from "@/components/ui";

export default function Models() {
  const { data, error, reload } = useLoad<Provider[]>("/providers");
  const [result, setResult] = useState<Record<string, string>>({});

  async function test(id: string) {
    setResult((r) => ({ ...r, [id]: "Testing…" }));
    const text = await api<{ models: string[] }>(`/providers/${id}/models`)
      .then((r) => `Reachable: ${r.models.length} models listed.`).catch((e) => e.message);
    setResult((r) => ({ ...r, [id]: text }));
  }

  return (
    <>
      <h1 className="text-2xl font-semibold">Model Engine</h1>
      <p className="text-sm text-muted">API keys are set as environment variables on the server and are never sent to this page.</p>
      <State error={error} loading={!data} retry={reload} />
      <div className="grid gap-3 sm:grid-cols-2">
        {data?.map((p) => (
          <div key={p.id} className="card space-y-2">
            <h2 className="font-semibold">{p.label}</h2>
            <p className={`text-sm ${p.configured ? "text-cyan" : "text-muted"}`}>{p.configured ? "Configured (not yet tested)" : "Unconfigured"}</p>
            {p.default_model && <p className="font-mono text-xs break-all text-muted">{p.default_model}</p>}
            {p.configured && <button className="btn" onClick={() => test(p.id)}>Test connection</button>}
            <p className="text-sm" role="status">{result[p.id]}</p>
          </div>
        ))}
      </div>
    </>
  );
}
