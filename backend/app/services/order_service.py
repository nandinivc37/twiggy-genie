
import hashlib
import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy.orm import Session, joinedload

from backend.app.models import (
    Cart, CartItem, Dish, Order, OrderItem, Restaurant, User
)
from backend.app.services.cart_service import validate_dish_for_user

CONFIRMATION_TTL_MINUTES = 5
EXTRA_CONFIRMATION_THRESHOLD = Decimal("2000.00")


def _cart_snapshot(cart: Cart) -> str:
    items = sorted(
        [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price),
            }
            for item in cart.items
        ],
        key=lambda item: item["dish_id"],
    )
    raw = json.dumps(items, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def _load_cart(db: Session, user: User) -> Cart:
    cart = (
        db.query(Cart)
        .options(joinedload(Cart.items).joinedload(CartItem.dish))
        .filter(Cart.user_id == user.id)
        .first()
    )
    if not cart or not cart.items:
        raise HTTPException(status_code=400, detail="Your cart is empty.")
    return cart


def _validate_checkout(db: Session, user: User, cart: Cart):
    restaurant_ids = {item.dish.restaurant_id for item in cart.items}
    if len(restaurant_ids) != 1:
        raise HTTPException(status_code=400, detail="Cart must contain one restaurant.")

    restaurant_id = next(iter(restaurant_ids))
    restaurant = db.get(Restaurant, restaurant_id)

    if not restaurant or not restaurant.is_open:
        raise HTTPException(status_code=409, detail="Restaurant is closed.")

    for item in cart.items:
        dish = db.get(Dish, item.dish_id)
        if not dish:
            raise HTTPException(status_code=400, detail="A cart item is no longer available.")
        validate_dish_for_user(user, dish)

    subtotal = sum(
        (Decimal(str(item.unit_price)) * item.quantity for item in cart.items),
        Decimal("0.00"),
    )

    if subtotal > Decimal(str(user.budget)):
        raise HTTPException(
            status_code=400,
            detail=f"Order total ₹{subtotal} exceeds your ₹{user.budget} budget.",
        )

    if not user.address:
        raise HTTPException(
            status_code=400,
            detail="Please add a delivery address to your profile before checkout.",
        )

    return restaurant, subtotal


def preview_order(db: Session, user: User):
    cart = _load_cart(db, user)
    restaurant, subtotal = _validate_checkout(db, user, cart)

    confirmation_id = str(uuid4())
    expires_at = datetime.now(timezone.utc) + timedelta(
        minutes=CONFIRMATION_TTL_MINUTES
    )

    # Store the preview as a pending Order. It cannot be placed
    # until the matching confirmation ID is supplied.
    order = Order(
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="PENDING_CONFIRMATION",
        subtotal=subtotal,
        delivery_address=user.address,
        confirmation_id=confirmation_id,
        confirmation_expires_at=expires_at,
    )

    db.add(order)
    db.flush()

    for item in cart.items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                quantity=item.quantity,
                unit_price=item.unit_price,
            )
        )

    return {
        "confirmation_id": confirmation_id,
        "expires_at": expires_at.isoformat(),
        "restaurant_name": restaurant.name,
        "items_count": sum(item.quantity for item in cart.items),
        "subtotal": subtotal,
        "delivery_address": user.address,
        "requires_extra_confirmation": subtotal > EXTRA_CONFIRMATION_THRESHOLD,
    }

def place_order(db: Session, user: User, confirmation_id: str, extra_confirmation: bool = False,):
    order = (
        db.query(Order)
        
        .filter(
            Order.confirmation_id == confirmation_id,
            Order.user_id == user.id,
        )
        .with_for_update()
        .first()
    )

    if not order:
        raise HTTPException(status_code=404, detail="Invalid confirmation ID.")

    if order.status != "PENDING_CONFIRMATION":
        raise HTTPException(status_code=409, detail="This confirmation has already been used.")

    now = datetime.now(timezone.utc)
    expires_at = order.confirmation_expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if now >= expires_at:
        order.status = "EXPIRED"
        db.flush()
        raise HTTPException(status_code=410, detail="Confirmation has expired. Preview again.")

    cart = _load_cart(db, user)
    current_snapshot = _cart_snapshot(cart)

    preview_items = sorted(
        [
            {
                "dish_id": item.dish_id,
                "quantity": item.quantity,
                "unit_price": str(item.unit_price),
            }
            for item in order.items
        ],
        key=lambda item: item["dish_id"],
    )
    preview_raw = json.dumps(preview_items, sort_keys=True, separators=(",", ":"))
    preview_snapshot = hashlib.sha256(preview_raw.encode()).hexdigest()

    if current_snapshot != preview_snapshot:
        order.status = "INVALIDATED"
        db.flush()
        raise HTTPException(status_code=409, detail="Cart changed. Preview your order again.")

    restaurant, subtotal = _validate_checkout(db, user, cart)
    if subtotal > EXTRA_CONFIRMATION_THRESHOLD and not extra_confirmation:
        raise HTTPException(
            status_code=428,
            detail="This order exceeds ₹2,000. Explicitly confirm the higher total.",
        )

    if subtotal != order.subtotal:
        raise HTTPException(status_code=409, detail="Order total changed. Preview again.")

    order.status = "PLACED"
    order.updated_at = now

    # Clear the cart only after successful placement.
    cart.items.clear()
    db.flush()

    return order


def track_order(db: Session, user: User, order_id: str):
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id, Order.user_id == user.id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail="Order not found.")
    return order


def cancel_order(db: Session, user: User, order_id: str):
    order = track_order(db, user, order_id)

    if order.status != "PLACED":
        raise HTTPException(
            status_code=409,
            detail="Only orders in PLACED status can be cancelled.",
        )

    order.status = "CANCELLED"
    db.flush()
    return order
