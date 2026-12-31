import json
from math import cos, hypot, radians
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .cuisines import OSM_CUISINES, match_cuisines
from .models import DietStatus

OVERPASS_URL = "https://overpass-api.de/api/interpreter"
# Q19660 is Bucharest. "out tags" leaves out the contributors' names.
QUERY = """
[out:json][timeout:90];
area["wikidata"="Q19660"]["boundary"="administrative"]->.city;
nwr["amenity"="restaurant"]["name"]["cuisine"](area.city);
out tags center;
"""
CENTRE = (44.4355, 26.1025)
DIET_TAGS = {
    "vegetarian": "diet:vegetarian",
    "vegan": "diet:vegan",
    "gluten_free": "diet:gluten_free",
    "halal": "diet:halal",
}
DIET_VALUES = {"yes": DietStatus.YES, "only": DietStatus.YES, "no": DietStatus.NO}


def fetch_elements():
    request = Request(
        OVERPASS_URL,
        data=urlencode({"data": QUERY}).encode(),
        headers={"User-Agent": "osm-import/1.0"},
    )
    with urlopen(request, timeout=120) as response:
        result = json.load(response)
    # Overpass reports timeouts here, with a partial list and status 200.
    if "remark" in result:
        raise OSError(result["remark"])
    return result["elements"]


def cuisine_tags(value):
    tags = value.lower().replace(",", ";").split(";")
    return [tag.strip().replace(" ", "_") for tag in tags if tag.strip()]


def parse_element(element):
    """Return the restaurant's fields and its cuisine codes."""
    tags = element["tags"]
    position = element.get("center", element)
    website = tags.get("website") or tags.get("contact:website", "")
    diets = {
        field: DIET_VALUES.get(tags.get(tag), DietStatus.UNCONFIRMED)
        for field, tag in DIET_TAGS.items()
    }
    has_diets = any(status != DietStatus.UNCONFIRMED for status in diets.values())
    fields = {
        "osm_id": f"{element['type']}/{element['id']}",
        "name": tags["name"].strip()[:200],
        "address": " ".join(
            filter(None, [tags.get("addr:street"), tags.get("addr:housenumber")])
        )[:250],
        "latitude": position["lat"],
        "longitude": position["lon"],
        "website": website
        if website.startswith(("http://", "https://")) and len(website) <= 500
        else "",
        "opening_hours": tags.get("opening_hours", "")[:255],
        "source": "OpenStreetMap" if has_diets else "",
        **diets,
    }
    return fields, match_cuisines(cuisine_tags(tags["cuisine"]), OSM_CUISINES)


def distance_from_centre(fields):
    latitude, longitude = CENTRE
    return hypot(
        fields["latitude"] - latitude,
        (fields["longitude"] - longitude) * cos(radians(latitude)),
    )
