import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Single-Source Retrieval",
  description: "RAG-based PDF question answering with cited sources",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-950 text-slate-100 antialiased">{children}</body>
    </html>
  );
}
