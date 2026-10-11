from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_POST

from accounts.utils import hx_trigger, login_required_htmx
from catalog.models import Product

from .models import CartItem
from .services import cart_items, cart_totals

MAX_QUANTITY = 99


def _sidebar(request, status=200, toast="", open_drawer=False):
    """Render the cart drawer contents plus an out-of-band navbar badge update."""
    items = list(cart_items(request.user))
    response = render(request, "cart/_cart_sidebar.html", {
        "items": items, "totals": cart_totals(items), "oob": True,
    }, status=status)
    events = {}
    if toast:
        events["toast"] = toast
    if open_drawer:
        events["cart_open"] = True
    return hx_trigger(response, **events) if events else response


@login_required_htmx
def view_cart(request):
    return _sidebar(request)


@login_required_htmx
@require_POST
def add_to_cart(request):
    product = get_object_or_404(Product.objects.active(), pk=request.POST.get("product_id"))
    item, created = CartItem.objects.get_or_create(user=request.user, product=product)
    if not created:
        item.quantity = min(item.quantity + 1, MAX_QUANTITY)
        item.save(update_fields=["quantity", "updated_at"])
    return _sidebar(request, toast=f"{product.name} added to cart", open_drawer=True)


@login_required_htmx
@require_POST
def remove_from_cart(request, item_id):
    get_object_or_404(CartItem, pk=item_id, user=request.user).delete()
    return _sidebar(request)


@login_required_htmx
@require_POST
def update_quantity(request, item_id):
    item = get_object_or_404(CartItem, pk=item_id, user=request.user)
    try:
        quantity = int(request.POST.get("quantity", ""))
    except ValueError:
        return HttpResponseBadRequest("Invalid quantity")
    if quantity <= 0:
        item.delete()
    else:
        item.quantity = min(quantity, MAX_QUANTITY)
        item.save(update_fields=["quantity", "updated_at"])
    return _sidebar(request)
