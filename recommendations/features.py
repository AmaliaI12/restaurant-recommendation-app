"""Features shared by offline training and the website."""

from collections import Counter
from dataclasses import dataclass, field
from math import cos, exp, hypot, log, log1p, radians

LIKED_STARS = 4
UNKNOWN_PRICE_MATCH = 0.5
SIMILAR_RESTAURANTS = 3
KM_PER_DEGREE = 111.32
CUISINE_SMOOTHING = 0.02
RATING_SMOOTHING = 10
FEATURES = (
    "cuisine_match",
    "price_match",
    "similarity",
    "closeness",
    "popularity",
    "recent_popularity",
    "rating",
)


@dataclass(frozen=True, slots=True)
class Restaurant:
    id: str
    cuisines: frozenset
    price: int | None
    latitude: float
    longitude: float
    popularity: float
    recent_popularity: float
    rating: float


@dataclass
class Profile:
    cuisine_weights: dict
    price: float | None
    liked: list
    visited: list
    _similarity: dict = field(default_factory=dict, repr=False)


def scaled_count(count, highest):
    """Put a number of ratings on a 0-1 scale, where early ratings matter most."""
    return log1p(count) / log1p(highest) if highest else 0.0


def smoothed_rating(total, count, average):
    """Average rating from 0 to 1, pulled towards the city average when few exist."""
    stars = (total + RATING_SMOOTHING * average) / (count + RATING_SMOOTHING)
    return stars / 5


def cuisine_shares(restaurants):
    counts = Counter(cuisine for r in restaurants for cuisine in r.cuisines)
    return {cuisine: n / len(restaurants) for cuisine, n in counts.items()}


def build_profile(ratings, city_shares):
    """Build a profile from (restaurant, stars) pairs."""
    liked = [restaurant for restaurant, stars in ratings if stars >= LIKED_STARS]
    liked_shares = cuisine_shares(liked)
    prices = [r.price for r in liked if r.price is not None]
    return Profile(
        cuisine_weights={
            cuisine: log(
                (liked_shares.get(cuisine, 0.0) + CUISINE_SMOOTHING)
                / (city_share + CUISINE_SMOOTHING)
            )
            for cuisine, city_share in city_shares.items()
        }
        if liked
        else {},
        price=sum(prices) / len(prices) if prices else None,
        liked=liked,
        visited=[restaurant for restaurant, _ in ratings],
    )


def cuisine_match(profile, restaurant):
    """Above 0 when the user likes these cuisines more than their city share."""
    if not restaurant.cuisines:
        return 0.0
    weights = [profile.cuisine_weights.get(c, 0.0) for c in restaurant.cuisines]
    return sum(weights) / len(weights)


def price_match(profile, restaurant):
    if profile.price is None or restaurant.price is None:
        return UNKNOWN_PRICE_MATCH
    return 1 - abs(profile.price - restaurant.price) / 3


def similarity(profile, restaurant):
    """Average cuisine overlap with the most similar liked restaurants."""
    cuisines = restaurant.cuisines
    if not cuisines or not profile.liked:
        return 0.0
    if cuisines not in profile._similarity:
        overlaps = sorted(
            (len(cuisines & r.cuisines) / len(cuisines | r.cuisines))
            for r in profile.liked
        )[-SIMILAR_RESTAURANTS:]
        profile._similarity[cuisines] = sum(overlaps) / len(overlaps)
    return profile._similarity[cuisines]


def closeness(profile, restaurant):
    """From 0 to 1, higher near the places the user usually visits."""
    if not profile.visited:
        return 0.0
    lat, lon = restaurant.latitude, restaurant.longitude
    lon_scale = cos(radians(lat))
    return sum(
        exp(-KM_PER_DEGREE * hypot(lat - r.latitude, (lon - r.longitude) * lon_scale))
        for r in profile.visited
    ) / len(profile.visited)


def extract_features(profile, restaurant):
    """Return the values in the order of FEATURES."""
    return (
        cuisine_match(profile, restaurant),
        price_match(profile, restaurant),
        similarity(profile, restaurant),
        closeness(profile, restaurant),
        restaurant.popularity,
        restaurant.recent_popularity,
        restaurant.rating,
    )
