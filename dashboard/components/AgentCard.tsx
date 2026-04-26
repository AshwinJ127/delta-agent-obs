import Link from "next/link";
import { AgentSummary } from "@/lib/types";
import { severityBadgeClass } from "@/lib/utils";

const tierDot: Record<string, string> = {
  critical: "bg-red-500 shadow-[0_0_6px_2px_rgba(239,68,68,0.5)]",
  alert: "bg-orange-500 shadow-[0_0_6px_2px_rgba(249,115,22,0.5)]",
  warning: "bg-amber-400 shadow-[0_0_6px_2px_rgba(251,191,36,0.4)]",
  watch: "bg-sky-400 shadow-[0_0_6px_2px_rgba(56,189,248,0.4)]",
};

export function AgentCard({ agent }: { agent: AgentSummary }) {
  const dotClass = tierDot[agent.worst_severity_tier] ?? "bg-d-faint";
  const isHealthy = !agent.has_active_pathologies && agent.baseline_anomaly_count === 0;

  return (
    <Link
      href={`/agents/${encodeURIComponent(agent.agent_id)}`}
      className="block bg-d-surface border border-d-border rounded-xl p-5 hover:border-d-border-hi hover:bg-d-surface-hi transition-all"
    >
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-2.5 min-w-0">
          <span className={`inline-block w-2 h-2 rounded-full flex-shrink-0 ${dotClass}`} />
          <span className="font-mono text-sm font-medium text-d-text truncate">{agent.agent_id}</span>
        </div>
        <div className="flex items-center gap-1.5 flex-shrink-0 ml-2">
          {agent.has_active_pathologies && (
            <span className="text-[10px] font-semibold text-amber-400 bg-amber-950/40 border border-amber-900/60 px-1.5 py-0.5 rounded uppercase tracking-wider">
              Pathologies
            </span>
          )}
          {agent.baseline_anomaly_count > 0 && (
            <span className="text-[10px] font-semibold text-orange-400 bg-orange-950/40 border border-orange-900/60 px-1.5 py-0.5 rounded uppercase tracking-wider">
              {agent.baseline_anomaly_count} anom.
            </span>
          )}
          {isHealthy && (
            <span className="text-[10px] text-emerald-500 bg-emerald-950/30 border border-emerald-900/40 px-1.5 py-0.5 rounded flex-shrink-0">
              healthy
            </span>
          )}
        </div>
      </div>

      <div className="grid grid-cols-3 gap-2">
        <div className="bg-d-bg/60 rounded-lg p-2.5 text-center border border-d-border/50">
          <div className="text-lg font-semibold tabular-nums text-d-text">{agent.total_runs}</div>
          <div className="text-[10px] text-d-faint mt-0.5 uppercase tracking-wider">runs</div>
        </div>
        <div className="bg-d-bg/60 rounded-lg p-2.5 text-center border border-d-border/50">
          <div className={`text-lg font-semibold tabular-nums ${
            agent.error_rate > 0.2 ? "text-red-400" : agent.error_rate > 0.05 ? "text-amber-400" : "text-d-text"
          }`}>
            {(agent.error_rate * 100).toFixed(0)}%
          </div>
          <div className="text-[10px] text-d-faint mt-0.5 uppercase tracking-wider">errors</div>
        </div>
        <div className="bg-d-bg/60 rounded-lg p-2.5 text-center border border-d-border/50">
          <div className={`text-[11px] font-semibold px-1 py-0.5 rounded inline-block ${severityBadgeClass(agent.worst_severity_tier)}`}>
            {agent.worst_severity_tier || "normal"}
          </div>
          <div className="text-[10px] text-d-faint mt-1 uppercase tracking-wider">severity</div>
        </div>
      </div>

      {agent.latest_run_at && (
        <div className="mt-3 text-[10px] text-d-faint flex items-center gap-1.5">
          <span className="w-1 h-1 rounded-full bg-d-faint inline-block" />
          {new Date(agent.latest_run_at).toLocaleDateString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" })}
        </div>
      )}
    </Link>
  );
}
