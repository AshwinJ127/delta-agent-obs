import { Emitter } from "./emitter.js";
import type { AgentEvent } from "./events.js";

export interface ClientOptions {
  agentId: string;
  endpoint?: string;        // default "http://localhost:8000"
  agentVersion?: string;
  redactContent?: boolean;  // if true, SHA-256 hash prompt before emitting
}

export class RunContext {
  constructor(
    private emitter: Emitter,
    private runId: string,
    private agentId: string,
    private nextSeq: () => number,
  ) {}

  recordLlmCall(opts: {
    model?: string; promptTokens?: number; completionTokens?: number;
    latencyMs?: number; success?: boolean; error?: string;
  }): void {
    this.emitter.emit({
      event_type: "llm_call", run_id: this.runId, agent_id: this.agentId,
      sequence_num: this.nextSeq(), timestamp: new Date().toISOString(),
      model: opts.model, prompt_tokens: opts.promptTokens,
      completion_tokens: opts.completionTokens, latency_ms: opts.latencyMs,
      success: opts.success, error: opts.error,
    });
  }

  recordToolCall(opts: {
    toolName: string; inputs?: unknown; output?: unknown;
    latencyMs?: number; success?: boolean; error?: string;
  }): void {
    this.emitter.emit({
      event_type: "tool_call", run_id: this.runId, agent_id: this.agentId,
      sequence_num: this.nextSeq(), timestamp: new Date().toISOString(),
      tool_name: opts.toolName, inputs: opts.inputs, output: opts.output,
      latency_ms: opts.latencyMs, success: opts.success, error: opts.error,
    });
  }

  recordRetry(opts: { retryCount: number; reason?: string }): void {
    this.emitter.emit({
      event_type: "retry", run_id: this.runId, agent_id: this.agentId,
      sequence_num: this.nextSeq(), timestamp: new Date().toISOString(),
      retry_count: opts.retryCount, reason: opts.reason,
    });
  }
}

export class AgentObsClient {
  private emitter: Emitter;

  constructor(private opts: ClientOptions) {
    this.emitter = new Emitter(opts.endpoint ?? "http://localhost:8000");
  }

  async run<T>(
    prompt: string,
    fn: (ctx: RunContext) => Promise<T>,
    metadata?: Record<string, unknown>,
  ): Promise<T> {
    const runId = crypto.randomUUID();
    let seq = 0;
    const nextSeq = () => seq++;

    const resolvedPrompt = this.opts.redactContent
      ? await hashString(prompt)
      : prompt;

    this.emitter.emit({
      event_type: "run_start", run_id: runId, agent_id: this.opts.agentId,
      sequence_num: nextSeq(), timestamp: new Date().toISOString(),
      initial_prompt: resolvedPrompt, agent_version: this.opts.agentVersion,
      metadata,
    });

    const ctx = new RunContext(this.emitter, runId, this.opts.agentId, nextSeq);
    let result: T;
    try {
      result = await fn(ctx);
    } catch (err) {
      this.emitter.emit({
        event_type: "run_end", run_id: runId, agent_id: this.opts.agentId,
        sequence_num: nextSeq(), timestamp: new Date().toISOString(),
        status: "errored",
      });
      await this.emitter.flush();
      throw err;
    }

    this.emitter.emit({
      event_type: "run_end", run_id: runId, agent_id: this.opts.agentId,
      sequence_num: nextSeq(), timestamp: new Date().toISOString(),
      status: "completed",
    });
    await this.emitter.flush();
    return result;
  }
}

async function hashString(s: string): Promise<string> {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return Array.from(new Uint8Array(buf)).map(b => b.toString(16).padStart(2, "0")).join("");
}
