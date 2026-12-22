from pydantic import BaseModel, Field


class LineItem(BaseModel):
    product_id: str = Field(min_length=1, max_length=80)
    quantity: int = Field(ge=1, le=100)


class ReservationInput(BaseModel):
    order_id: str = Field(min_length=1, max_length=100)
    items: list[LineItem] = Field(min_length=1, max_length=20)


class StockAdjustment(BaseModel):
    quantity: int = Field(ge=0, le=1_000_000)
