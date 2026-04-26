export type Severity = "watch" | "warning" | "alert" | "critical";

export interface Pathology {
  pathology_type: string;
  severity: Severity;
  description: string;
  remediation: string;
}

export interface TraceEvent {
  event_type: "run_start" | "run_end" | "llm_call" | "tool_call" | "retry";
  sequence_num: number;
  timestamp: string;
  model?: string;
  prompt_tokens?: number;
  completion_tokens?: number;
  latency_ms?: number;
  tool_name?: string;
  inputs?: unknown;
  output?: unknown;
  success?: boolean;
  error?: string;
  retry_count?: number;
  reason?: string;
  initial_prompt?: string;
  agent_version?: string;
  status?: string;
  duration_ms?: number;
  total_tokens?: number;
  total_tool_calls?: number;
  total_llm_calls?: number;
}

export interface RunSummary {
  run_id: string;
  agent_id: string;
  agent_version: string | null;
  status: string;
  started_at: string | null;
  ended_at: string | null;
  duration_ms: number | null;
  total_tokens: number;
  total_tool_calls: number;
  total_llm_calls: number;
  drift_score: number | null;
  is_fatigued: boolean;
  conformance_score: number | null;
  severity_score: number | null;
  severity_tier: string;
}

export interface FatigueData {
  gradients: Record<string, number>;
  fatigued_metrics: string[];
  is_fatigued: boolean;
  run_count: number;
}

export interface BaselineMetric {
  mean: number;
  stddev: number;
  sample_count: number;
}

export interface AgentBaseline {
  agent_id: string;
  metrics: Record<string, BaselineMetric>;
}

export interface RunDetail extends RunSummary {
  metadata: Record<string, unknown>;
  raw_events: TraceEvent[];
  features: Record<string, unknown>;
  pathologies: Pathology[];
  baseline_scores: Record<string, number>;
  fatigue_data: FatigueData | null;
}

export interface RunListResponse {
  total: number;
  runs: RunSummary[];
}

export interface AgentSummary {
  agent_id: string;
  total_runs: number;
  latest_run_at: string | null;
  error_rate: number;
  has_active_pathologies: boolean;
  baseline_anomaly_count: number;
  worst_severity_tier: string;
}

export interface SimilarRun {
  run_id: string;
  similarity: number;
  status: string;
  started_at: string | null;
  pathology_types: string[];
}

export interface SimilarRunsResponse {
  run_id: string;
  similar: SimilarRun[];
}

export interface MetricDataPoint {
  run_id: string;
  created_at: string | null;
  status: string;
  duration_ms: number | null;
  total_tokens: number | null;
  total_tool_calls: number | null;
  retry_rate: number | null;
  tool_error_rate: number | null;
  drift_score: number | null;
  is_fatigued: boolean;
  anomaly_count: number;
}

export interface AgentMetricsResponse {
  agent_id: string;
  data: MetricDataPoint[];
}

export interface SignalLayer {
  name: string;
  track: number;
  threshold: number;
  active: boolean;
  description: string;
}

export interface SignalStrengthResponse {
  agent_id: string;
  run_count: number;
  layers: SignalLayer[];
  next_activation_at: number | null;
  runs_until_next: number;
}
