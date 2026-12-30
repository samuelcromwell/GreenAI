import subprocess
import sys
import unittest


class ProductionStaticFilesTests(unittest.TestCase):
    def test_collected_assets_are_served_with_debug_disabled(self):
        result = subprocess.run(
            [sys.executable, "-c", """
import os
import tempfile
os.environ['DJANGO_SETTINGS_MODULE'] = 'GreenAI.settings'
os.environ['DJANGO_SECRET_KEY'] = 'isolated-static-test-key'
os.environ['DJANGO_DEBUG'] = 'False'
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
from django.test import Client, override_settings
with tempfile.TemporaryDirectory() as root:
    with override_settings(STATIC_ROOT=root, ALLOWED_HOSTS=['testserver']):
        assert settings.DEBUG is False
        call_command('collectstatic', interactive=False, verbosity=0)
        client = Client()
        for path, content_type in (
            ('css/style.css', 'text/css'),
            ('css/bootstrap.min.css', 'text/css'),
            ('js/script.js', 'text/javascript'),
            ('images/banner/earth.png', 'image/png'),
        ):
            response = client.get('/static/' + path)
            assert response.status_code == 200, (path, response.status_code)
            assert response['Content-Type'].split(';')[0] == content_type
            response.close()
"""],
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class PillowSecurityTests(unittest.TestCase):
    def test_int32_min_division_and_modulo_do_not_crash(self):
        # Isolate the native extension so a regression cannot kill the test runner.
        for operator, expected in (("/", -2147483648), ("%", 0)):
            with self.subTest(operator=operator):
                result = subprocess.run(
                    [sys.executable, "-c", f"""
from PIL import Image, ImageMath
a = Image.new('I', (1, 1), -2147483648)
b = Image.new('I', (1, 1), -1)
result = ImageMath.lambda_eval(lambda args: args['a'] {operator} args['b'], a=a, b=b)
assert result.getpixel((0, 0)) == {expected}
"""],
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
