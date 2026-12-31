import os
import subprocess
import sys

PRODUCTION = {
    "SECRET_KEY": "only-for-tests-" * 5,
    "DEBUG": "False",
    "RENDER_EXTERNAL_HOSTNAME": "example.onrender.com",
}


def run(*args, **env):
    return subprocess.run(
        [sys.executable, *args],
        env={**os.environ, **PRODUCTION, **env},
        capture_output=True,
        text=True,
    )


def test_production_settings_pass_the_django_security_check():
    result = run("manage.py", "check", "--deploy", "--fail-level", "WARNING")

    assert result.returncode == 0, result.stderr


def test_render_hostname_is_allowed():
    code = "from config.settings import ALLOWED_HOSTS; print(ALLOWED_HOSTS)"

    assert "example.onrender.com" in run("-c", code).stdout


def test_neon_database_address_keeps_its_encryption_options():
    code = "from config.settings import DATABASES; print(DATABASES['default'])"
    url = "postgresql://u:p@db.example/app?sslmode=require&channel_binding=require"

    output = run("-c", code, DATABASE_URL=url).stdout

    assert "'sslmode': 'require'" in output
    assert "django.db.backends.postgresql" in output
