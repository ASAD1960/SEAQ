"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import ResultCard from "@/components/ResultCard";
import SearchBox from "@/components/SearchBox";
import SiteNav from "@/components/SiteNav";
import { apiGet, Mode, SearchResponse } from "@/lib/api";

export default function SearchView() {
  const sp = useSearchParams();
  const router = useRouter();
  const q = sp.get("q") ?? "";
  const mode = (sp.get("mode") ?? "keyword") as Mode;
  const page = Number(sp.get("page") ?? 1);
  const domain = sp.get("domain") ?? "";

  const [data, setData] = useState<SearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [domainInput, setDomainInput] = useState(domain);

  useEffect(() => {
    if (!q) {
      setData(null);
      return;
    }

    let active = true;
    setLoading(true);
    setError(null);

    const params = new URLSearchParams({
      q,
      mode,
      page: String(page),
      page_size: "10",
    });
    if (domain) params.set("domain", domain);

    apiGet<SearchResponse>(`/api/search?${params}`)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((e: Error) => {
        if (active) {
          setData(null);
          setError(e.message);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [q, mode, page, domain]);

  useEffect(() => {
    setDomainInput(domain);
  }, [domain]);

  function go(next: Record<string, string>) {
    const params = new URLSearchParams({
      q,
      mode,
      ...(domain ? { domain } : {}),
      ...next,
    });
    router.push(`/search?${params}`);
  }

  const pages = data
    ? Math.max(1, Math.ceil(data.total / data.page_size))
    : 1;

  return (
    <>
      <SiteNav />
      <main className="wrap search-page" style={{ maxWidth: 980 }}>
        <div className="search-page-toolbar">
          <SearchBox initialQuery={q} initialMode={mode} />
        </div>

        <form
          className="filters"
          onSubmit={(e) => {
            e.preventDefault();
            go({ domain: domainInput.trim(), page: "1" });
          }}
        >
          <label>
            Domain
            <input
              value={domainInput}
              onChange={(e) => setDomainInput(e.target.value)}
              placeholder="example.org"
            />
          </label>
          <button className="btn ghost" type="submit">
            Apply filter
          </button>
        </form>

        {loading && <p className="meta">Searching...</p>}
        {error && <div className="notice error" role="alert">{error}</div>}

        {data && !loading && (
          <>
            <p className="meta">
              {data.total} result{data.total === 1 ? "" : "s"} in {data.took_ms} ms
              {" · "}{data.mode} search
            </p>

            {data.results.length === 0 && (
              <div className="notice">
                No documents matched "{data.query}". Try different words or
                switch to semantic search.
              </div>
            )}

            {data.results.map((result) => (
              <ResultCard key={result.id} r={result} query={data.query} />
            ))}

            {data.total > data.page_size && (
              <nav className="pager" aria-label="Pagination">
                <button
                  className="btn"
                  disabled={page <= 1}
                  onClick={() => go({ page: String(page - 1) })}
                >
                  Previous
                </button>
                <span>Page {page} of {pages}</span>
                <button
                  className="btn"
                  disabled={page >= pages}
                  onClick={() => go({ page: String(page + 1) })}
                >
                  Next
                </button>
              </nav>
            )}
          </>
        )}

        {!q && !loading && (
          <div className="search-empty">
            <h1>Search the SEAQ index</h1>
            <p>Enter a query above to discover indexed information.</p>
          </div>
        )}
      </main>
    </>
  );
}
