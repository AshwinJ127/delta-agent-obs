import { getRun, getSimilarRuns } from "@/lib/api";
import { TraceTimeline } from "@/components/TraceTimeline";
import { PathologyAlert } from "@/components/PathologyAlert";
import { ZScoreBar } from "@/components/ZScoreBar";
import { formatDuration, formatTokens, statusBadgeClass, severityBadgeClass, driftColor, shortId } from "@/lib/utils";
import Link from "next/link";

function SectionCard({ title, accent, children }: { title: string; accent?: string; children: React.ReactNode }) {
  return (
    <div className="bg-d-surface border border-d-border rounded-xl overflow-hidden">
      <div className="px-4 py-3 border-b border-d-border flex items-center gap-2">
        {accent && <span className="text-xs" style={{ color: accent }}>{accent === "#f0b429" ? "Δ" : "◈"}</span>}
        <h2 className="text-[10px] font-semibold text-d-muted uppercase tracking-wider">{title}</h2>
      </div>
      <div className="p-4">{children}</div>
    </div>
  );
}

export default async function IncidentPage({ params }: { params: Promise<{ runId: string }> }) {
  const { runId } = await params;
  const [run, similarData] = await Promise.all([
    getRun(decodeURIComponent(runId)),
    getSimilarRuns(decodeURIComponent(runId)),
  ]);

  return (
    <div>
      <div className="mb-6">
        <Link href={`/agents/${encodeURIComponent(run.agent_id)}`} className="text-xs text-d-faint hover:text-d-muted transition-colors">
          ← {run.agent_id}
        </Link>
        <div className="flex items-center gap-3 mt-2 flex-wrap">
          <h1 className="font-mono text-base font-bold text-d-text">{run.run_id}</h1>
          <span className={`text-[11px] font-medium px-1.5 py-0.5 rounded ${statusBadgeClass(run.status)}`}>
            {run.status}
          </span>
          {run.severity_tier && run.severity_tier !== "normal" && (
            <span className={`text-[11px] font-medium px-1.5 py-0.5 rounded ${severityBadgeClass(run.severity_tier)}`}>
              {run.severity_tier}
            </span>
          )}
        </div>
      </div>

      <div className="flex gap-6">
        <div className="flex-1 min-w-0">
          <div className="bg-d-surface border border-d-border rounded-xl overflow-hidden">
            <div className="px-5 py-3 border-b border-d-border flex items-center gap-2">
              <span className="text-d-purple text-xs">◈</span>
              <h2 className="text-[10px] font-semibold text-d-muted uppercase tracking-wider">Trace</h2>
            </div>
            <div className="p-5">
              <TraceTimeline events={run.raw_events} />
            </div>
          </div>
        </div>

        <div className="w-72 flex-shrink-0 space-y-4">
          <SectionCard title="Summary" accent="#f0b429">
            <dl className="space-y-2.5">
              {([
                ["Duration", formatDuration(run.duration_ms)],
                ["Tokens", formatTokens(run.total_tokens)],
                ["LLM calls", String(run.total_llm_calls)],
                ["Tool calls", String(run.total_tool_calls)],
                ["Version", run.agent_version ?? "—"],
                ...(run.drift_score != null ? [["Drift Δ", run.drift_score.toFixed(3)]] : []),
                ...(run.conformance_score != null ? [["Conformance", run.conformance_score.toFixed(3)]] : []),
              ] as [string, string][]).map(([label, value]) => (
                <div key={label} className="flex justify-between items-baseline">
                  <dt className="text-xs text-d-muted">{label}</dt>
                  <dd className={`text-sm font-medium tabular-nums ${
                    label === "Drift Δ" && run.drift_score != null ? driftColor(run.drift_score) : "text-d-text"
                  }`}>{value}</dd>
                </div>
              ))}
            </dl>
          </SectionCard>

          {run.pathologies.length > 0 && (
            <div className="bg-d-surface border border-d-border rounded-xl overflow-hidden">
              <div className="px-4 py-3 border-b border-d-border flex items-center gap-2">
                <span className="text-amber-400 text-xs">!</span>
                <h2 className="text-[10px] font-semibold text-d-muted uppercase tracking-wider">
                  Pathologies
                </h2>
                <span className="ml-auto text-[10px] text-d-faint">({run.pathologies.length})</span>
              </div>
              <div className="p-4 space-y-3">
                {run.pathologies.map((p, i) => <PathologyAlert key={i} p={p} />)}
              </div>
            </div>
          )}

          {run.baseline_scores && Object.keys(run.baseline_scores).length > 0 && (
            <SectionCard title="Baseline Z-Scores">
              <div className="space-y-3">
                {Object.entries(run.baseline_scores).map(([metric, z]) => (
                  <ZScoreBar key={metric} metric={metric} zScore={z} />
                ))}
              </div>
            </SectionCard>
          )}

          {run.pathologies.length > 0 && similarData.similar.length > 0 && (
            <SectionCard title="Similar Runs">
              <div className="space-y-2">
                {similarData.similar.map((s) => (
                  <Link
                    key={s.run_id}
                    href={`/runs/${s.run_id}`}
                    className="block text-xs border border-d-border rounded-lg p-2.5 hover:border-d-border-hi hover:bg-d-surface-hi transition-colors"
                  >
                    <div className="flex justify-between mb-1">
                      <span className="font-mono text-d-gold">{shortId(s.run_id)}</span>
                      <span className="text-d-faint">{(s.similarity * 100).toFixed(0)}% match</span>
                    </div>
                    {s.pathology_types.length > 0 && (
                      <div className="text-d-faint">{s.pathology_types.join(", ")}</div>
                    )}
                  </Link>
                ))}
              </div>
            </SectionCard>
          )}
        </div>
      </div>
    </div>
  );
}
