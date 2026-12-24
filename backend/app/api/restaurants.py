
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import Restaurant

router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])


@router.get("/")
def search_restaurants(
    city: str | None = None,
    cuisine: str | None = None,
    min_rating: float | None = Query(default=None, ge=0, le=5),
    price_band: int | None = Query(default=None, ge=1, le=4),
    is_open: bool | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = select(Restaurant)

    if city:
        query = query.where(Restaurant.city.ilike(city.strip()))

    if cuisine:
        query = query.where(Restaurant.cuisine.ilike(cuisine.strip()))

    if min_rating is not None:
        query = query.where(Restaurant.rating >= min_rating)

    if price_band is not None:
        query = query.where(Restaurant.price_band == price_band)

    if is_open is not None:
        query = query.where(Restaurant.is_open == is_open)

    query = query.order_by(Restaurant.rating.desc())
    query = query.offset(offset).limit(limit)

    restaurants = db.scalars(query).all()

    return {
        "count": len(restaurants),
        "limit": limit,
        "offset": offset,
        "restaurants": [
            {
                "id": restaurant.id,
                "name": restaurant.name,
                "city": restaurant.city,
                "cuisine": restaurant.cuisine,
                "description": restaurant.description,
                "rating": restaurant.rating,
                "price_band": restaurant.price_band,
                "is_open": restaurant.is_open,
            }
            for restaurant in restaurants
        ],
    }


@router.get("/{restaurant_id}")
def get_restaurant(
    restaurant_id: str,
    db: Session = Depends(get_db),
):
    restaurant = db.get(Restaurant, restaurant_id)

    if restaurant is None:
        raise HTTPException(
            status_code=404,
            detail="Restaurant not found",
        )

    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "description": restaurant.description,
        "rating": restaurant.rating,
        "price_band": restaurant.price_band,
        "is_open": restaurant.is_open,
    }
