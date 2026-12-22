from fastapi import APIRouter, HTTPException

from services.api_gateway.scenarios.schemas.choice import ChoiceRequest
from services.api_gateway.scenarios.services.scenario_service import (
    AttemptAlreadyCompleted,
    AttemptNotFound,
    InvalidChoice,
    ScenarioNotFound,
    scenario_service,
)

router = APIRouter()


@router.get("/api/scenarios")
def list_scenarios():
    return scenario_service.list_scenarios()


@router.post("/api/scenarios/{scenario_id}/start")
def start_scenario(scenario_id: str):
    try:
        return scenario_service.start_attempt(scenario_id)
    except ScenarioNotFound as error:
        raise HTTPException(status_code=404, detail="Scenario not found") from error


@router.post("/api/attempts/{attempt_id}/choice")
def submit_choice(attempt_id: str, request: ChoiceRequest):
    try:
        return scenario_service.submit_choice(attempt_id, request.choice_id)
    except AttemptNotFound as error:
        raise HTTPException(status_code=404, detail="Practice attempt not found") from error
    except AttemptAlreadyCompleted as error:
        raise HTTPException(status_code=409, detail="This practice attempt is already complete") from error
    except InvalidChoice as error:
        raise HTTPException(
            status_code=400,
            detail="Choice is not valid for the current phase",
        ) from error
    except ScenarioNotFound as error:
        raise HTTPException(status_code=404, detail="Scenario not found") from error
