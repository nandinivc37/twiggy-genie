
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.app.api.auth import get_current_user
from backend.app.database import get_db
from backend.app.models import CartItem, User
from backend.app.schemas.cart import (
    AddCartItemRequest,
    CartItemResponse,
    CartResponse,
    UpdateCartItemRequest,
)
from backend.app.services.cart_service import (
    add_item_to_cart,
    clear_cart,
    get_cart,
    get_or_create_cart,
)

router = APIRouter(prefix="/api/cart", tags=["Cart"])


def build_cart_response(cart) -> CartResponse:
    items = []
    subtotal = Decimal("0.00")
    restaurant_id = None
    restaurant_name = None

    for item in cart.items:
        dish = item.dish
        line_total = Decimal(str(item.unit_price)) * item.quantity
        subtotal += line_total

        restaurant_id = dish.restaurant_id
        restaurant_name = dish.restaurant.name

        items.append(
            CartItemResponse(
                id=item.id,
                dish_id=dish.id,
                dish_name=dish.name,
                veg_type=dish.veg_type,
                quantity=item.quantity,
                unit_price=Decimal(str(item.unit_price)),
                line_total=line_total,
            )
        )

    return CartResponse(
        id=cart.id,
        restaurant_id=restaurant_id,
        restaurant_name=restaurant_name,
        items=items,
        subtotal=subtotal,
    )


@router.get("/", response_model=CartResponse)
def view_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_cart(db, current_user)

    if not cart:
        cart = get_or_create_cart(db, current_user)
        db.commit()
        cart = get_cart(db, current_user)

    return build_cart_response(cart)


@router.post("/items", response_model=CartResponse, status_code=status.HTTP_201_CREATED)
def add_cart_item(
    request: AddCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = add_item_to_cart(
        db=db,
        user=current_user,
        dish_id=request.dish_id,
        quantity=request.quantity,
    )
    db.commit()

    cart = get_cart(db, current_user)
    return build_cart_response(cart)


@router.patch("/items/{item_id}", response_model=CartResponse)
def update_cart_item(
    item_id: str,
    request: UpdateCartItemRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_cart(db, current_user)

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found.")

    item = next((item for item in cart.items if item.id == item_id), None)

    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found.")

    item.quantity = request.quantity
    db.commit()

    cart = get_cart(db, current_user)
    return build_cart_response(cart)


@router.delete("/items/{item_id}", response_model=CartResponse)
def remove_cart_item(
    item_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    cart = get_cart(db, current_user)

    if not cart:
        raise HTTPException(status_code=404, detail="Cart not found.")

    item = next((item for item in cart.items if item.id == item_id), None)

    if not item:
        raise HTTPException(status_code=404, detail="Cart item not found.")

    db.delete(item)
    db.commit()

    cart = get_cart(db, current_user)
    return build_cart_response(cart)


@router.delete("/", response_model=CartResponse)
def empty_cart(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    clear_cart(db, current_user)
    db.commit()

    cart = get_cart(db, current_user)
    return build_cart_response(cart)
