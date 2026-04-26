import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Set

from sqlalchemy.orm import Session
from .analysis.baseline import score_run, update_baseline
from .analysis.aggregator import compute_severity
from .analysis.conformance import compute_conformance_score
from .analysis.drift import compute_drift_score
from .analysis.fatigue import compute_fatigue
from .analysis.pipeline import analyze_run
from .config import settings
from .db import SessionLocal
from .models import Event, Run


def _assemble_run(run_id: str, events: List[Event], db: Session) -> None:
    sorted_events = sorted(events, key=lambda e: e.sequence_num)
    payloads = [e.payload for e in sorted_events]

    run_start = next((p for p in payloads if p["event_type"] == "run_start"), None)
    if run_start is None:
        return

    run_end = next((p for p in payloads if p["event_type"] == "run_end"), None)
    started_at = datetime.fromisoformat(run_start["timestamp"])

    if run_end:
        status = run_end["status"]
        ended_at = datetime.fromisoformat(run_end["timestamp"])
        duration_ms = run_end["duration_ms"]
        total_tokens = run_end["total_tokens"]
        total_tool_calls = run_end["total_tool_calls"]
        total_llm_calls = run_end["total_llm_calls"]
    else:
        status = "timed_out"
        ended_at = None
        duration_ms = None
        total_tokens = sum(p.get("prompt_tokens", 0) + p.get("completion_tokens", 0)
                          for p in payloads if p["event_type"] == "llm_call")
        total_tool_calls = sum(1 for p in payloads if p["event_type"] == "tool_call")
        total_llm_calls = sum(1 for p in payloads if p["event_type"] == "llm_call")

    # Fetch known terminal tools for this agent from existing runs
    known_terminals: Set[str] = set()
    existing_runs = (db.query(Run).filter(Run.agent_id == run_start["agent_id"],
                                           Run.run_id != run_id)
                     .with_entities(Run.features).limit(200).all())
    for (feat,) in existing_runs:
        if feat and feat.get("terminal_tool"):
            known_terminals.add(feat["terminal_tool"])

    analysis = analyze_run(payloads, known_terminal_tools=known_terminals)

    existing = db.query(Run).filter_by(run_id=run_id).first()
    attrs = dict(agent_id=run_start["agent_id"], agent_version=run_start.get("agent_version"),
                 status=status, started_at=started_at, ended_at=ended_at, duration_ms=duration_ms,
                 total_tokens=total_tokens, total_tool_calls=total_tool_calls,
                 total_llm_calls=total_llm_calls, run_metadata=run_start.get("metadata", {}),
                 raw_events=payloads, features=analysis["features"],
                 pathologies=analysis["pathologies"])
    if existing:
        for k, v in attrs.items():
            setattr(existing, k, v)
        run = existing
    else:
        run = Run(run_id=run_id, **attrs)
        db.add(run)

    for event in events:
        event.processed = True
    db.commit()  # commit run first so score_run and update_baseline can see it

    from .analysis.vectors import compute_feature_vector
    run.baseline_scores = score_run(run, db)
    run.feature_vector = compute_feature_vector(run)
    run.drift_score = compute_drift_score(run, db)
    run.fatigue_data = compute_fatigue(run, db)
    run.conformance_score = compute_conformance_score(run, db)
    run.severity_score, run.severity_tier = compute_severity(run)
    db.add(run)
    db.commit()
    update_baseline(run.agent_id, db)


def poll_and_assemble(db: Session) -> int:
    timeout = timedelta(seconds=settings.run_timeout_seconds)
    now = datetime.now(timezone.utc)

    unprocessed = (db.query(Event).filter(Event.processed == False)
                   .order_by(Event.received_at.asc()).limit(500).all())

    by_run: Dict[str, List[Event]] = {}
    for event in unprocessed:
        by_run.setdefault(event.run_id, []).append(event)

    assembled = 0
    for run_id, events in by_run.items():
        payloads = [e.payload for e in events]
        has_end = any(p["event_type"] == "run_end" for p in payloads)
        latest = max(
            e.received_at.replace(tzinfo=timezone.utc) if e.received_at.tzinfo is None else e.received_at
            for e in events
        )
        is_stale = (now - latest) > timeout
        if has_end or is_stale:
            _assemble_run(run_id, events, db)
            assembled += 1
    return assembled


class AssemblerWorker:
    def __init__(self):
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=10.0)

    def _run(self) -> None:
        while not self._stop.is_set():
            with SessionLocal() as db:
                poll_and_assemble(db)
            self._stop.wait(timeout=settings.assembler_poll_interval)
