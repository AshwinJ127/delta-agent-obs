import dataclasses
import hashlib
import time
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Dict, Generator, Optional

from .emitter import Emitter
from .events import (
    LLMCallEvent,
    RetryEvent,
    RunEndEvent,
    RunStartEvent,
    ToolCallEvent,
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class RunContext:
    def __init__(self, run_id: str, agent_id: str, emitter: Emitter, next_seq, redact: bool):
        self.run_id = run_id
        self._agent_id = agent_id
        self._emitter = emitter
        self._next_seq = next_seq
        self._redact = redact
        self.total_tokens = 0
        self.total_tool_calls = 0
        self.total_llm_calls = 0

    def record_llm_call(self, model: str, prompt_tokens: int, completion_tokens: int,
                        latency_ms: int, success: bool = True, error: Optional[str] = None) -> None:
        self.total_tokens += prompt_tokens + completion_tokens
        self.total_llm_calls += 1
        self._emitter.emit(dataclasses.asdict(LLMCallEvent(
            run_id=self.run_id, agent_id=self._agent_id,
            sequence_num=self._next_seq(), timestamp=_now(),
            model=model, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
            latency_ms=latency_ms, success=success, error=error,
        )))

    def record_tool_call(self, tool_name: str, inputs: Any, output: Any,
                         latency_ms: int, success: bool = True, error: Optional[str] = None) -> None:
        self.total_tool_calls += 1
        inputs_hash = hashlib.sha256(str(inputs).encode()).hexdigest()[:16] if self._redact else None
        self._emitter.emit(dataclasses.asdict(ToolCallEvent(
            run_id=self.run_id, agent_id=self._agent_id,
            sequence_num=self._next_seq(), timestamp=_now(),
            tool_name=tool_name,
            inputs=None if self._redact else inputs,
            inputs_hash=inputs_hash,
            output=None if self._redact else output,
            latency_ms=latency_ms, success=success, error=error,
        )))

    def record_retry(self, retry_count: int, reason: Optional[str] = None) -> None:
        self._emitter.emit(dataclasses.asdict(RetryEvent(
            run_id=self.run_id, agent_id=self._agent_id,
            sequence_num=self._next_seq(), timestamp=_now(),
            retry_count=retry_count, reason=reason,
        )))


class AgentObsClient:
    def __init__(self, agent_id: str, endpoint: str, agent_version: str = "unknown",
                 redact_content: bool = False):
        self._agent_id = agent_id
        self._agent_version = agent_version
        self._redact = redact_content
        self._emitter = Emitter(endpoint=f"{endpoint}/ingest/events")

    def flush(self) -> None:
        self._emitter.flush()

    @contextmanager
    def run(self, prompt: str, metadata: Optional[Dict[str, Any]] = None) -> Generator[RunContext, None, None]:
        run_id = str(uuid.uuid4())
        counter = [0]

        def next_seq() -> int:
            n = counter[0]
            counter[0] += 1
            return n

        start_time = time.time()
        prompt_hash = hashlib.sha256(prompt.encode()).hexdigest()[:16] if self._redact else None

        self._emitter.emit(dataclasses.asdict(RunStartEvent(
            run_id=run_id, agent_id=self._agent_id, agent_version=self._agent_version,
            timestamp=_now(), sequence_num=next_seq(),
            initial_prompt=None if self._redact else prompt,
            initial_prompt_hash=prompt_hash, metadata=metadata or {},
        )))

        ctx = RunContext(run_id=run_id, agent_id=self._agent_id,
                        emitter=self._emitter, next_seq=next_seq, redact=self._redact)
        status = "completed"
        try:
            yield ctx
        except Exception:
            status = "errored"
            raise
        finally:
            duration_ms = int((time.time() - start_time) * 1000)
            self._emitter.emit(dataclasses.asdict(RunEndEvent(
                run_id=run_id, agent_id=self._agent_id,
                sequence_num=next_seq(), timestamp=_now(),
                status=status, duration_ms=duration_ms,
                total_tokens=ctx.total_tokens,
                total_tool_calls=ctx.total_tool_calls,
                total_llm_calls=ctx.total_llm_calls,
            )))
