"""
Batch runner: 15 coding agent runs + 15 web search agent runs.
Tracks token usage and calculates cost.

Usage:
    cd /path/to/agent-analysis
    python scripts/run_batch.py

Flags:
    --coding N       Number of coding runs (default 15)
    --search N       Number of search runs (default 15)
    --prior-spend F  Prior spend to show in totals (default 3.78)
"""
import argparse
import importlib.util
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).parent.parent
sys.path.insert(0, str(BASE / "sdk"))
sys.path.insert(0, str(BASE / "backend"))

# claude-sonnet-4-6 pricing (USD per million tokens)
INPUT_PRICE_PER_M  = 3.00
OUTPUT_PRICE_PER_M = 15.00

CODING_TASKS = [
    "implement a binary search tree with insert, search, and in-order traversal",
    "write a LRU cache class with get and put operations in O(1) time",
    "implement a thread-safe producer-consumer queue using Python threading",
    "write a recursive descent expression parser for +, -, *, / and parentheses",
    "implement Dijkstra's shortest path algorithm with a priority queue",
    "write a simple pub-sub event system with subscribe, unsubscribe, and publish",
    "implement a trie data structure with insert, search, and starts_with methods",
    "write a CSV parser that handles quoted fields and escaped commas without the csv module",
    "implement a basic tokenizer that splits code into keywords, identifiers, and operators",
    "write a retry decorator with exponential backoff and jitter",
    "implement a directed graph with cycle detection using DFS",
    "write a function to serialize and deserialize a binary tree to a string",
    "implement a sliding window rate limiter that tracks requests per second",
    "write a merge sort implementation that also counts inversions",
    "implement a simple state machine for a vending machine with coin insert and item select",
]

SEARCH_TASKS = [
    "explain how transformer self-attention mechanisms work step by step",
    "what are the main differences between REST and GraphQL APIs and when to use each",
    "how does PostgreSQL handle MVCC for concurrent transactions",
    "explain the CAP theorem and its practical implications for distributed systems",
    "what is the difference between Docker containers and Kubernetes orchestration",
    "how does retrieval-augmented generation work and when should you use it over fine-tuning",
    "explain the differences between SGD, Adam, and RMSProp optimizers",
    "what are the tradeoffs between microservices and monolithic architecture",
    "how does observability differ from monitoring and what are the three pillars",
    "explain how Git rebasing works and when to use it versus merging",
    "what are the main concurrency patterns in async Python with asyncio",
    "how does a vector database differ from a traditional relational database",
    "explain TypeScript generics and how they differ from union types",
    "how does FastAPI handle dependency injection and what are its benefits",
    "what is the difference between L1 and L2 regularization in machine learning",
]


@dataclass
class RunResult:
    agent_type: str
    task: str
    duration_s: float = 0.0
    success: bool = True
    error: str = ""


