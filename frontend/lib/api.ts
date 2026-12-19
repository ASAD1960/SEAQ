export const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Mode = "keyword" | "semantic" | "hybrid";

export interface SearchResult {
  id: number; title: string; url: string; domain: string; snippet: string;
  published_at: string | null; score: number; signals: Record<string, number>;
}
export interface SearchResponse {
  query: string; mode: string; total: number; page: number; page_size: number; took_ms: number; results: SearchResult[];
}

export async function apiGet<T>(path: string, headers: Record<string, string> = {}): Promise<T> {
  const res = await fetch(`${API}${path}`, { headers, cache: "no-store" });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail ?? `Request failed (${res.status})`);
  return res.json();
}

export async function apiPost<T>(path: string, token: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Admin-Token": token },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail ?? `Request failed (${res.status})`);
  return res.json();
}
