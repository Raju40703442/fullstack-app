import asyncio
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from services.api_gateway.clients.downstream import SERVICE_URLS, service_request

router = APIRouter()


@router.get("/api/health")
async def health(request: Request) -> dict[str, Any]:
    services = list(SERVICE_URLS)
    results = await asyncio.gather(
        *(service_request(request, service, "GET", "/health") for service in services),
        return_exceptions=True,
    )
    status = {
        service: result if isinstance(result, dict) else {"status": "down"}
        for service, result in zip(services, results)
    }
    if any(item.get("status") != "ok" for item in status.values()):
        raise HTTPException(status_code=503, detail={"status": "degraded", "services": status})
    return {"status": "ok", "service": "api-gateway", "services": status}
