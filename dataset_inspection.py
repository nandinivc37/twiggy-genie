
import json
from pathlib import Path
from collections import Counter

folder = next(Path("data/raw").rglob("restaurants.json")).parent

def load(filename):
    with open(folder / filename) as f:
        return json.load(f)

restaurants = load("restaurants.json")
dishes = load("dishes.json")
intents = load("intents.json")

print("\n--- RESTAURANT DISTRIBUTION ---")
print("Cities:", Counter(r["city"] for r in restaurants))
print("Cuisines:", Counter(r["cuisine"] for r in restaurants))
print("Open:", Counter(r["is_open"] for r in restaurants))

print("\n--- DISH DISTRIBUTION ---")
print("Diet:", Counter(d["veg_type"] for d in dishes))
print("Jain friendly:", Counter(d["jain_friendly"] for d in dishes))
print("Spice:", Counter(d["spice_level"] for d in dishes))

print("\n--- INTENT DISTRIBUTION ---")
print("Diets:", Counter(i["profile"]["diet"] for i in intents))
print("Cities:", Counter(i["profile"]["city"] for i in intents))

print("\n--- INTENT EXPECTATIONS ---")
for intent in intents:
    print(f'\nIntent {intent["id"]}: {intent["text"]}')
    print("Expected:", intent["expect"])
