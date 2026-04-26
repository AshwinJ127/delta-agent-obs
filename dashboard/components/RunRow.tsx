import Link from "next/link";
import { RunSummary } from "@/lib/types";
import { formatDuration, formatTokens, shortId, statusBadgeClass, severityBadgeClass, driftColor } from "@/lib/utils";

export function RunRow({ run }: { run: RunSummary }) {
  return (
    <tr className="border-b border-d-border/50 hover:bg-d-surface-hi/40 transition-colors">
      <td className="py-2.5 pr-4">
        <Link href={`/runs/${run.run_id}`} className="font-mono text-xs text-d-gold hover:text-d-gold-hi transition-colors">
          {shortId(run.run_id)}
        </Link>
      </td>
      <td className="py-2.5 pr-4">
        <span className={`text-[11px] font-medium px-1.5 py-0.5 rounded ${statusBadgeClass(run.status)}`}>
          {run.status}
        </span>
      </td>
      <td className="py-2.5 pr-4 text-sm tabular-nums text-d-muted">{formatDuration(run.duration_ms)}</td>
      <td className="py-2.5 pr-4 text-sm tabular-nums text-d-muted">{formatTokens(run.total_tokens)}</td>
      <td className="py-2.5 pr-4 text-sm tabular-nums text-d-muted">{run.total_tool_calls}</td>
      <td className="py-2.5 pr-4 text-xs text-d-faint">
        {run.started_at ? new Date(run.started_at).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "—"}
      </td>
      <td className="py-2.5 pr-4 text-sm tabular-nums">
        {run.drift_score == null ? (
          <span className="text-d-faint">—</span>
        ) : (
          <span className={`font-medium ${driftColor(run.drift_score)}`}>
            {run.drift_score.toFixed(2)}
          </span>
        )}
      </td>
      <td className="py-2.5">
        <span className={`text-[11px] font-medium px-1.5 py-0.5 rounded ${severityBadgeClass(run.severity_tier)}`}>
          {run.severity_tier || "normal"}
        </span>
      </td>
    </tr>
  );
}
