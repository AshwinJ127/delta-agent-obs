"""
Web search agent instrumented with the agent-analysis observability SDK.
Simulates a research agent that answers questions by "searching" and synthesizing info.
Usage: python agent.py "what is the capital of France"
"""
import os
import re
import sys
import time
import json
from pathlib import Path

import anthropic

sys.path.insert(0, str(Path(__file__).parent.parent / "sdk"))
from agent_obs import AgentObsClient

MODEL = "claude-sonnet-4-6"
MAX_STEPS = 12
OBS_ENDPOINT = os.environ.get("OBS_ENDPOINT", "http://localhost:8000")
AGENT_ID = "web-search-agent-v1"

# Simulated search index — realistic enough to create varied tool-call patterns
KNOWLEDGE = {
    "python": "Python is a high-level, general-purpose programming language. Created by Guido van Rossum, released in 1991. Known for readability and simplicity.",
    "machine learning": "Machine learning is a subset of AI enabling systems to learn from data. Key algorithms: regression, decision trees, neural networks, SVMs.",
    "transformer": "Transformer architecture (Attention is All You Need, 2017) underpins modern LLMs. Uses self-attention mechanisms instead of recurrence.",
    "api": "API (Application Programming Interface) defines interactions between software components. REST and GraphQL are common web API paradigms.",
    "docker": "Docker is a containerization platform. Packages apps with dependencies into isolated containers for consistent deployment.",
    "kubernetes": "Kubernetes (K8s) is an open-source container orchestration system. Automates deployment, scaling, and management of containerized apps.",
    "react": "React is a JavaScript library for building user interfaces, developed by Facebook. Uses a component-based model with a virtual DOM.",
    "postgresql": "PostgreSQL is an open-source relational database system with strong ACID compliance and support for JSON, full-text search, and extensions.",
    "git": "Git is a distributed version control system. Core operations: commit, branch, merge, rebase. GitHub/GitLab host remote repositories.",
    "fastapi": "FastAPI is a modern Python web framework for building APIs. Based on Pydantic and Starlette, with automatic OpenAPI docs generation.",
    "llm": "Large Language Models are neural networks trained on large text corpora to predict and generate text. Examples: GPT-4, Claude, Gemini.",
    "vector database": "Vector databases store high-dimensional embeddings for similarity search. Used in RAG pipelines. Examples: Pinecone, Weaviate, pgvector.",
    "rag": "Retrieval-Augmented Generation combines a retriever (vector search) with a generator (LLM) to answer questions with up-to-date or private data.",
    "devops": "DevOps is a set of practices combining software development and IT operations. Emphasizes CI/CD, automation, and monitoring.",
    "microservices": "Microservices architecture structures an application as a collection of loosely coupled services, each responsible for a distinct function.",
    "observability": "Observability in software systems covers logs, metrics, and traces (the three pillars). Tools: Prometheus, Grafana, Jaeger, OpenTelemetry.",
    "typescript": "TypeScript is a strongly typed superset of JavaScript developed by Microsoft. Compiles to plain JavaScript and adds static type checking.",
    "neural network": "Neural networks are computing systems inspired by biological neurons. Layers of interconnected nodes learn representations from data.",
    "gradient descent": "Gradient descent is an optimization algorithm that iteratively adjusts parameters to minimize a loss function by moving in the direction of steepest descent.",
    "concurrency": "Concurrency allows multiple tasks to make progress. Python uses threading, multiprocessing, or asyncio. Key challenges: race conditions, deadlocks.",
}


def search(query: str) -> tuple[str, bool]:
    query_lower = query.lower()
    hits = [(k, v) for k, v in KNOWLEDGE.items() if k in query_lower or any(w in query_lower for w in k.split())]
    if hits:
        return "\n\n".join(f"[{k}] {v}" for k, v in hits[:3]), True
    # Fuzzy fallback: any word overlap
    words = set(re.sub(r"[^\w\s]", "", query_lower).split())
    for k, v in KNOWLEDGE.items():
        if words & set(k.split()):
            return f"[{k}] {v}", True
    return f"No results found for: {query}", False


def fetch_page(url: str) -> tuple[str, bool]:
    # Simulate fetching — return a plausible stub based on URL keywords
    url_lower = url.lower()
    for k, v in KNOWLEDGE.items():
        if any(w in url_lower for w in k.split()):
            return f"Page content from {url}:\n{v}\n\n(Simulated fetch — no real HTTP request made)", True
    return f"Fetched {url}: No relevant content found. (Simulated fetch)", False


