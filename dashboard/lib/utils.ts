import { clsx, type ClassValue } from "clsx"
import { twMerge } from "tailwind-merge"
import { Severity } from "./types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

export function formatDuration(ms: number | null): string {
  if (ms == null) return "—";
  if (ms < 1000) return `${ms}ms`;
  if (ms < 60_000) return `${(ms / 1000).toFixed(1)}s`;
  return `${(ms / 60_000).toFixed(1)}m`;
}

export function formatTokens(n: number): string {
  if (n >= 1000) return `${(n / 1000).toFixed(1)}k`;
  return String(n);
}

export function shortId(id: string): string {
  return id.length > 8 ? id.slice(0, 8) : id;
}

export function severityColor(s: string): string {
  const map: Record<string, string> = {
    watch: "text-sky-400",
    warning: "text-amber-400",
    alert: "text-orange-400",
    critical: "text-red-400",
  };
  return map[s] ?? "text-zinc-500";
}

export function severityBadgeClass(s: string | null | undefined): string {
  const map: Record<string, string> = {
    watch: "bg-sky-950/60 text-sky-300 border border-sky-900",
    warning: "bg-amber-950/60 text-amber-300 border border-amber-900",
    alert: "bg-orange-950/60 text-orange-300 border border-orange-900",
    critical: "bg-red-950/60 text-red-300 border border-red-900",
  };
  return map[s ?? ""] ?? "bg-d-surface text-d-muted border border-d-border";
}

export function statusBadgeClass(status: string): string {
  if (status === "completed") return "bg-emerald-950/60 text-emerald-300 border border-emerald-900";
  if (status === "errored") return "bg-red-950/60 text-red-300 border border-red-900";
  if (status === "timed_out") return "bg-yellow-950/60 text-yellow-300 border border-yellow-900";
  return "bg-d-surface text-d-muted border border-d-border";
}

export function statusColor(status: string): string {
  if (status === "completed") return "text-emerald-400";
  if (status === "errored" || status === "timed_out") return "text-red-400";
  return "text-d-muted";
}

export function driftColor(score: number): string {
  if (score < 0.3) return "text-emerald-400";
  if (score < 0.6) return "text-amber-400";
  return "text-red-400";
}
