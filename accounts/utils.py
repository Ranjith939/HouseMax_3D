import json
from functools import wraps
from urllib.parse import quote

from django.conf import settings
from django.core.paginator import Paginator
from django.http import HttpResponse
from django.shortcuts import redirect
from django.utils.http import url_has_allowed_host_and_scheme


def client_ip(request):
    return request.META.get(settings.RATELIMIT_IP_META_KEY) or request.META.get("REMOTE_ADDR", "")


def is_htmx(request):
    return request.headers.get("HX-Request") == "true"


def safe_next(request, default="/"):
    """The ?next= target if it points back at this site, else default (prevents open redirects)."""
    target = request.POST.get("next") or request.GET.get("next")
    if target and url_has_allowed_host_and_scheme(target, {request.get_host()}, request.is_secure()):
        return target
    return default


def htmx_redirect(url):
    response = HttpResponse(status=204)
    response["HX-Redirect"] = url
    return response


def login_required_htmx(view):
    """login_required that sends HTMX requests to the login page with a full-page redirect."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return view(request, *args, **kwargs)
        if is_htmx(request):
            back = request.headers.get("HX-Current-URL", "/")
            return htmx_redirect(f"{settings.LOGIN_URL}?next={quote(back)}")
        return redirect(f"{settings.LOGIN_URL}?next={quote(request.get_full_path())}")

    return wrapper


def paginate(request, queryset, per_page=12):
    return Paginator(queryset, per_page).get_page(request.GET.get("page"))


def page_info(request, page):
    """Context for templates/partials/_pager.html; keeps the current filters in page links."""
    params = request.GET.copy()
    params.pop("page", None)
    return {"page": page, "page_query": params.urlencode()}


def redirect_back(request, default):
    """Redirect to the same-site Referer (e.g. after a staff status change), else default."""
    referer = request.headers.get("Referer", "")
    if referer and url_has_allowed_host_and_scheme(referer, {request.get_host()}, request.is_secure()):
        return redirect(referer)
    return redirect(default)


def hx_trigger(response, **events):
    """Set HX-Trigger, firing each event on <body> so it still arrives if the requesting element was swapped out.

    Event names use underscores in Python and dashes in the browser (cart_open -> "cart-open").
    """
    payload = {name.replace("_", "-"): {"target": "body", "value": value} for name, value in events.items()}
    response["HX-Trigger"] = json.dumps(payload)  # ASCII-escaped, safe as a header value
    return response