def summarize(texts: list[str]) -> str:
    return f"Summary of {len(texts)} source(s): " + " | ".join(t[:120] for t in texts)


TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for information on a topic. Returns relevant snippets.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Search query"}},
            "required": ["query"],
        },
    },
    {
        "name": "fetch_page",
        "description": "Fetch and read the content of a web page given its URL.",
        "input_schema": {
            "type": "object",
            "properties": {"url": {"type": "string", "description": "URL to fetch"}},
            "required": ["url"],
        },
    },
    {
        "name": "extract_facts",
        "description": "Extract key facts from a block of text. Returns a structured list of facts.",
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string", "description": "Text to extract facts from"}},
            "required": ["text"],
        },
    },
    {
        "name": "save_notes",
        "description": "Save research notes to memory for later use in the response.",
        "input_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Note identifier"},
                "content": {"type": "string", "description": "Note content"},
            },
            "required": ["key", "content"],
        },
    },
]

_notes: dict[str, str] = {}


def run_tool(name: str, inputs: dict) -> tuple[str, bool]:
    try:
        if name == "web_search":
            return search(inputs["query"])
        elif name == "fetch_page":
            return fetch_page(inputs["url"])
        elif name == "extract_facts":
            text = inputs["text"]
            sentences = [s.strip() for s in re.split(r"[.!?]", text) if len(s.strip()) > 20]
            facts = [f"• {s}." for s in sentences[:5]]
            return "\n".join(facts) if facts else "No facts extracted.", bool(facts)
        elif name == "save_notes":
            _notes[inputs["key"]] = inputs["content"]
            return f"Saved note '{inputs['key']}' ({len(inputs['content'])} chars)", True
        return f"Unknown tool: {name}", False
    except Exception as e:
        return f"Error: {e}", False


def run_agent(task: str) -> str:
    _notes.clear()
    client = anthropic.Anthropic()
    obs = AgentObsClient(agent_id=AGENT_ID, endpoint=OBS_ENDPOINT, agent_version="1.0")

    result = "Max steps reached."
    try:
        with obs.run(task) as ctx:
            messages = [{"role": "user", "content": task}]
            system = (
                "You are a research assistant with web search capabilities. "
                "Use your tools to search for information, fetch pages, extract facts, and save notes. "
                "After gathering enough information, synthesize a clear and accurate answer. "
                "Be thorough but efficient — don't search for the same thing twice."
            )

            for step in range(MAX_STEPS):
                t0 = time.time()
                for attempt in range(5):
                    try:
                        response = client.messages.create(
                            model=MODEL,
                            max_tokens=4096,
                            system=system,
                            tools=TOOLS,
                            messages=messages,
                        )
                        break
                    except anthropic.RateLimitError:
                        wait = 60 * (attempt + 1)
                        print(f"  [rate limit] waiting {wait}s...")
                        ctx.record_retry(retry_count=attempt + 1, reason="rate_limit")
                        time.sleep(wait)
                llm_latency = int((time.time() - t0) * 1000)

                ctx.record_llm_call(
                    model=MODEL,
                    prompt_tokens=response.usage.input_tokens,
                    completion_tokens=response.usage.output_tokens,
                    latency_ms=llm_latency,
                    success=True,
                )

                text_parts = [b.text for b in response.content if b.type == "text"]
                if text_parts:
                    print(f"\n[step {step + 1}] {text_parts[0][:200]}")

                if response.stop_reason == "end_turn":
                    result = text_parts[0] if text_parts else "Done."
                    break

                if response.stop_reason != "tool_use":
                    result = f"Stopped: {response.stop_reason}"
                    break

                tool_results = []
                for block in response.content:
                    if block.type != "tool_use":
                        continue

                    print(f"  → {block.name}({json.dumps({k: str(v)[:60] for k, v in block.input.items()})})")
                    t0 = time.time()
                    output, success = run_tool(block.name, block.input)
                    tool_latency = int((time.time() - t0) * 1000)

                    ctx.record_tool_call(
                        tool_name=block.name,
                        inputs=block.input,
                        output=output,
                        latency_ms=tool_latency,
                        success=success,
                    )

                    print(f"  {'✓' if success else '✗'} {output[:80]}")

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": output,
                    })

                messages.append({"role": "assistant", "content": response.content})
                messages.append({"role": "user", "content": tool_results})
    finally:
        obs.flush()
    return result


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python agent.py '<question>'")
        sys.exit(1)

    task = " ".join(sys.argv[1:])
    print(f"Task: {task}")
    print(f"Reporting to: {OBS_ENDPOINT}\n")

    result = run_agent(task)
    print(f"\nAnswer: {result[:500]}")
