from dataclasses import dataclass, field
from typing import Any, Dict, Optional

@dataclass
class RunStartEvent:
    run_id: str
    agent_id: str
    agent_version: str
    timestamp: str
    sequence_num: int
    initial_prompt: Optional[str] = None
    initial_prompt_hash: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    event_type: str = "run_start"

@dataclass
class LLMCallEvent:
    run_id: str
    agent_id: str
    sequence_num: int
    timestamp: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int
    success: bool
    error: Optional[str] = None
    event_type: str = "llm_call"

@dataclass
class ToolCallEvent:
    run_id: str
    agent_id: str
    sequence_num: int
    timestamp: str
    tool_name: str
    latency_ms: int
    success: bool
    inputs: Optional[Any] = None
    inputs_hash: Optional[str] = None
    output: Optional[Any] = None
    error: Optional[str] = None
    event_type: str = "tool_call"

@dataclass
class RetryEvent:
    run_id: str
    agent_id: str
    sequence_num: int
    timestamp: str
    retry_count: int
    reason: Optional[str] = None
    event_type: str = "retry"

@dataclass
class RunEndEvent:
    run_id: str
    agent_id: str
    sequence_num: int
    timestamp: str
    status: str
    duration_ms: int
    total_tokens: int
    total_tool_calls: int
    total_llm_calls: int
    event_type: str = "run_end"
