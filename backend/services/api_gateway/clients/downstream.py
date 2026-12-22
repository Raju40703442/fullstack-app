from __future__ import annotations

import logging
from typing import Any

import httpx
from fastapi import HTTPException, Request

from services.shared.config import settings

logger = logging.getLogger("shopeasy.gateway")
SERVICE_URLS = settings.service_urls


async def service_request(
    request: Request,
    service: str,
    method: str,
    path: str,
    *,
    payload: dict[str, Any] | None = None,
) -> Any:
    url = f"{SERVICE_URLS[service]}{path}"
    try:
        headers = {}
        request_id = getattr(request.state, "request_id", None)
        if request_id:
            headers["X-Request-ID"] = request_id
        response = await request.app.state.http.request(
            method,
            url,
            json=payload,
            headers=headers,
        )
    except httpx.RequestError as error:
        logger.warning("Downstream service request failed", extra={"service": service, "url": url})
        raise HTTPException(status_code=503, detail=f"{service.title()} service is unavailable") from error
    try:
        result = response.json()
    except ValueError:
        result = {"detail": f"{service.title()} service returned an invalid response"}
    if not response.is_success:
        detail = result.get("detail", f"HTTP {response.status_code}") if isinstance(result, dict) else str(result)
        status = response.status_code if 400 <= response.status_code < 500 else 502
        raise HTTPException(status_code=status, detail=f"{service.title()} service: {detail}")
    return result
