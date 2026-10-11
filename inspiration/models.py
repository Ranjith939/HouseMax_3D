from django.conf import settings
from django.db import models
from django.templatetags.static import static
from django.urls import reverse


class Style(models.TextChoices):
    WARM_MINIMAL = "warm-minimal", "Warm minimal"
    CONTEMPORARY = "contemporary", "Contemporary"
    JAPANDI = "japandi", "Japandi"
    INDUSTRIAL = "industrial", "Industrial"
    LUXE = "luxe", "Modern luxe"
    SCANDINAVIAN = "scandinavian", "Scandinavian"


class RoomType(models.TextChoices):
    LIVING = "living", "Living room"
    BEDROOM = "bedroom", "Bedroom"
    KITCHEN = "kitchen", "Kitchen"
    DINING = "dining", "Dining room"
    BATHROOM = "bathroom", "Bathroom"
    OFFICE = "office", "Home office"


class Project(models.Model):
    class Kind(models.TextChoices):
        APARTMENT = "apartment", "Luxury apartment"
        VILLA = "villa", "Contemporary villa"
        HOUSE = "house", "Family home"
        STUDIO = "studio", "Studio apartment"

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=120)
    kind = models.CharField(max_length=12, choices=Kind.choices)
    style = models.CharField(max_length=20, choices=Style.choices, db_index=True)
    summary = models.CharField(max_length=240)
    description = models.TextField()
    brief = models.TextField(blank=True, help_text="What the design set out to solve")
    palette = models.JSONField(default=list, blank=True, help_text='[{"name": "Walnut", "hex": "#6a4630"}, ...]')
    features = models.JSONField(default=list, blank=True, help_text="Featured architectural details")
    finishes = models.ManyToManyField("catalog.MaterialFinish", blank=True, related_name="projects")
    area_sqm = models.PositiveIntegerField(null=True, blank=True)
    is_concept = models.BooleanField(
        default=True, help_text="Concept project rendered by HOUSEMAX (not a client build)"
    )
    featured = models.BooleanField(default=False)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("project_detail", args=[self.slug])

    @property
    def hero(self):
        return self.images.filter(is_hero=True).first() or self.images.exclude(is_before=True).first()

    @property
    def before_after(self):
        before = self.images.filter(is_before=True).first()
        return (before, before.pair) if before and before.pair else None


class ProjectImage(models.Model):
    """One rendered view. The gallery is a browse of these; each belongs to a project."""

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="images")
    image = models.CharField(max_length=200, help_text="Static path, e.g. img/renders/walnut-living.webp")
    room_type = models.CharField(max_length=12, choices=RoomType.choices, db_index=True)
    title = models.CharField(max_length=120)
    caption = models.CharField(max_length=300, blank=True)
    alt = models.CharField(max_length=300)
    mood = models.CharField(max_length=120, blank=True, help_text="Atmosphere, e.g. 'Evening, warm 2700K light'")
    materials_note = models.CharField(max_length=200, blank=True)
    is_hero = models.BooleanField(default=False)
    is_before = models.BooleanField(default=False, help_text="'Before' (empty shell) view; pair with the after image")
    pair = models.ForeignKey("self", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    featured = models.BooleanField(default=False, help_text="Shown large in the gallery")
    scene = models.JSONField(
        default=dict, blank=True, help_text="Finishes used, so 'design similar' can prefill the studio"
    )
    sort_order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["sort_order", "id"]

    def __str__(self):
        return f"{self.project}: {self.title}"

    @property
    def url(self):
        return static(self.image)

    @property
    def studio_url(self):
        return f"/studio/new?room_type={self.room_type}&style={self.project.style}"


class SavedDesign(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_designs")
    image = models.ForeignKey(ProjectImage, on_delete=models.CASCADE, related_name="saved_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [models.UniqueConstraint(fields=["user", "image"], name="uniq_saved_design")]

    def __str__(self):
        return f"{self.user} saved {self.image}"
