"""Reduce the raw Yelp files to two small Parquet files."""

import json
import os
import sys
from pathlib import Path

import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.json as pj
import pyarrow.parquet as pq

BUSINESS_FILE = "yelp_academic_dataset_business.json"
REVIEW_FILE = "yelp_academic_dataset_review.json"
OUTPUT_DIR = Path(__file__).resolve().parent / "data"
CHUNK_BYTES = 32 * 1024 * 1024

# Yelp's average rating and review count are left out: they cover the whole
# period, so they would leak future ratings into a time-based test.
RESTAURANT_SCHEMA = pa.schema(
    [
        ("business_id", pa.string()),
        ("city", pa.string()),
        ("state", pa.string()),
        ("latitude", pa.float64()),
        ("longitude", pa.float64()),
        ("price", pa.int8()),
        ("categories", pa.list_(pa.string())),
    ]
)
REVIEW_SCHEMA = pa.schema(
    [
        ("user_id", pa.string()),
        ("business_id", pa.string()),
        ("stars", pa.float32()),
        ("date", pa.timestamp("s")),
    ]
)


def normalise_city(city):
    words = city.replace(".", ". ").lower().split()
    return " ".join("saint" if w in ("st", "st.") else w for w in words).title()


def parse_price(attributes):
    value = (attributes or {}).get("RestaurantsPriceRange2")
    return int(value) if value in ("1", "2", "3", "4") else None


def parse_restaurant(business):
    categories = [c.strip() for c in (business["categories"] or "").split(",")]
    if "Restaurants" not in categories:
        return None
    return {
        "business_id": business["business_id"],
        "city": normalise_city(business["city"]),
        "state": business["state"],
        "latitude": business["latitude"],
        "longitude": business["longitude"],
        "price": parse_price(business["attributes"]),
        "categories": [c for c in categories if c != "Restaurants"],
    }


def prepare_restaurants(source, target):
    with open(source, encoding="utf-8") as lines:
        parsed = (parse_restaurant(json.loads(line)) for line in lines)
        rows = [row for row in parsed if row]
    table = pa.Table.from_pylist(rows, schema=RESTAURANT_SCHEMA)
    pq.write_table(table, target)
    return table["business_id"].combine_chunks()


def prepare_reviews(source, target, restaurant_ids):
    reader = pj.open_json(
        source,
        read_options=pj.ReadOptions(block_size=CHUNK_BYTES),
        parse_options=pj.ParseOptions(
            explicit_schema=REVIEW_SCHEMA, unexpected_field_behavior="ignore"
        ),
    )
    # An interrupted run must not look complete.
    partial = Path(f"{target}.partial")
    kept = 0
    with reader, pq.ParquetWriter(partial, REVIEW_SCHEMA) as writer:
        for chunk in reader:
            is_restaurant = pc.is_in(chunk["business_id"], value_set=restaurant_ids)
            chunk = chunk.filter(is_restaurant).select(REVIEW_SCHEMA.names)
            writer.write_batch(chunk)
            kept += chunk.num_rows
    partial.replace(target)
    return kept


def main():
    if not os.environ.get("YELP_DATA_DIR"):
        sys.exit("Set YELP_DATA_DIR to the folder with the raw Yelp files.")
    source = Path(os.environ["YELP_DATA_DIR"])
    for name in (BUSINESS_FILE, REVIEW_FILE):
        if not (source / name).is_file():
            sys.exit(f"{name} was not found in {source}")

    OUTPUT_DIR.mkdir(exist_ok=True)
    ids = prepare_restaurants(
        source / BUSINESS_FILE, OUTPUT_DIR / "restaurants.parquet"
    )
    print(f"Saved {len(ids):,} restaurants")
    kept = prepare_reviews(source / REVIEW_FILE, OUTPUT_DIR / "reviews.parquet", ids)
    print(f"Saved {kept:,} reviews")


if __name__ == "__main__":
    main()
