import json

from django.test import TestCase, override_settings

from accounts.models import User
from consultations.models import DesignConsultation


class MarketingTests(TestCase):
    def test_home_has_csp_nonce(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        nonce = response.wsgi_request.csp_nonce
        self.assertIn(f"'nonce-{nonce}'", response["Content-Security-Policy"])
        self.assertContains(response, f'nonce="{nonce}"')

    def test_sitemap(self):
        self.assertContains(self.client.get("/sitemap.xml"), "<urlset")

    def test_consultation_submit_and_honeypot(self):
        data = {"name": "Asha", "email": "a@example.com", "room_type": "bedroom", "message": "Help"}
        response = self.client.post("/consultation", data, HTTP_HX_REQUEST="true")
        self.assertContains(response, "Thank you")
        self.client.post("/consultation", {**data, "website": "spam.example"}, HTTP_HX_REQUEST="true")
        self.assertEqual(DesignConsultation.objects.count(), 1)
        invalid = self.client.post("/consultation", {"name": "x"}, HTTP_HX_REQUEST="true")
        self.assertEqual(invalid.status_code, 422)

    @override_settings(OPENAI_API_KEY="")
    def test_ai_chat_requires_login_and_falls_back(self):
        self.assertEqual(self.client.post("/api/ai-chat", "{}", content_type="application/json").status_code, 302)
        self.client.force_login(User.objects.create_user("a@example.com", "pw-12345678"))
        reply = self.client.post("/api/ai-chat", json.dumps({"message": "what colours?"}),
                                 content_type="application/json").json()
        self.assertIn("response", reply)
        planner = self.client.post("/api/ai-chat", json.dumps({"message": "open the planner"}),
                                   content_type="application/json").json()
        self.assertEqual(planner["redirect"], "/planner")
