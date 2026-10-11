from django.core import mail
from django.test import TestCase, override_settings

from accounts.models import User
from consultations.models import Enquiry

VALID = {"name": "Asha", "email": "asha@example.com", "enquiry_type": "design", "subject": "Living room",
         "message": "We'd like help redesigning our living room."}


@override_settings(MANAGERS=[("Studio", "studio@example.com")])
class ContactTests(TestCase):
    def test_valid_enquiry_is_saved_then_confirmed_and_emailed(self):
        response = self.client.post("/contact", VALID, HTTP_HX_REQUEST="true")
        self.assertContains(response, "we've received your message")
        self.assertEqual(Enquiry.objects.count(), 1)
        self.assertEqual(len(mail.outbox), 1)

    def test_invalid_enquiry_shows_errors_not_success(self):
        response = self.client.post("/contact", {**VALID, "email": "nope", "message": "short"}, HTTP_HX_REQUEST="true")
        self.assertEqual(response.status_code, 422)
        self.assertNotContains(response, "received your message", status_code=422)
        self.assertFalse(Enquiry.objects.exists())

    def test_honeypot_stores_nothing(self):
        self.client.post("/contact", {**VALID, "website": "spam.example"})
        self.assertFalse(Enquiry.objects.exists())

    def test_prefill_and_owner(self):
        user = User.objects.create_user("a@example.com", "pw-12345678", first_name="Asha")
        self.client.force_login(user)
        page = self.client.get("/contact?enquiry=order&project=sage-house")
        self.assertEqual(page.context["form"].initial["enquiry_type"], "order")
        self.client.post("/contact", VALID)
        self.assertEqual(Enquiry.objects.get().user, user)
