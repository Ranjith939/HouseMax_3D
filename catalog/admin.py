from django.contrib import admin

from .models import Category, Product, Subcategory


class SubcategoryInline(admin.TabularInline):
    model = Subcategory
    extra = 0


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "description"]
    search_fields = ["name"]
    inlines = [SubcategoryInline]


@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "category"]
    list_filter = ["category"]
    search_fields = ["name"]


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price", "stock_quantity", "rating", "trending", "is_active"]
    list_filter = ["is_active", "trending", "category"]
    list_editable = ["trending", "is_active"]
    search_fields = ["name", "description", "tags"]
    autocomplete_fields = ["category", "subcategory"]
