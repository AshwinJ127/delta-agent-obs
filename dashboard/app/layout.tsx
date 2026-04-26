import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Link from "next/link";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Delta · Agent Observability",
  description: "Detect behavioral drift in your AI agents before users do.",
};

function DeltaLogo() {
  return (
    <svg width="22" height="22" viewBox="0 0 22 22" fill="none" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="logo-grad" x1="0%" y1="100%" x2="100%" y2="0%">
          <stop offset="0%" stopColor="#7c5cfc"/>
          <stop offset="100%" stopColor="#f0b429"/>
        </linearGradient>
      </defs>
      <polygon points="11,2 2,20 20,20" fill="none" stroke="url(#logo-grad)" strokeWidth="1.8" strokeLinejoin="round"/>
      <circle cx="11" cy="2" r="1.5" fill="#f0b429"/>
    </svg>
  );
}

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className={`${inter.className} bg-d-bg text-d-text min-h-screen antialiased`}>
        <header className="border-b border-d-border bg-d-bg/95 backdrop-blur sticky top-0 z-10">
          <div className="max-w-6xl mx-auto px-6 h-14 flex items-center justify-between">
            <Link href="/" className="flex items-center gap-2.5 group">
              <DeltaLogo />
              <div className="flex items-baseline gap-2">
                <span className="font-bold text-sm tracking-wide text-d-text group-hover:text-white transition-colors">
                  Delta
                </span>
                <span className="text-[10px] text-d-muted tracking-[0.2em] uppercase font-medium hidden sm:inline">
                  Agent Obs
                </span>
              </div>
            </Link>
            <nav className="flex items-center gap-1">
              <Link href="/" className="text-xs text-d-muted hover:text-d-text px-3 py-1.5 rounded hover:bg-d-surface transition-colors">
                Agents
              </Link>
            </nav>
          </div>
        </header>
        <main className="max-w-6xl mx-auto px-6 py-8">{children}</main>
      </body>
    </html>
  );
}
