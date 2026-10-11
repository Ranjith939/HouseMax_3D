import json
from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from cart.models import CartItem
from catalog.models import Product


class CartTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@example.com", "pw-12345678")
        self.product = Product.objects.create(name="Sofa", price=Decimal("1000"), stock_quantity=5)
        self.client.force_login(self.user)

    def test_add_twice_increments_and_updates_badge(self):
        self.client.post("/cart/add", {"product_id": self.product.pk}, HTTP_HX_REQUEST="true")
        response = self.client.post("/cart/add", {"product_id": self.product.pk}, HTTP_HX_REQUEST="true")
        self.assertEqual(CartItem.objects.get().quantity, 2)
        self.assertContains(response, 'id="cart-count" hx-swap-oob="true"')
        self.assertEqual(json.loads(response["HX-Trigger"])["cart-open"]["target"], "body")

    def test_update_to_zero_removes(self):
        item = CartItem.objects.create(user=self.user, product=self.product)
        self.client.post(f"/cart/update/{item.pk}", {"quantity": "0"})
        self.assertFalse(CartItem.objects.exists())

    def test_cannot_touch_other_users_items(self):
        other = User.objects.create_user("b@example.com", "pw-12345678")
        item = CartItem.objects.create(user=other, product=self.product)
        self.assertEqual(self.client.post(f"/cart/remove/{item.pk}").status_code, 404)

    def test_anonymous_htmx_gets_login_redirect(self):
        self.client.logout()
        response = self.client.post("/cart/add", {"product_id": self.product.pk}, HTTP_HX_REQUEST="true",
                                    HTTP_HX_CURRENT_URL="/shop")
        self.assertEqual(response.status_code, 204)
        self.assertEqual(response["HX-Redirect"], "/auth/login?next=/shop")
