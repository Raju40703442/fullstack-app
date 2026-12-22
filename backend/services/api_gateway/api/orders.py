from typing import Any

from fastapi import APIRouter, Request

from services.api_gateway.clients.downstream import service_request
from services.api_gateway.schemas.requests import CreateOrderInput
from services.api_gateway.services.checkout import create_order

router = APIRouter()


@router.get("/api/orders")
async def get_orders(request: Request) -> dict[str, Any]:
    return await service_request(request, "orders", "GET", "/orders")


@router.post("/api/orders", status_code=201)
async def post_order(payload: CreateOrderInput, request: Request) -> dict[str, Any]:
    return await create_order(payload, request)
