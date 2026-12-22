from sqlalchemy import func, select

from backend.app.database import SessionLocal
from backend.app.models import Dish, Restaurant


def verify_dataset():
    db = SessionLocal()

    try:
        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        print("=== TWIGGY GENIE DATABASE VERIFICATION ===")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")

        print("\n=== SAMPLE RESTAURANTS ===")
        restaurants = db.scalars(
            select(Restaurant).limit(5)
        ).all()

        for restaurant in restaurants:
            print(
                f"{restaurant.id} | {restaurant.name} | "
                f"{restaurant.city} | {len(restaurant.dishes)} dishes"
            )

        print("\n=== SAMPLE DISHES ===")
        dishes = db.scalars(select(Dish).limit(5)).all()

        for dish in dishes:
            print(
                f"{dish.id} | {dish.name} | "
                f"₹{dish.price} | {dish.veg_type}"
            )

    finally:
        db.close()


if __name__ == "__main__":
    verify_dataset()