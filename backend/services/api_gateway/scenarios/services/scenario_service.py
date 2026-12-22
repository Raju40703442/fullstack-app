from __future__ import annotations

from copy import deepcopy
from typing import Any
from uuid import uuid4

from services.api_gateway.scenarios.data.scenarios import SCENARIOS
from services.api_gateway.scenarios.models.attempt import Attempt
from services.api_gateway.scenarios.repositories.attempt_repository import AttemptRepository


class ScenarioNotFound(Exception):
    pass


class AttemptNotFound(Exception):
    pass


class AttemptAlreadyCompleted(Exception):
    pass


class InvalidChoice(Exception):
    pass


class ScenarioService:
    def __init__(self, attempts: AttemptRepository | None = None) -> None:
        self._attempts = attempts if attempts is not None else AttemptRepository()

    def list_scenarios(self) -> dict[str, list[dict[str, Any]]]:
        return {
            "scenarios": [
                {
                    key: value
                    for key, value in scenario.items()
                    if key not in {"phases", "metrics", "symptoms", "brief"}
                }
                for scenario in SCENARIOS
            ]
        }

    def start_attempt(self, scenario_id: str) -> dict[str, Any]:
        scenario = self._get_scenario(scenario_id)
        attempt_id = str(uuid4())
        attempt = Attempt(scenario_id=scenario_id, metrics=deepcopy(scenario["metrics"]))
        self._attempts.add(attempt_id, attempt)
        return self._attempt_payload(attempt_id, attempt, scenario)

    def submit_choice(self, attempt_id: str, choice_id: str) -> dict[str, Any]:
        attempt = self._attempts.get(attempt_id)
        if attempt is None:
            raise AttemptNotFound
        if attempt.completed:
            raise AttemptAlreadyCompleted

        scenario = self._get_scenario(attempt.scenario_id)
        phase = scenario["phases"][attempt.phase_index]
        choice = next((option for option in phase["options"] if option["id"] == choice_id), None)
        if choice is None:
            raise InvalidChoice

        attempt.score += choice["score"]
        improvement = 0.18 if choice["score"] == 2 else -0.12 if choice["score"] == 0 else 0
        for metric in attempt.metrics:
            adjustment = 1 - improvement if metric["lower_is_better"] else 1 + improvement
            metric["value"] = max(0, metric["value"] * adjustment)

        attempt.history.append({
            "phase_title": phase["title"],
            "choice_label": choice["label"],
            "feedback": choice["feedback"],
            "score_earned": choice["score"],
        })
        attempt.phase_index += 1
        attempt.completed = attempt.phase_index >= len(scenario["phases"])
        return self._attempt_payload(attempt_id, attempt, scenario)

    @staticmethod
    def _get_scenario(scenario_id: str) -> dict[str, Any]:
        scenario = next((item for item in SCENARIOS if item["id"] == scenario_id), None)
        if scenario is None:
            raise ScenarioNotFound
        return scenario

    @staticmethod
    def _attempt_payload(
        attempt_id: str,
        attempt: Attempt,
        scenario: dict[str, Any],
    ) -> dict[str, Any]:
        metrics = []
        for metric in attempt.metrics:
            value = round(metric["value"], metric["precision"])
            metrics.append({**metric, "display": f"{value:g}{metric['unit']}"})
        return {
            "attempt_id": attempt_id,
            "scenario": {key: value for key, value in scenario.items() if key != "phases"},
            "metrics": metrics,
            "phase_index": attempt.phase_index,
            "phase_count": len(scenario["phases"]),
            "phase": scenario["phases"][attempt.phase_index] if not attempt.completed else None,
            "score": attempt.score,
            "history": attempt.history,
            "completed": attempt.completed,
            "result": (
                "resolved" if attempt.completed and attempt.score >= 4
                else "needs-review" if attempt.completed else None
            ),
        }


scenario_service = ScenarioService()
