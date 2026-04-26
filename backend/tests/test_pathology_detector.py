import pytest
from app.analysis.pathology.detector import detect_pathologies, Pathology

def _clean_features():
    return {"has_cycle": False, "cycle_count": 0, "repeated_tool_count": 0,
            "identical_call_repeat_count": 0, "retry_rate": 0.1,
            "context_pressure_flagged": False, "max_context_utilization": 0.5,
            "tool_error_rate": 0.0, "terminal_tool": "write", "total_tool_calls": 3}

def test_no_pathologies_on_clean_run():
    assert len(detect_pathologies(_clean_features(), known_terminal_tools={"write"})) == 0

def test_cycle_pathology_detected():
    f = {**_clean_features(), "has_cycle": True, "cycle_count": 2, "repeated_tool_count": 1}
    types = [p.pathology_type for p in detect_pathologies(f, known_terminal_tools={"write"})]
    assert "cycle" in types

def test_identical_repeat_pathology_detected():
    f = {**_clean_features(), "identical_call_repeat_count": 1}
    types = [p.pathology_type for p in detect_pathologies(f, known_terminal_tools={"write"})]
    assert "identical_repeat" in types

def test_context_pressure_pathology_detected():
    f = {**_clean_features(), "context_pressure_flagged": True, "max_context_utilization": 0.91}
    types = [p.pathology_type for p in detect_pathologies(f, known_terminal_tools={"write"})]
    assert "context_pressure" in types

def test_high_retry_rate_pathology_detected():
    f = {**_clean_features(), "retry_rate": 0.45}
    types = [p.pathology_type for p in detect_pathologies(f, known_terminal_tools={"write"})]
    assert "high_retry_rate" in types

def test_novel_terminal_tool_pathology_detected():
    f = {**_clean_features(), "terminal_tool": "debug_dump"}
    types = [p.pathology_type for p in detect_pathologies(f, known_terminal_tools={"write", "summarize"})]
    assert "novel_terminal" in types

def test_pathology_has_description_and_remediation():
    f = {**_clean_features(), "has_cycle": True, "cycle_count": 1}
    pathologies = detect_pathologies(f, known_terminal_tools={"write"})
    cycle = next(p for p in pathologies if p.pathology_type == "cycle")
    assert len(cycle.description) > 20
    assert len(cycle.remediation) > 20
    assert cycle.severity in ("warning", "alert", "critical")
