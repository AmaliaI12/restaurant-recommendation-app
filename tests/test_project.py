import os
import subprocess
import sys

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from accounts.models import User


def test_home_page_loads_in_romanian(client):
    response = client.get(reverse("home"))

    assert response.status_code == 200
    assert '<html lang="ro">' in response.content.decode()


@pytest.mark.django_db
def test_custom_user_model_is_used_and_hashes_passwords():
    user = get_user_model().objects.create_user("ana", password="parola-de-test")

    assert isinstance(user, User)
    assert user.password != "parola-de-test"
    assert user.check_password("parola-de-test")


def test_app_refuses_to_start_without_a_secret_key():
    result = subprocess.run(
        [sys.executable, "manage.py", "check"],
        env={**os.environ, "SECRET_KEY": ""},
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_debug_is_off_unless_enabled():
    env = {**os.environ, "SECRET_KEY": "test", "DEBUG": ""}
    result = subprocess.run(
        [sys.executable, "-c", "from config.settings import DEBUG; print(DEBUG)"],
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.stdout.strip() == "False"
