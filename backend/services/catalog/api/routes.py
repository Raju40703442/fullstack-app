from typing import Any

from fastapi import APIRouter, HTTPException, Response

from services.catalog.repositories import catalog_repository as repository
from services.catalog.schemas import ProductInput
from services.shared.db.connection import INTEGRITY_ERRORS, is_unique_violation

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    repository.health_check()
    return {"status": "ok", "service": "catalog"}


@router.get("/products")
def list_products() -> dict[str, list[dict[str, Any]]]:
    return {"products": repository.list_products()}


@router.get("/products/{product_id}")
def get_product(product_id: str) -> dict[str, Any]:
    product = repository.get_product(product_id)
    if product is None:
        raise HTTPException(status_code=404, detail=f"Product not found: {product_id}")
    return product


@router.post("/products", status_code=201)
def create_product(product: ProductInput) -> dict[str, Any]:
    try:
        repository.create_product(product.model_dump())
    except INTEGRITY_ERRORS as error:
        if is_unique_violation(error):
            raise HTTPException(status_code=409, detail="A product with this id already exists") from error
        raise
    return product.model_dump()


@router.delete("/products/{product_id}", status_code=204)
def delete_product(product_id: str) -> Response:
    repository.delete_product(product_id)
    return Response(status_code=204)
