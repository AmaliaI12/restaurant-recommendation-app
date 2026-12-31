"""Every record here is made up."""

import json

import pyarrow.parquet as pq
import pytest

from ml.prepare_yelp import (
    normalise_city,
    parse_price,
    prepare_restaurants,
    prepare_reviews,
)


def write_lines(path, records):
    path.write_text("\n".join(json.dumps(r) for r in records), encoding="utf-8")
    return path


def business(business_id, categories, attributes=None):
    return {
        "business_id": business_id,
        "name": "Sample",
        "city": "Sample City",
        "state": "XX",
        "latitude": 1.0,
        "longitude": 2.0,
        "stars": 4.5,
        "review_count": 10,
        "attributes": attributes,
        "categories": categories,
    }


def review(business_id, stars=4.0):
    return {
        "review_id": "r",
        "user_id": "u",
        "business_id": business_id,
        "stars": stars,
        "text": "private text",
        "date": "2020-01-02 03:04:05",
    }


@pytest.mark.parametrize(
    "city", ["Saint Louis", "St. Louis", "ST LOUIS", " St.Louis ", "saint  louis"]
)
def test_city_spellings_are_merged(city):
    assert normalise_city(city) == "Saint Louis"


@pytest.mark.parametrize(
    ("attributes", "expected"),
    [
        ({"RestaurantsPriceRange2": "2"}, 2),
        ({"RestaurantsPriceRange2": "None"}, None),
        ({}, None),
        (None, None),
    ],
)
def test_unknown_price_stays_unknown(attributes, expected):
    assert parse_price(attributes) == expected


def test_only_restaurants_are_kept(tmp_path):
    source = write_lines(
        tmp_path / "business.json",
        [
            business("a", "Italian, Restaurants", {"RestaurantsPriceRange2": "2"}),
            business("b", "Doctors"),
            business("c", None),
        ],
    )
    ids = prepare_restaurants(source, tmp_path / "out.parquet")

    rows = pq.read_table(tmp_path / "out.parquet").to_pylist()
    assert ids.to_pylist() == ["a"]
    assert rows[0]["categories"] == ["Italian"]
    assert rows[0]["price"] == 2
    assert not {"stars", "review_count"} & rows[0].keys()


def test_reviews_are_filtered_and_text_is_dropped(tmp_path, monkeypatch):
    # Small enough to force several chunks.
    monkeypatch.setattr("ml.prepare_yelp.CHUNK_BYTES", 400)
    restaurants = write_lines(tmp_path / "b.json", [business("a", "Restaurants")])
    ids = prepare_restaurants(restaurants, tmp_path / "r.parquet")
    records = [review("a", 5.0), review("other"), review("a", 1.0)] * 10
    source = write_lines(tmp_path / "reviews.json", records)

    kept = prepare_reviews(source, tmp_path / "out.parquet", ids)

    table = pq.read_table(tmp_path / "out.parquet")
    assert kept == table.num_rows == 20
    assert table.column_names == ["user_id", "business_id", "stars", "date"]
    assert table["stars"].to_pylist() == [5.0, 1.0] * 10
    assert table["date"][0].as_py().isoformat() == "2020-01-02T03:04:05"
