import sqlite3
from typing import Any

from fastapi import APIRouter, HTTPException

from services.payments.repositories import payments_repository as repository
from services.payments.schemas import CreatePayment

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    repository.health_check()
    return {"status": "ok", "service": "payments"}


@router.get("/payments")
def list_payments() -> dict[str, list[dict[str, Any]]]:
    return {"payments": repository.list_payments()}


@router.post("/payments", status_code=201)
def create_payment(payload: CreatePayment) -> dict[str, Any]:
    try:
        return repository.create_payment(payload.model_dump())
    except sqlite3.IntegrityError as error:
        if "UNIQUE constraint failed" in str(error):
            raise HTTPException(
                status_code=409,
                detail="Payment already exists for this order",
            ) from error
        raise


@router.post("/payments/{payment_id}/void")
def void_payment(payment_id: str) -> dict[str, Any]:
    try:
        return repository.void_payment(payment_id)
    except repository.PaymentNotFound as error:
        raise HTTPException(status_code=404, detail="Payment not found") from error
    except repository.PaymentCannotBeVoided as error:
        raise HTTPException(status_code=409, detail="Payment cannot be voided") from error


@router.post("/payments/orders/{order_id}/void")
def void_order_payment(order_id: str) -> dict[str, Any]:
    return repository.void_order_payment(order_id)
