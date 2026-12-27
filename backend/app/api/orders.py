from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.api.auth import get_current_user
from backend.app.models import User
from backend.app.schemas.order import (
    PreviewOrderResponse,
    PlaceOrderRequest,
    OrderResponse,
    OrderItemResponse,
)
from backend.app.services.order_service import (
    preview_order,
    place_order,
    track_order,
    cancel_order,
)

router = APIRouter(prefix="/api/orders", tags=["Orders"])


def serialize_order(order):
    return OrderResponse(
        id=order.id,
        status=order.status,
        restaurant_id=order.restaurant_id,
        subtotal=order.subtotal,
        delivery_address=order.delivery_address,
        items=[
            OrderItemResponse(
                dish_name=item.dish_name,
                quantity=item.quantity,
                unit_price=item.unit_price,
                line_total=item.unit_price * item.quantity,
            )
            for item in order.items
        ],
    )


@router.post("/preview", response_model=PreviewOrderResponse)
def create_order_preview(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    result = preview_order(db, user)
    db.commit()
    return result


@router.post("/place", response_model=OrderResponse)
def create_order(
    payload: PlaceOrderRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = place_order(
        db,
        user,
        payload.confirmation_id,
        payload.extra_confirmation,
    )
    db.commit()
    return serialize_order(order)


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = track_order(db, user, order_id)
    return serialize_order(order)


@router.post("/{order_id}/cancel", response_model=OrderResponse)
def cancel_existing_order(
    order_id: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    order = cancel_order(db, user, order_id)
    db.commit()
    return serialize_order(order)