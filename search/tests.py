from decimal import Decimal

from django.test import TestCase

from accounts.models import User
from catalog.models import Category, Product
from search.models import SearchHistory, UserFavorite
from search.services import recommend_for


class RecommendationTests(TestCase):
    def setUp(self):
        self.lighting = Category.objects.create(name="Lighting")
        self.furniture = Category.objects.create(name="Furniture")
        self.lamp = Product.objects.create(name="Brass Lamp", price=Decimal("10"), category=self.lighting,
                                           tags=["brass", "lamp"], popularity=Decimal("0.2"), rating=Decimal("4"))
        self.sofa = Product.objects.create(name="Sofa", price=Decimal("10"), category=self.furniture,
                                           tags=["sofa"], popularity=Decimal("0.9"), rating=Decimal("4.5"),
                                           trending=True)
        self.user = User.objects.create_user("a@example.com", "pw-12345678")

    def test_anonymous_gets_trending(self):
        self.assertEqual(recommend_for(None), [self.sofa])

    def test_history_drives_ranking(self):
        SearchHistory.objects.create(user=self.user, query="brass lamp", category="Lighting")
        self.assertEqual(recommend_for(self.user)[0], self.lamp)

    def test_live_search_keystrokes_collapse(self):
        self.client.force_login(self.user)
        for q in ("so", "sof", "sofa"):
            self.client.get("/search", {"q": q}, HTTP_HX_REQUEST="true")
        self.assertEqual(list(SearchHistory.objects.values_list("query", flat=True)), ["sofa"])

    def test_toggle_favorite(self):
        self.client.force_login(self.user)
        self.client.post(f"/favorites/toggle/{self.lamp.pk}")
        self.assertTrue(UserFavorite.objects.filter(user=self.user, product=self.lamp).exists())
        self.client.post(f"/favorites/toggle/{self.lamp.pk}")
        self.assertFalse(UserFavorite.objects.exists())

    def test_recommendations_api(self):
        data = self.client.get("/api/recommendations", {"limit": "abc"}).json()
        self.assertEqual(data["results"][0]["name"], "Sofa")
