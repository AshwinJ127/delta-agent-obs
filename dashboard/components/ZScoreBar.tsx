import { Severity } from "@/lib/types";

const METRIC_LABELS: Record<string, string> = {
  duration_ms: "Duration",
  total_tokens: "Tokens",
  total_tool_calls: "Tool Calls",
  retry_rate: "Retry Rate",
  tool_error_rate: "Error Rate",
  tool_latency_mean_ms: "Tool Latency",
};

function zColor(z: number): string {
  const abs = Math.abs(z);
  if (abs <= 1) return "bg-emerald-500";
  if (abs <= 2) return "bg-yellow-500";
  return "bg-red-500";
}

function zLabel(z: number): string {
  const sign = z >= 0 ? "+" : "";
  return `${sign}${z.toFixed(1)}σ`;
}

export function ZScoreBar({ metric, zScore }: { metric: string; zScore: number }) {
  const label = METRIC_LABELS[metric] ?? metric;
  const pct = Math.min(Math.abs(zScore) / 3, 1) * 100; // cap at ±3σ → 100%
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-zinc-400">{label}</span>
        <span className={`font-mono ${Math.abs(zScore) > 2 ? "text-red-400" : Math.abs(zScore) > 1 ? "text-yellow-400" : "text-emerald-400"}`}>
          {zLabel(zScore)}
        </span>
      </div>
      <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all ${zColor(zScore)}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
