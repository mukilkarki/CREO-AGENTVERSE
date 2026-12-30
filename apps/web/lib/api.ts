"use client";
import { useCallback, useEffect, useState } from "react";

export type Agent = {
  id: string; name: string; slug: string; avatar: string; description: string; role: string;
  system_prompt: string; personality: string; model_provider: string; model_name: string;
  temperature: number; status: "active" | "paused" | "archived";
  configuration: {
    max_tokens: number; history_limit: number; timeout_seconds: number;
    knowledge?: string[]; retrieval_count?: number; cache_seconds?: number;
    route_provider?: string | null; route_model?: string; route_min_chars?: number;
  };
};
export type Provider = { id: string; label: string; configured: boolean; default_model: string };
export type Activity = { id: string; event_type: string; description: string; created_at: string };

export class ApiError extends Error {
  constructor(public status: number, public code: string, message: string, public details: any = {}) {
    super(message);
  }
}

export async function api<T = any>(path: string, method = "GET", body?: unknown): Promise<T> {
  const res = await fetch(`/api/v1${path}`, {
    method,
    headers: { "X-Requested-With": "agentverse", ...(body ? { "Content-Type": "application/json" } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  }).catch(() => null);
  if (res?.status === 204) return undefined as T;
  const data = await res?.json().catch(() => null);
  if (res?.ok && data !== null) return data as T;
  const err = data?.error;
  const fields = err?.details?.fields
    ? " " + Object.entries(err.details.fields).map(([k, v]) => `${k}: ${v}`).join("; ") : "";
  throw new ApiError(res?.status ?? 0, err?.code ?? "offline",
    (err?.message ?? "The server is not responding. A free server can take about a minute to wake; try again.") + fields,
    err?.details);
}

/** Load a GET endpoint with loading and error states. */
export function useLoad<T>(path: string | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState("");
  const reload = useCallback(() => {
    if (!path) return;
    setError("");
    api<T>(path).then(setData).catch((e) => setError(e.message));
  }, [path]);
  useEffect(reload, [reload]);
  return { data, error, reload };
}
