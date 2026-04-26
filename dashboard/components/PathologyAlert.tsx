import { Pathology } from "@/lib/types";
import { severityBadgeClass } from "@/lib/utils";

const severityBorderMap: Record<string, string> = {
  watch: "border-sky-900/50 bg-sky-950/15",
  warning: "border-amber-900/50 bg-amber-950/15",
  alert: "border-orange-900/50 bg-orange-950/15",
  critical: "border-red-900/50 bg-red-950/15",
};

export function PathologyAlert({ p }: { p: Pathology }) {
  const borderClass = severityBorderMap[p.severity] ?? "border-d-border bg-d-surface";
  return (
    <div className={`border rounded-lg p-3.5 ${borderClass}`}>
      <div className="flex items-center gap-2 mb-2">
        <span className={`text-[11px] font-semibold px-1.5 py-0.5 rounded ${severityBadgeClass(p.severity)}`}>
          {p.severity}
        </span>
        <span className="text-xs font-mono text-d-muted">{p.pathology_type}</span>
      </div>
      <p className="text-xs text-d-text mb-2 leading-relaxed">{p.description}</p>
      <p className="text-xs text-d-faint leading-relaxed">
        <span className="text-d-muted font-medium">Fix: </span>{p.remediation}
      </p>
    </div>
  );
}
