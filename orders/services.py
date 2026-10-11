"""Checkout: create_order() -> (Stripe confirms) -> complete_payment(). All steps are idempotent and atomic."""

import logging

import stripe
from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone

from cart.models import CartItem
from cart.services import cart_totals
from catalog.models import Product

from .models import Order, OrderItem

log = logging.getLogger(__name__)


class CheckoutError(Exception):
    pass


def stripe_enabled():
    return bool(settings.STRIPE_SECRET_KEY) and not settings.PAYMENTS_DEMO_MODE


@transaction.atomic
def create_order(user, shipping_address, billing_address=None, notes=""):
    items = list(CartItem.objects.filter(user=user).select_related("product").select_for_update(of=("self",)))
    if not items:
        raise CheckoutError("Your cart is empty.")
    products = {p.pk: p for p in Product.objects.select_for_update().filter(pk__in=[i.product_id for i in items])}
    for item in items:
        product = products[item.product_id]
        if not product.is_active:
            raise CheckoutError(f"{product.name} is no longer available.")
        if product.stock_quantity < item.quantity:
            raise CheckoutError(f"Only {product.stock_quantity} of {product.name} left in stock.")

    totals = cart_totals(items)
    order = Order.objects.create(
        user=user,
        subtotal=totals["subtotal"],
        tax_amount=totals["tax"],
        shipping_amount=totals["shipping"],
        total_amount=totals["total"],
        shipping_address=shipping_address,
        billing_address=billing_address or shipping_address,
        notes=notes,
    )
    OrderItem.objects.bulk_create([
        OrderItem(order=order, product=item.product, product_name=item.product.name,
                  product_price=item.product.price, quantity=item.quantity, total_price=item.line_total)
        for item in items
    ])
    return order


def create_payment_intent(order):
    intent = stripe.PaymentIntent.create(
        api_key=settings.STRIPE_SECRET_KEY,
        amount=int(order.total_amount * 100),  # paise
        currency=settings.CURRENCY.lower(),
        automatic_payment_methods={"enabled": True},
        receipt_email=order.user.email,
        metadata={"order_id": str(order.pk), "order_number": order.order_number},
        idempotency_key=f"order-{order.pk}",
    )
    Order.objects.filter(pk=order.pk).update(stripe_payment_intent=intent.id)
    return intent


@transaction.atomic
def complete_payment(order_id, payment_intent_id=""):
    """Mark the order paid, take stock and clear the purchased items from the cart. Safe to call twice."""
    order = Order.objects.select_for_update().get(pk=order_id)
    if order.payment_status == Order.PaymentStatus.PAID:
        return order
    if payment_intent_id and order.stripe_payment_intent and order.stripe_payment_intent != payment_intent_id:
        raise CheckoutError("Payment does not match this order.")
    order.payment_status = Order.PaymentStatus.PAID
    order.status = Order.Status.PROCESSING
    order.paid_at = timezone.now()
    if payment_intent_id:
        order.stripe_payment_intent = payment_intent_id
    order.save()
    for item in order.items.exclude(product=None):
        Product.objects.filter(pk=item.product_id).update(stock_quantity=F("stock_quantity") - item.quantity)
    CartItem.objects.filter(user=order.user, product_id__in=order.items.values("product_id")).delete()
    log.info("Order %s paid", order.order_number)
    transaction.on_commit(lambda: send_confirmation(order.pk))
    return order


def send_confirmation(order_id):
    """Email the customer a receipt. Failures are logged; the order itself is already paid."""
    from django.core.mail import send_mail
    from django.template.loader import render_to_string

    order = Order.objects.select_related("user").prefetch_related("items").get(pk=order_id)
    try:
        send_mail(
            f"Your HOUSEMAX order {order.order_number}",
            render_to_string("orders/emails/confirmation.txt", {"order": order, "SITE_URL": settings.SITE_URL}),
            settings.DEFAULT_FROM_EMAIL, [order.user.email],
        )
    except Exception:  # noqa: BLE001
        log.exception("Could not send confirmation for %s", order.order_number)


def mark_payment_failed(order_id):
    Order.objects.filter(pk=order_id, payment_status=Order.PaymentStatus.PENDING).update(
        payment_status=Order.PaymentStatus.FAILED
    )


def sync_from_stripe(order):
    """On the success page, don't wait for the webhook: ask Stripe directly."""
    if order.payment_status == Order.PaymentStatus.PAID or not (stripe_enabled() and order.stripe_payment_intent):
        return order
    intent = stripe.PaymentIntent.retrieve(order.stripe_payment_intent, api_key=settings.STRIPE_SECRET_KEY)
    if intent.status == "succeeded":
        return complete_payment(order.pk, intent.id)
    return order


@transaction.atomic
def cancel_order(order):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if not order.is_cancellable:
        raise CheckoutError("This order can no longer be cancelled.")
    if order.payment_status == Order.PaymentStatus.PAID:
        if stripe_enabled() and order.stripe_payment_intent:
            stripe.Refund.create(api_key=settings.STRIPE_SECRET_KEY, payment_intent=order.stripe_payment_intent,
                                 idempotency_key=f"refund-{order.pk}")
        order.payment_status = Order.PaymentStatus.REFUNDED
        for item in order.items.exclude(product=None):
            Product.objects.filter(pk=item.product_id).update(stock_quantity=F("stock_quantity") + item.quantity)
    order.status = Order.Status.CANCELLED
    order.save()
    return order
