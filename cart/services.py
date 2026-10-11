from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings

from .models import CartItem


def cart_items(user):
    return CartItem.objects.filter(user=user).select_related("product", "product__category")


def cart_totals(items):
    subtotal = sum((item.line_total for item in items), Decimal("0"))
    tax = (subtotal * Decimal(str(settings.TAX_RATE))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    shipping = Decimal("0")
    return {
        "subtotal": subtotal,
        "tax": tax,
        "shipping": shipping,
        "total": subtotal + tax + shipping,
        "count": sum(item.quantity for item in items),
    }
