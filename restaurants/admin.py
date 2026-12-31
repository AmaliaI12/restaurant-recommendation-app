from django.contrib import admin
from django.utils.html import format_html

from .models import Cuisine, Restaurant

admin.site.register(Cuisine)


@admin.register(Restaurant)
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ["name", "address", "price_level", "is_checked", "is_active"]
    list_filter = ["is_checked", "is_active", "price_level", "cuisines"]
    list_per_page = 100
    search_fields = ["name", "address"]
    filter_horizontal = ["cuisines"]
    readonly_fields = ["osm_link"]
    radio_fields = dict.fromkeys(
        ["price_level", "vegetarian", "vegan", "gluten_free", "halal"],
        admin.HORIZONTAL,
    )

    @admin.display(description="OpenStreetMap")
    def osm_link(self, restaurant):
        if not restaurant.osm_id:
            return "-"
        return format_html(
            '<a href="https://www.openstreetmap.org/{}" target="_blank" '
            'rel="noopener">Vezi pe hartă</a>',
            restaurant.osm_id,
        )
