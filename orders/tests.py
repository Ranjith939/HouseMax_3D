import json
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings

from accounts.models import User
from cart.models import CartItem
from catalog.models import Product
from orders.models import Order
from orders.services import complete_payment

SHIPPING = {"name": "Asha", "address": "1 MG Road", "city": "Bengaluru", "state": "KA", "zip_code": "560001",
            "country": "India"}


@override_settings(PAYMENTS_DEMO_MODE=True, TAX_RATE=0.08)
class DemoCheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@example.com", "pw-12345678")
        self.product = Product.objects.create(name="Sofa", price=Decimal("1000"), stock_quantity=5)
        CartItem.objects.create(user=self.user, product=self.product, quantity=2)
        self.client.force_login(self.user)

    def test_checkout_creates_paid_order_and_clears_cart(self):
        response = self.client.post("/payment/create-intent", {**SHIPPING, "save_address": "on"})
        self.assertEqual(response.status_code, 200)
        order = Order.objects.get()
        self.assertEqual(response.json()["redirect"], f"/payment/success/{order.pk}")
        self.assertEqual(order.payment_status, "paid")
        self.assertEqual(order.status, "processing")
        self.assertEqual(order.subtotal, Decimal("2000"))
        self.assertEqual(order.total_amount, Decimal("2160.00"))
        self.assertEqual(order.items.get().product_name, "Sofa")
        self.assertFalse(CartItem.objects.exists())
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)
        self.assertEqual(self.user.addresses.count(), 1)
        self.assertContains(self.client.get(f"/payment/success/{order.pk}"), "Payment Successful")

    def test_missing_address_is_rejected(self):
        response = self.client.post("/payment/create-intent", {"name": "Asha"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("city", response.json()["errors"])
        self.assertFalse(Order.objects.exists())

    def test_insufficient_stock(self):
        CartItem.objects.filter(user=self.user).update(quantity=10)
        response = self.client.post("/payment/create-intent", SHIPPING)
        self.assertIn("left in stock", response.json()["errors"]["__all__"][0])

    def test_cancel_refunds_and_restocks(self):
        self.client.post("/payment/create-intent", SHIPPING)
        order = Order.objects.get()
        self.client.post(f"/orders/{order.pk}/cancel")
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual((order.status, order.payment_status), ("cancelled", "refunded"))
        self.assertEqual(self.product.stock_quantity, 5)

    def test_orders_are_private(self):
        self.client.post("/payment/create-intent", SHIPPING)
        order = Order.objects.get()
        self.client.force_login(User.objects.create_user("b@example.com", "pw-12345678"))
        self.assertEqual(self.client.get(f"/orders/{order.pk}").status_code, 404)
        self.assertEqual(self.client.get(f"/payment/success/{order.pk}").status_code, 404)

    def test_complete_payment_is_idempotent(self):
        self.client.post("/payment/create-intent", SHIPPING)
        order = Order.objects.get()
        complete_payment(order.pk)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock_quantity, 3)


@override_settings(PAYMENTS_DEMO_MODE=False, STRIPE_SECRET_KEY="sk_test_x", STRIPE_WEBHOOK_SECRET="whsec_x")
class StripeCheckoutTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@example.com", "pw-12345678")
        self.product = Product.objects.create(name="Lamp", price=Decimal("500"), stock_quantity=3)
        CartItem.objects.create(user=self.user, product=self.product)
        self.client.force_login(self.user)

    @mock.patch("orders.services.stripe.PaymentIntent.create")
    def test_intent_then_webhook_marks_paid(self, create):
        create.return_value = mock.Mock(id="pi_123", client_secret="pi_123_secret")
        response = self.client.post("/payment/create-intent", SHIPPING)
        self.assertEqual(response.json()["client_secret"], "pi_123_secret")
        self.assertEqual(create.call_args.kwargs["amount"], 54000)  # ₹540 in paise
        order = Order.objects.get()
        self.assertEqual(order.payment_status, "pending")
        self.assertTrue(CartItem.objects.exists())

        event = {"type": "payment_intent.succeeded",
                 "data": {"object": {"id": "pi_123", "metadata": {"order_id": str(order.pk)}}}}
        with mock.patch("orders.views.stripe.Webhook.construct_event", return_value=event):
            hook = self.client.post("/payment/webhook", json.dumps(event), content_type="application/json",
                                    HTTP_STRIPE_SIGNATURE="t=1,v1=x")
        self.assertEqual(hook.status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, "paid")
        self.assertFalse(CartItem.objects.exists())

    def test_webhook_rejects_bad_signature(self):
        response = self.client.post("/payment/webhook", "{}", content_type="application/json",
                                    HTTP_STRIPE_SIGNATURE="bad")
        self.assertEqual(response.status_code, 400)


@override_settings(PAYMENTS_DEMO_MODE=True)
class ConfirmationEmailTests(TestCase):
    def test_paid_order_sends_receipt(self):
        from django.core import mail

        user = User.objects.create_user("a@example.com", "pw-12345678")
        product = Product.objects.create(name="Lamp", price=Decimal("500"), stock_quantity=3)
        CartItem.objects.create(user=user, product=product)
        self.client.force_login(user)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post("/payment/create-intent", SHIPPING)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(Order.objects.get().order_number, mail.outbox[0].subject)
