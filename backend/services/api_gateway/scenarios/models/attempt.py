from dataclasses import dataclass, field
from typing import Any


@dataclass
class Attempt:
    scenario_id: str
    phase_index: int = 0
    score: int = 0
    metrics: list[dict[str, Any]] = field(default_factory=list)
    history: list[dict[str, Any]] = field(default_factory=list)
    completed: bool = False
