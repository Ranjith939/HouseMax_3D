import json

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from accounts.models import User
from planner.models import SavedPlan


class PlannerTests(TestCase):
    def test_pages_render(self):
        self.assertContains(self.client.get("/planner"), "/bp3d/new_plan.html")
        self.assertContains(self.client.get("/planner/view"), "/bp3d/view_plan.html")

    def test_save_view_and_isolation(self):
        user = User.objects.create_user("a@example.com", "pw-12345678")
        self.client.force_login(user)
        upload = SimpleUploadedFile("room.json", json.dumps({"floorplan": {}}).encode(), "application/json")
        self.client.post("/planner/save", {"name": "Room", "plan": upload})
        plan = SavedPlan.objects.get()
        self.assertEqual(self.client.get(f"/planner/plans/{plan.pk}.json").json(), {"floorplan": {}})
        self.assertContains(self.client.get("/planner/view", {"plan": plan.pk}), f"?plan=/planner/plans/{plan.pk}.json")
        self.client.force_login(User.objects.create_user("b@example.com", "pw-12345678"))
        self.assertEqual(self.client.get(f"/planner/plans/{plan.pk}.json").status_code, 404)

    def test_invalid_upload(self):
        self.client.force_login(User.objects.create_user("a@example.com", "pw-12345678"))
        self.client.post("/planner/save", {"plan": SimpleUploadedFile("x.json", b"not json")})
        self.assertFalse(SavedPlan.objects.exists())
