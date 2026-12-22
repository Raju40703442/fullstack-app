from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from fastapi import HTTPException, Request

from services.api_gateway.clients.downstream import service_request
from services.api_gateway.schemas.requests import CreateOrderInput

logger = logging.getLogger("shopeasy.checkout")


async def _compensate(request: Request, order_id: str, payment_id: str | None) -> None:
    failures: list[str] = []
    payment_path = (
        f"/payments/{payment_id}/void"
        if payment_id
        else f"/payments/orders/{order_id}/void"
    )
    try:
        await service_request(request, "payments", "POST", payment_path)
    except HTTPException as error:
        failures.append(f"payment void ({error.detail})")

    try:
        await service_request(
            request,
            "orders",
            "PATCH",
            f"/orders/{order_id}",
            payload={
                "status": "payment_failed",
                "payment_status": "voided" if payment_id else "failed",
            },
        )
    except HTTPException as error:
        failures.append(f"order update ({error.detail})")

    try:
        await service_request(request, "inventory", "DELETE", f"/reservations/{order_id}")
    except HTTPException as error:
        failures.append(f"stock release ({error.detail})")

    if failures:
        logger.error(
            "Checkout compensation incomplete",
            extra={"order_id": order_id, "failures": failures},
        )
        raise HTTPException(
            status_code=502,
            detail=f"Checkout failed and compensation needs attention for order {order_id}",
        )


async def create_order(payload: CreateOrderInput, request: Request) -> dict[str, Any]:
    customer_name = payload.customer_name.strip()
    if len(customer_name) < 2:
        raise HTTPException(status_code=422, detail="A valid customer name is required")

    catalog_data = await service_request(request, "catalog", "GET", "/products")
    products = {item["id"]: item for item in catalog_data["products"]}
    quantities: dict[str, int] = {}
    for item in payload.items:
        quantities[item.product_id] = quantities.get(item.product_id, 0) + item.quantity

    order_lines = []
    for product_id, quantity in quantities.items():
        product = products.get(product_id)
        if product is None:
            raise HTTPException(status_code=404, detail=f"Product not found: {product_id}")
        order_lines.append({
            "product_id": product_id,
            "product_name": product["name"],
            "quantity": quantity,
            "unit_price_cents": product["price_cents"],
        })

    order_id = f"SE-{uuid4().hex[:8].upper()}"
    await service_request(
        request,
        "inventory",
        "POST",
        "/reservations",
        payload={
            "order_id": order_id,
            "items": [
                {"product_id": line["product_id"], "quantity": line["quantity"]}
                for line in order_lines
            ],
        },
    )

    try:
        order = await service_request(
            request,
            "orders",
            "POST",
            "/orders",
            payload={
                "id": order_id,
                "customer_name": customer_name,
                "customer_email": str(payload.customer_email),
                "payment_method": payload.payment_method,
                "items": order_lines,
            },
        )
    except HTTPException:
        await service_request(request, "inventory", "DELETE", f"/reservations/{order_id}")
        raise

    payment: dict[str, Any] | None = None
    try:
        payment = await service_request(
            request,
            "payments",
            "POST",
            "/payments",
            payload={
                "order_id": order_id,
                "customer_name": customer_name,
                "method": payload.payment_method,
                "amount_cents": order["total_cents"],
            },
        )
        status = "confirmed" if payment["status"] == "authorized" else "processing"
        order = await service_request(
            request,
            "orders",
            "PATCH",
            f"/orders/{order_id}",
            payload={"status": status, "payment_status": payment["status"]},
        )
        await service_request(
            request,
            "inventory",
            "POST",
            f"/reservations/{order_id}/commit",
        )
    except HTTPException:
        await _compensate(request, order_id, payment["id"] if payment else None)
        raise
    return order
