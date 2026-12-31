"""Summarise the prepared data. Yelp's terms restrict publishing this output."""

from pathlib import Path

import pandas as pd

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
CUISINES = set(
    "African,American (New),American (Traditional),Asian Fusion,Brazilian,British,"
    "Cajun/Creole,Canadian (New),Cantonese,Caribbean,Chinese,Colombian,Cuban,"
    "Ethiopian,Filipino,French,German,Greek,Hawaiian,Indian,Irish,Italian,Japanese,"
    "Korean,Latin American,Lebanese,Mediterranean,Mexican,Middle Eastern,"
    "Modern European,New Mexican Cuisine,Pakistani,Pan Asian,Peruvian,Puerto Rican,"
    "Soul Food,Southern,Spanish,Szechuan,Taiwanese,Tex-Mex,Thai,Turkish,"
    "Vietnamese".split(",")
)
FOOD_TYPES = set(
    "Barbeque,Breakfast & Brunch,Burgers,Cafes,Cheesesteaks,Chicken Wings,Delis,"
    "Diners,Fast Food,Pizza,Salad,Sandwiches,Seafood,Soup,Steakhouses,Sushi Bars,"
    "Tacos,Vegan,Vegetarian".split(",")
)


def has_any(categories, wanted):
    return categories.map(lambda values: not wanted.isdisjoint(values))


def main():
    restaurants = pd.read_parquet(DATA_DIR / "restaurants.parquet")
    reviews = pd.read_parquet(DATA_DIR / "reviews.parquet")
    restaurants["metro"] = restaurants["state"].map(METRO_BY_STATE).fillna("Other")
    restaurants["cuisine"] = has_any(restaurants["categories"], CUISINES)
    restaurants["cuisine_or_food"] = has_any(
        restaurants["categories"], CUISINES | FOOD_TYPES
    )
    restaurants["has_price"] = restaurants["price"].notna()
    restaurants["complete"] = restaurants["cuisine_or_food"] & restaurants["has_price"]
    coverage = ["cuisine", "cuisine_or_food", "has_price", "complete"]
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
        table = table.join(restaurants.groupby(keys)[coverage[1:3]].mean().round(2))
        table = table.sort_values("reviews", ascending=False)
        print(f"\nBy {' and '.join(keys)} (top 20 of {len(table)}):")
        print(table.head(20).to_string())


if __name__ == "__main__":
    main()
