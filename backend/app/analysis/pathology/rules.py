from typing import Any, Dict, Optional, Set

def cycle_rule(features: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if features.get("has_cycle"):
        count = features.get("cycle_count", 1)
        return {"pathology_type": "cycle",
                "severity": "alert" if count >= 2 else "warning",
                "description": f"This run contains {count} cycle(s) in its tool call sequence — the agent returned to a previously visited tool. Loops are one of the most common and expensive production failure modes."}
    return None

def identical_repeat_rule(features: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    count = features.get("identical_call_repeat_count", 0)
    if count >= 1:
        return {"pathology_type": "identical_repeat", "severity": "warning",
                "description": f"The same tool was called with identical inputs {count} time(s) in a single run. This almost never reflects intentional behavior."}
    return None

def context_pressure_rule(features: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    if features.get("context_pressure_flagged"):
        pct = int(features.get("max_context_utilization", 0) * 100)
        return {"pathology_type": "context_pressure",
                "severity": "warning" if pct < 90 else "alert",
                "description": f"This run used {pct}% of the available context window. Context saturation causes silent reasoning degradation."}
    return None

def high_retry_rate_rule(features: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rate = features.get("retry_rate", 0.0)
    if rate > 0.40:
        return {"pathology_type": "high_retry_rate", "severity": "warning",
                "description": f"Retry rate was {int(rate * 100)}% in this run — more than 40% of tool call attempts were retries."}
    return None

def novel_terminal_rule(features: Dict[str, Any], known_terminal_tools: Set[str]) -> Optional[Dict[str, Any]]:
    terminal = features.get("terminal_tool")
    if terminal and known_terminal_tools and terminal not in known_terminal_tools:
        return {"pathology_type": "novel_terminal", "severity": "warning",
                "description": f"This run ended at '{terminal}', which has never been the final tool in any previous run of this agent."}
    return None
