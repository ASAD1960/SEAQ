"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";

const LINKS = [
  { label: "Engine", href: "/" },
  { label: "Semantic Search", href: "/search?mode=semantic" },
  { label: "Index Status", href: "/#index-status" },
  { label: "API", href: "/#api" },
  { label: "Docs", href: "/#docs" },
];

export default function SiteNav() {
  const [open, setOpen] = useState(false);

  return (
    <header className="site-nav-wrap">
      <nav className="site-nav" aria-label="Main navigation">
        <Link href="/" className="site-brand" onClick={() => setOpen(false)}>
          <Image src="/seaq-logo.png" alt="" width={38} height={38} priority />
          <span>SEAQ</span>
        </Link>

        <button
          className="nav-toggle"
          type="button"
          aria-label={open ? "Close navigation" : "Open navigation"}
          aria-expanded={open}
          aria-controls="site-nav-links"
          onClick={() => setOpen((value) => !value)}
        >
          <span />
          <span />
          <span />
        </button>

        <div
          className={`site-nav-links${open ? " is-open" : ""}`}
          id="site-nav-links"
        >
          {LINKS.map((link) => (
            <Link
              key={link.label}
              href={link.href}
              onClick={() => setOpen(false)}
            >
              {link.label}
            </Link>
          ))}
        </div>

        <div className="site-nav-actions">
          <Link className="nav-signin" href="/admin">Admin</Link>
          <a className="nav-cta" href="/#search">Explore SEAQ <span aria-hidden="true">→</span></a>
        </div>
      </nav>
    </header>
  );
}
