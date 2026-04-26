import Link from "next/link";
import { listRuns, getSignalStrength } from "@/lib/api";
import { EmptyState } from "@/components/EmptyState";
import { severityBadgeClass, statusBadgeClass, driftColor } from "@/lib/utils";

export default async function AgentRunsPage({ params }: { params: Promise<{ agentId: string }> }) {
  const { agentId } = await params;
  const decoded = decodeURIComponent(agentId);
  const [{ runs, total }, signalStrength] = await Promise.all([
    listRuns(decoded),
    getSignalStrength(decoded),
  ]);

  const activeLayers = signalStrength.layers.filter((l) => l.active).length;
  const totalLayers = signalStrength.layers.length;

  return (
    <div>
      <div className="mb-6">
        <Link href="/" className="text-xs text-d-faint hover:text-d-muted transition-colors">
          ← Agents
        </Link>
        <div className="flex items-end justify-between mt-2">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="text-[10px] uppercase tracking-[0.2em] text-d-muted font-medium">Δ Agent</span>
            </div>
            <h1 className="font-mono text-lg font-bold text-d-text">{decoded}</h1>
            <p className="text-sm text-d-muted mt-0.5">{total} run{total !== 1 ? "s" : ""} recorded</p>
          </div>
          <Link
            href={`/agents/${agentId}/metrics`}
            className="text-xs text-d-muted hover:text-d-text px-3 py-1.5 rounded border border-d-border hover:border-d-border-hi transition-colors"
          >
            Metrics →
          </Link>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-3 mb-8">
        <div className="bg-d-surface border border-d-border rounded-xl px-4 py-3">
          <div className="text-xl font-bold tabular-nums text-d-text">{total}</div>
          <div className="text-[10px] text-d-muted mt-0.5 uppercase tracking-wider">total runs</div>
        </div>
        <div className="bg-d-surface border border-d-border rounded-xl px-4 py-3">
          <div className="text-xl font-bold tabular-nums text-d-text">{activeLayers}/{totalLayers}</div>
          <div className="text-[10px] text-d-muted mt-0.5 uppercase tracking-wider">signal layers</div>
        </div>
        <div className="bg-d-surface border border-d-border rounded-xl px-4 py-3">
          {signalStrength.runs_until_next > 0 ? (
            <>
              <div className="text-xl font-bold tabular-nums text-d-gold">{signalStrength.runs_until_next}</div>
              <div className="text-[10px] text-d-muted mt-0.5 uppercase tracking-wider">runs to next layer</div>
            </>
          ) : (
            <>
              <div className="text-xl font-bold text-emerald-400">all</div>
              <div className="text-[10px] text-d-muted mt-0.5 uppercase tracking-wider">layers active</div>
            </>
          )}
        </div>
      </div>

      {runs.length === 0 ? (
        <EmptyState message="No runs yet." />
      ) : (
        <div className="bg-d-surface border border-d-border rounded-xl overflow-hidden mb-6">
          <div className="px-5 py-3 border-b border-d-border flex items-center gap-2">
            <span className="text-d-gold text-xs">Δ</span>
            <h2 className="text-[10px] font-semibold text-d-muted uppercase tracking-wider">Runs</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="border-b border-d-border/60 text-[10px] text-d-faint uppercase tracking-wider">
                  <th className="pb-2.5 pt-3 px-5 pr-4 font-medium">Run ID</th>
                  <th className="pb-2.5 pt-3 pr-4 font-medium">Status</th>
                  <th className="pb-2.5 pt-3 pr-4 font-medium">Duration</th>
                  <th className="pb-2.5 pt-3 pr-4 font-medium">Tokens</th>
                  <th className="pb-2.5 pt-3 pr-4 font-medium">Tools</th>
                  <th className="pb-2.5 pt-3 pr-4 font-medium">Started</th>
                  <th className="pb-2.5 pt-3 pr-4 font-medium">Drift</th>
                  <th className="pb-2.5 pt-3 pr-5 font-medium">Severity</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((r) => (
                  <tr key={r.run_id} className="border-b border-d-border/40 hover:bg-d-surface-hi/50 transition-colors">
                    <td className="py-2.5 px-5 pr-4">
                      <Link href={`/runs/${r.run_id}`} className="font-mono text-xs text-d-gold hover:text-d-gold-hi transition-colors">
                        {r.run_id.slice(0, 8)}
                      </Link>
                    </td>
                    <td className="py-2.5 pr-4">
                      <span className={`text-[11px] font-medium px-1.5 py-0.5 rounded ${statusBadgeClass(r.status)}`}>{r.status}</span>
                    </td>
                    <td className="py-2.5 pr-4 text-sm tabular-nums text-d-muted">
                      {r.duration_ms == null ? "—" : r.duration_ms < 1000 ? `${r.duration_ms}ms` : r.duration_ms < 60_000 ? `${(r.duration_ms/1000).toFixed(1)}s` : `${(r.duration_ms/60_000).toFixed(1)}m`}
                    </td>
                    <td className="py-2.5 pr-4 text-sm tabular-nums text-d-muted">
                      {r.total_tokens >= 1000 ? `${(r.total_tokens/1000).toFixed(1)}k` : r.total_tokens}
                    </td>
                    <td className="py-2.5 pr-4 text-sm tabular-nums text-d-muted">{r.total_tool_calls}</td>
                    <td className="py-2.5 pr-4 text-xs text-d-faint">
                      {r.started_at ? new Date(r.started_at).toLocaleString(undefined, { month: "short", day: "numeric", hour: "2-digit", minute: "2-digit" }) : "—"}
                    </td>
                    <td className="py-2.5 pr-4 text-sm tabular-nums">
                      {r.drift_score == null ? (
                        <span className="text-d-faint">—</span>
                      ) : (
                        <span className={`font-medium ${driftColor(r.drift_score)}`}>{r.drift_score.toFixed(2)}</span>
                      )}
                    </td>
                    <td className="py-2.5 pr-5">
                      <span className={`text-[11px] font-medium px-1.5 py-0.5 rounded ${severityBadgeClass(r.severity_tier)}`}>
                        {r.severity_tier || "normal"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <div className="bg-d-surface border border-d-border rounded-xl overflow-hidden">
        <div className="px-5 py-3 border-b border-d-border flex items-center gap-2">
          <span className="text-d-purple text-xs">◈</span>
          <h2 className="text-[10px] font-semibold text-d-muted uppercase tracking-wider">Signal Layers</h2>
        </div>
        <div className="p-5 space-y-3">
          {signalStrength.layers.map((layer) => (
            <div key={layer.name} className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${layer.active ? "bg-d-gold shadow-[0_0_4px_1px_rgba(240,180,41,0.4)]" : "bg-d-faint"}`} />
                <div>
                  <span className={`text-sm ${layer.active ? "text-d-text" : "text-d-faint"}`}>{layer.name}</span>
                  <span className="text-xs text-d-faint ml-2 hidden sm:inline">{layer.description}</span>
                </div>
              </div>
              <div className="text-xs">
                {layer.active ? (
                  <span className="text-d-gold font-medium">active</span>
                ) : layer.threshold > 0 ? (
                  <span className="text-d-faint">{layer.threshold - signalStrength.run_count} more</span>
                ) : null}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
