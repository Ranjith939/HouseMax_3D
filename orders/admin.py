from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product", "product_name", "product_price", "quantity", "total_price"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["order_number", "user", "status", "payment_status", "total_amount", "created_at"]
    list_filter = ["status", "payment_status"]
    search_fields = ["order_number", "user__email", "stripe_payment_intent"]
    readonly_fields = ["order_number", "stripe_payment_intent", "paid_at", "created_at", "updated_at"]
    inlines = [OrderItemInline]
