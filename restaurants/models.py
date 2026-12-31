from django.core.exceptions import ValidationError
from django.db import models


class Cuisine(models.Model):
    slug = models.SlugField("cod", unique=True)
    name = models.CharField("nume", max_length=50)

    class Meta:
        verbose_name = "bucătărie"
        verbose_name_plural = "bucătării"
        ordering = ["name"]

    def __str__(self):
        return self.name


class PriceLevel(models.IntegerChoices):
    LOW = 1, "1 – sub 40 lei"
    MEDIUM = 2, "2 – 40-70 lei"
    HIGH = 3, "3 – 70-120 lei"
    VERY_HIGH = 4, "4 – peste 120 lei"


class DietStatus(models.TextChoices):
    YES = "yes", "Da"
    NO = "no", "Nu"
    UNCONFIRMED = "unconfirmed", "Neconfirmat"


def diet_field(label):
    return models.CharField(
        label, max_length=11, choices=DietStatus, default=DietStatus.UNCONFIRMED
    )


class Restaurant(models.Model):
    # Null for places added by hand, because empty strings would clash.
    osm_id = models.CharField(  # noqa: DJ001
        "ID OpenStreetMap", max_length=30, unique=True, null=True, editable=False
    )
    name = models.CharField("nume", max_length=200)
    address = models.CharField("adresă", max_length=250, blank=True)
    latitude = models.FloatField("latitudine")
    longitude = models.FloatField("longitudine")
    website = models.URLField("site web", max_length=500, blank=True)
    opening_hours = models.CharField("program", max_length=255, blank=True)
    cuisines = models.ManyToManyField(Cuisine, verbose_name="bucătării")
    price_level = models.PositiveSmallIntegerField(
        "nivel de preț",
        choices=PriceLevel,
        null=True,
        blank=True,
        help_text="Prețul obișnuit al unui fel principal.",
    )
    vegetarian = diet_field("opțiuni vegetariene")
    vegan = diet_field("opțiuni vegane")
    gluten_free = diet_field("opțiuni fără gluten")
    halal = diet_field("opțiuni halal")
    source = models.CharField(
        "sursa informațiilor",
        max_length=500,
        blank=True,
        help_text="De exemplu, adresa meniului de pe site-ul restaurantului.",
    )
    is_active = models.BooleanField(
        "vizibil în aplicație",
        default=True,
        help_text="Debifează dacă restaurantul s-a închis.",
    )
    is_checked = models.BooleanField("verificat", default=False)

    class Meta:
        verbose_name = "restaurant"
        verbose_name_plural = "restaurante"
        ordering = ["id"]

    def __str__(self):
        return self.name

    def clean(self):
        if self.is_checked and self.is_active:
            errors = {}
            if self.price_level is None:
                errors["price_level"] = "Completează prețul înainte de verificare."
            if not self.source:
                errors["source"] = "Completează sursa înainte de verificare."
            if errors:
                raise ValidationError(errors)
