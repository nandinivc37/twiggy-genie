
import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.database import Base, SessionLocal, engine
from backend.app.models import Dish, Restaurant


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATA_DIR = (
    PROJECT_ROOT
    / "data"
    / "raw"
    / "1797832421911-twiggy_genie_v1"
    / "twiggy_genie_v1"
)


def load_json(filename: str):
    file_path = DATA_DIR / filename

    if not file_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {file_path}")

    with file_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def import_restaurants(db: Session, records: list[dict]):
    for record in records:
        db.merge(Restaurant(**record))

    db.flush()
    print(f"Processed {len(records)} restaurants.")


def import_dishes(db: Session, records: list[dict]):
    for record in records:
        db.merge(Dish(**record))

    db.flush()
    print(f"Processed {len(records)} dishes.")


def run_import():
    print("Starting Twiggy Genie dataset import...")

    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    print(f"Loaded {len(restaurants)} restaurant records.")
    print(f"Loaded {len(dishes)} dish records.")

    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        import_restaurants(db, restaurants)
        import_dishes(db, dishes)

        db.commit()

        print("\nDataset import completed successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    run_import()
