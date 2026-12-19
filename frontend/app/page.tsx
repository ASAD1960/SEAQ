import Image from "next/image";
import Link from "next/link";
import SearchBox from "@/components/SearchBox";

const SAMPLES = [
  "How does renewable energy reduce electricity costs?",
  "what is an inverted index",
  "finding documents by meaning instead of exact words",
];

export default function Home() {
  return (
    <main className="hero">
      <div className="contours" aria-hidden />
      <div className="wrap">
        <div className="home-brand">
          <Image src="/seaq-logo.png" alt="SEAQ logo" width={76} height={76} priority />
          <h1 className="brand">SEAQ</h1>
        </div>
        <p className="tagline">A search engine that crawls, indexes and ranks its own collection of pages. No outside search service involved.</p>
        <SearchBox />
        <div className="samples">
          {SAMPLES.map((s) => (
            <Link key={s} href={`/search?q=${encodeURIComponent(s)}&mode=keyword`}>{s}</Link>
          ))}
        </div>
        <p className="meta"><Link href="/admin">Admin dashboard</Link></p>
      </div>
    </main>
  );
}