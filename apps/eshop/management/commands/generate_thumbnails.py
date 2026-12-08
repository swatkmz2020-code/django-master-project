from pathlib import Path

from PIL import Image, ImageOps

from django.core.management.base import BaseCommand
from django.conf import settings

from eshop.models import Product


class Command(BaseCommand):
    help = "Создание оптимизированных WebP-миниатюр товаров"

    def handle(self, *args, **options):
        output_dir = Path(settings.MEDIA_ROOT) / "eshop_thumbnails"
        output_dir.mkdir(parents=True, exist_ok=True)

        products = Product.objects.exclude(
            image=""
        ).exclude(
            image__isnull=True
        )

        total = products.count()
        processed = 0
        errors = 0

        self.stdout.write(
            f"Найдено товаров с фотографиями: {total}"
        )

        for product in products.iterator():
            try:
                image_path = Path(product.image.path)

                if not image_path.exists():
                    self.stdout.write(
                        self.style.WARNING(
                            f"Файл не найден: {image_path}"
                        )
                    )
                    errors += 1
                    continue

                with Image.open(image_path) as image:
                    image = ImageOps.exif_transpose(image)

                    image.thumbnail(
                        (600, 600),
                        Image.Resampling.LANCZOS
                    )

                    if image.mode not in ("RGB", "RGBA"):
                        if "A" in image.getbands():
                            image = image.convert("RGBA")
                        else:
                            image = image.convert("RGB")

                    output_path = output_dir / f"{product.pk}.webp"

                    image.save(
                        output_path,
                        "WEBP",
                        quality=85,
                        method=6
                    )

                processed += 1

                self.stdout.write(
                    f"Обработан товар {product.pk}: {product.title}"
                )

            except Exception as error:
                errors += 1
                self.stdout.write(
                    self.style.ERROR(
                        f"Ошибка товара {product.pk}: {error}"
                    )
                )

        self.stdout.write(
            self.style.SUCCESS(
                f"Готово! Обработано: {processed}, ошибок: {errors}"
            )
        )
