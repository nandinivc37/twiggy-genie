
from decimal import Decimal

from pydantic import BaseModel, Field


class AddCartItemRequest(BaseModel):
    dish_id: str
    quantity: int = Field(default=1, ge=1, le=99)


class UpdateCartItemRequest(BaseModel):
    quantity: int = Field(ge=1, le=99)


class CartItemResponse(BaseModel):
    id: str
    dish_id: str
    dish_name: str
    veg_type: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class CartResponse(BaseModel):
    id: str
    restaurant_id: str | None
    restaurant_name: str | None
    items: list[CartItemResponse]
    subtotal: Decimal
