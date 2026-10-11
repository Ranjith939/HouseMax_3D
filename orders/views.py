import logging

import stripe
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from accounts.utils import page_info, paginate
from cart.services import cart_items, cart_totals

from . import services
from .forms import CheckoutForm
from .models import Order

log = logging.getLogger(__name__)


@login_required
def payment(request):
    items = list(cart_items(request.user))
    if not items:
        messages.info(request, "Your cart is empty.")
        return redirect("/shop")
    return render(request, "orders/payment.html", {
        "form": CheckoutForm(user=request.user),
        "items": items,
        "totals": cart_totals(items),
        "stripe_enabled": services.stripe_enabled(),
        "stripe_publishable_key": settings.STRIPE_PUBLISHABLE_KEY,
    })


@login_required
@require_POST
@ratelimit(key="user", rate="10/m", block=True)
def create_payment_intent(request):
    """Validate the shipping form, create a pending order and hand back what the browser needs to pay."""
    form = CheckoutForm(request.POST, user=request.user)
    if not form.is_valid():
        return JsonResponse({"errors": {k: [str(e) for e in v] for k, v in form.errors.items()}}, status=400)
    try:
        order = services.create_order(request.user, form.shipping_address(), notes=form.cleaned_data["notes"])
    except services.CheckoutError as exc:
        return JsonResponse({"errors": {"__all__": [str(exc)]}}, status=400)
    form.maybe_save_address()
    success_url = f"/payment/success/{order.pk}"

    if not services.stripe_enabled():
        services.complete_payment(order.pk)
        return JsonResponse({"order_id": str(order.pk), "redirect": success_url})
    try:
        intent = services.create_payment_intent(order)
    except stripe.StripeError:
        log.exception("Stripe PaymentIntent creation failed for %s", order.order_number)
        return JsonResponse({"errors": {"__all__": ["Payment provider unavailable. Please try again."]}},
                            status=502)
    return JsonResponse({
        "order_id": str(order.pk),
        "client_secret": intent.client_secret,
        "return_url": request.build_absolute_uri(success_url),
    })


@csrf_exempt
@require_POST
def stripe_webhook(request):
    if not settings.STRIPE_WEBHOOK_SECRET:
        return HttpResponse(status=404)
    try:
        event = stripe.Webhook.construct_event(
            request.body, request.headers.get("Stripe-Signature", ""), settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse(status=400)

    intent = event["data"]["object"]
    order_id = (intent.get("metadata") or {}).get("order_id")
    if not order_id or not Order.objects.filter(pk=order_id).exists():
        return HttpResponse(status=200)
    if event["type"] == "payment_intent.succeeded":
        services.complete_payment(order_id, intent["id"])
    elif event["type"] == "payment_intent.payment_failed":
        services.mark_payment_failed(order_id)
    return HttpResponse(status=200)


@login_required
def payment_success(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    try:
        order = services.sync_from_stripe(order)
    except stripe.StripeError:
        log.exception("Could not confirm payment for %s with Stripe", order.order_number)
    return render(request, "orders/payment_success.html", {"order": order})


@login_required
def order_list(request):
    orders = request.user.orders.prefetch_related("items")
    status = request.GET.get("status", "")
    if status in Order.Status.values:
        orders = orders.filter(status=status)
    page = paginate(request, orders, per_page=10)
    return render(request, "orders/list.html", {
        "status": status, "statuses": Order.Status.choices, **page_info(request, page),
    })


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order.objects.prefetch_related("items__product"), pk=order_id, user=request.user)
    return render(request, "orders/detail.html", {"order": order})


@login_required
@require_POST
def cancel_order(request, order_id):
    order = get_object_or_404(Order, pk=order_id, user=request.user)
    try:
        services.cancel_order(order)
        messages.success(request, f"Order {order.order_number} cancelled.")
    except services.CheckoutError as exc:
        messages.error(request, str(exc))
    except stripe.StripeError:
        log.exception("Refund failed for %s", order.order_number)
        messages.error(request, "We couldn't process the refund. Please contact support.")
    return redirect(f"/orders/{order.pk}")
