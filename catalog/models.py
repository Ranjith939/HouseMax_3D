import uuid

from django.contrib.postgres.fields import ArrayField
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVector
from django.db import models


class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    image_url = models.URLField(max_length=500, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Subcategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="subcategories")
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "subcategories"
        constraints = [models.UniqueConstraint(fields=["category", "name"], name="uniq_subcategory_per_category")]

    def __str__(self):
        return f"{self.category} / {self.name}"


class ProductQuerySet(models.QuerySet):
    def active(self):
        return self.filter(is_active=True)


class Product(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, help_text="Price in INR")
    category = models.ForeignKey(Category, null=True, blank=True, on_delete=models.SET_NULL, related_name="products")
    subcategory = models.ForeignKey(
        Subcategory, null=True, blank=True, on_delete=models.SET_NULL, related_name="products"
    )
    image_url = models.CharField(max_length=500, blank=True, help_text="URL or site path, e.g. /products/x.png")
    tags = ArrayField(models.CharField(max_length=50), default=list, blank=True)
    popularity = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)
    trending = models.BooleanField(default=False, db_index=True)
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ProductQuerySet.as_manager()

    class Meta:
        ordering = ["-popularity", "name"]
        indexes = [
            GinIndex(SearchVector("name", "description", config="english"), name="product_search_gin"),
        ]

    def __str__(self):
        return self.name

    @property
    def in_stock(self):
        return self.stock_quantity > 0

    @property
    def image(self):
        """A local image path set by staff wins; otherwise pick a curated photo by keyword (as Shop.tsx did)."""
        if self.image_url.startswith("/"):
            return self.image_url
        return product_image(self.name) or self.image_url or "/placeholder.svg"


# Keyword -> curated photo in public/products, ported from Shop.tsx getProductImage().
_IMAGE_KEYWORDS = [
    (("patio dining", "outdoor table"), "patio_dining_table.png"),
    (("luxury throw", "throw blanket", "fur blanket"), "luxury_throw_blanket.png"),
    (("modern dining", "dining set"), "modern_dining_set.png"),
    (("modern sectional", "sectional sofa"), "modern_sectional_sofa.png"),
    (("bulb", "led", "cync", "smart light"), "smart_bulbs.png"),
    (("cookware", "pot", "pan", "stainless", "cooking"), "cookware_set.png"),
    (("outdoor", "patio", "garden", "terrace"), "outdoor_patio_set.png"),
    (("persian", "oriental", "traditional rug"), "persian_rug.png"),
    (("shower", "rain", "faucet", "tap"), "rain_shower.png"),
    (("smart", "alexa", "speaker", "home device", "tech"), "smart_home_devices.png"),
    (("bathroom", "vanity", "mirror", "sink"), "bathroom_vanity.png"),
    (("dining room",), "dining_room_set.png"),
    (("rug", "carpet", "mat", "floor covering"), "geometric_rug.png"),
    (("cabinet", "cupboard", "wardrobe", "locker"), "storage_cabinet.png"),
    (("table lamp", "desk lamp", "bedside lamp", "night lamp"), "table_lamp_globe.png"),
    (("pillow", "cushion", "throw"), "decorative_pillows.png"),
    (("chesterfield", "leather sofa", "tufted"), "chesterfield_sofa.png"),
    (("floor lamp", "arc lamp", "standing lamp"), "arc_floor_lamp.png"),
    (("bedroom", "bed set", "blanket", "fur"), "luxury_bedroom.png"),
    (("living room", "wall art", "artwork"), "living_room_sofa.png"),
    (("kitchen", "organizer", "storage", "drawer"), "kitchen_organizer.png"),
    (("dinner", "plate", "dish", "dinnerware", "bowl"), "blue_dinnerware.png"),
    (("vase", "ceramic", "decor", "decoration"), "white_ceramic_vases.png"),
    (("chandelier", "crystal"), "crystal_chandelier.png"),
    (("sofa", "couch"), "chesterfield_sofa.png"),
    (("dining", "table"), "dining_table_modern.png"),
    (("bed", "mattress"), "luxury_bedroom.png"),
    (("shelf", "bookcase", "bookshelf"), "storage_cabinet.png"),
    (("chair", "seat"), "office_chair_1764869389469.png"),
    (("lamp", "light"), "table_lamp_globe.png"),
]


def product_image(name):
    lowered = name.lower()
    for keywords, filename in _IMAGE_KEYWORDS:
        if any(k in lowered for k in keywords):
            return f"/products/{filename}"
    return None
