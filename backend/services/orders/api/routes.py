from typing import Any

from fastapi import APIRouter, HTTPException

from services.orders.repositories import orders_repository as repository
from services.orders.schemas import CreateOrder, OrderUpdate
from services.shared.db.connection import INTEGRITY_ERRORS, is_unique_violation

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    repository.health_check()
    return {"status": "ok", "service": "orders"}


@router.get("/orders")
def list_orders() -> dict[str, list[dict[str, Any]]]:
    return {"orders": repository.list_orders()}


@router.post("/orders", status_code=201)
def create_order(payload: CreateOrder) -> dict[str, Any]:
    try:
        return repository.create_order(payload.model_dump())
    except INTEGRITY_ERRORS as error:
        if is_unique_violation(error):
            raise HTTPException(status_code=409, detail="Order already exists") from error
        raise


@router.patch("/orders/{order_id}")
def update_order(order_id: str, payload: OrderUpdate) -> dict[str, Any]:
    try:
        return repository.update_order(order_id, payload.status, payload.payment_status)
    except repository.OrderNotFound as error:
        raise HTTPException(status_code=404, detail="Order not found") from error
