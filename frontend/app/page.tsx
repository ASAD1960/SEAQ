import Link from "next/link";
import SearchBox from "@/components/SearchBox";
import SiteNav from "@/components/SiteNav";
import IndexStatus from "@/components/IndexStatus";

const SAMPLES = [
  "How does renewable energy reduce electricity costs?",
  "What is an inverted index?",
  "Finding documents by meaning instead of exact words",
];

export default function Home() {
  return (
    <>
      <SiteNav />
      <main className="hero">
        <div className="hero-glow" aria-hidden="true" />
        <div className="hero-grid" aria-hidden="true" />

        <div className="wrap hero-content">
          <div className="eyebrow">
            <span className="eyebrow-dot" />
            INDEPENDENT SEARCH ENGINE
          </div>

          <h1 className="hero-title">
            Find what you <span>mean.</span>
          </h1>

          <p className="tagline">
            Go beyond exact words. Discover information through keywords,
            meaning and intelligent ranking, powered by an independent search index.
          </p>

          <div className="search-area" id="search">
            <SearchBox />
            <p className="search-caption">
              Explore indexed information with keyword, semantic and hybrid search.
            </p>
          </div>

          <div className="sample-area">
            <p className="sample-label">TRY A SEARCH</p>
            <div className="samples">
              {SAMPLES.map((sample) => (
                <Link
                  key={sample}
                  href={`/search?q=${encodeURIComponent(sample)}&mode=keyword`}
                >
                  {sample}
                  <span aria-hidden="true">&rarr;</span>
                </Link>
              ))}
            </div>
          </div>

          <IndexStatus />

          <section className="home-resources" id="api">
            <div>
              <span className="resource-kicker">BUILT FOR DISCOVERY</span>
              <h2>Search with more context.</h2>
              <p>
                Switch between lexical matching and meaning-based retrieval.
                SEAQ combines multiple ranking signals to help surface relevant pages.
              </p>
            </div>
            <div className="resource-links" id="docs">
              <a href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/health`} target="_blank" rel="noreferrer">
                Public API health <span aria-hidden="true">&rarr;</span>
              </a>
              <a href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/modes`} target="_blank" rel="noreferrer">
                Available search modes <span aria-hidden="true">&rarr;</span>
              </a>
              <a href={`${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/docs`} target="_blank" rel="noreferrer">
                API documentation <span aria-hidden="true">&rarr;</span>
              </a>
            </div>
          </section>

          <footer className="home-footer">
            <span>SEAQ</span>
            <span className="footer-separator">&middot;</span>
            <span>Search independently.</span>
            <Link href="/admin">Administration</Link>
          </footer>
        </div>
      </main>
    </>
  );
}
