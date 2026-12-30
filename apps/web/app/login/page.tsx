"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, useLoad } from "@/lib/api";
import { State } from "@/components/ui";

export default function Login() {
  const router = useRouter();
  const status = useLoad<{ registration_open: boolean }>("/auth/status");
  const [signup, setSignup] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.currentTarget));
    setBusy(true);
    setError("");
    try {
      await api(signup ? "/auth/register" : "/auth/login", "POST", form);
      router.replace("/dashboard");
    } catch (err: any) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-dvh max-w-sm flex-col justify-center gap-5 p-5">
      <div>
        <h1 className="text-2xl font-semibold">CREO <span className="text-cyan">AGENTVERSE</span></h1>
        <p className="text-sm text-muted">Build Agents. Connect Everything. Automate Intelligently.</p>
      </div>
      <State error={status.error} retry={status.reload} />
      <form onSubmit={submit} className="card space-y-3">
        <h2 className="text-lg font-semibold">{signup ? "Create account" : "Sign in"}</h2>
        {signup && (
          <label className="block"><span className="label">Name</span>
            <input className="input" name="name" required maxLength={100} autoComplete="name" /></label>
        )}
        <label className="block"><span className="label">Email</span>
          <input className="input" name="email" type="email" required autoComplete="email" /></label>
        <label className="block"><span className="label">Password{signup && " (10+ characters)"}</span>
          <input className="input" name="password" type="password" required minLength={signup ? 10 : 1}
            autoComplete={signup ? "new-password" : "current-password"} /></label>
        <State error={error} />
        <button className="btn-primary w-full" disabled={busy}>{busy ? "Please wait…" : signup ? "Create account" : "Sign in"}</button>
      </form>
      {status.data?.registration_open && (
        <button className="btn" onClick={() => { setSignup(!signup); setError(""); }}>
          {signup ? "I already have an account" : "Create an account"}
        </button>
      )}
    </main>
  );
}
