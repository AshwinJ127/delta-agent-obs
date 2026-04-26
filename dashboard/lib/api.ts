import { RunDetail, RunListResponse, AgentSummary, AgentBaseline, SimilarRunsResponse, AgentMetricsResponse, SignalStrengthResponse } from "./types";

const BACKEND = process.env.BACKEND_URL ?? "http://localhost:8000";

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${BACKEND}${path}`, { cache: "no-store" });
  if (!res.ok) throw new Error(`API error ${res.status} for ${path}`);
  return res.json() as Promise<T>;
}

export async function listRuns(agentId: string, limit = 50, offset = 0): Promise<RunListResponse> {
  return get<RunListResponse>(
    `/runs?agent_id=${encodeURIComponent(agentId)}&limit=${limit}&offset=${offset}`
  );
}

export async function getRun(runId: string): Promise<RunDetail> {
  return get<RunDetail>(`/runs/${encodeURIComponent(runId)}`);
}

export async function listAgents(): Promise<AgentSummary[]> {
  return get<AgentSummary[]>("/agents");
}

export async function getAgentBaseline(agentId: string): Promise<AgentBaseline> {
  return get<AgentBaseline>(`/agents/${encodeURIComponent(agentId)}/baseline`);
}

export async function getSimilarRuns(runId: string, limit = 5): Promise<SimilarRunsResponse> {
  return get<SimilarRunsResponse>(`/runs/${encodeURIComponent(runId)}/similar?limit=${limit}`);
}

export async function getAgentMetrics(agentId: string, limit = 100): Promise<AgentMetricsResponse> {
  return get<AgentMetricsResponse>(`/agents/${encodeURIComponent(agentId)}/metrics?limit=${limit}`);
}

export async function getSignalStrength(agentId: string): Promise<SignalStrengthResponse> {
  return get<SignalStrengthResponse>(`/agents/${encodeURIComponent(agentId)}/signal_strength`);
}
