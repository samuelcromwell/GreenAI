"""Serve public admin-uploaded images and cache bounded display previews."""

import hashlib
import os
import tempfile
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404, HttpResponseNotModified
from django.utils.http import http_date, parse_etags
from django.views.decorators.http import require_safe
from PIL import Image, ImageOps, UnidentifiedImageError, features


def image_preview(source, stat, width, generate=True):
    """Return an atomically cached preview, shared by uploads and HTTP requests."""
    if features.check('webp'):
        format_, extension, mime = 'WEBP', 'webp', 'image/webp'
    elif source.suffix.lower() in {'.jpg', '.jpeg'}:
        format_, extension, mime = 'JPEG', 'jpg', 'image/jpeg'
    else:
        format_, extension, mime = 'PNG', 'png', 'image/png'
    fingerprint = f'{source}:{stat.st_mtime_ns}:{stat.st_size}:{width}:{format_}:v1'
    key = hashlib.sha256(fingerprint.encode()).hexdigest()
    cache = Path(settings.MEDIA_PREVIEW_ROOT)
    preview = cache / f'{key}.{extension}'
    if generate and not preview.exists():
        cache.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with Image.open(source) as original:
                # JPEG decoders can downsample before loading large photos.
                original.draft('RGB', (int(width), int(width)))
                image = ImageOps.exif_transpose(original)
                image.thumbnail((int(width), int(width)), Image.Resampling.LANCZOS)
                if format_ == 'JPEG':
                    image = image.convert('RGB')
                elif image.mode not in {'RGB', 'RGBA', 'L', 'LA', 'P'}:
                    image = image.convert('RGBA')
                with tempfile.NamedTemporaryFile(dir=cache, delete=False) as output:
                    temporary = output.name
                    image.save(output, format=format_, quality=82, optimize=True)
                os.replace(temporary, preview)
        except (OSError, ValueError, UnidentifiedImageError, Image.DecompressionBombError) as error:
            raise Http404 from error
        finally:
            if temporary and os.path.exists(temporary):
                os.unlink(temporary)
    return preview, mime, key


@require_safe
def uploaded_image(request, path):
    root = Path(settings.MEDIA_ROOT).resolve()
    source = (root / path).resolve()
    if not source.is_relative_to(root) or source.suffix.lower() not in {
        '.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif',
    }:
        raise Http404
    try:
        stat = source.stat()
        if not source.is_file():
            raise Http404
    except OSError as error:
        raise Http404 from error

    # A fixed set of sizes bounds CPU and cache usage for arbitrary requests.
    width = request.GET.get('width', '1600')
    if width not in {'240', '480', '960', '1600'}:
        raise Http404
    preview, mime, key = image_preview(source, stat, width, generate=False)
    etag = f'"{key}"'
    if etag in parse_etags(request.headers.get('If-None-Match', '')):
        response = HttpResponseNotModified()
    else:
        preview, mime, key = image_preview(source, stat, width)
        response = FileResponse(preview.open('rb'), content_type=mime)
    response['ETag'] = etag
    response['Last-Modified'] = http_date(stat.st_mtime)
    response['Cache-Control'] = 'public, max-age=3600'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


def warm_image_previews(field, widths):
    """Prepare display sizes without changing the uploaded original."""
    if not field:
        return
    root = Path(settings.MEDIA_ROOT).resolve()
    source = (root / field.name).resolve()
    if not source.is_relative_to(root):
        raise ValueError('Image must be inside MEDIA_ROOT')
    stat = source.stat()
    for width in widths:
        image_preview(source, stat, str(width))
