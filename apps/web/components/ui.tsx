export function State({ error, loading, retry }: { error?: string; loading?: boolean; retry?: () => void }) {
  if (error)
    return (
      <div className="error flex flex-wrap items-center justify-between gap-2" role="alert">
        <span>{error}</span>
        {retry && <button className="btn" onClick={retry}>Retry</button>}
      </div>
    );
  return loading ? <p className="animate-pulse text-muted" role="status">Loading…</p> : null;
}

export function ActivityList({ items }: { items: { id: string; event_type: string; description: string; created_at: string; meta?: Record<string, unknown> }[] }) {
  if (!items.length) return <p className="text-muted">No activity yet.</p>;
  return (
    <ul className="divide-y divide-line">
      {items.map((a) => (
        <li key={a.id} className="py-2 text-sm">
          <p className={`break-words ${a.event_type.endsWith("failed") ? "text-red-300" : ""}`}>{a.description}</p>
          <p className="text-xs text-muted">{a.event_type} · {new Date(a.created_at).toLocaleString()}</p>
          {a.meta && Object.keys(a.meta).length > 0 && (
            <details className="mt-1 text-xs text-muted">
              <summary className="cursor-pointer">Event details</summary>
              <dl className="mt-1 grid gap-1">
                {Object.entries(a.meta).map(([key, value]) => (
                  <div key={key}><dt className="inline font-semibold">{key} </dt>
                    <dd className="inline break-words">{typeof value === "object" ? JSON.stringify(value) : String(value)}</dd></div>
                ))}
              </dl>
            </details>
          )}
        </li>
      ))}
    </ul>
  );
}
