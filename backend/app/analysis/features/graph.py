import hashlib
from collections import Counter
from typing import Any, Dict, List, Optional
import networkx as nx

def extract_graph_features(raw_events: List[Dict[str, Any]]) -> Dict[str, Any]:
    tool_events = [e for e in raw_events if e.get("event_type") == "tool_call"]
    if not tool_events:
        return {"has_cycle": False, "cycle_count": 0, "repeated_tool_count": 0,
                "identical_call_repeat_count": 0, "tool_diversity_ratio": 0.0,
                "terminal_tool": None, "total_tool_calls": 0, "unique_tools": 0}

    sorted_events = sorted(tool_events, key=lambda e: e.get("sequence_num", 0))
    tool_sequence = [e["tool_name"] for e in sorted_events]

    G = nx.DiGraph()
    for tool in tool_sequence:
        G.add_node(tool)
    for a, b in zip(tool_sequence, tool_sequence[1:]):
        G.add_edge(a, b)

    try:
        cycles = list(nx.simple_cycles(G))
    except Exception:
        cycles = []

    tool_counts = Counter(tool_sequence)
    repeated_tools = [t for t, c in tool_counts.items() if c > 2]

    call_signatures = []
    for e in sorted_events:
        inputs = e.get("inputs", {})
        inputs_repr = str(sorted(inputs.items()) if isinstance(inputs, dict) else inputs)
        sig = hashlib.sha256(f"{e['tool_name']}:{inputs_repr}".encode()).hexdigest()
        call_signatures.append(sig)
    sig_counts = Counter(call_signatures)
    identical_repeats = sum(1 for c in sig_counts.values() if c >= 3)

    total = len(tool_sequence)
    unique = len(set(tool_sequence))

    return {"has_cycle": len(cycles) > 0, "cycle_count": len(cycles),
            "repeated_tool_count": len(repeated_tools),
            "identical_call_repeat_count": identical_repeats,
            "tool_diversity_ratio": unique / total if total > 0 else 0.0,
            "terminal_tool": tool_sequence[-1] if tool_sequence else None,
            "total_tool_calls": total, "unique_tools": unique}
