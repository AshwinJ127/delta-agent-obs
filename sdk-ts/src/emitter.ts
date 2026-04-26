import type { AgentEvent } from "./events.js";

export class Emitter {
  private queue: AgentEvent[] = [];
  private timer: ReturnType<typeof setTimeout> | null = null;

  constructor(private endpoint: string, private batchSize = 50) {}

  emit(event: AgentEvent): void {
    this.queue.push(event);
    if (!this.timer) {
      this.timer = setTimeout(() => { this.timer = null; this.flush(); }, 100);
    }
  }

  async flush(): Promise<void> {
    if (this.timer) { clearTimeout(this.timer); this.timer = null; }
    const items = this.queue.splice(0);
    for (let i = 0; i < items.length; i += this.batchSize) {
      await this.sendBatch(items.slice(i, i + this.batchSize));
    }
  }

  private async sendBatch(events: AgentEvent[]): Promise<void> {
    for (let attempt = 0; attempt < 3; attempt++) {
      try {
        const res = await fetch(`${this.endpoint}/ingest/events`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ events }),
        });
        if (res.ok) return;
      } catch {}
      await new Promise(r => setImmediate(r));
    }
    // silently drop after 3 failures
  }
}
