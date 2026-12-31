"""Summarise the prepared data. Yelp's terms restrict publishing this output."""

from pathlib import Path

import pandas as pd

from restaurants.cuisines import YELP_CUISINES, match_cuisines

DATA_DIR = Path(__file__).resolve().parent / "data"

METRO_BY_STATE = {
    "PA": "Philadelphia",
    "NJ": "Philadelphia",
    "DE": "Philadelphia",
    "FL": "Tampa Bay",
    "LA": "New Orleans",
    "TN": "Nashville",
    "MO": "St. Louis",
    "IL": "St. Louis",
    "IN": "Indianapolis",
    "AZ": "Tucson",
    "NV": "Reno",
    "ID": "Boise",
    "CA": "Santa Barbara",
    "AB": "Edmonton",
}


def main():
    restaurants = pd.read_parquet(DATA_DIR / "restaurants.parquet")
    reviews = pd.read_parquet(DATA_DIR / "reviews.parquet")
    restaurants["metro"] = restaurants["state"].map(METRO_BY_STATE).fillna("Other")
    restaurants["has_cuisine"] = [
        bool(match_cuisines(categories, YELP_CUISINES))
        for categories in restaurants["categories"]
    ]
    restaurants["has_price"] = restaurants["price"].notna()
    restaurants["complete"] = restaurants["has_cuisine"] & restaurants["has_price"]
    coverage = ["has_cuisine", "has_price", "complete"]
    reviews = reviews.merge(
        restaurants[["business_id", "city", "state", "metro"]], on="business_id"
    )

    print(f"Restaurants: {len(restaurants):,}")
    print(f"Users:       {reviews['user_id'].nunique():,}")
    print(f"Reviews:     {len(reviews):,}")
    print(f"Dates:       {reviews['date'].min()} to {reviews['date'].max()}")
    print("\nRestaurants with information:")
    print(restaurants[coverage].agg(["sum", "mean"]).T.round(3).to_string())

    for keys in (["metro"], ["city", "state"]):
        table = reviews.groupby(keys).agg(
            reviews=("stars", "size"),
            users=("user_id", "nunique"),
            restaurants=("business_id", "nunique"),
        )
        table = table.join(restaurants.groupby(keys)[coverage[:2]].mean().round(2))
        table = table.sort_values("reviews", ascending=False)
        print(f"\nBy {' and '.join(keys)} (top 20 of {len(table)}):")
        print(table.head(20).to_string())


if __name__ == "__main__":
    main()
