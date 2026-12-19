import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SEAQ",
  description: "An independent search engine with keyword, semantic and hybrid ranking.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
