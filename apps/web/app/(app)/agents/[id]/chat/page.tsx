"use client";
import { useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { Agent, api, useLoad } from "@/lib/api";
import { State } from "@/components/ui";

type Msg = { id: string; role: string; content: string; meta: any };

export default function Chat() {
  const { id } = useParams<{ id: string }>();
  const agent = useLoad<Agent>(`/agents/${id}`);
  const conversations = useLoad<{ id: string; title: string }[]>(`/agents/${id}/conversations`);
  const [conversation, setConversation] = useState("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; others: string[] } | null>(null);
  const end = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const draft = sessionStorage.getItem("draft");
    if (draft) { setText(draft); sessionStorage.removeItem("draft"); }
  }, []);
  useEffect(() => { end.current?.scrollIntoView({ block: "nearest" }); }, [messages, busy]);

  async function open(cid: string) {
    setConversation(cid);
    setError(null);
    setMessages([]);
    if (cid) await api<Msg[]>(`/conversations/${cid}/messages`).then(setMessages)
      .catch((e) => setError({ message: e.message, others: [] }));
  }

  async function send(provider?: string) {
    if (!text.trim() || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api(`/agents/${id}/execute`, "POST",
        { message: text, conversation_id: conversation || null, provider: provider ?? null });
      setConversation(res.conversation_id);
      setMessages((m) => [...m, ...res.messages]);
      setText("");
      conversations.reload();
    } catch (e: any) {
      // The typed message stays in the box so it can be retried.
      setError({ message: e.message, others: e.details?.other_providers ?? [] });
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h1 className="text-2xl font-semibold">{agent.data ? `${agent.data.avatar} ${agent.data.name}` : "Chat"}</h1>
        <select aria-label="Conversation" className="input max-w-60" value={conversation} disabled={busy}
          onChange={(e) => open(e.target.value)}>
          <option value="">New conversation</option>
          {conversations.data?.map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
        </select>
      </div>
      <State error={agent.error || conversations.error} />
      <div className="card min-h-64 space-y-3" aria-live="polite">
        {!messages.length && !busy && <p className="text-muted">No messages yet.</p>}
        {messages.map((m) => (
          <div key={m.id} className={m.role === "user" ? "ml-auto w-fit max-w-[90%] rounded-2xl bg-blue/20 p-3" : "max-w-[95%]"}>
            <p className="break-words whitespace-pre-wrap">{m.content}</p>
            {m.role === "assistant" && <p className="mt-1 text-xs text-muted">{m.meta.provider} · {m.meta.model}</p>}
          </div>
        ))}
        {busy && <p className="animate-pulse text-muted">Thinking…</p>}
        <div ref={end} />
      </div>
      {error && (
        <div className="error space-y-2" role="alert">
          <p>{error.message}</p>
          {error.others.map((p) => <button key={p} className="btn mr-2" onClick={() => send(p)}>Retry with {p}</button>)}
        </div>
      )}
      <form className="flex gap-2" onSubmit={(e) => { e.preventDefault(); send(); }}>
        <textarea className="input" rows={2} value={text} maxLength={20000} placeholder="Message" aria-label="Message"
          onChange={(e) => setText(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) send(); }} />
        <button className="btn-primary self-end" disabled={busy || !text.trim()}>Send</button>
      </form>
    </>
  );
}
