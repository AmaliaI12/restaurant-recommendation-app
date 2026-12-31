"""Every rating here is made up."""

import numpy as np
import pandas as pd

from ml.experiment import build_city, precision_at_top

START, END = pd.Timestamp("2018-01-01"), pd.Timestamp("2019-01-01")


def sample_city(extra_reviews=()):
    restaurants = pd.DataFrame(
        {
            "business_id": [f"r{i}" for i in range(8)],
            "categories": [["Italian"]] * 8,
            "price": [2.0, None] * 4,
            "latitude": 1.0,
            "longitude": 2.0,
        }
    )
    history = [("ana", f"r{i}", 5.0, "2017-05-01") for i in range(5)]
    rows = [
        *history,
        ("bob", "r5", 4.0, "2017-06-01"),
        ("ana", "r0", 1.0, "2018-02-01"),
        ("ana", "r5", 5.0, "2018-03-01"),
        *extra_reviews,
    ]
    reviews = pd.DataFrame(rows, columns=["user_id", "business_id", "stars", "date"])
    reviews["date"] = pd.to_datetime(reviews["date"])
    return build_city("Sample", restaurants, reviews, START, END)


def test_history_and_outcomes_are_separated_by_time():
    city = sample_city()

    history, outcomes = city.users[0]
    assert len(city.users) == 1
    assert history == {i: 5.0 for i in range(5)}
    assert outcomes == {5: 5.0}


def test_later_reviews_change_nothing_known_before_the_period():
    later = [("eve", "r1", 5.0, "2018-06-01"), ("eve", "r7", 5.0, "2019-06-01")]

    assert sample_city(later).restaurants == sample_city().restaurants
    assert sample_city(later).users == sample_city().users


def test_precision_ignores_restaurants_already_visited():
    scores = np.arange(20, dtype=float)

    assert precision_at_top(scores, history={19: 5.0}, liked={18, 9, 8}) == 0.2
