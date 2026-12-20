"use client";

import { useEffect, useState } from "react";
import { API } from "@/lib/api";

type Health = {
  status: string;
  indexed_documents: number;
};

export default function IndexStatus() {
  const [health, setHealth] = useState<Health | null>(null);
  const [checked, setChecked] = useState(false);

  useEffect(() => {
    let active = true;

    fetch(`${API}/api/health`, { cache: "no-store" })
      .then((response) => {
        if (!response.ok) throw new Error("API unavailable");
        return response.json() as Promise<Health>;
      })
      .then((data) => {
        if (active) setHealth(data);
      })
      .catch(() => {
        if (active) setHealth(null);
      })
      .finally(() => {
        if (active) setChecked(true);
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <section className="index-status" id="index-status" aria-label="Live index status">
      <div className="status-indicator">
        <span className={`status-dot ${health?.status === "ok" ? "online" : "offline"}`} />
        <span>{!checked ? "Checking index" : health?.status === "ok" ? "Search API connected" : "Search API unavailable"}</span>
      </div>

      <div className="status-divider" />

      <div className="status-metric">
        <strong>{health ? health.indexed_documents.toLocaleString() : checked ? "--" : "..."}</strong>
        <span>Indexed documents</span>
      </div>

      <div className="status-divider" />

      <div className="status-metric">
        <strong>3</strong>
        <span>Search modes</span>
      </div>
    </section>
  );
}
