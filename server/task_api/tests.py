import os
import runpy
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import SimpleTestCase

SETTINGS_FILE = Path(settings.BASE_DIR) / "task_api" / "settings.py"

HTTPS_NAMES = [
    "SECURE_PROXY_SSL_HEADER",
    "SESSION_COOKIE_SECURE",
    "CSRF_COOKIE_SECURE",
    "SECURE_HSTS_SECONDS",
]


def load_settings(**env):
    base = {"SECRET_KEY": "test-only-key"}
    base.update(env)
    with mock.patch.dict(os.environ, base, clear=False):
        if "DEBUG" not in env:
            os.environ.pop("DEBUG", None)
        return runpy.run_path(str(SETTINGS_FILE))


class HttpsSettingsTests(SimpleTestCase):
    def test_production_trusts_the_proxy_header_and_secures_cookies(self):
        loaded = load_settings(DEBUG="False")
        self.assertEqual(loaded["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertIs(loaded["SESSION_COOKIE_SECURE"], True)
        self.assertIs(loaded["CSRF_COOKIE_SECURE"], True)

    def test_production_sends_hsts_without_subdomains_or_preload(self):
        loaded = load_settings(DEBUG="False")
        self.assertGreater(loaded["SECURE_HSTS_SECONDS"], 0)
        self.assertIs(loaded["SECURE_HSTS_INCLUDE_SUBDOMAINS"], False)
        self.assertIs(loaded["SECURE_HSTS_PRELOAD"], False)

    def test_production_does_not_add_a_second_redirect_inside_django(self):
        loaded = load_settings(DEBUG="False")
        self.assertNotIn("SECURE_SSL_REDIRECT", loaded)

    def test_an_unset_debug_counts_as_production(self):
        loaded = load_settings()
        for name in HTTPS_NAMES:
            self.assertIn(name, loaded)

    def test_anything_other_than_exactly_true_counts_as_production(self):
        loaded = load_settings(DEBUG="true")
        self.assertIs(loaded["DEBUG"], False)
        self.assertIs(loaded["SESSION_COOKIE_SECURE"], True)

    def test_development_leaves_https_settings_off(self):
        loaded = load_settings(DEBUG="True")
        for name in HTTPS_NAMES:
            self.assertNotIn(name, loaded)
