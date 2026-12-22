import asyncio
from typing import Any

from fastapi import APIRouter, Request

from services.api_gateway.clients.downstream import service_request

router = APIRouter()


@router.get("/api/inventory")
async def get_inventory(request: Request) -> dict[str, Any]:
    inventory_data, catalog_data = await asyncio.gather(
        service_request(request, "inventory", "GET", "/inventory"),
        service_request(request, "catalog", "GET", "/products"),
    )
    products = {item["id"]: item for item in catalog_data["products"]}
    items = [
        {
            "product_id": item["product_id"],
            "name": products[item["product_id"]]["name"] if item["product_id"] in products else item["product_id"],
            "category": products[item["product_id"]]["category"] if item["product_id"] in products else "Unlisted",
            "quantity": item["quantity"],
            "reserved": item["reserved"],
        }
        for item in inventory_data["items"]
    ]
    return {**inventory_data, "items": items}
