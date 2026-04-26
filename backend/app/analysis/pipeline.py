import dataclasses
from typing import Any, Dict, List, Set
from .features.graph import extract_graph_features
from .features.statistical import extract_statistical_features
from .pathology.detector import detect_pathologies

def analyze_run(raw_events: List[Dict[str, Any]], known_terminal_tools: Set[str]) -> Dict[str, Any]:
    features = {**extract_graph_features(raw_events), **extract_statistical_features(raw_events)}
    pathologies = detect_pathologies(features, known_terminal_tools)
    return {"features": features, "pathologies": [dataclasses.asdict(p) for p in pathologies]}
