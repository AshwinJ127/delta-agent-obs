import dataclasses
from typing import Any, Dict, List, Set
from .remediation import REMEDIATION
from .rules import cycle_rule, identical_repeat_rule, context_pressure_rule, high_retry_rate_rule, novel_terminal_rule

@dataclasses.dataclass
class Pathology:
    pathology_type: str
    severity: str
    description: str
    remediation: str

def detect_pathologies(features: Dict[str, Any], known_terminal_tools: Set[str]) -> List[Pathology]:
    raw = [cycle_rule(features), identical_repeat_rule(features),
           context_pressure_rule(features), high_retry_rate_rule(features),
           novel_terminal_rule(features, known_terminal_tools)]
    return [Pathology(pathology_type=r["pathology_type"], severity=r["severity"],
                      description=r["description"], remediation=REMEDIATION.get(r["pathology_type"], ""))
            for r in raw if r is not None]
