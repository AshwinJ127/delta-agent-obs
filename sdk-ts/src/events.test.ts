import { test } from "node:test";
import assert from "node:assert/strict";
import type {
  RunStartEvent,
  LLMCallEvent,
  ToolCallEvent,
  RetryEvent,
  RunEndEvent,
  AgentEvent,
} from "./events.js";

test("RunStartEvent has required fields", () => {
  const event: RunStartEvent = {
    event_type: "run_start",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 1,
    timestamp: "2026-04-19T12:00:00Z",
  };
  assert.equal(event.event_type, "run_start");
  assert.equal(event.run_id, "run-123");
  assert.equal(event.agent_id, "agent-456");
  assert.equal(event.sequence_num, 1);
  assert.equal(event.timestamp, "2026-04-19T12:00:00Z");
});

test("RunStartEvent accepts optional fields", () => {
  const event: RunStartEvent = {
    event_type: "run_start",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 1,
    timestamp: "2026-04-19T12:00:00Z",
    initial_prompt: "What is 2+2?",
    agent_version: "1.0.0",
    metadata: { source: "test" },
  };
  assert.equal(event.initial_prompt, "What is 2+2?");
  assert.equal(event.agent_version, "1.0.0");
  assert.deepEqual(event.metadata, { source: "test" });
});

test("LLMCallEvent has required fields", () => {
  const event: LLMCallEvent = {
    event_type: "llm_call",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 2,
    timestamp: "2026-04-19T12:00:01Z",
  };
  assert.equal(event.event_type, "llm_call");
  assert.equal(event.run_id, "run-123");
});

test("LLMCallEvent accepts optional fields", () => {
  const event: LLMCallEvent = {
    event_type: "llm_call",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 2,
    timestamp: "2026-04-19T12:00:01Z",
    model: "claude-3-sonnet",
    prompt_tokens: 100,
    completion_tokens: 50,
    latency_ms: 1200,
    success: true,
  };
  assert.equal(event.model, "claude-3-sonnet");
  assert.equal(event.prompt_tokens, 100);
  assert.equal(event.completion_tokens, 50);
  assert.equal(event.latency_ms, 1200);
  assert.equal(event.success, true);
});

test("ToolCallEvent requires tool_name", () => {
  const event: ToolCallEvent = {
    event_type: "tool_call",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 3,
    timestamp: "2026-04-19T12:00:02Z",
    tool_name: "search",
  };
  assert.equal(event.tool_name, "search");
  assert.equal(event.event_type, "tool_call");
});

test("ToolCallEvent accepts optional fields", () => {
  const event: ToolCallEvent = {
    event_type: "tool_call",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 3,
    timestamp: "2026-04-19T12:00:02Z",
    tool_name: "search",
    inputs: { query: "typescript" },
    output: { results: [] },
    latency_ms: 500,
    success: true,
  };
  assert.deepEqual(event.inputs, { query: "typescript" });
  assert.deepEqual(event.output, { results: [] });
  assert.equal(event.latency_ms, 500);
  assert.equal(event.success, true);
});

test("RetryEvent has required fields", () => {
  const event: RetryEvent = {
    event_type: "retry",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 4,
    timestamp: "2026-04-19T12:00:03Z",
    retry_count: 1,
  };
  assert.equal(event.event_type, "retry");
  assert.equal(event.retry_count, 1);
});

test("RetryEvent accepts optional reason", () => {
  const event: RetryEvent = {
    event_type: "retry",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 4,
    timestamp: "2026-04-19T12:00:03Z",
    retry_count: 2,
    reason: "timeout",
  };
  assert.equal(event.reason, "timeout");
});

test("RunEndEvent requires status", () => {
  const event: RunEndEvent = {
    event_type: "run_end",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 5,
    timestamp: "2026-04-19T12:00:04Z",
    status: "completed",
  };
  assert.equal(event.status, "completed");
  assert.equal(event.event_type, "run_end");
});

test("RunEndEvent accepts all status values", () => {
  const completed: RunEndEvent = {
    event_type: "run_end",
    run_id: "run-1",
    agent_id: "agent-1",
    sequence_num: 1,
    timestamp: "2026-04-19T12:00:00Z",
    status: "completed",
  };
  assert.equal(completed.status, "completed");

  const errored: RunEndEvent = {
    event_type: "run_end",
    run_id: "run-2",
    agent_id: "agent-2",
    sequence_num: 1,
    timestamp: "2026-04-19T12:00:00Z",
    status: "errored",
  };
  assert.equal(errored.status, "errored");

  const timedOut: RunEndEvent = {
    event_type: "run_end",
    run_id: "run-3",
    agent_id: "agent-3",
    sequence_num: 1,
    timestamp: "2026-04-19T12:00:00Z",
    status: "timed_out",
  };
  assert.equal(timedOut.status, "timed_out");
});

test("RunEndEvent accepts optional fields", () => {
  const event: RunEndEvent = {
    event_type: "run_end",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 5,
    timestamp: "2026-04-19T12:00:04Z",
    status: "completed",
    duration_ms: 5000,
    total_tokens: 500,
    total_tool_calls: 3,
    total_llm_calls: 2,
  };
  assert.equal(event.duration_ms, 5000);
  assert.equal(event.total_tokens, 500);
  assert.equal(event.total_tool_calls, 3);
  assert.equal(event.total_llm_calls, 2);
});

test("AgentEvent union accepts RunStartEvent", () => {
  const event: AgentEvent = {
    event_type: "run_start",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 1,
    timestamp: "2026-04-19T12:00:00Z",
  };
  assert.equal(event.event_type, "run_start");
});

test("AgentEvent union accepts LLMCallEvent", () => {
  const event: AgentEvent = {
    event_type: "llm_call",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 2,
    timestamp: "2026-04-19T12:00:01Z",
  };
  assert.equal(event.event_type, "llm_call");
});

test("AgentEvent union accepts ToolCallEvent", () => {
  const event: AgentEvent = {
    event_type: "tool_call",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 3,
    timestamp: "2026-04-19T12:00:02Z",
    tool_name: "search",
  };
  assert.equal(event.event_type, "tool_call");
});

test("AgentEvent union accepts RetryEvent", () => {
  const event: AgentEvent = {
    event_type: "retry",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 4,
    timestamp: "2026-04-19T12:00:03Z",
    retry_count: 1,
  };
  assert.equal(event.event_type, "retry");
});

test("AgentEvent union accepts RunEndEvent", () => {
  const event: AgentEvent = {
    event_type: "run_end",
    run_id: "run-123",
    agent_id: "agent-456",
    sequence_num: 5,
    timestamp: "2026-04-19T12:00:04Z",
    status: "completed",
  };
  assert.equal(event.event_type, "run_end");
});
