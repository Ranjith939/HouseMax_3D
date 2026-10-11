from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from catalog.models import Category, Product
from search.models import SearchHistory


class CatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_products", stdout=open("/dev/null", "w"))

    def test_seed_converts_prices_to_inr(self):
        sofa = Product.objects.get(name="Modern Sectional Sofa")
        self.assertEqual(sofa.price, 1299 * 83)
        self.assertEqual(Product.objects.count(), 24)
        self.assertEqual(sofa.image, "/products/modern_sectional_sofa.png")

    def test_shop_lists_and_filters(self):
        furniture = Category.objects.get(name="Furniture")
        response = self.client.get("/shop", {"category": furniture.pk, "sort": "price_asc"})
        prices = [p.price for p in response.context["page"].object_list]
        self.assertEqual(prices, sorted(prices))
        self.assertTrue(all(p.category_id == furniture.pk for p in response.context["page"].object_list))

    def test_stale_subcategory_is_ignored(self):
        lighting = Category.objects.get(name="Lighting")
        sofa_sub = Product.objects.get(name="Modern Sectional Sofa").subcategory_id
        response = self.client.get("/shop", {"category": lighting.pk, "subcategory": sofa_sub})
        self.assertGreater(response.context["page"].paginator.count, 0)

    def test_full_text_search_and_history(self):
        user = User.objects.create_user("a@example.com", "pw-12345678")
        self.client.force_login(user)
        response = self.client.get("/shop", {"search": "sofa"})
        names = [p.name for p in response.context["page"].object_list]
        self.assertIn("Luxury Chesterfield Sofa", names)
        self.assertEqual(SearchHistory.objects.get(user=user).query, "sofa")

    def test_htmx_partial_returns_grid_only(self):
        response = self.client.get("/shop", {"search": "lamp"}, HTTP_HX_REQUEST="true", HTTP_HX_TARGET="product-grid")
        self.assertTemplateUsed(response, "catalog/_product_grid.html")
        self.assertNotContains(response, "<html")

    def test_inactive_products_hidden(self):
        product = Product.objects.first()
        product.is_active = False
        product.save()
        self.assertEqual(self.client.get(f"/shop/{product.pk}").status_code, 404)
