import { test, beforeEach } from "node:test";
import assert from "node:assert/strict";
import { Emitter } from "./emitter.js";
import type { RunStartEvent } from "./events.js";

const makeEvent = (seq: number): RunStartEvent => ({
  event_type: "run_start", run_id: "r1", agent_id: "a1",
  sequence_num: seq, timestamp: new Date().toISOString(),
});

type Req = { url: string; body: { events: unknown[] } };
let reqs: Req[] = [];
let responses: Array<{ ok: boolean }> = [];

globalThis.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
  reqs.push({ url: input.toString(), body: JSON.parse(init!.body as string) });
  const r = responses.shift() ?? { ok: true };
  return { ok: r.ok, status: r.ok ? 200 : 500 } as Response;
};

beforeEach(() => { reqs = []; responses = []; });

test("emit queues events", () => {
  const e = new Emitter("http://localhost:8000");
  e.emit(makeEvent(0));
  e.emit(makeEvent(1));
  assert.equal((e as unknown as { queue: unknown[] }).queue.length, 2);
});

test("flush drains queue", async () => {
  const e = new Emitter("http://localhost:8000");
  e.emit(makeEvent(0));
  await e.flush();
  assert.equal((e as unknown as { queue: unknown[] }).queue.length, 0);
});

test("flush sends correct payload", async () => {
  const e = new Emitter("http://localhost:8000");
  e.emit(makeEvent(0));
  await e.flush();
  assert.equal(reqs.length, 1);
  assert.equal(reqs[0].url, "http://localhost:8000/ingest/events");
  assert.equal((reqs[0].body.events as unknown[]).length, 1);
});

test("batching splits into multiple requests", async () => {
  const e = new Emitter("http://localhost:8000", 3);
  for (let i = 0; i < 4; i++) e.emit(makeEvent(i));
  await e.flush();
  assert.equal(reqs.length, 2);
  assert.equal((reqs[0].body.events as unknown[]).length, 3);
  assert.equal((reqs[1].body.events as unknown[]).length, 1);
});

test("retries on failure then succeeds", async () => {
  responses = [{ ok: false }, { ok: false }, { ok: true }];
  const e = new Emitter("http://localhost:8000");
  e.emit(makeEvent(0));
  await e.flush();
  assert.equal(reqs.length, 3);
});

test("silently drops after 3 failures", async () => {
  responses = [{ ok: false }, { ok: false }, { ok: false }];
  const e = new Emitter("http://localhost:8000");
  e.emit(makeEvent(0));
  await e.flush(); // must not throw
  assert.equal(reqs.length, 3);
});
