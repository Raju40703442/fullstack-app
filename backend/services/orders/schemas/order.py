from typing import Literal

from pydantic import BaseModel, Field


class OrderLine(BaseModel):
    product_id: str
    product_name: str
    quantity: int = Field(ge=1)
    unit_price_cents: int = Field(ge=0)


class CreateOrder(BaseModel):
    id: str
    customer_name: str
    customer_email: str
    payment_method: Literal["card", "paypal", "cash_on_delivery"]
    items: list[OrderLine] = Field(min_length=1)


class OrderUpdate(BaseModel):
    status: Literal["processing", "confirmed", "payment_failed", "cancelled"]
    payment_status: Literal["authorized", "pending", "failed", "voided"]
