"""Every restaurant here is made up."""

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import CommandError, call_command
from django.urls import reverse

from restaurants.models import DietStatus, Restaurant
from restaurants.osm import CENTRE, parse_element

IMPORT = "restaurants.management.commands.import_osm.fetch_elements"


def element(osm_id=1, latitude=CENTRE[0], **tags):
    return {
        "type": "node",
        "id": osm_id,
        "lat": latitude,
        "lon": CENTRE[1],
        "tags": {"name": f"Exemplu {osm_id}", "cuisine": "pizza", **tags},
    }


@pytest.fixture
def run_import(monkeypatch, db):
    def run(*elements):
        monkeypatch.setattr(IMPORT, lambda: list(elements))
        call_command("import_osm")

    return run


def test_cuisine_spellings_are_matched():
    _, slugs = parse_element(element(cuisine="Italian_Pizza; turceasca, unknown"))

    assert slugs == {"italiana", "pizza", "turceasca"}


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("yes", DietStatus.YES),
        ("only", DietStatus.YES),
        ("no", DietStatus.NO),
        ("limited", DietStatus.UNCONFIRMED),
        (None, DietStatus.UNCONFIRMED),
    ],
)
def test_diets_are_unconfirmed_unless_clearly_stated(value, expected):
    tags = {"diet:vegan": value} if value else {}
    fields, _ = parse_element(element(**tags))

    assert fields["vegan"] == expected
    assert fields["halal"] == DietStatus.UNCONFIRMED


def test_unsafe_website_is_dropped():
    fields, _ = parse_element(element(website="javascript:alert(1)"))

    assert fields["website"] == ""


def test_import_starts_with_the_most_central_restaurants(run_import):
    run_import(element(1, latitude=44.50), element(2), element(3, cuisine="unknown"))

    assert [r.osm_id for r in Restaurant.objects.all()] == ["node/2", "node/1"]
    first = Restaurant.objects.first()
    assert first.price_level is None
    assert [c.slug for c in first.cuisines.all()] == ["pizza"]


def test_second_import_keeps_manual_changes_and_adds_new_places(run_import):
    run_import(element(1))
    Restaurant.objects.update(name="Corectat", price_level=2)

    run_import(element(1), element(2))

    corrected = Restaurant.objects.get(osm_id="node/1")
    assert (corrected.name, corrected.price_level) == ("Corectat", 2)
    assert Restaurant.objects.count() == 2


def test_failed_download_is_reported(monkeypatch, db):
    def fail():
        raise OSError("timeout")

    monkeypatch.setattr(IMPORT, fail)

    with pytest.raises(CommandError, match="timeout"):
        call_command("import_osm")


def test_checked_restaurant_needs_a_price_and_a_source():
    restaurant = Restaurant(name="Exemplu", is_checked=True)

    with pytest.raises(ValidationError) as error:
        restaurant.clean()

    assert set(error.value.message_dict) == {"price_level", "source"}


def test_editors_can_only_correct_restaurants(client, run_import):
    run_import(element(1))
    call_command("create_editors_group")
    editor = get_user_model().objects.create_user("editor", is_staff=True)
    editor.groups.add(Group.objects.get(name="Editori restaurante"))
    client.force_login(editor)
    restaurant = Restaurant.objects.get()

    def status(page, *args):
        return client.get(reverse(f"admin:{page}", args=args)).status_code

    assert status("restaurants_restaurant_change", restaurant.pk) == 200
    assert status("restaurants_restaurant_delete", restaurant.pk) == 403
    assert status("restaurants_restaurant_add") == 403
    assert status("accounts_user_changelist") == 403
