from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand

PERMISSIONS = ["view_restaurant", "change_restaurant", "view_cuisine"]


class Command(BaseCommand):
    help = "Create the group for people who may only correct restaurants."

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(name="Editori restaurante")
        group.permissions.set(
            Permission.objects.filter(
                content_type__app_label="restaurants", codename__in=PERMISSIONS
            )
        )
        self.stdout.write(f"Group ready: {group.name}")
