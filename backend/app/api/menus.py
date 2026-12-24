
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Dish, Restaurant

router = APIRouter(
    prefix="/api/restaurants",
    tags=["Menus"],
)


@router.get("/{restaurant_id}/menu")
def get_menu(
    restaurant_id: str,
    veg_type: str | None = Query(
        default=None,
        pattern="^(veg|egg|nonveg)$",
    ),
    jain_only: bool = False,
    exclude_allergens: list[str] = Query(default=[]),
    max_price: float | None = Query(default=None, gt=0),
    limit: int = Query(default=100, ge=1, le=300),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    query = select(Dish).where(
        Dish.restaurant_id == restaurant_id
    )

    if veg_type:
        query = query.where(Dish.veg_type == veg_type)

    if jain_only:
        query = query.where(Dish.jain_friendly.is_(True))

    if max_price is not None:
        query = query.where(Dish.price <= max_price)

    dishes = db.scalars(query).all()

    # Exclude dishes containing any prohibited allergen.
    excluded = {item.strip().lower() for item in exclude_allergens}

    if excluded:
        dishes = [
            dish
            for dish in dishes
            if not excluded.intersection(
                allergen.lower()
                for allergen in (dish.allergens or [])
            )
        ]

    total = len(dishes)
    dishes = dishes[offset:offset + limit]

    return {
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "count": len(dishes),
        "total_matching": total,
        "limit": limit,
        "offset": offset,
        "dishes": [
            {
                "id": dish.id,
                "name": dish.name,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": dish.allergens,
                "price": float(dish.price),
                "prep_minutes": dish.prep_minutes,
                "rating": float(dish.rating),
            }
            for dish in dishes
        ],
    }
