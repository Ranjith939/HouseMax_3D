from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from catalog.models import Category, Product
from orders.models import Order


class StaffTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser("admin@example.com", "pw-12345678")
        self.designer = User.objects.create_user("d@example.com", "pw-12345678", role=User.Role.DESIGNER)
        self.customer = User.objects.create_user("c@example.com", "pw-12345678")
        self.product = Product.objects.create(name="Sofa", price=Decimal("10"), stock_quantity=1)

    def test_access_control(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get("/admin").status_code, 403)
        self.client.force_login(self.designer)
        self.assertEqual(self.client.get("/admin").status_code, 200)
        self.assertEqual(self.client.post(f"/admin/products/{self.product.pk}/delete").status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get("/admin").status_code, 302)

    def test_product_crud(self):
        self.client.force_login(self.admin)
        category = Category.objects.create(name="Furniture")
        response = self.client.post("/admin/products/create", {
            "name": "Chair", "description": "", "price": "4999", "category": category.pk, "image_url": "",
            "tags": "Wood, Modern", "popularity": "0.5", "rating": "4.2", "stock_quantity": "3", "is_active": "on",
        })
        self.assertRedirects(response, "/admin/products", fetch_redirect_response=False)
        chair = Product.objects.get(name="Chair")
        self.assertEqual(chair.tags, ["wood", "modern"])
        self.client.post(f"/admin/products/{chair.pk}/trending", HTTP_HX_REQUEST="true")
        chair.refresh_from_db()
        self.assertTrue(chair.trending)
        self.client.post(f"/admin/products/{chair.pk}/delete")
        self.assertFalse(Product.objects.filter(pk=chair.pk).exists())

    def test_order_status_and_roles(self):
        order = Order.objects.create(user=self.customer, subtotal=10, total_amount=10)
        self.client.force_login(self.admin)
        self.client.post(f"/admin/orders/{order.pk}/status", {"status": "shipped"})
        order.refresh_from_db()
        self.assertEqual(order.status, "shipped")
        self.client.post(f"/admin/users/{self.customer.pk}/role", {"role": "designer"})
        self.customer.refresh_from_db()
        self.assertEqual(self.customer.role, "designer")
        self.client.post(f"/admin/users/{self.admin.pk}/role", {"role": "customer"})
        self.admin.refresh_from_db()
        self.assertEqual(self.admin.role, "admin")
        self.assertEqual(self.client.get("/admin").status_code, 200)
