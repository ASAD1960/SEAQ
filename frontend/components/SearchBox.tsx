"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Mode } from "@/lib/api";

export default function SearchBox({
  initialQuery = "",
  initialMode = "keyword",
}: {
  initialQuery?: string;
  initialMode?: Mode;
}) {
  const router = useRouter();
  const [q, setQ] = useState(initialQuery);
  const [mode, setMode] = useState<Mode>(initialMode);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!q.trim()) return;
    router.push(`/search?q=${encodeURIComponent(q.trim())}&mode=${mode}`);
  }

  return (
    <form className="searchbox" onSubmit={submit} role="search">
      <div className="search-input-wrap">
        <svg
          className="search-icon"
          viewBox="0 0 24 24"
          fill="none"
          aria-hidden="true"
        >
          <circle cx="10.8" cy="10.8" r="6.8" />
          <path d="m16 16 4.2 4.2" />
        </svg>
        <input
          type="search"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="Search the SEAQ index..."
          aria-label="Search query"
          maxLength={300}
        />
      </div>

      <select
        value={mode}
        onChange={(e) => setMode(e.target.value as Mode)}
        aria-label="Search mode"
      >
        <option value="keyword">Keyword (BM25)</option>
        <option value="semantic">Semantic</option>
        <option value="hybrid">Hybrid</option>
      </select>

      <button className="btn primary" type="submit">Search</button>

      {q && (
        <button className="btn ghost" type="button" onClick={() => setQ("")}>
          Clear
        </button>
      )}
    </form>
  );
}
