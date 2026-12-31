import pytest

from recommendations.features import (
    FEATURES,
    UNKNOWN_PRICE_MATCH,
    Restaurant,
    build_profile,
    extract_features,
    scaled_count,
    smoothed_rating,
)

CITY_SHARES = {"Italian": 0.2, "Pizza": 0.2, "Thai": 0.1}


def restaurant(cuisines=("Italian",), price=2, latitude=44.43, longitude=26.10):
    return Restaurant(
        "sample", frozenset(cuisines), price, latitude, longitude, 0.3, 0.2, 0.8
    )


def features(profile, candidate):
    return dict(zip(FEATURES, extract_features(profile, candidate), strict=True))


def test_only_liked_restaurants_shape_the_profile():
    profile = build_profile(
        [
            (restaurant(["Italian"], price=2), 5),
            (restaurant(["Italian", "Pizza"], price=1), 4),
            (restaurant(["Thai"], price=4), 3),
        ],
        CITY_SHARES,
    )

    weights = profile.cuisine_weights
    assert weights["Italian"] > weights["Pizza"] > 0 > weights["Thai"]
    assert profile.price == 1.5


def test_matching_restaurant_scores_higher_on_every_personal_feature():
    profile = build_profile([(restaurant(), 5)], CITY_SHARES)
    same = features(profile, restaurant())
    different = features(profile, restaurant(["Thai"], price=4, latitude=44.50))

    for name in ("price_match", "similarity", "closeness"):
        assert same[name] == pytest.approx(1.0)
    for name in ("cuisine_match", "price_match", "similarity", "closeness"):
        assert different[name] < same[name]


def test_unknown_price_is_neutral():
    profile = build_profile([(restaurant(), 5)], CITY_SHARES)

    assert features(profile, restaurant(price=None))["price_match"] == (
        UNKNOWN_PRICE_MATCH
    )


def test_closeness_uses_every_visited_restaurant():
    far_and_disliked = (restaurant(latitude=45.0), 1)
    profile = build_profile([(restaurant(), 5), far_and_disliked], CITY_SHARES)

    assert features(profile, restaurant())["closeness"] == pytest.approx(0.5)


def test_rating_features_are_neutral_without_local_ratings():
    assert scaled_count(0, highest=0) == 0.0
    assert smoothed_rating(0, 0, average=3.5) == pytest.approx(0.7)


def test_one_top_rating_does_not_beat_many_good_ones():
    assert smoothed_rating(5, 1, average=3.5) < smoothed_rating(450, 100, average=3.5)


def test_user_without_liked_restaurants_gets_no_taste_signal():
    profile = build_profile([(restaurant(), 1)], CITY_SHARES)

    assert features(profile, restaurant()) == {
        "cuisine_match": 0.0,
        "price_match": UNKNOWN_PRICE_MATCH,
        "similarity": 0.0,
        "closeness": 1.0,
        "popularity": 0.3,
        "recent_popularity": 0.2,
        "rating": 0.8,
    }
