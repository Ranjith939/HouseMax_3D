import uuid

from django.conf import settings
from django.db import models


class DesignConsultation(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending"
        CONTACTED = "contacted"
        SCHEDULED = "scheduled"
        COMPLETED = "completed"
        CANCELLED = "cancelled"

    ROOM_TYPES = [
        ("living-room", "Living Room"), ("bedroom", "Bedroom"), ("kitchen", "Kitchen"), ("bathroom", "Bathroom"),
        ("dining-room", "Dining Room"), ("office", "Home Office"), ("outdoor", "Outdoor Space"),
        ("entire-home", "Entire Home"),
    ]
    STYLES = [
        ("modern", "Modern"), ("traditional", "Traditional"), ("minimalist", "Minimalist"),
        ("industrial", "Industrial"), ("scandinavian", "Scandinavian"), ("bohemian", "Bohemian"),
        ("farmhouse", "Farmhouse"), ("contemporary", "Contemporary"), ("not-sure", "Not Sure"),
    ]
    BUDGETS = [
        ("under-50k", "Under ₹50,000"), ("50k-2l", "₹50,000 - ₹2,00,000"), ("2l-5l", "₹2,00,000 - ₹5,00,000"),
        ("5l-10l", "₹5,00,000 - ₹10,00,000"), ("over-10l", "Over ₹10,00,000"), ("flexible", "Flexible"),
    ]
    TIMELINES = [
        ("asap", "ASAP"), ("1-month", "Within 1 month"), ("3-months", "Within 3 months"),
        ("6-months", "Within 6 months"), ("planning", "Just planning for now"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="consultations"
    )
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    room_type = models.CharField(max_length=20, choices=ROOM_TYPES)
    style = models.CharField(max_length=20, choices=STYLES, blank=True)
    budget = models.CharField(max_length=20, choices=BUDGETS, blank=True)
    timeline = models.CharField(max_length=20, choices=TIMELINES, blank=True)
    message = models.TextField(max_length=3000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} ({self.get_room_type_display()})"


class Enquiry(models.Model):
    """General contact form submissions (the consultation form remains for design bookings)."""

    class Type(models.TextChoices):
        DESIGN = "design", "Interior design project"
        CONSULTATION = "consultation", "Book a consultation"
        ORDER = "order", "Order or delivery"
        PRODUCT = "product", "Product question"
        PARTNERSHIP = "partnership", "Partnership or trade"
        OTHER = "other", "Something else"

    class Status(models.TextChoices):
        NEW = "new", "New"
        REPLIED = "replied", "Replied"
        CLOSED = "closed", "Closed"

    BUDGETS = DesignConsultation.BUDGETS

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name="enquiries")
    name = models.CharField(max_length=120)
    email = models.EmailField()
    phone = models.CharField(max_length=20, blank=True)
    enquiry_type = models.CharField(max_length=14, choices=Type.choices, default=Type.DESIGN)
    subject = models.CharField(max_length=160)
    message = models.TextField(max_length=4000)
    budget = models.CharField(max_length=20, choices=BUDGETS, blank=True)
    reference = models.CharField(max_length=120, blank=True, help_text="Project or order the enquiry relates to")
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.NEW, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name_plural = "enquiries"

    def __str__(self):
        return f"{self.subject} ({self.email})"
