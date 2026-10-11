from django.test import TestCase, override_settings

from catalog.content import seed_finishes


class ExperienceTests(TestCase):
    def test_explorer_lists_library_finishes(self):
        seed_finishes()
        response = self.client.get("/explore-3d")
        self.assertContains(response, 'data-finish="wood" data-key="walnut"')
        self.assertContains(response, "js/three/explorer.js")

    @override_settings(DEBUG=False)
    def test_render_page_is_debug_only(self):
        self.assertEqual(self.client.get("/dev/render").status_code, 404)

    def test_materials_page(self):
        seed_finishes()
        response = self.client.get("/materials?category=stone")
        self.assertContains(response, "White marble")
        self.assertContains(response, "/explore-3d?stone=marble")
        self.assertNotContains(response, "Charcoal wool")

    def test_about_page(self):
        self.assertContains(self.client.get("/about"), "Design the room before you build it.")
