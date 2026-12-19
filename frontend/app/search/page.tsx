import { Suspense } from "react";
import SearchView from "@/components/SearchView";

export default function SearchPage() {
  return (
    <Suspense fallback={<p className="wrap meta">Loading…</p>}>
      <SearchView />
    </Suspense>
  );
}
