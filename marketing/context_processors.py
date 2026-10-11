from django.conf import settings
from django.utils.functional import SimpleLazyObject

from cart.models import CartItem
from search.models import UserFavorite

from .navigation import NAV_GROUPS, NAV_LINKS


def site(request):
    user = getattr(request, "user", None)
    cart_count = 0
    if user is not None and user.is_authenticated:
        cart_count = sum(CartItem.objects.filter(user=user).values_list("quantity", flat=True))
    return {
        "SITE_URL": settings.SITE_URL,
        "GA_MEASUREMENT_ID": settings.GA_MEASUREMENT_ID,
        "cart_count": cart_count,
        "csp_nonce": getattr(request, "csp_nonce", ""),
        "nav_groups": NAV_GROUPS,
        "nav_links": NAV_LINKS,
        # Lazy so pages without product cards don't pay for the query.
        "favorite_ids": SimpleLazyObject(lambda: _favorite_ids(user)),
    }


def _favorite_ids(user):
    if user is None or not user.is_authenticated:
        return set()
    return set(UserFavorite.objects.filter(user=user).values_list("product_id", flat=True))
