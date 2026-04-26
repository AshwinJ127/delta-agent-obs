import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { AgentObsClient } from "./client.js";

type Req = { url: string; body: { events: unknown[] } };
let reqs: Req[] = [];

globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  reqs.push({ url: input.toString(), body: JSON.parse(init!.body as string) });
  return { ok: true, status: 200 } as Response;
};

beforeEach(() => { reqs = []; });

test("run() emits run_start then run_end on success", async () => {
  const client = new AgentObsClient({ agentId: "agent1" });
  await client.run("hello", async () => {});
  assert.equal(reqs.length, 1);
  const events = reqs[0].body.events as Array<{ event_type: string }>;
  assert.equal(events.length, 2);
  assert.equal(events[0].event_type, "run_start");
  assert.equal(events[1].event_type, "run_end");
});

test("run() returns fn result", async () => {
  const client = new AgentObsClient({ agentId: "agent1" });
  const result = await client.run("hello", async () => 42);
  assert.equal(result, 42);
});

test("run() emits run_end with errored status on throw", async () => {
  const client = new AgentObsClient({ agentId: "agent1" });
  const err = new Error("boom");
  await assert.rejects(
    () => client.run("hello", async () => { throw err; }),
    (e: Error) => e === err,
  );
  const events = reqs[0].body.events as Array<{ event_type: string; status?: string }>;
  const runEnd = events.find(e => e.event_type === "run_end");
  assert.ok(runEnd);
  assert.equal(runEnd.status, "errored");
});

test("sequence numbers increment", async () => {
  const client = new AgentObsClient({ agentId: "agent1" });
  await client.run("hello", async (ctx) => {
    ctx.recordToolCall({ toolName: "myTool" });
  });
  const events = reqs[0].body.events as Array<{ event_type: string; sequence_num: number }>;
  const runStart = events.find(e => e.event_type === "run_start")!;
  const toolCall = events.find(e => e.event_type === "tool_call")!;
  const runEnd = events.find(e => e.event_type === "run_end")!;
  assert.equal(runStart.sequence_num, 0);
  assert.equal(toolCall.sequence_num, 1);
  assert.equal(runEnd.sequence_num, 2);
});

test("redactContent hashes prompt", async () => {
  const client = new AgentObsClient({ agentId: "agent1", redactContent: true });
  const prompt = "my secret prompt";
  await client.run(prompt, async () => {});
  const events = reqs[0].body.events as Array<{ event_type: string; initial_prompt?: string }>;
  const runStart = events.find(e => e.event_type === "run_start")!;
  assert.ok(runStart.initial_prompt);
  assert.notEqual(runStart.initial_prompt, prompt);
  // hex hash is 64 chars
  assert.match(runStart.initial_prompt, /^[0-9a-f]{64}$/);
});
