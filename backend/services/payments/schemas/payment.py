from typing import Literal

from pydantic import BaseModel, Field


class CreatePayment(BaseModel):
    order_id: str = Field(min_length=1, max_length=100)
    customer_name: str = Field(min_length=2, max_length=100)
    method: Literal["card", "paypal", "cash_on_delivery"]
    amount_cents: int = Field(ge=0, le=2_000_000_000_000)
