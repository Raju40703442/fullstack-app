from fastapi import APIRouter

from services.api_gateway.api import catalog, health, inventory, orders, payments

router = APIRouter()
router.include_router(health.router)
router.include_router(catalog.router)
router.include_router(inventory.router)
router.include_router(orders.router)
router.include_router(payments.router)
