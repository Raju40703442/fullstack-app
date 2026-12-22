import asyncio
import logging
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from services.api_gateway.clients.downstream import service_request
from services.api_gateway.schemas.requests import CreateProductInput

logger = logging.getLogger("shopeasy.catalog")
router = APIRouter()


@router.get("/api/catalog")
async def get_catalog(request: Request) -> dict[str, Any]:
    catalog_data, inventory_data = await asyncio.gather(
        service_request(request, "catalog", "GET", "/products"),
        service_request(request, "inventory", "GET", "/inventory"),
    )
    stock = {item["product_id"]: item["quantity"] for item in inventory_data["items"]}
    return {
        "products": [
            {**product, "stock": stock.get(product["id"], 0)}
            for product in catalog_data["products"]
        ]
    }


@router.post("/api/catalog", status_code=201)
async def create_product(payload: CreateProductInput, request: Request) -> dict[str, Any]:
    product = payload.model_dump(exclude={"initial_stock"})
    created = await service_request(request, "catalog", "POST", "/products", payload=product)
    try:
        stock = await service_request(
            request,
            "inventory",
            "PUT",
            f"/inventory/{payload.id}",
            payload={"quantity": payload.initial_stock},
        )
    except HTTPException as error:
        failures = []
        for service, method, path in (
            ("inventory", "DELETE", f"/inventory/{payload.id}"),
            ("catalog", "DELETE", f"/products/{payload.id}"),
        ):
            try:
                await service_request(request, service, method, path)
            except HTTPException as cleanup_error:
                failures.append(cleanup_error.detail)
        if failures:
            logger.error(
                "Catalog creation compensation incomplete",
                extra={"product_id": payload.id, "failures": failures},
            )
            raise HTTPException(
                status_code=502,
                detail=f"Product creation failed and cleanup needs attention for {payload.id}",
            ) from error
        raise
    return {**created, "stock": stock["quantity"]}
