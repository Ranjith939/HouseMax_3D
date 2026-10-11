from django.contrib import admin

from .models import Project, ProjectImage, SavedDesign


class ProjectImageInline(admin.TabularInline):
    model = ProjectImage
    fk_name = "project"
    extra = 0
    fields = ["image", "room_type", "title", "alt", "is_hero", "is_before", "pair", "featured", "sort_order"]


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ["title", "kind", "style", "is_concept", "featured", "sort_order"]
    list_filter = ["kind", "style", "featured", "is_concept"]
    list_editable = ["featured", "sort_order"]
    prepopulated_fields = {"slug": ["title"]}
    filter_horizontal = ["finishes"]
    inlines = [ProjectImageInline]


@admin.register(SavedDesign)
class SavedDesignAdmin(admin.ModelAdmin):
    list_display = ["user", "image", "created_at"]
