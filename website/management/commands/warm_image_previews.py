from django.core.management.base import BaseCommand
from django.http import Http404

from website.media import warm_image_previews
from website.models import Blog, FooterGallery


class Command(BaseCommand):
    help = 'Prepare cached footer and news image sizes before serving visitors.'

    def handle(self, *args, **options):
        prepared = failed = 0
        for model, field, widths in (
            (FooterGallery, 'image', (240, 1600)),
            (Blog, 'thumbnail_img', (480, 960, 1600)),
        ):
            for obj in model.objects.only(field).iterator():
                image = getattr(obj, field)
                if not image:
                    continue
                try:
                    warm_image_previews(image, widths)
                    prepared += 1
                except (OSError, ValueError, Http404) as error:
                    failed += 1
                    self.stderr.write(f'Could not prepare {image.name}: {error}')
        self.stdout.write(f'Prepared {prepared} images; {failed} failed.')
