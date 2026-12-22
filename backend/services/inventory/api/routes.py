from typing import Any

from fastapi import APIRouter, HTTPException

from services.inventory.repositories import inventory_repository as repository
from services.inventory.schemas import ReservationInput, StockAdjustment

router = APIRouter()


@router.get("/health")
def health() -> dict[str, str]:
    repository.health_check()
    return {"status": "ok", "service": "inventory"}


@router.get("/inventory")
def list_inventory() -> dict[str, Any]:
    return repository.list_inventory()


@router.put("/inventory/{product_id}")
def set_stock(product_id: str, adjustment: StockAdjustment) -> dict[str, Any]:
    return repository.set_stock(product_id, adjustment.quantity)


@router.delete("/inventory/{product_id}")
def delete_stock(product_id: str) -> dict[str, str]:
    try:
        repository.delete_stock(product_id)
    except repository.ReservationAlreadyReleased as error:
        raise HTTPException(
            status_code=409,
            detail="Cannot remove stock with active reservations",
        ) from error
    return {"product_id": product_id, "status": "deleted"}


@router.post("/reservations", status_code=201)
def reserve_stock(payload: ReservationInput) -> dict[str, str]:
    try:
        repository.reserve_stock(payload.order_id, [item.model_dump() for item in payload.items])
    except repository.ReservationAlreadyExists as error:
        raise HTTPException(status_code=409, detail="Stock is already reserved for this order") from error
    except repository.InventoryItemNotFound as error:
        product_id = error.args[0]
        raise HTTPException(status_code=404, detail=f"Inventory item not found: {product_id}") from error
    except repository.InsufficientStock as error:
        product_id = error.args[0]
        raise HTTPException(status_code=409, detail=f"Not enough stock for {product_id}") from error
    return {"order_id": payload.order_id, "status": "reserved"}


@router.post("/reservations/{order_id}/commit")
def commit_reservation(order_id: str) -> dict[str, str]:
    try:
        repository.commit_reservation(order_id)
    except repository.ReservationNotFound as error:
        raise HTTPException(status_code=404, detail="Reservation not found") from error
    except repository.ActiveReservationExists as error:
        raise HTTPException(status_code=409, detail="Reservation was already released") from error
    return {"order_id": order_id, "status": "committed"}


@router.delete("/reservations/{order_id}")
def release_reservation(order_id: str) -> dict[str, str]:
    repository.release_reservation(order_id)
    return {"order_id": order_id, "status": "released"}
