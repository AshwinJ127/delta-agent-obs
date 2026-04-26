import { severityBadgeClass } from "@/lib/utils";

export function SeverityBadge({ severity }: { severity: string }) {
  return (
    <span className={`text-[11px] font-semibold px-1.5 py-0.5 rounded ${severityBadgeClass(severity)}`}>
      {severity}
    </span>
  );
}
