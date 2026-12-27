
from decimal import Decimal
from pydantic import BaseModel, Field


class PreviewOrderResponse(BaseModel):
    confirmation_id: str
    expires_at: str
    restaurant_name: str
    items_count: int
    subtotal: Decimal
    delivery_address: str
    requires_extra_confirmation: bool


class PlaceOrderRequest(BaseModel):
    confirmation_id: str = Field(min_length=36, max_length=36)
    extra_confirmation: bool = False


class OrderItemResponse(BaseModel):
    dish_name: str
    quantity: int
    unit_price: Decimal
    line_total: Decimal


class OrderResponse(BaseModel):
    id: str
    status: str
    restaurant_id: str
    subtotal: Decimal
    delivery_address: str
    items: list[OrderItemResponse]