def load_agent(path: Path):
    """Load an agent module from a file path."""
    spec = importlib.util.spec_from_file_location("agent_mod", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_one(agent_type: str, run_agent_fn, task: str, idx: int, total: int) -> RunResult:
    print(f"\n{'─'*60}")
    print(f"  [{agent_type} {idx}/{total}] {task[:65]}")
    print(f"{'─'*60}")
    result = RunResult(agent_type=agent_type, task=task)
    t0 = time.time()
    try:
        run_agent_fn(task)
        result.success = True
    except Exception as e:
        result.success = False
        result.error = str(e)
        print(f"  ERROR: {e}")
    result.duration_s = time.time() - t0
    return result


def pull_batch_stats(batch_start: datetime, agent_ids: list[str]) -> list:
    """Query DB for runs created after batch_start for the given agent IDs."""
    os.environ.setdefault("AGENTOBS_DATABASE_URL", "postgresql://agentobs:agentobs@localhost:5432/agentobs")
    from app.db import SessionLocal
    from app.models import Run
    from sqlalchemy import func

    with SessionLocal() as db:
        rows = (
            db.query(
                Run.agent_id,
                func.count(Run.run_id).label("runs"),
                func.sum(Run.total_tokens).label("total_tokens"),
                func.avg(Run.duration_ms).label("avg_duration_ms"),
                func.sum(Run.total_tool_calls).label("total_tool_calls"),
            )
            .filter(
                Run.agent_id.in_(agent_ids),
                Run.created_at >= batch_start,
            )
            .group_by(Run.agent_id)
            .all()
        )
    return rows


def cost_usd(total_tokens: int, output_ratio: float = 0.30) -> float:
    input_tok = int(total_tokens * (1 - output_ratio))
    output_tok = int(total_tokens * output_ratio)
    return (input_tok / 1_000_000) * INPUT_PRICE_PER_M + (output_tok / 1_000_000) * OUTPUT_PRICE_PER_M


def print_summary(results: list[RunResult], batch_start: datetime, prior_spend: float):
    coding_results = [r for r in results if r.agent_type == "coding"]
    search_results  = [r for r in results if r.agent_type == "search"]

    try:
        db_rows = pull_batch_stats(batch_start, ["coding-agent-v1", "web-search-agent-v1"])
        db_by_agent = {row.agent_id: row for row in db_rows}
    except Exception as e:
        print(f"\n[warn] DB stats unavailable: {e}")
        db_by_agent = {}

    coding_db = db_by_agent.get("coding-agent-v1")
    search_db  = db_by_agent.get("web-search-agent-v1")

    coding_tokens = int(coding_db.total_tokens or 0) if coding_db else 0
    search_tokens  = int(search_db.total_tokens or 0) if search_db else 0
    coding_db_runs = int(coding_db.runs) if coding_db else 0
    search_db_runs  = int(search_db.runs) if search_db else 0

    coding_cost = cost_usd(coding_tokens)
    search_cost  = cost_usd(search_tokens)
    batch_cost  = coding_cost + search_cost
    total_cost  = prior_spend + batch_cost

    coding_avg_tok = coding_tokens // coding_db_runs if coding_db_runs else 0
    search_avg_tok  = search_tokens  // search_db_runs  if search_db_runs  else 0
    coding_avg_dur  = int(coding_db.avg_duration_ms / 1000) if coding_db and coding_db.avg_duration_ms else 0
    search_avg_dur  = int(search_db.avg_duration_ms  / 1000) if search_db  and search_db.avg_duration_ms  else 0

    W = 62
    print(f"\n{'═'*W}")
    print(f"  BATCH SUMMARY")
    print(f"{'═'*W}")
    print(f"  {'Agent':<26} {'Runs':>5} {'Tokens':>10} {'Avg tok':>8} {'Avg dur':>8} {'Cost':>8}")
    print(f"  {'─'*58}")
    print(f"  {'coding-agent-v1':<26} {len(coding_results):>5} {coding_tokens:>10,} {coding_avg_tok:>8,} {coding_avg_dur:>7}s {'$'+f'{coding_cost:.4f}':>8}")
    print(f"  {'web-search-agent-v1':<26} {len(search_results):>5} {search_tokens:>10,} {search_avg_tok:>8,} {search_avg_dur:>7}s {'$'+f'{search_cost:.4f}':>8}")
    print(f"  {'─'*58}")
    print(f"  {'Batch total':<26} {len(results):>5} {coding_tokens+search_tokens:>10,} {'':>8} {'':>8} {'$'+f'{batch_cost:.4f}':>8}")
    print(f"  {'Prior spend':<26} {'':>5} {'':>10} {'':>8} {'':>8} {'$'+f'{prior_spend:.2f}':>8}")
    print(f"  {'─'*58}")
    print(f"  {'TOTAL SPEND':<26} {'':>5} {'':>10} {'':>8} {'':>8} {'$'+f'{total_cost:.4f}':>8}")
    print(f"{'═'*W}")

    successes = sum(r.success for r in results)
    wall_min = sum(r.duration_s for r in results) / 60
    print(f"\n  Runs: {successes}/{len(results)} succeeded  |  Wall time: {wall_min:.1f}m")

    failed = [r for r in results if not r.success]
    if failed:
        print(f"\n  Failed:")
        for r in failed:
            print(f"    [{r.agent_type}] {r.task[:55]}")
            if r.error:
                print(f"             {r.error[:70]}")

    print(f"\n  Pricing: ${INPUT_PRICE_PER_M}/M input, ${OUTPUT_PRICE_PER_M}/M output (claude-sonnet-4-6)")
    print(f"  Cost estimate assumes 30% output tokens. token count from DB assembler.")
    if not db_by_agent:
        print(f"  [!] Could not read DB — token counts above are 0. Check backend is running.")
    print(f"{'═'*W}\n")


def main():
    parser = argparse.ArgumentParser(description="Run coding + search agent batches")
    parser.add_argument("--coding", type=int, default=15, help="Number of coding runs")
    parser.add_argument("--search", type=int, default=15, help="Number of search runs")
    parser.add_argument("--prior-spend", type=float, default=3.78, help="Prior spend in USD")
    parser.add_argument("--delay", type=float, default=3.0, help="Seconds between runs (rate limit buffer)")
    args = parser.parse_args()

    coding_agent = load_agent(BASE / "coding-agent" / "agent.py")
    search_agent  = load_agent(BASE / "web-search-agent" / "agent.py")

    batch_start = datetime.now(timezone.utc)
    results: list[RunResult] = []

    total = args.coding + args.search
    print(f"{'═'*62}")
    print(f"  AgentObs Batch Runner")
    print(f"  {args.coding} coding + {args.search} search = {total} total runs")
    print(f"  Prior spend: ${args.prior_spend:.2f}  |  Model: {coding_agent.MODEL}")
    print(f"  Started: {batch_start.strftime('%Y-%m-%d %H:%M:%S UTC')}")
    print(f"{'═'*62}\n")

    for i, task in enumerate(CODING_TASKS[:args.coding], 1):
        r = run_one("coding", coding_agent.run_agent, task, i, args.coding)
        results.append(r)
        if i < args.coding:
            time.sleep(args.delay)

    for i, task in enumerate(SEARCH_TASKS[:args.search], 1):
        r = run_one("search", search_agent.run_agent, task, i, args.search)
        results.append(r)
        if i < args.search:
            time.sleep(args.delay)

    print_summary(results, batch_start, args.prior_spend)


if __name__ == "__main__":
    main()
