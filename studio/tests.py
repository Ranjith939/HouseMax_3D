import io
from unittest import mock

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from PIL import Image

from accounts.models import User
from studio import services
from studio.models import DesignSession


def photo(fmt="JPEG", exif=True):
    img = Image.new("RGB", (640, 480), "#c8b8a4")
    buf = io.BytesIO()
    kwargs = {}
    if exif:
        ex = Image.Exif()
        ex[0x8825] = {2: (12, 58, 0)}  # GPS block
        kwargs["exif"] = ex
    img.save(buf, fmt, **kwargs)
    return SimpleUploadedFile("room.jpg", buf.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT="/tmp/housemax-test-media")
class StudioTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@example.com", "pw-12345678")
        self.client.force_login(self.user)

    def upload(self):
        response = self.client.post("/studio/new", {"room_photo": photo(), "room_type": "living", "style": "japandi"})
        session = DesignSession.objects.get()
        self.assertRedirects(response, f"/studio/{session.pk}", fetch_redirect_response=False)
        return session

    def test_upload_strips_exif_and_is_private(self):
        session = self.upload()
        with session.room_photo.open("rb") as fh:
            self.assertFalse(Image.open(fh).getexif())
        self.assertEqual(self.client.get(f"/studio/{session.pk}/photo").status_code, 200)
        self.client.force_login(User.objects.create_user("b@example.com", "pw-12345678"))
        self.assertEqual(self.client.get(f"/studio/{session.pk}/photo").status_code, 404)
        self.assertEqual(self.client.get(f"/studio/{session.pk}").status_code, 404)

    def test_rejects_non_image(self):
        fake = SimpleUploadedFile("room.jpg", b"not an image", content_type="image/jpeg")
        response = self.client.post("/studio/new", {"room_photo": fake, "room_type": "living", "style": "japandi"})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(DesignSession.objects.exists())

    @override_settings(OPENAI_API_KEY="")
    def test_generate_without_service_shows_dev_state_and_does_nothing(self):
        session = self.upload()
        page = self.client.get(f"/studio/{session.pk}")
        self.assertContains(page, "AI generation is not connected")
        self.client.post(f"/studio/{session.pk}/generate")
        session.refresh_from_db()
        self.assertEqual(session.status, "draft")
        self.assertFalse(session.result_image)

    @override_settings(OPENAI_API_KEY="sk-test", STUDIO_GENERATION_ENABLED=True)
    def test_generate_saves_result_from_service(self):
        session = self.upload()
        png = io.BytesIO()
        Image.new("RGB", (32, 32), "#6a4630").save(png, "PNG")
        import base64

        fake = mock.Mock(data=[mock.Mock(b64_json=base64.b64encode(png.getvalue()).decode())])
        with mock.patch("openai.OpenAI") as client_cls, mock.patch("studio.services.threading.Thread") as thread:
            client_cls.return_value.images.edit.return_value = fake
            thread.side_effect = lambda target, args, daemon: mock.Mock(start=lambda: services._run(*args))
            self.client.post(f"/studio/{session.pk}", {"action": "generate", "room_type": "living", "style": "japandi",
                                                        "palette": "warm-neutrals", "furniture": ["plants"]})
        session.refresh_from_db()
        self.assertEqual(session.status, "completed")
        self.assertIn("japandi", session.prompt)
        self.assertIn("Warm neutrals", session.prompt)
        self.assertTrue(session.result_image)
        self.assertContains(self.client.get(f"/studio/{session.pk}/status"), "Redesign")

    @override_settings(OPENAI_API_KEY="sk-test")
    def test_provider_failure_is_reported_not_faked(self):
        session = self.upload()
        with mock.patch("openai.OpenAI") as client_cls, mock.patch("studio.services.threading.Thread") as thread:
            client_cls.return_value.images.edit.side_effect = RuntimeError("429 rate limit")
            thread.side_effect = lambda target, args, daemon: mock.Mock(start=lambda: services._run(*args))
            self.client.post(f"/studio/{session.pk}/generate")
        session.refresh_from_db()
        self.assertEqual(session.status, "failed")
        self.assertIn("busy", session.error)
        self.assertFalse(session.result_image)

    def test_stale_processing_job_is_marked_failed(self):
        from django.utils import timezone

        session = self.upload()
        DesignSession.objects.filter(pk=session.pk).update(status="processing",
                                                           generation_started_at=timezone.now() - timezone.timedelta(hours=1))
        self.client.get(f"/studio/{session.pk}")
        session.refresh_from_db()
        self.assertEqual(session.status, "failed")
