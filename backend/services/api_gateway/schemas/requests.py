from typing import Literal

from pydantic import BaseModel, EmailStr, Field


class OrderLineInput(BaseModel):
    product_id: str = Field(min_length=1, max_length=80)
    quantity: int = Field(ge=1, le=100)


class CreateOrderInput(BaseModel):
    customer_name: str = Field(min_length=2, max_length=100)
    customer_email: EmailStr = Field(max_length=254)
    payment_method: Literal["card", "paypal", "cash_on_delivery"]
    items: list[OrderLineInput] = Field(min_length=1, max_length=20)


class CreateProductInput(BaseModel):
    id: str = Field(min_length=1, max_length=80, pattern="^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=60)
    description: str = Field(min_length=3, max_length=500)
    price_cents: int = Field(ge=0, le=100_000_000)
    color: str = Field(min_length=1, max_length=40)
    initial_stock: int = Field(default=0, ge=0, le=1_000_000)
