from typing import Any, Dict, List

_MODEL_CONTEXT_LIMITS: Dict[str, int] = {
    "claude-opus-4": 200_000, "claude-sonnet-4": 200_000, "claude-haiku-4": 200_000,
    "gpt-4": 128_000, "gpt-3.5": 16_385, "default": 128_000,
}

def _context_limit(model: str) -> int:
    for prefix, limit in _MODEL_CONTEXT_LIMITS.items():
        if model.startswith(prefix):
            return limit
    return _MODEL_CONTEXT_LIMITS["default"]

def extract_statistical_features(raw_events: List[Dict[str, Any]]) -> Dict[str, Any]:
    tool_events = [e for e in raw_events if e.get("event_type") == "tool_call"]
    llm_events = [e for e in raw_events if e.get("event_type") == "llm_call"]
    retry_events = [e for e in raw_events if e.get("event_type") == "retry"]

    total_tool_calls = len(tool_events)
    total_llm_calls = len(llm_events)
    total_retries = len(retry_events)
    total_steps = total_tool_calls + total_llm_calls

    denominator = total_tool_calls + total_retries
    retry_rate = total_retries / denominator if denominator > 0 else 0.0

    failed_tools = sum(1 for e in tool_events if not e.get("success", True))
    tool_error_rate = failed_tools / total_tool_calls if total_tool_calls > 0 else 0.0

    tool_latencies = [e.get("latency_ms", 0) for e in tool_events]
    tool_latency_mean = sum(tool_latencies) / len(tool_latencies) if tool_latencies else 0.0

    max_context_utilization = 0.0
    for e in llm_events:
        limit = _context_limit(e.get("model", "default"))
        utilization = e.get("prompt_tokens", 0) / limit
        max_context_utilization = max(max_context_utilization, utilization)

    total_tokens = sum(e.get("prompt_tokens", 0) + e.get("completion_tokens", 0) for e in llm_events)

    return {"total_steps": total_steps, "total_tool_calls": total_tool_calls,
            "total_llm_calls": total_llm_calls, "total_retries": total_retries,
            "total_tokens": total_tokens, "retry_rate": retry_rate,
            "tool_error_rate": tool_error_rate, "tool_latency_mean_ms": tool_latency_mean,
            "max_context_utilization": max_context_utilization,
            "context_pressure_flagged": max_context_utilization > 0.8}
