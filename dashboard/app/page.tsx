import { listAgents } from "@/lib/api";
import { AgentCard } from "@/components/AgentCard";
import { EmptyState } from "@/components/EmptyState";

export default async function VitalsPage() {
  const agents = await listAgents();
  const totalRuns = agents.reduce((s, a) => s + a.total_runs, 0);
  const critical = agents.filter((a) => a.worst_severity_tier === "critical" || a.worst_severity_tier === "alert").length;

  return (
    <div>
      <div className="mb-8 flex items-end justify-between">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <span className="text-[10px] uppercase tracking-[0.2em] text-d-muted font-medium">Δ Delta</span>
          </div>
          <h1 className="text-2xl font-bold text-d-text">Agents</h1>
          <p className="text-sm text-d-muted mt-1">Monitor behavioral drift and anomalies across your AI agents</p>
        </div>
      </div>

      {agents.length > 0 && (
        <div className="grid grid-cols-3 gap-3 mb-8">
          {[
            { label: "Agents", value: agents.length, sub: "registered" },
            { label: "Total Runs", value: totalRuns, sub: "recorded" },
            { label: "Needs Attention", value: critical, sub: "alert or critical", highlight: critical > 0 },
          ].map(({ label, value, sub, highlight }) => (
            <div key={label} className="bg-d-surface border border-d-border rounded-xl px-5 py-4">
              <div className={`text-2xl font-bold tabular-nums ${highlight ? "text-orange-400" : "text-d-text"}`}>
                {value}
              </div>
              <div className="text-[11px] text-d-muted mt-0.5 uppercase tracking-wider">{label}</div>
              <div className="text-[10px] text-d-faint mt-0.5">{sub}</div>
            </div>
          ))}
        </div>
      )}

      {agents.length === 0 ? (
        <EmptyState message="No agents yet. Send events to /ingest/events to get started." />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {agents.map((a) => <AgentCard key={a.agent_id} agent={a} />)}
        </div>
      )}
    </div>
  );
}
