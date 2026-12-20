"use client";
import SiteNav from "@/components/SiteNav";
import { useCallback, useEffect, useState } from "react";
import { apiGet, apiPost } from "@/lib/api";

type Json = Record<string, any>;

export default function Admin() {
  const [token, setToken] = useState("");
  const [stats, setStats] = useState<Json | null>(null);
  const [crawl, setCrawl] = useState<Json | null>(null);
  const [failures, setFailures] = useState<Json[]>([]);
  const [seeds, setSeeds] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => { setToken(sessionStorage.getItem("seaq_token") ?? sessionStorage.getItem("atlas_token") ?? ""); }, []);

  const refresh = useCallback(async () => {
    if (!token) return;
    const h = { "X-Admin-Token": token };
    try {
      const [s, c, f] = await Promise.all([apiGet<Json>("/api/admin/stats", h), apiGet<Json>("/api/admin/crawl/status", h), apiGet<Json>("/api/admin/failures?limit=20", h)]);
      setStats(s); setCrawl(c); setFailures(f.failures); setError(null);
    } catch (e) { setError((e as Error).message); }
  }, [token]);

  useEffect(() => { refresh(); const t = setInterval(refresh, 5000); return () => clearInterval(t); }, [refresh]);

  async function act(path: string, body?: unknown) {
    try { setMessage(JSON.stringify(await apiPost<Json>(path, token, body))); setError(null); refresh(); }
    catch (e) { setError((e as Error).message); }
  }

  const sum = (o?: Json) => Object.values(o ?? {}).reduce((a: number, b) => a + (b as number), 0);

  return (
    <><SiteNav /><main className="wrap admin-page">
      <div className="admin-heading"><span className="resource-kicker">SEAQ CONTROL CENTER</span><h1>Administration</h1><p>Monitor indexing, manage crawling and maintain your search infrastructure.</p></div>

      <section className="panel">
        <h2>Admin token</h2>
        <div className="row">
          <input type="password" value={token} onChange={(e) => { setToken(e.target.value); sessionStorage.setItem("seaq_token", e.target.value); }} placeholder="Value of SEAQ_ADMIN_TOKEN" style={{ flex: 1 }} />
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        {message && <p className="meta">{message}</p>}
      </section>

      {stats && (
        <section className="panel">
          <h2>Overview</h2>
          <div className="grid">
            <div className="stat"><b>{stats.index.documents_indexed}</b><span>indexed documents</span></div>
            <div className="stat"><b>{sum(stats.urls)}</b><span>discovered URLs</span></div>
            <div className="stat"><b>{stats.index.terms}</b><span>indexed terms</span></div>
            <div className="stat"><b>{(stats.db_size_bytes / 1024).toFixed(0)} KB</b><span>database size</span></div>
            <div className="stat"><b>{stats.crawl.success_rate === null ? "–" : `${Math.round(stats.crawl.success_rate * 100)}%`}</b><span>crawl success</span></div>
            <div className="stat"><b>{stats.searches.total}</b><span>searches ({stats.searches.avg_ms} ms avg)</span></div>
            <div className="stat"><b>{stats.embeddings}</b><span>embeddings</span></div>
            <div className="stat"><b>{stats.index.last_index_docs_per_second ?? "–"}</b><span>docs/sec last index</span></div>
          </div>
        </section>
      )}

      <section className="panel">
        <h2>Seed URLs</h2>
        <textarea rows={4} value={seeds} onChange={(e) => setSeeds(e.target.value)} placeholder={"One URL per line. Only add sites that permit crawling."} />
        <div className="row" style={{ marginTop: 8 }}>
          <button className="btn primary" onClick={() => act("/api/admin/seeds", { urls: seeds.split("\n").map((s) => s.trim()).filter(Boolean) })}>Add seeds</button>
        </div>
      </section>

      <section className="panel">
        <h2>Crawler {crawl?.running ? (crawl.paused ? "(paused)" : "(running)") : "(idle)"}</h2>
        <p className="meta">Pages crawled this run: {crawl?.pages_crawled ?? 0}{crawl?.error ? ` · error: ${crawl.error}` : ""}</p>
        <div className="row">
          <button className="btn primary" onClick={() => act("/api/admin/crawl/start", {})}>Start crawl</button>
          <button className="btn" onClick={() => act("/api/admin/crawl/pause")}>Pause</button>
          <button className="btn" onClick={() => act("/api/admin/crawl/resume")}>Resume</button>
          <button className="btn" onClick={() => act("/api/admin/crawl/stop")}>Stop</button>
        </div>
      </section>

      <section className="panel">
        <h2>Index maintenance</h2>
        <div className="row">
          <button className="btn" onClick={() => act("/api/admin/index/rebuild")}>Rebuild index</button>
          <button className="btn" onClick={() => act("/api/admin/pagerank")}>Recalculate PageRank</button>
          <button className="btn" onClick={() => act("/api/admin/embeddings")}>Generate embeddings</button>
        </div>
      </section>

      {stats && (
        <section className="panel">
          <h2>Recent crawl activity</h2>
          <table><thead><tr><th>URL</th><th>Result</th><th>Time</th></tr></thead>
            <tbody>{stats.recent_activity.map((r: Json, i: number) => <tr key={i}><td>{r.url}</td><td>{r.result}</td><td>{r.created_at}</td></tr>)}</tbody></table>
        </section>
      )}

      <section className="panel">
        <h2>Failed URLs</h2>
        {failures.length === 0 ? <p className="meta">No failures recorded.</p> : (
          <table><thead><tr><th>URL</th><th>Result</th><th>Detail</th></tr></thead>
            <tbody>{failures.map((r, i) => <tr key={i}><td>{r.url}</td><td>{r.result}</td><td>{r.error_message}</td></tr>)}</tbody></table>
        )}
      </section>
    </main></>
  );
}
