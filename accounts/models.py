from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Defined from the start because AUTH_USER_MODEL is hard to change later."""
