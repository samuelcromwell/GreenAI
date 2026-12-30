import subprocess
import sys
import unittest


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
