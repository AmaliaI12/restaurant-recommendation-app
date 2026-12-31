from collections import Counter

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from restaurants.cuisines import CATEGORIES, OSM_CUISINES
from restaurants.models import Cuisine, Restaurant
from restaurants.osm import (
    cuisine_tags,
    distance_from_centre,
    fetch_elements,
    parse_element,
)


class Command(BaseCommand):
    help = "Add new Bucharest restaurants from OpenStreetMap. Never changes old ones."

    def handle(self, *args, **options):
        try:
            elements = fetch_elements()
        except (OSError, ValueError) as error:
            raise CommandError(f"OpenStreetMap download failed: {error}") from error

        parsed = [parse_element(element) for element in elements]
        existing = set(Restaurant.objects.values_list("osm_id", flat=True))
        new = [
            (fields, slugs)
            for fields, slugs in parsed
            if slugs and fields["osm_id"] not in existing
        ]
        # The admin lists by id, so the most central places are checked first.
        new.sort(key=lambda item: distance_from_centre(item[0]))
        self.save(new)

        unknown = Counter(
            tag
            for element in elements
            for tag in cuisine_tags(element["tags"]["cuisine"])
            if tag not in OSM_CUISINES
        )
        skipped = sum(not slugs for _, slugs in parsed)
        self.stdout.write(f"Found {len(parsed)}, added {len(new)}.")
        self.stdout.write(f"Skipped {skipped} without a known cuisine.")
        self.stdout.write(f"Unknown cuisine tags: {dict(unknown.most_common())}")

    @transaction.atomic
    def save(self, new):
        cuisines = {
            slug: Cuisine.objects.get_or_create(
                slug=slug, defaults={"name": category.name}
            )[0]
            for slug, category in CATEGORIES.items()
        }
        created = Restaurant.objects.bulk_create(
            Restaurant(**fields) for fields, _ in new
        )
        link = Restaurant.cuisines.through
        link.objects.bulk_create(
            link(restaurant=restaurant, cuisine=cuisines[slug])
            for restaurant, (_, slugs) in zip(created, new, strict=True)
            for slug in sorted(slugs)
        )
