import os
import subprocess
import sys

from django.conf import settings
from django.core.management.utils import get_random_secret_key
from django.test import SimpleTestCase


class SecretKeySettingsTests(SimpleTestCase):
    @staticmethod
    def check_settings(debug, secret_key):
        return subprocess.run(
            [sys.executable, "manage.py", "check"],
            cwd=settings.BASE_DIR,
            env={**os.environ, "DJANGO_DEBUG": debug, "DJANGO_SECRET_KEY": secret_key},
            capture_output=True,
            text=True,
            check=False,
        )

    def test_production_rejects_empty_and_development_keys(self):
        for key in (
            "",
            "   ",
            "unsafe-local-development-key-do-not-use-in-production",
            "docker-local-secret-key-change-me-in-production",
            "change-me-for-local-development-at-least-32-chars",
        ):
            with self.subTest(key=key):
                result = self.check_settings("false", key)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("При DJANGO_DEBUG=false задайте собственный DJANGO_SECRET_KEY.", result.stderr)

    def test_production_with_an_explicit_key_and_debug_without_one(self):
        for debug, key in (("false", get_random_secret_key()), ("true", "")):
            with self.subTest(debug=debug):
                result = self.check_settings(debug, key)
                self.assertEqual(result.returncode, 0, result.stderr)
