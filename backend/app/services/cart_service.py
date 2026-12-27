
from decimal import Decimal

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from backend.app.models import Cart, CartItem, Dish, User


def get_or_create_cart(db: Session, user: User) -> Cart:
    cart = db.query(Cart).filter(Cart.user_id == user.id).first()

    if not cart:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()

    return cart


def validate_dish_for_user(user: User, dish: Dish) -> None:
    allowed_diets = {
        "veg": {"veg"},
        "jain": {"veg"},
        "eggetarian": {"veg", "egg"},
        "nonveg": {"veg", "egg", "nonveg"},
    }

    if dish.veg_type not in allowed_diets.get(user.diet, set()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This dish does not match your {user.diet} diet preference.",
        )

    if user.diet == "jain" and not dish.jain_friendly:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This dish is not marked as Jain-friendly.",
        )

    user_allergens = {a.strip().lower() for a in (user.allergens or [])}
    dish_allergens = {a.strip().lower() for a in (dish.allergens or [])}

    conflicts = user_allergens.intersection(dish_allergens)

    if conflicts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Dish contains your allergen(s): {', '.join(sorted(conflicts))}.",
        )


def add_item_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int,
) -> Cart:
    dish = (
        db.query(Dish)
        .options(joinedload(Dish.restaurant))
        .filter(Dish.id == dish_id)
        .first()
    )

    if not dish:
        raise HTTPException(status_code=404, detail="Dish not found.")

    if not dish.restaurant.is_open:
        raise HTTPException(
            status_code=409,
            detail="This restaurant is currently closed.",
        )

    validate_dish_for_user(user, dish)

    cart = get_or_create_cart(db, user)

    existing_items = (
        db.query(CartItem)
        .options(joinedload(CartItem.dish))
        .filter(CartItem.cart_id == cart.id)
        .all()
    )

    if existing_items:
        current_restaurant_id = existing_items[0].dish.restaurant_id

        if current_restaurant_id != dish.restaurant_id:
            raise HTTPException(
                status_code=409,
                detail="Your cart already contains items from another restaurant. Clear your cart before switching restaurants.",
            )

    item = next(
        (item for item in existing_items if item.dish_id == dish.id),
        None,
    )

    if item:
        if item.quantity + quantity > 99:
            raise HTTPException(
                status_code=400,
                detail="Maximum quantity per dish is 99.",
            )
        item.quantity += quantity
    else:
        item = CartItem(
            cart_id=cart.id,
            dish_id=dish.id,
            quantity=quantity,
            unit_price=Decimal(str(dish.price)),
        )
        db.add(item)

    db.flush()
    return cart


def get_cart(db: Session, user: User) -> Cart | None:
    return (
        db.query(Cart)
        .options(
            joinedload(Cart.items).joinedload(CartItem.dish)
        )
        .filter(Cart.user_id == user.id)
        .first()
    )


def clear_cart(db: Session, user: User) -> None:
    cart = get_or_create_cart(db, user)
    cart.items.clear()
    db.flush()
