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
from django.contrib.staticfiles.storage import staticfiles_storage
from django.core.management import call_command
from django.test import Client, override_settings
from django.template.loader import render_to_string
from website.forms import ContactForm, SubscribeForm
from html.parser import HTMLParser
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
        # Versioned assets can be cached across visits without stale CSS/JS.
        versioned = staticfiles_storage.url('css/style.css')
        assert versioned != '/static/css/style.css'
        response = client.get(versioned, HTTP_ACCEPT_ENCODING='gzip')
        assert response.status_code == 200
        assert 'immutable' in response['Cache-Control']
        assert response['Content-Encoding'] == 'gzip'
        response.close()
        html = render_to_string('website/index.html', {
            'form': ContactForm(), 'subscribe_form': SubscribeForm(),
            'blogs': [], 'images': [],
        })
        class Scripts(HTMLParser):
            sources = []
            def handle_starttag(self, tag, attrs):
                attrs = dict(attrs)
                if tag == 'script' and 'src' in attrs:
                    self.sources.append(attrs['src'])
                    assert 'defer' in attrs
        scripts = Scripts()
        scripts.feed(html)
        assert len([src for src in scripts.sources if '/jquery-' in src]) == 1
        assert not any('recaptcha/api.js' in src for src in scripts.sources)
        assert 'fetchpriority="high"' in html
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


class UploadedImageTests(unittest.TestCase):
    def test_production_media_previews_and_path_safety(self):
        result = subprocess.run(
            [sys.executable, "-c", """
import io
import os
import tempfile
from pathlib import Path
os.environ['DJANGO_SETTINGS_MODULE'] = 'GreenAI.settings'
os.environ['DJANGO_SECRET_KEY'] = 'isolated-media-test-key'
os.environ['DJANGO_DEBUG'] = 'False'
import django
django.setup()
from django.test import Client, override_settings
from PIL import Image
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    media = root / 'media'
    media.mkdir()
    (media / 'footer_gallery').mkdir()
    source = media / 'footer_gallery' / 'photo.jpg'
    Image.new('RGB', (2400, 1600), 'green').save(source)
    (root / 'private.jpg').write_bytes(source.read_bytes())
    (media / 'secret.jpg').symlink_to(root / 'private.jpg')
    (media / 'unsafe.html').write_text('<script>alert(1)</script>')
    (media / 'fake.jpg').write_text('<script>alert(1)</script>')
    with override_settings(MEDIA_ROOT=media, MEDIA_PREVIEW_ROOT=root / 'cache', ALLOWED_HOSTS=['testserver']):
        client = Client()
        url = '/media/footer_gallery/photo.jpg?width=240'
        response = client.get(url)
        assert response.status_code == 200
        assert response['Content-Type'].startswith('image/')
        etag = response['ETag']
        data = b''.join(response.streaming_content)
        response.close()
        assert Image.open(io.BytesIO(data)).size == (240, 160)
        assert source.exists()
        assert len(list((root / 'cache').iterdir())) == 1
        assert client.get(url, HTTP_IF_NONE_MATCH=etag).status_code == 304
        assert client.head(url).status_code == 200
        assert client.get('/media/footer_gallery/photo.jpg?width=99999').status_code == 404
        for path in ('missing.jpg', '../private.jpg', 'secret.jpg', 'unsafe.html', 'fake.jpg'):
            assert client.get('/media/' + path).status_code == 404, path
        # Preparing an upload removes image encoding from the visitor's request.
        from types import SimpleNamespace
        from unittest.mock import patch
        from django.contrib import admin
        from website.admin import FooterGalleryAdmin, BlogAdmin
        from website.models import FooterGallery, Blog
        from website.media import warm_image_previews
        from django.core.management import call_command
        field = SimpleNamespace(name='footer_gallery/photo.jpg')
        for admin_class, model, field_name, widths in (
            (FooterGalleryAdmin, FooterGallery, 'image', (240, 1600)),
            (BlogAdmin, Blog, 'thumbnail_img', (480, 960, 1600)),
        ):
            obj = SimpleNamespace(**{field_name: field})
            with patch.object(admin.ModelAdmin, 'save_model'), patch('website.media.warm_image_previews') as warm:
                instance = admin_class(model, admin.site)
                instance.save_model(None, obj, SimpleNamespace(changed_data=[field_name]), True)
                warm.assert_called_once_with(field, widths)
                warm.reset_mock()
                instance.save_model(None, obj, SimpleNamespace(changed_data=['title']), True)
                warm.assert_not_called()
        warm_image_previews(field, (240, 1600))
        with patch('website.media.Image.open', side_effect=AssertionError('Preview should be cached')):
            for width in (240, 1600):
                response = client.get('/media/footer_gallery/photo.jpg?width=' + str(width))
                assert response.status_code == 200
                response.close()
        with patch.object(FooterGallery.objects, 'only') as footer_rows, patch.object(Blog.objects, 'only') as blog_rows:
            footer_rows.return_value.iterator.return_value = [SimpleNamespace(image=field)]
            blog_rows.return_value.iterator.return_value = [SimpleNamespace(thumbnail_img=field)]
            output = io.StringIO()
            call_command('warm_image_previews', stdout=output)
            assert 'Prepared 2 images; 0 failed.' in output.getvalue()
        # An admin replacing an image must invalidate its cached preview.
        Image.new('RGB', (2400, 1600), 'blue').save(source)
        response = client.get(url, HTTP_IF_NONE_MATCH=etag)
        assert response.status_code == 200
        assert response['ETag'] != etag
        response.close()
"""],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
