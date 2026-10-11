from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from catalog import seed_data
from catalog.models import Category, Product, Subcategory

# Supabase stored USD-ish prices and the React app displayed them x83 as INR; we store INR.
USD_TO_INR = Decimal("83")


class Command(BaseCommand):
    help = "Load the HouseMax catalogue (categories, subcategories, products) from catalog/seed_data.py."

    def add_arguments(self, parser):
        parser.add_argument("--no-convert", action="store_true", help="Keep seed prices as-is instead of x83 to INR.")

    @transaction.atomic
    def handle(self, *args, no_convert=False, **options):
        for row in seed_data.CATEGORIES:
            Category.objects.update_or_create(id=row["id"], defaults={
                "name": row["name"], "description": row["description"] or "", "image_url": row["image_url"] or "",
            })
        for row in seed_data.SUBCATEGORIES:
            Subcategory.objects.update_or_create(id=row["id"], defaults={
                "category_id": row["category_id"], "name": row["name"], "description": row["description"] or "",
            })
        rate = Decimal("1") if no_convert else USD_TO_INR
        for row in seed_data.PRODUCTS:
            Product.objects.update_or_create(id=row["id"], defaults={
                "name": row["name"],
                "description": row["description"] or "",
                "price": (Decimal(row["price"]) * rate).quantize(Decimal("0.01")),
                "category_id": row["category_id"],
                "subcategory_id": row["subcategory_id"],
                "image_url": row["image_url"] or "",
                "tags": row["tags"] or [],
                "popularity": Decimal(str(row["popularity"])),
                "rating": Decimal(str(row["rating"])),
                "trending": row["trending"],
                "stock_quantity": row["stock_quantity"],
                "is_active": True,
            })
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {len(seed_data.CATEGORIES)} categories, {len(seed_data.SUBCATEGORIES)} subcategories, "
            f"{len(seed_data.PRODUCTS)} products."
        ))
