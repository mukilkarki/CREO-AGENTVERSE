"use client";
import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { Agent, Provider, api, useLoad } from "@/lib/api";
import { State } from "@/components/ui";

const BLANK = {
  name: "", avatar: "🤖", description: "", role: "", system_prompt: "", personality: "",
  model_provider: "gemini", model_name: "", temperature: 0.7, status: "active",
  configuration: { max_tokens: 2048, history_limit: 20, timeout_seconds: 60 },
};

export default function AgentForm() {
  const { id } = useParams<{ id: string }>();
  const isNew = id === "new";
  const router = useRouter();
  const agent = useLoad<Agent>(isNew ? null : `/agents/${id}`);
  const providers = useLoad<Provider[]>("/providers");
  const [form, setForm] = useState<any>(isNew ? BLANK : null);
  const [models, setModels] = useState<string[]>([]);
  const [error, setError] = useState("");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { if (agent.data) setForm(agent.data); }, [agent.data]);
  if (!form) return <State error={agent.error} loading retry={agent.reload} />;

  const set = (key: string, value: unknown) => setForm((f: any) => ({ ...f, [key]: value }));
  const field = (key: string, label: string, props: any = {}) => (
    <label className="block"><span className="label">{label}</span>
      {props.rows
        ? <textarea className="input" value={form[key]} onChange={(e) => set(key, e.target.value)} {...props} />
        : <input className="input" value={form[key]} onChange={(e) => set(key, e.target.value)} {...props} />}
    </label>
  );
  const limit = (key: string, label: string, min: number, max: number) => (
    <label className="block"><span className="label">{label}</span>
      <input className="input" type="number" min={min} max={max} required value={form.configuration[key] ?? (key === "route_min_chars" ? 2000 : key === "retrieval_count" ? 3 : 0)}
        onChange={(e) => set("configuration", { ...form.configuration, [key]: Number(e.target.value) })} /></label>
  );
  const provider = providers.data?.find((p) => p.id === form.model_provider);

  async function loadModels() {
    setNote("Contacting provider…");
    await api<{ models: string[] }>(`/providers/${form.model_provider}/models`)
      .then((r) => { setModels(r.models); setNote(`Connected: ${r.models.length} models listed.`); })
      .catch((e) => setNote(e.message));
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    const { id: _i, slug: _s, updated_at: _u, ...body } = form;
    try {
      await api(isNew ? "/agents" : `/agents/${id}`, isNew ? "POST" : "PATCH", body);
      router.push("/agents");
    } catch (err: any) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <form onSubmit={save} className="space-y-4">
      <h1 className="text-2xl font-semibold">{isNew ? "New agent" : `Edit ${agent.data?.name ?? ""}`}</h1>
      <div className="card grid gap-3 sm:grid-cols-2">
        {field("name", "Name", { required: true, maxLength: 80 })}
        {field("avatar", "Avatar (emoji)", { maxLength: 8 })}
        {field("role", "Role", { maxLength: 120 })}
        {field("description", "Description", { maxLength: 500 })}
        <div className="sm:col-span-2">{field("system_prompt", "System instructions", { rows: 6 })}</div>
        <div className="sm:col-span-2">{field("personality", "Personality", { rows: 2 })}</div>
      </div>
      <div className="card grid gap-3 sm:grid-cols-2">
        <label className="block"><span className="label">Provider</span>
          <select className="input" value={form.model_provider}
            onChange={(e) => { setForm({ ...form, model_provider: e.target.value, model_name: "" }); setModels([]); setNote(""); }}>
            {providers.data?.map((p) => <option key={p.id} value={p.id}>{p.label}{p.configured ? "" : " (not configured)"}</option>)}
          </select></label>
        <div>
          {field("model_name", "Model", { list: "models", placeholder: provider?.default_model || "Enter a model name" })}
          <datalist id="models">{models.map((m) => <option key={m} value={m} />)}</datalist>
        </div>
        <div className="flex flex-wrap items-center gap-2 sm:col-span-2">
          <button type="button" className="btn" onClick={loadModels}>Check connection and list models</button>
          <span className="text-sm text-muted" role="status">{note}</span>
        </div>
        <label className="block"><span className="label">Temperature: {form.temperature}</span>
          <input className="w-full" type="range" min={0} max={2} step={0.1} value={form.temperature}
            onChange={(e) => set("temperature", Number(e.target.value))} /></label>
        {limit("max_tokens", "Max output tokens", 64, 32000)}
        {limit("history_limit", "Past messages sent to the model", 0, 100)}
        {limit("timeout_seconds", "Timeout (seconds)", 5, 120)}
      </div>
      <div className="card grid gap-3 sm:grid-cols-2">
        <h2 className="font-semibold sm:col-span-2">Knowledge and routing</h2>
        <label className="block sm:col-span-2"><span className="label">Reference documents (one per line)</span>
          <textarea className="input" rows={6} value={(form.configuration.knowledge ?? []).join("\n")}
            onChange={(e) => set("configuration", { ...form.configuration, knowledge: e.target.value.split("\n") })} />
          <span className="text-xs text-muted">Up to 50 documents, 12,000 characters each.</span>
        </label>
        {limit("retrieval_count", "Reference chunks per reply", 0, 10)}
        {limit("cache_seconds", "Cache lifetime in seconds (0 disables)", 0, 3600)}
        <p className="text-xs text-muted sm:col-span-2">Caching applies only when temperature is zero and lasts until the API process restarts.</p>
        <label className="block"><span className="label">Alternate provider for long messages</span>
          <select className="input" value={form.configuration.route_provider ?? ""}
            onChange={(e) => set("configuration", { ...form.configuration, route_provider: e.target.value || null })}>
            <option value="">Use default provider</option>
            {providers.data?.map((p) => <option key={p.id} value={p.id}>{p.label}</option>)}
          </select>
        </label>
        <label className="block"><span className="label">Alternate model (optional)</span>
          <input className="input" value={form.configuration.route_model ?? ""}
            onChange={(e) => set("configuration", { ...form.configuration, route_model: e.target.value })} />
        </label>
        {limit("route_min_chars", "Route messages at this length or longer", 1, 20000)}
      </div>
      <State error={error || providers.error} />
      <div className="flex gap-2">
        <button className="btn-primary" disabled={busy}>{busy ? "Saving…" : "Save agent"}</button>
        <button type="button" className="btn" onClick={() => router.push("/agents")}>Cancel</button>
      </div>
    </form>
  );
}
