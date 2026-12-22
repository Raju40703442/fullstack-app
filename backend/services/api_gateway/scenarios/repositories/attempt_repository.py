from services.api_gateway.scenarios.models.attempt import Attempt


class AttemptRepository:
    def __init__(self) -> None:
        self._attempts: dict[str, Attempt] = {}

    def get(self, attempt_id: str) -> Attempt | None:
        return self._attempts.get(attempt_id)

    def add(self, attempt_id: str, attempt: Attempt) -> None:
        self._attempts[attempt_id] = attempt
