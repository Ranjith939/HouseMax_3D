from django.test import TestCase

from accounts.models import User
from catalog.content import seed_finishes
from inspiration.content import seed_projects
from inspiration.models import Project, ProjectImage, SavedDesign
from marketing.navigation import NAV_GROUPS, NAV_LINKS


class InspirationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        seed_finishes()
        seed_projects()

    def test_seed_links_before_after_and_finishes(self):
        walnut = Project.objects.get(slug="walnut-residence")
        before, after = walnut.before_after
        self.assertTrue(before.is_before)
        self.assertEqual(after.title, "The whole floor")
        self.assertIn("dark-walnut", walnut.finishes.values_list("slug", flat=True))
        self.assertTrue(walnut.hero.is_hero)

    def test_gallery_filters_and_hides_before_images(self):
        response = self.client.get("/gallery")
        self.assertFalse(any(i.is_before for i in response.context["images"]))
        response = self.client.get("/gallery", {"room": "bathroom", "style": "luxe"})
        self.assertEqual([i.title for i in response.context["images"]], ["Marble bathroom"])
        response = self.client.get("/gallery", {"q": "travertine"})
        self.assertTrue(response.context["images"])
        partial = self.client.get("/gallery", {"room": "kitchen"}, HTTP_HX_REQUEST="true", HTTP_HX_TARGET="gallery-results")
        self.assertTemplateUsed(partial, "inspiration/_gallery_results.html")

    def test_save_requires_login_and_toggles(self):
        image = ProjectImage.objects.filter(is_before=False).first()
        anon = self.client.post(f"/gallery/save/{image.pk}", HTTP_HX_REQUEST="true", HTTP_HX_CURRENT_URL="/gallery")
        self.assertEqual(anon.status_code, 204)
        user = User.objects.create_user("a@example.com", "pw-12345678")
        self.client.force_login(user)
        self.client.post(f"/gallery/save/{image.pk}")
        self.assertTrue(SavedDesign.objects.filter(user=user, image=image).exists())
        self.client.post(f"/gallery/save/{image.pk}")
        self.assertFalse(SavedDesign.objects.exists())

    def test_project_detail_tracks_recent_and_links_studio(self):
        response = self.client.get("/projects/sage-house")
        self.assertContains(response, "Concept project")
        self.assertContains(response, "/studio/new?style=japandi")
        self.client.get("/projects/walnut-residence")
        self.assertEqual(self.client.session["recent_projects"][:2], ["walnut-residence", "sage-house"])
        self.assertEqual(self.client.get("/projects/missing").status_code, 404)

    def test_render_assets_exist_for_every_image(self):
        from django.contrib.staticfiles import finders

        for image in ProjectImage.objects.all():
            self.assertTrue(finders.find(image.image), image.image)


class NavigationTests(TestCase):
    def test_every_nav_destination_resolves(self):
        User.objects.create_superuser("admin@example.com", "pw-12345678")
        self.client.login(email="admin@example.com", password="pw-12345678")
        for href in [i["href"] for g in NAV_GROUPS for i in g["items"]] + [link["href"] for link in NAV_LINKS] + ["/dashboard"]:
            self.assertEqual(self.client.get(href).status_code, 200, href)
