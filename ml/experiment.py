"""Quick check of the approach on validation data. Never reads the test year.

Yelp's terms restrict publishing the output.
"""

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from ml.summarize_yelp import CUISINES, FOOD_TYPES
from recommendations.features import (
    FEATURES,
    LIKED_STARS,
    Restaurant,
    build_profile,
    cuisine_shares,
    extract_features,
    scaled_count,
    smoothed_rating,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
CITIES = {"Philadelphia": "PA", "New Orleans": "LA", "Nashville": "TN"}
TRAIN = (pd.Timestamp("2017-01-01"), pd.Timestamp("2018-01-01"))
VALIDATION = (pd.Timestamp("2018-01-01"), pd.Timestamp("2019-01-01"))
MIN_REVIEWS = 5
NEGATIVES_PER_LIKED = 20
TOP = 10
SEED = 42
LOCAL_RATING_FEATURES = ("popularity", "recent_popularity", "rating")


@dataclass
class City:
    name: str
    restaurants: list
    # One (history, outcomes) pair per user, each a {restaurant index: stars} dict.
    users: list
    cuisine_shares: dict


def build_city(name, restaurants, reviews, start, end):
    """Separate what was known before the period from what happened in it."""
    reviews = reviews[reviews["date"] < end].sort_values("date")
    before = reviews[reviews["date"] < start]
    counts = before["business_id"].value_counts()
    last_year = before[before["date"] >= start - pd.DateOffset(years=1)]
    recent = last_year["business_id"].value_counts().reindex(counts.index, fill_value=0)
    totals = before.groupby("business_id")["stars"].sum()
    average = before["stars"].mean()
    before = before.drop_duplicates(["user_id", "business_id"], keep="last")
    during = reviews[reviews["date"] >= start]
    during = during.drop_duplicates(["user_id", "business_id"], keep="last")

    known = restaurants[restaurants["business_id"].isin(counts.index)]
    candidates = [
        Restaurant(
            id=row.business_id,
            cuisines=frozenset(row.categories) & (CUISINES | FOOD_TYPES),
            price=None if pd.isna(row.price) else int(row.price),
            latitude=row.latitude,
            longitude=row.longitude,
            popularity=scaled_count(counts[row.business_id], counts.max()),
            recent_popularity=scaled_count(recent[row.business_id], recent.max()),
            rating=smoothed_rating(
                totals[row.business_id], counts[row.business_id], average
            ),
        )
        for row in known.itertuples()
    ]
    index = {restaurant.id: i for i, restaurant in enumerate(candidates)}

    def ratings_by_user(frame):
        ratings = {}
        for user, business, stars in zip(
            frame["user_id"], frame["business_id"], frame["stars"], strict=True
        ):
            if business in index:
                ratings.setdefault(user, {})[index[business]] = stars
        return ratings

    outcomes = ratings_by_user(during)
    users = []
    for user, history in ratings_by_user(before).items():
        new = {i: s for i, s in outcomes.get(user, {}).items() if i not in history}
        if len(history) >= MIN_REVIEWS and any(s >= LIKED_STARS for s in new.values()):
            users.append((history, new))
    return City(name, candidates, users, cuisine_shares(candidates))


def profile_of(city, history):
    ratings = [(city.restaurants[i], stars) for i, stars in history.items()]
    return build_profile(ratings, city.cuisine_shares)


def training_examples(city, rng):
    rows, labels = [], []
    for history, outcomes in city.users:
        profile = profile_of(city, history)
        liked = sum(stars >= LIKED_STARS for stars in outcomes.values())
        sampled = rng.integers(len(city.restaurants), size=liked * NEGATIVES_PER_LIKED)
        unseen = set(sampled.tolist()) - history.keys() - outcomes.keys()
        for i in [*outcomes, *sorted(unseen)]:
            rows.append(extract_features(profile, city.restaurants[i]))
            labels.append(outcomes.get(i, 0) >= LIKED_STARS)
    return rows, labels


def precision_at_top(scores, history, liked):
    scores = scores.copy()
    scores[list(history)] = -np.inf
    best = np.argpartition(-scores, TOP)[:TOP]
    return len(liked.intersection(best.tolist())) / TOP


def evaluate_users(city, weights, users):
    """Return one row per user and one column per set of weights."""
    # Tiny random values break ties without favouring the order of the file.
    ties = np.random.default_rng(SEED).random(len(city.restaurants)) * 1e-9
    results = []
    for history, outcomes in users:
        profile = profile_of(city, history)
        liked = {i for i, stars in outcomes.items() if stars >= LIKED_STARS}
        features = np.array([extract_features(profile, r) for r in city.restaurants])
        scores = features @ weights.T + ties[:, None]
        results.append([precision_at_top(s, history, liked) for s in scores.T])
    return results


def fit(rows, labels, excluded=()):
    used = [i for i, name in enumerate(FEATURES) if name not in excluded]
    weights = np.zeros(len(FEATURES))
    model = LogisticRegression(max_iter=1000).fit(rows[:, used], labels)
    weights[used] = model.coef_[0]
    return weights


def only(feature):
    return np.array([float(name == feature) for name in FEATURES])


def switch_off(weights, features):
    return np.where(np.isin(FEATURES, features), 0, weights)


def improvement_interval(model, baseline, rng):
    """95% bootstrap interval for the relative improvement."""
    picks = rng.integers(len(model), size=(1000, len(model)))
    ratios = model[picks].mean(axis=1) / baseline[picks].mean(axis=1) - 1
    return np.percentile(ratios, [2.5, 97.5])


def main():
    rng = np.random.default_rng(SEED)
    restaurants = pd.read_parquet(DATA_DIR / "restaurants.parquet")
    restaurants = restaurants[
        restaurants["state"] == restaurants["city"].map(CITIES)
    ].sort_values("business_id")
    reviews = pd.read_parquet(
        DATA_DIR / "reviews.parquet", filters=[("date", "<", VALIDATION[1])]
    ).merge(restaurants[["business_id", "city"]], on="business_id")

    def cities(period):
        return [
            build_city(
                name,
                restaurants[restaurants["city"] == name],
                reviews[reviews["city"] == name],
                *period,
            )
            for name in CITIES
        ]

    examples = [training_examples(city, rng) for city in cities(TRAIN)]
    rows = np.array([row for part, _ in examples for row in part])
    labels = np.array([label for _, part in examples for label in part])
    full = fit(rows, labels)
    models = {
        "Baseline: most popular": only("popularity"),
        "Baseline: recently popular": only("recent_popularity"),
        "Random order": np.zeros(len(FEATURES)),
        "Model": full,
        "Model, no local ratings yet": switch_off(full, LOCAL_RATING_FEATURES),
        "Without all-time popularity": fit(rows, labels, ["popularity"]),
        "Without similarity": fit(rows, labels, ["similarity"]),
        "Without both": fit(rows, labels, ["popularity", "similarity"]),
    }
    weights = np.array(list(models.values()))
    print(f"Training examples: {len(rows):,} ({labels.mean():.1%} liked)")
    print(pd.DataFrame(weights[3:], list(models)[3:], FEATURES).round(2).to_string())

    by_city = {}
    workers = max(1, (os.cpu_count() or 2) // 2)
    with ProcessPoolExecutor(workers) as pool:
        for city in cities(VALIDATION):
            chunks = [city.users[i::workers] for i in range(workers)]
            parts = pool.map(partial(evaluate_users, city, weights), chunks)
            by_city[city.name] = np.array([row for part in parts for row in part])

    scores = np.concatenate(list(by_city.values()))
    table = pd.DataFrame({"Precision@10": scores.mean(axis=0)}, index=list(models))
    for column, label in enumerate(["popular", "recent"]):
        baseline = scores[:, column]
        table[f"vs {label}"] = table["Precision@10"] / baseline.mean() - 1
        intervals = [improvement_interval(s, baseline, rng) for s in scores.T]
        table[f"{label} low"], table[f"{label} high"] = np.array(intervals).T
    for name, values in by_city.items():
        table[name] = values.mean(axis=0)
    print(f"\nValidation year 2018, {len(scores):,} users")
    print(table.round(4).to_string())


if __name__ == "__main__":
    main()
