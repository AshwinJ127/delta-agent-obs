# Delta - Agent Observability

**Know your agents.**

Delta is a behavioral observability platform for AI agents. Instrument any agent with one SDK call and get drift detection, anomaly scoring, fatigue tracking, and process conformance - surfaced in a real-time dashboard.

![Delta thumbnail](thumbnail.jpg)

---

## The Problem

Every team is shipping AI agents. But the moment an agent goes live, it becomes a black box. Token usage spikes. Tool calls fail silently. Behavior drifts run to run. You find out from a user, not a dashboard.

There's Datadog for APIs and Sentry for errors, but nothing purpose-built for the way AI agents actually fail - across multi-step reasoning, tool use, and emergent behavioral patterns.

## What Delta Does

Delta tracks every run of your agent and computes:

| Signal | What it measures |
|---|---|
| **Drift** | Cosine similarity between each run's behavioral fingerprint and the agent's rolling baseline |
| **Anomaly scoring** | Z-score baselines per metric (duration, tokens, tool calls, error rate) |
| **Fatigue** | Linear regression over a 14-day window to detect gradual degradation |
| **Conformance** | Markov chain model over tool call sequences to catch agents going off-script |
| **Severity** | Weighted aggregation → normal / watch / warning / alert / critical |

Signal layers activate progressively as more run data accumulates, so you get meaningful analysis from run 1 and deeper insight as the baseline grows.

---

## Architecture

```
┌─────────────┐     events      ┌──────────────┐     assemble     ┌──────────────┐
│  Your Agent │ ──────────────▶ │  FastAPI API  │ ───────────────▶ │  Assembler   │
│  + SDK      │                 │  /ingest      │                  │  + Analysis  │
└─────────────┘                 └──────────────┘                  └──────┬───────┘
                                                                          │
                                                                    PostgreSQL
                                                                          │
                                                                   ┌──────▼───────┐
                                                                   │  Next.js     │
                                                                   │  Dashboard   │
                                                                   └──────────────┘
```

**Stack:** Python · FastAPI · PostgreSQL · SQLAlchemy · Next.js 16 · TypeScript · Tailwind CSS · Anthropic Claude API

---

## Quick Start

### 1. Start the backend

```bash
docker compose up -d        # starts PostgreSQL
cd backend
pip install -e .
alembic upgrade head
uvicorn app.main:app --reload
```

### 2. Instrument your agent

```python
from agent_obs import AgentObsClient

obs = AgentObsClient(agent_id="my-agent", endpoint="http://localhost:8000")

with obs.run("summarize this document") as ctx:
    # your agent loop
    response = llm.call(prompt)
    ctx.record_llm_call(
        model="claude-sonnet-4-6",
        prompt_tokens=response.usage.input_tokens,
        completion_tokens=response.usage.output_tokens,
        latency_ms=latency,
        success=True,
    )

    tool_output, success = run_tool(tool_name, inputs)
    ctx.record_tool_call(
        tool_name=tool_name,
        inputs=inputs,
        output=tool_output,
        latency_ms=latency,
        success=success,
    )

obs.flush()
```

### 3. Start the dashboard

```bash
cd dashboard
npm install
npm run dev
# open http://localhost:3000
```

---

## SDK Reference

### `AgentObsClient(agent_id, endpoint, agent_version)`

| Method | Description |
|---|---|
| `obs.run(task)` | Context manager - emits `run_start` on enter, `run_end` on exit |
| `ctx.record_llm_call(...)` | Record an LLM call with token counts and latency |
| `ctx.record_tool_call(...)` | Record a tool call with inputs, output, and success flag |
| `ctx.record_retry(retry_count, reason)` | Record a retry event |
| `obs.flush()` | Flush buffered events to the backend (call in `finally`) |

A TypeScript SDK is also available in `sdk-ts/`.

---

## Event Schema

Events are posted to `POST /ingest/events` as JSON. Five event types:

```
run_start    - agent_id, agent_version, timestamp, metadata
llm_call     - model, prompt_tokens, completion_tokens, latency_ms, success
tool_call    - tool_name, inputs, output, latency_ms, success
retry        - retry_count, reason
run_end      - status, duration_ms, total_tokens, total_tool_calls, total_llm_calls
```

---

## Analysis Pipeline

After a run is assembled, Delta runs five analysis layers in sequence:

1. **Baseline scoring** - compares each metric to the agent's rolling mean/stddev, producing per-metric z-scores
2. **Feature vectorization** - builds a 6-dimensional normalized vector: `[duration_ms, total_tokens, total_tool_calls, retry_rate, tool_error_rate, tool_latency_mean_ms]`
3. **Drift detection** - cosine distance between the run vector and the mean of recent run vectors, excluding zero-magnitude vectors
4. **Fatigue tracking** - linear regression gradient per metric over the last 14 days of runs
5. **Conformance scoring** - Laplace-smoothed Markov bigram model over tool call sequences, normalized via sigmoid

All scores feed into the aggregator:

```
severity = 0.40 × pathology + 0.25 × baseline + 0.15 × drift + 0.10 × fatigue + 0.10 × conformance
```

---

## Repo Structure

```
backend/            FastAPI app, analysis pipeline, assembler
  app/
    analysis/       drift, fatigue, conformance, vectors, aggregator
    ingestion.py    event ingestion
    assembler.py    run assembly + full analysis pipeline
  tests/            127 tests, pytest
sdk/                Python SDK (agent_obs)
sdk-ts/             TypeScript SDK
dashboard/          Next.js dashboard
coding-agent/       Example Claude coding agent instrumented with the SDK
web-search-agent/   Example research agent instrumented with the SDK
scripts/            run_batch.py (batch runner + cost calculator), recompute_runs.py
```

---

## Running Tests

```bash
cd backend
pytest tests/ -q
# 127 passed
```

Tests run against a dedicated `agentobs_test` database - production data is never touched.

---

## Example Agents

Two fully instrumented example agents are included:

**Coding agent** (`coding-agent/agent.py`) - Claude-powered agent that writes, tests, and verifies Python code using file and shell tools.

**Web search agent** (`web-search-agent/agent.py`) - Research agent with `web_search`, `fetch_page`, `extract_facts`, and `save_notes` tools.

Run a batch of both:

```bash
ANTHROPIC_API_KEY=sk-... python scripts/run_batch.py --coding 5 --search 5
```

Prints a cost summary table after completion.

---

## License

MIT - see [LICENSE](LICENSE).
