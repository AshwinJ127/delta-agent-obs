import Link from "next/link";
import { getAgentMetrics } from "@/lib/api";

function MiniChart({
  values,
  label,
  color = "#34d399",
  formatter = (v: number) => v.toFixed(1),
}: {
  values: (number | null)[];
  label: string;
  color?: string;
  formatter?: (v: number) => string;
}) {
  const nums = values.filter((v): v is number => v !== null);
  const latest = nums[nums.length - 1];

  if (nums.length < 2) {
    return (
      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
        <div className="text-xs text-zinc-500 mb-1">{label}</div>
        <div className="text-xs text-zinc-700 h-20 flex items-center">Not enough data</div>
      </div>
    );
  }

  const min = Math.min(...nums);
  const max = Math.max(...nums);
  const range = max - min || 1;
  const W = 300, H = 64, pad = 2;
  const points = nums
    .map((v, i) => {
      const x = pad + (i / (nums.length - 1)) * (W - 2 * pad);
      const y = pad + ((max - v) / range) * (H - 2 * pad);
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  const areaPoints = `${pad},${H} ` + points + ` ${W - pad},${H}`;

  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-5">
      <div className="flex items-baseline justify-between mb-3">
        <div className="text-xs text-zinc-500">{label}</div>
        {latest != null && (
          <div className="text-sm font-semibold tabular-nums" style={{ color }}>
            {formatter(latest)}
          </div>
        )}
      </div>
      <svg width={W} height={H} className="overflow-visible w-full" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none">
        <defs>
          <linearGradient id={`grad-${label.replace(/\s/g, "")}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.15" />
            <stop offset="100%" stopColor={color} stopOpacity="0" />
          </linearGradient>
        </defs>
        <polygon points={areaPoints} fill={`url(#grad-${label.replace(/\s/g, "")})`} />
        <polyline points={points} fill="none" stroke={color} strokeWidth="1.5" strokeLinejoin="round" />
        {/* latest value dot */}
        {(() => {
          const lastIdx = nums.length - 1;
          const x = pad + (lastIdx / (nums.length - 1)) * (W - 2 * pad);
          const y = pad + ((max - nums[lastIdx]) / range) * (H - 2 * pad);
          return <circle cx={x} cy={y} r="2.5" fill={color} />;
        })()}
      </svg>
      <div className="flex justify-between text-[10px] text-zinc-700 mt-2">
        <span>min {formatter(min)}</span>
        <span>max {formatter(max)}</span>
      </div>
    </div>
  );
}

export default async function AgentMetricsPage({ params }: { params: Promise<{ agentId: string }> }) {
  const { agentId } = await params;
  const decoded = decodeURIComponent(agentId);
  const { data } = await getAgentMetrics(decoded);

  return (
    <div>
      <div className="mb-6">
        <Link
          href={`/agents/${agentId}`}
          className="text-xs text-zinc-600 hover:text-zinc-400 transition-colors"
        >
          ← {decoded}
        </Link>
        <div className="mt-2">
          <h1 className="font-mono text-lg font-semibold text-zinc-100">{decoded}</h1>
          <p className="text-sm text-zinc-500 mt-0.5">Longitudinal metrics across {data.length} runs</p>
        </div>
      </div>

      {data.length < 5 ? (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-8 text-center">
          <p className="text-sm text-zinc-500">Need at least 5 runs to show trends. {5 - data.length} more to go.</p>
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-4">
          <MiniChart
            values={data.map((d) => d.duration_ms)}
            label="Duration"
            color="#34d399"
            formatter={(v) => v < 60000 ? `${(v / 1000).toFixed(1)}s` : `${(v / 60000).toFixed(1)}m`}
          />
          <MiniChart
            values={data.map((d) => d.total_tokens)}
            label="Total Tokens"
            color="#818cf8"
            formatter={(v) => v >= 1000 ? `${(v / 1000).toFixed(1)}k` : String(v)}
          />
          <MiniChart
            values={data.map((d) => d.retry_rate)}
            label="Retry Rate"
            color="#fbbf24"
            formatter={(v) => `${(v * 100).toFixed(1)}%`}
          />
          <MiniChart
            values={data.map((d) => d.tool_error_rate)}
            label="Tool Error Rate"
            color="#f87171"
            formatter={(v) => `${(v * 100).toFixed(1)}%`}
          />
          <MiniChart
            values={data.map((d) => d.drift_score)}
            label="Drift Score"
            color="#a78bfa"
            formatter={(v) => v.toFixed(3)}
          />
          <MiniChart
            values={data.map((d) => d.anomaly_count)}
            label="Anomaly Count"
            color="#fb923c"
            formatter={(v) => v.toFixed(0)}
          />
        </div>
      )}
    </div>
  );
}
