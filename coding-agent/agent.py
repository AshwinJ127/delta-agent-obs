"""
Coding agent instrumented with the agent-analysis observability SDK.
Usage: python agent.py "write a fibonacci function"
"""
import os
import subprocess
import sys
import time
from pathlib import Path

import anthropic

sys.path.insert(0, str(Path(__file__).parent.parent / "sdk"))
from agent_obs import AgentObsClient

WORKSPACE = Path(__file__).parent / "workspace"
WORKSPACE.mkdir(exist_ok=True)

MODEL = "claude-sonnet-4-6"
MAX_STEPS = 20
OBS_ENDPOINT = os.environ.get("OBS_ENDPOINT", "http://localhost:8000")
AGENT_ID = "coding-agent-v1"

TOOLS = [
    {
        "name": "read_file",
        "description": "Read a file from the workspace. Returns file contents.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Relative path within workspace"}},
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Write content to a file in the workspace. Creates parent directories as needed.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path within workspace"},
                "content": {"type": "string", "description": "File content to write"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "run_python",
        "description": "Execute Python code. Returns stdout and stderr. Has access to files in workspace.",
        "input_schema": {
            "type": "object",
            "properties": {"code": {"type": "string", "description": "Python code to execute"}},
            "required": ["code"],
        },
    },
    {
        "name": "list_files",
        "description": "List all files currently in the workspace.",
        "input_schema": {"type": "object", "properties": {}},
    },
]


def run_tool(name: str, inputs: dict) -> tuple[str, bool]:
    """Execute a tool and return (output, success)."""
    try:
        if name == "read_file":
            path = WORKSPACE / inputs["path"]
            if not path.exists():
                return f"Error: {inputs['path']} does not exist", False
            return path.read_text(), True

        elif name == "write_file":
            path = WORKSPACE / inputs["path"]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(inputs["content"])
            return f"Written {len(inputs['content'])} bytes to {inputs['path']}", True

        elif name == "run_python":
            result = subprocess.run(
                ["python3", "-c", inputs["code"]],
                capture_output=True, text=True, timeout=15,
                cwd=str(WORKSPACE),
            )
            out = result.stdout + result.stderr
            return out[:4000] if out else "(no output)", result.returncode == 0

        elif name == "list_files":
            files = [str(p.relative_to(WORKSPACE)) for p in WORKSPACE.rglob("*") if p.is_file()]
            return "\n".join(files) if files else "(workspace empty)", True

        return f"Unknown tool: {name}", False
    except subprocess.TimeoutExpired:
        return "Error: execution timed out after 15s", False
    except Exception as e:
        return f"Error: {e}", False


def run_agent(task: str) -> str:
    """Run the coding agent on a task, emitting observability events throughout."""
    client = anthropic.Anthropic()
    obs = AgentObsClient(agent_id=AGENT_ID, endpoint=OBS_ENDPOINT, agent_version="1.0")

    result = "Max steps reached."
    try:
        with obs.run(task) as ctx:
            messages = [{"role": "user", "content": task}]
            system = (
                "You are a coding agent. You have tools to read/write files and run Python code in a workspace. "
                "Complete the given task, write well-tested code, run it to verify it works, then stop."
            )

            for step in range(MAX_STEPS):
                t0 = time.time()
                for attempt in range(5):
                    try:
                        response = client.messages.create(
                            model=MODEL,
                            max_tokens=8192,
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

                    print(f"  → {block.name}({list(block.input.keys())})")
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

                    if not success:
                        print(f"  ✗ {output[:100]}")
                    else:
                        print(f"  ✓ {output[:80]}")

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
        print("Usage: python agent.py '<task>'")
        sys.exit(1)

    task = " ".join(sys.argv[1:])
    print(f"Task: {task}")
    print(f"Reporting to: {OBS_ENDPOINT}\n")

    result = run_agent(task)
    print(f"\nFinal: {result}")
