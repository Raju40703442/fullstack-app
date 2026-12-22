from pydantic import BaseModel, Field


class ProductInput(BaseModel):
    id: str = Field(min_length=1, max_length=80, pattern="^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=2, max_length=120)
    category: str = Field(min_length=2, max_length=60)
    description: str = Field(min_length=3, max_length=500)
    price_cents: int = Field(ge=0, le=100_000_000)
    color: str = Field(min_length=1, max_length=40)
