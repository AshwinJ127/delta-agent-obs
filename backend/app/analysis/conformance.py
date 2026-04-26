import math
from collections import defaultdict
from sqlalchemy.orm import Session

CONFORMANCE_MIN_RUNS = 15


def _extract_tool_sequence(raw_events: list) -> list:
    return [
        e["tool_name"]
        for e in raw_events
        if e.get("event_type") == "tool_call" and e.get("tool_name")
    ]


def _build_transition_counts(sequences):
    counts = defaultdict(lambda: defaultdict(int))
    for seq in sequences:
        for a, b in zip(seq, seq[1:]):
            counts[a][b] += 1
    return counts


def compute_conformance_score(run, db: Session):
    if not run.raw_events:
        return None

    seq = _extract_tool_sequence(run.raw_events)
    if len(seq) < 2:
        return None

    Run = run.__class__
    recent = (
        db.query(Run)
        .filter(
            Run.agent_id == run.agent_id,
            Run.run_id != run.run_id,
            Run.raw_events.isnot(None),
        )
        .order_by(Run.created_at.desc())
        .limit(200)
        .all()
    )

    if len(recent) < CONFORMANCE_MIN_RUNS:
        return None

    historical_seqs = [_extract_tool_sequence(r.raw_events) for r in recent]
    historical_seqs = [s for s in historical_seqs if len(s) >= 2]

    if len(historical_seqs) < CONFORMANCE_MIN_RUNS:
        return None

    counts = _build_transition_counts(historical_seqs)

    # Collect all unique successor tools for Laplace smoothing denominator
    all_tools = set(t for s in historical_seqs for t in s)
    vocab_size = len(all_tools) + 1

    log_probs = []
    for a, b in zip(seq, seq[1:]):
        transitions = counts.get(a, {})
        total = sum(transitions.values()) + vocab_size
        count_ab = transitions.get(b, 0) + 1
        log_probs.append(math.log(count_ab / total))

    mean_log_prob = sum(log_probs) / len(log_probs)
    # sigmoid-based normalization: score=1.0 when mean_log_prob=0, score→0 as mean_log_prob→-inf
    score = 1.0 / (1.0 + math.exp(-mean_log_prob - math.log(vocab_size - 1)))
    return round(max(0.0, min(1.0, score)), 4)
