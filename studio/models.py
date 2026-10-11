import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone

from inspiration.models import RoomType, Style

PALETTES = {
    "warm-neutrals": ("Warm neutrals", ["#efe7dc", "#d6bfa0", "#9c8a78", "#6a4630"]),
    "soft-earth": ("Soft earth", ["#d9b9a3", "#b5654a", "#9aa68f", "#4b4947"]),
    "monochrome": ("Monochrome", ["#f3efe9", "#b9b4ad", "#7d7a76", "#1f1d1b"]),
    "sage-calm": ("Sage & oak", ["#ddd4c6", "#9aa68f", "#d9bc93", "#5f6b55"]),
    "coastal": ("Coastal light", ["#f4f1ec", "#cfdde0", "#8fa9b5", "#d6bfa0"]),
    "dark-moody": ("Dark & moody", ["#2e2a27", "#4b4947", "#6a4630", "#c49a5a"]),
}
FURNITURE = [
    ("keep-layout", "Keep my current layout"),
    ("replace-all", "Replace all furniture"),
    ("statement", "Add one statement piece"),
    ("storage", "More storage"),
    ("plants", "Add plants"),
    ("lighting", "Layered lighting"),
]
BUDGETS = [("essential", "Essential"), ("mid", "Mid-range"), ("premium", "Premium"), ("luxury", "Luxury")]


def _upload(instance, filename, kind):
    ext = filename.rsplit(".", 1)[-1].lower()
    return f"studio/{instance.user_id}/{instance.pk}/{kind}-{uuid.uuid4().hex[:8]}.{ext}"


def room_upload_path(instance, filename):
    return _upload(instance, filename, "room")


def result_upload_path(instance, filename):
    return _upload(instance, filename, "result")


class DesignSession(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft"
        PROCESSING = "processing"
        COMPLETED = "completed"
        FAILED = "failed"

    STEPS = ["Upload", "Room", "Style", "Customise", "Generate", "Review"]
    STALE_AFTER = timezone.timedelta(minutes=10)

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="design_sessions")
    title = models.CharField(max_length=120, blank=True)
    room_photo = models.ImageField(upload_to=room_upload_path, width_field="photo_width", height_field="photo_height")
    photo_width = models.PositiveIntegerField(null=True, blank=True)
    photo_height = models.PositiveIntegerField(null=True, blank=True)
    room_type = models.CharField(max_length=12, choices=RoomType.choices, blank=True)
    style = models.CharField(max_length=20, choices=Style.choices, blank=True)
    palette = models.CharField(max_length=20, blank=True, choices=[(k, v[0]) for k, v in PALETTES.items()])
    materials = models.ManyToManyField("catalog.MaterialFinish", blank=True, related_name="+")
    furniture = models.JSONField(default=list, blank=True)
    budget = models.CharField(max_length=12, choices=BUDGETS, blank=True)
    notes = models.TextField(max_length=1000, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.DRAFT, db_index=True)
    result_image = models.ImageField(upload_to=result_upload_path, blank=True)
    prompt = models.TextField(blank=True)
    provider = models.CharField(max_length=60, blank=True)
    error = models.CharField(max_length=300, blank=True)
    generation_started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return self.display_title

    @property
    def display_title(self):
        if self.title:
            return self.title
        parts = [self.get_style_display() if self.style else "",
                 self.get_room_type_display() if self.room_type else "room"]
        return " ".join(p for p in parts if p).capitalize() or "Untitled design"

    @property
    def palette_colors(self):
        return PALETTES.get(self.palette, ("", []))[1]

    @property
    def furniture_labels(self):
        labels = dict(FURNITURE)
        return [labels[k] for k in self.furniture if k in labels]

    @property
    def is_ready(self):
        return bool(self.room_photo and self.room_type and self.style)

    @property
    def current_step(self):
        """1-based step the user should see next."""
        if self.status == self.Status.COMPLETED:
            return 6
        if self.status == self.Status.PROCESSING:
            return 5
        if not self.room_type:
            return 2
        if not self.style:
            return 3
        return 4 if not (self.palette or self.furniture or self.notes) else 5

    def mark_stale_if_needed(self):
        if (self.status == self.Status.PROCESSING and self.generation_started_at
                and timezone.now() - self.generation_started_at > self.STALE_AFTER):
            self.status = self.Status.FAILED
            self.error = "Generation timed out. Please try again."
            self.save(update_fields=["status", "error", "updated_at"])
