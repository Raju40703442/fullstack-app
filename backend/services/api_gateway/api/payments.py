from typing import Any

from fastapi import APIRouter, Request

from services.api_gateway.clients.downstream import service_request

router = APIRouter()


@router.get("/api/payments")
async def get_payments(request: Request) -> dict[str, Any]:
    return await service_request(request, "payments", "GET", "/payments")
