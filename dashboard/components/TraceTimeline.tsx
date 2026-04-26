import { TraceEvent } from "@/lib/types";
import { formatDuration } from "@/lib/utils";

function eventLabel(e: TraceEvent): string {
  if (e.event_type === "tool_call") return e.tool_name ?? "tool";
  if (e.event_type === "llm_call") return e.model ? `llm · ${e.model.split("/").pop()}` : "llm";
  if (e.event_type === "retry") return "retry";
  if (e.event_type === "run_start") return "run start";
  if (e.event_type === "run_end") return "run end";
  return e.event_type;
}

function eventDotClass(e: TraceEvent): string {
  if (e.event_type === "run_start") return "bg-d-border-hi";
  if (e.event_type === "run_end") return "bg-d-border-hi";
  if (e.event_type === "llm_call") return "bg-d-purple";
  if (e.event_type === "retry") return "bg-orange-500";
  if (e.success === false) return "bg-red-500";
  return "bg-emerald-500";
}

function eventTag(e: TraceEvent): string {
  if (e.event_type === "tool_call") return "tool";
  if (e.event_type === "llm_call") return "llm";
  if (e.event_type === "retry") return "retry";
  return "";
}

const tagColors: Record<string, string> = {
  tool: "text-emerald-500 bg-emerald-950/40 border border-emerald-900/40",
  llm: "text-d-purple-hi bg-d-surface border border-d-border-hi",
  retry: "text-orange-400 bg-orange-950/40 border border-orange-900/40",
};

export function TraceTimeline({ events }: { events: TraceEvent[] }) {
  const sorted = [...events].sort((a, b) => a.sequence_num - b.sequence_num);
  return (
    <div className="space-y-0">
      {sorted.map((e, idx) => {
        const tag = eventTag(e);
        const isLast = idx === sorted.length - 1;
        return (
          <div key={e.sequence_num} className="flex items-stretch gap-3">
            <div className="flex flex-col items-center w-4 flex-shrink-0">
              <div className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${eventDotClass(e)}`} />
              {!isLast && <div className="w-px flex-1 bg-d-border mt-1" />}
            </div>
            <div className={`${isLast ? "pb-0" : "pb-3"} min-w-0 flex-1`}>
              <div className="flex items-center gap-2 flex-wrap">
                {tag && (
                  <span className={`text-[10px] font-medium px-1 py-0.5 rounded ${tagColors[tag]}`}>
                    {tag}
                  </span>
                )}
                <span className="text-sm text-d-text font-mono">{eventLabel(e)}</span>
                {e.latency_ms != null && (
                  <span className="text-xs text-d-faint">{formatDuration(e.latency_ms)}</span>
                )}
                {e.prompt_tokens != null && (
                  <span className="text-xs text-d-faint">{e.prompt_tokens + (e.completion_tokens ?? 0)} tok</span>
                )}
                {e.success === false && (
                  <span className="text-[11px] text-red-400 bg-red-950/40 px-1.5 py-0.5 rounded border border-red-900/40">failed</span>
                )}
              </div>
              {e.error && (
                <p className="text-xs text-red-400/70 mt-0.5 font-mono">{e.error}</p>
              )}
              {e.event_type === "run_start" && e.initial_prompt && (
                <p className="text-xs text-d-faint mt-0.5 truncate max-w-sm">{e.initial_prompt}</p>
              )}
              {e.event_type === "retry" && e.reason && (
                <p className="text-xs text-d-faint mt-0.5">{e.reason}</p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}
