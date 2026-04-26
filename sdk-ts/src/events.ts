export interface BaseEvent {
  event_type: string;
  run_id: string;
  agent_id: string;
  sequence_num: number;
  timestamp: string;  // ISO8601 UTC
}

export interface RunStartEvent extends BaseEvent {
  event_type: "run_start";
  initial_prompt?: string;
  agent_version?: string;
  metadata?: Record<string, unknown>;
}

export interface LLMCallEvent extends BaseEvent {
  event_type: "llm_call";
  model?: string;
  prompt_tokens?: number;
  completion_tokens?: number;
  latency_ms?: number;
  success?: boolean;
  error?: string;
}

export interface ToolCallEvent extends BaseEvent {
  event_type: "tool_call";
  tool_name: string;
  inputs?: unknown;
  output?: unknown;
  latency_ms?: number;
  success?: boolean;
  error?: string;
}

export interface RetryEvent extends BaseEvent {
  event_type: "retry";
  retry_count: number;
  reason?: string;
}

export interface RunEndEvent extends BaseEvent {
  event_type: "run_end";
  status: "completed" | "errored" | "timed_out";
  duration_ms?: number;
  total_tokens?: number;
  total_tool_calls?: number;
  total_llm_calls?: number;
}

export type AgentEvent = RunStartEvent | LLMCallEvent | ToolCallEvent | RetryEvent | RunEndEvent;
