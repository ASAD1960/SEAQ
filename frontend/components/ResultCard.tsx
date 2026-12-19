import type { SearchResult } from "@/lib/api";

function highlight(text: string, query: string) {
  const words = query.toLowerCase().split(/\W+/).filter((w) => w.length > 2);
  if (!words.length) return text;
  const re = new RegExp(`(${words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|")})`, "gi");
  return text.split(re).map((part, i) => (i % 2 ? <mark key={i}>{part}</mark> : part));
}

export default function ResultCard({ r, query }: { r: SearchResult; query: string }) {
  const isWeb = /^https?:\/\//.test(r.url);
  return (
    <article className="result">
      <div className="url">{r.url}{r.published_at ? ` — ${r.published_at}` : ""}</div>
      <h2>{isWeb ? <a href={r.url} target="_blank" rel="noopener noreferrer">{r.title}</a> : r.title}</h2>
      <p>{highlight(r.snippet, query)}</p>
      <div className="signals">
        relevance {r.score.toFixed(3)}
        {Object.entries(r.signals).map(([k, v]) => `, ${k} ${v.toFixed(3)}`).join("")}
      </div>
    </article>
  );
}
